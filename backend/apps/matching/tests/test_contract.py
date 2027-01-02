"""
Contract Tests: Django payloads vs the FastAPI engine's Pydantic schemas (0.6.0).

Proves both sides of the contract (docs/ai/MATCHING_CONTRACT.md) agree: a
request built by Django validates against the engine's MatchRequest, the real
v2.2 rules engine answers it with a body Django parses, a forced engine failure
answers with the error envelope (and error reference) Django parses, and the
response validation rules on both sides match.

Skipped automatically when the engine dependencies (FastAPI/Pydantic) are not
installed in the Django test environment.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A + Component B
"""

import os
import unittest
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase

from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.schemas import matching_request
from apps.matching.schemas.matching_response import (
    EngineErrorPayload,
    MatchingResponsePayload,
)
from apps.matching.services import request_builder
from apps.matching.services.request_builder import (
    build_matching_request,
    evidence_type_token,
)
from apps.matching.tests.helpers import (
    EVALUATION_DATE,
    candidate,
    eligible_result,
    engine_success_response,
    requirement,
)

try:
    from fastapi.testclient import TestClient

    from ai_matching.core import constants as engine_constants
    from ai_matching.main import app as engine_app
    from ai_matching.schemas.matching import MatchRequest
    from ai_matching.schemas.result import MatchResponse
    from ai_matching.services import matching_pipeline
    from ai_matching.tests.factories import engine_auth_headers

    ENGINE_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    ENGINE_AVAILABLE = False

# Set REQUIRE_ENGINE_TESTS=1 in CI so a missing engine install FAILS instead of
# being reported as skipped (ISSUES.md ISSUE-045).
REQUIRE_ENGINE_TESTS = os.environ.get("REQUIRE_ENGINE_TESTS") == "1"


class EngineAvailabilityTests(SimpleTestCase):
    def test_engine_dependencies_present_when_required(self):
        if not REQUIRE_ENGINE_TESTS:
            self.skipTest("REQUIRE_ENGINE_TESTS is not set; contract tests may skip.")
        self.assertTrue(
            ENGINE_AVAILABLE,
            "REQUIRE_ENGINE_TESTS=1 but the FastAPI engine dependencies are not installed "
            "(pip install -r ai_matching/requirements-dev.txt).",
        )


@unittest.skipUnless(ENGINE_AVAILABLE, "FastAPI engine dependencies are not installed.")
class DjangoEngineContractTests(SimpleTestCase):
    def _request_body(self, candidates=None):
        candidates = (
            candidates if candidates is not None else [candidate(1), candidate(2)]
        )
        return build_matching_request(
            requirement(), candidates, EVALUATION_DATE, "corr-1"
        ).to_dict()

    def test_shared_constants_agree(self):
        self.assertEqual(
            matching_request.CONTRACT_VERSION, engine_constants.CONTRACT_VERSION
        )
        self.assertEqual(matching_request.RULES_VERSION, engine_constants.RULES_VERSION)
        self.assertEqual(
            request_builder.MAX_CANDIDATES_PER_REQUEST,
            engine_constants.MAX_CANDIDATES_PER_REQUEST,
        )
        self.assertEqual(
            request_builder.MAX_LONG_TEXT_LENGTH, engine_constants.MAX_LONG_TEXT_LENGTH
        )
        self.assertEqual(
            request_builder.MANUAL_REVIEW_OPERATOR,
            engine_constants.MANUAL_REVIEW_OPERATOR,
        )

    def test_active_category_agrees_with_the_engine(self):
        """v1.3: Django's requirement gate and the engine agree on the one active category."""
        from ai_matching.services.preprocessing import normalise_category

        self.assertEqual(
            {matching_request.ACTIVE_CATEGORY_CODE},
            set(engine_constants.ACTIVE_CATEGORY_CODES),
        )
        for token in matching_request.ACTIVE_CATEGORY_TOKENS:
            with self.subTest(token=token):
                self.assertEqual(
                    normalise_category(token).code,
                    matching_request.ACTIVE_CATEGORY_CODE,
                )

    def test_registry_category_codes_are_the_engine_codes(self):
        """NEW-04 (D-02): every approved registry category code is the engine's own code, so
        a product in one of the four inactive categories is left out as category_not_active,
        never a Category Fail; AGRICULTURE_FOOD is the only active one (v1.3-C4)."""
        from ai_matching.services.preprocessing import normalise_category
        from apps.registry.controlled_values import ProductCategoryCode

        for code in ProductCategoryCode.values:
            with self.subTest(code=code):
                self.assertEqual(normalise_category(code).code, code)
        self.assertEqual(
            {c for c in ProductCategoryCode.values}
            & set(engine_constants.ACTIVE_CATEGORY_CODES),
            {"AGRICULTURE_FOOD"},
        )
        self.assertEqual(
            sorted(ProductCategoryCode.values),
            sorted(
                [
                    "AGRICULTURE_FOOD",
                    "CHEMICALS",
                    "MARINE_PRODUCTS",
                    "MINERALS_METALS",
                    "PETROLEUM_PRODUCTS",
                ]
            ),
        )

    def test_older_demand_categories_are_recognised_by_the_engine(self):
        """NEW-04: the older v1.4 values a requirement may still hold are recognised (so an inactive
        one is blocked with its reason), never left unrecognised or mapped to another category."""
        from ai_matching.services.preprocessing import normalise_category
        from apps.demand.models import ProductCategory

        expected = {
            "Agriculture and Food": "AGRICULTURE_FOOD",
            "Textiles": "TEXTILES",
            "Engineering Goods": "ENGINEERING",
            "Electronic Goods": "ELECTRONICS",
            "Chemicals": "CHEMICALS",
            "Minerals & Metals": "MINERALS_METALS",
            "Marine Products": "MARINE_PRODUCTS",
        }
        self.assertEqual(set(ProductCategory.values), set(expected))
        for value, code in expected.items():
            with self.subTest(value=value):
                self.assertEqual(normalise_category(value).code, code)

    def test_django_request_validates_against_engine_schema(self):
        validated = MatchRequest.model_validate(self._request_body())
        self.assertEqual(len(validated.candidates), 2)
        self.assertEqual(validated.rules_version, engine_constants.RULES_VERSION)
        self.assertEqual(validated.requirement.mandatory_criteria[0].operator, "equals")

    def test_full_round_trip_through_real_rules_engine(self):
        """Django request -> real v2.2 rules engine (no model, no weights) -> Django parse."""
        body = self._request_body(
            [
                candidate(1),
                candidate(2, moq_value=Decimal(9000)),
                candidate(3, lead_time_value=None),
                candidate(4, product_category="SHELF_STABLE_FOOD"),
            ]
        )
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=body
        )
        self.assertEqual(response.status_code, 200, response.text)
        parsed = MatchingResponsePayload.from_dict(response.json())
        by_id = {r.candidate_id: r.eligibility_result for r in parsed.results}
        self.assertEqual(
            by_id,
            {
                candidate(1).candidate_id: "ELIGIBLE",
                candidate(2).candidate_id: "NOT_ELIGIBLE",
                candidate(3).candidate_id: "INFORMATION_REQUIRED",
            },
        )
        # v1.3: a Phase 2 category candidate is not included, with a reason, and gets no result.
        self.assertEqual(
            [(n.candidate_id, n.reason_code) for n in parsed.not_included],
            [(candidate(4).candidate_id, "category_not_active")],
        )
        self.assertEqual(
            (parsed.engine, parsed.rules_version),
            ("deterministic_rules", matching_request.RULES_VERSION),
        )

    def test_requirement_in_phase2_category_is_refused_by_the_engine(self):
        """v1.3 defence in depth: Django blocks it first; the engine answers 409, never a Category Fail."""
        body = build_matching_request(
            requirement(product_category="ENG_COMPONENT"),
            [candidate(1)],
            EVALUATION_DATE,
            "corr-1",
        ).to_dict()
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=body
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "category_not_active")

    def test_undefined_evidence_assurance_level_is_unknown_through_the_engine(self):
        """v1.3: legacy evidence criteria without an assurance level reach evaluation as Unknown."""
        req = requirement(
            evidence_criteria=(
                matching_request.EvidenceCriterionPayload("TEST_REPORT", "mandatory"),
            )
        )
        request = build_matching_request(req, [candidate(1)], EVALUATION_DATE, "corr-1")
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=request.to_dict()
        )
        self.assertEqual(response.status_code, 200, response.text)
        findings = {
            f.rule: f.outcome
            for f in MatchingResponsePayload.from_dict(response.json())
            .results[0]
            .mandatory_findings
        }
        self.assertEqual(findings["REQUIRED_EVIDENCE"], "UNKNOWN")

    def test_cfg_fields_round_trip_through_the_real_engine(self):
        """0.4.0: evidence verification (CFG-01), price unit (CFG-07) and delivery window (CFG-08) are honoured."""
        req = requirement(
            evidence_criteria=(
                matching_request.EvidenceCriterionPayload(
                    "TEST_REPORT", "mandatory", "source_check"
                ),
            ),
            target_price_max=Decimal(12),
            currency_code="USD",
            price_basis="FOB",
            delivery_window_start="2026-12-01",
            delivery_window_end="2026-12-31",
        )
        cand = candidate(
            1,
            price_min=Decimal(9),
            price_max=Decimal(11),
            currency="USD",
            price_basis="FOB",
            price_unit="PIECES",
        )
        request = build_matching_request(req, [cand], EVALUATION_DATE, "corr-1")
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=request.to_dict()
        )
        self.assertEqual(response.status_code, 200, response.text)
        parsed = MatchingResponsePayload.from_dict(response.json())
        parsed.check_matches_request(request)
        findings = {f.rule: f.outcome for f in parsed.results[0].mandatory_findings}
        self.assertEqual(findings["COMMERCIAL_FIT"], "PASS")
        self.assertEqual(findings["QUANTITY_CAPACITY"], "PASS")
        self.assertEqual(
            findings["REQUIRED_EVIDENCE"], "UNKNOWN"
        )  # unverified document, source check needed
        self.assertEqual(parsed.results[0].eligibility_result, "INFORMATION_REQUIRED")

    def test_candidate_without_ready_assessment_is_refused_by_the_engine(self):
        """CFG-05: a candidate Django should have prefiltered out is refused (422), never evaluated."""
        body = build_matching_request(
            requirement(),
            [candidate(1, readiness_outcome="information_required")],
            EVALUATION_DATE,
            "corr-1",
        ).to_dict()
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=body
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["code"], "validation_error")

    def test_real_engine_response_answers_the_request_it_was_sent(self):
        """#119: the real engine's echo of IDs and input versions passes Django's cross-check."""
        request = build_matching_request(
            requirement(), [candidate(1), candidate(2)], EVALUATION_DATE, "corr-1"
        )
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=request.to_dict()
        )
        self.assertEqual(response.status_code, 200, response.text)
        MatchingResponsePayload.from_dict(response.json()).check_matches_request(
            request
        )

    def test_forced_engine_failure_answers_with_parseable_envelope_and_reference(self):
        with mock.patch.object(
            matching_pipeline,
            "evaluate_candidate",
            side_effect=RuntimeError("synthetic"),
        ):
            response = TestClient(engine_app, headers=engine_auth_headers()).post(
                "/match",
                json=self._request_body(),
                headers={"X-Correlation-ID": "corr-1"},
            )
        self.assertEqual(response.status_code, 500)
        error = EngineErrorPayload.from_dict(response.json())
        self.assertEqual(
            (error.code, error.correlation_id), ("rule_evaluation_failed", "corr-1")
        )
        self.assertTrue(error.error_reference.startswith("MER-"))

    def test_synthetic_success_body_is_valid_on_both_sides(self):
        body = engine_success_response()
        MatchResponse.model_validate(body)
        MatchingResponsePayload.from_dict(body)

    def test_product_type_reason_codes_round_trip_through_real_engine(self):
        """NEW-51: missing -> PRODUCT_TYPE_MISSING; invalid/different -> PRODUCT_TYPE_MISMATCH; pass -> None."""
        body = self._request_body(
            [
                candidate(1, product_type_code="CUMIN_SEEDS"),
                candidate(2, product_type_code=""),
                candidate(3, product_type_code="BLACK_PEPPER"),
                candidate(4, product_type_code="cumin_seeds"),
            ]
        )
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=body
        )
        self.assertEqual(response.status_code, 200, response.text)
        parsed = MatchingResponsePayload.from_dict(response.json())
        self.assertEqual(parsed.not_included, ())
        by_id = {
            r.candidate_id: next(
                f for f in r.mandatory_findings if f.rule == "PRODUCT_TYPE"
            )
            for r in parsed.results
        }
        self.assertIsNone(by_id[candidate(1).candidate_id].reason_code)
        self.assertEqual(
            by_id[candidate(2).candidate_id].reason_code, "PRODUCT_TYPE_MISSING"
        )
        self.assertEqual(
            by_id[candidate(3).candidate_id].reason_code, "PRODUCT_TYPE_MISMATCH"
        )
        self.assertEqual(
            by_id[candidate(4).candidate_id].reason_code, "PRODUCT_TYPE_MISMATCH"
        )

    def test_lab_report_validity_and_lot_reason_codes_round_trip_through_real_engine(
        self,
    ):
        """NEW-40: day 90 passes; day 91 -> EVIDENCE_EXPIRED; wrong lot -> EVIDENCE_SCOPE_MISMATCH; missing -> MISSING_EVIDENCE."""
        req = requirement(
            evidence_criteria=(
                matching_request.EvidenceCriterionPayload(
                    evidence_type="LAB_REPORT",
                    classification="mandatory",
                    verification="source_check",
                    lot_number="LOT-100",
                ),
            )
        )
        c1 = candidate(
            1,
            evidence=(
                matching_request.EvidencePayload(
                    evidence_type="LAB_REPORT",
                    condition="THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    test_date="2026-09-02",  # exactly 90 days before 2026-12-01
                    lot_number="LOT-100",
                ),
            ),
        )
        c2 = candidate(
            2,
            evidence=(
                matching_request.EvidencePayload(
                    evidence_type="LAB_REPORT",
                    condition="THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    test_date="2026-09-01",  # 91 days before 2026-12-01
                    lot_number="LOT-100",
                ),
            ),
        )
        c3 = candidate(
            3,
            evidence=(
                matching_request.EvidencePayload(
                    evidence_type="LAB_REPORT",
                    condition="THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    test_date="2026-11-20",
                    lot_number="LOT-999",
                ),
            ),
        )
        c4 = candidate(4, evidence=())

        body = build_matching_request(
            req, [c1, c2, c3, c4], EVALUATION_DATE, "corr-new40"
        ).to_dict()
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=body
        )
        self.assertEqual(response.status_code, 200, response.text)
        parsed = MatchingResponsePayload.from_dict(response.json())
        by_id = {
            r.candidate_id: next(
                f for f in r.mandatory_findings if f.rule == "REQUIRED_EVIDENCE"
            )
            for r in parsed.results
        }
        self.assertEqual(by_id[c1.candidate_id].outcome, "PASS")
        self.assertIsNone(by_id[c1.candidate_id].reason_code)
        self.assertEqual(by_id[c2.candidate_id].outcome, "UNKNOWN")
        self.assertEqual(by_id[c2.candidate_id].reason_code, "EVIDENCE_EXPIRED")
        self.assertEqual(by_id[c3.candidate_id].outcome, "UNKNOWN")
        self.assertEqual(by_id[c3.candidate_id].reason_code, "EVIDENCE_SCOPE_MISMATCH")
        self.assertEqual(by_id[c4.candidate_id].outcome, "UNKNOWN")
        self.assertEqual(by_id[c4.candidate_id].reason_code, "MISSING_EVIDENCE")

    def test_dictionary_switch_off_by_default_and_stores_version_only_when_on(self):
        """NEW-54: dictionary_version is empty when switch is off and v0.9.2 when on."""
        from unittest.mock import patch

        req = requirement(
            mandatory_criteria=(
                matching_request.MandatoryCriteriaPayload(
                    criterion_key="spec.moisture_content",
                    operator="lte",
                    value={"value": 10.5, "unit": "PCT_MASS"},
                ),
            )
        )
        cand = candidate(
            1,
            declared_attributes={
                "spec.moisture_content": {"value": 9.0, "unit": "PCT_MASS"}
            },
        )
        body = build_matching_request(
            req, [cand], EVALUATION_DATE, "corr-new54"
        ).to_dict()

        # Default (switch OFF): dictionary_version stays empty.
        off_resp = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=body
        )
        self.assertEqual(off_resp.status_code, 200, off_resp.text)
        off_parsed = MatchingResponsePayload.from_dict(off_resp.json())
        self.assertEqual(off_parsed.dictionary_version, "")

        # Switch ON: dictionary_version is v0.9.2 and unapproved grade key is refused.
        with patch.dict("os.environ", {"MATCHING_DICTIONARY_ENABLED": "true"}):
            on_resp = TestClient(engine_app, headers=engine_auth_headers()).post(
                "/match", json=body
            )
            self.assertEqual(on_resp.status_code, 200, on_resp.text)
            on_parsed = MatchingResponsePayload.from_dict(on_resp.json())
            self.assertEqual(on_parsed.dictionary_version, "v0.9.2")

            bad_req = requirement(
                mandatory_criteria=(
                    matching_request.MandatoryCriteriaPayload(
                        criterion_key="spec.grade",
                        operator="equals",
                        value={"value": "GRADE_I"},
                    ),
                )
            )
            bad_body = build_matching_request(
                bad_req, [cand], EVALUATION_DATE, "corr-new54-bad"
            ).to_dict()
            bad_resp = TestClient(engine_app, headers=engine_auth_headers()).post(
                "/match", json=bad_body
            )
            self.assertEqual(bad_resp.status_code, 422)


class ResponseValidationTests(SimpleTestCase):
    def _rejects(self, body):
        with self.assertRaises(InvalidMatchingPayloadError):
            MatchingResponsePayload.from_dict(body)

    def test_result_contradicting_its_findings_rejected(self):
        """v2.2 §9.3 is re-checked on the Django side."""
        findings = [
            {"rule": "MOQ", "criterion_key": "moq", "outcome": "FAIL", "detail": ""}
        ]
        self._rejects(
            engine_success_response(
                results=[eligible_result(mandatory_findings=findings)]
            )
        )

    def test_preferences_on_a_non_eligible_result_rejected(self):
        findings = [
            {"rule": "MOQ", "criterion_key": "moq", "outcome": "UNKNOWN", "detail": ""}
        ]
        self._rejects(
            engine_success_response(
                results=[
                    eligible_result(
                        eligibility_result="INFORMATION_REQUIRED",
                        mandatory_findings=findings,
                    )
                ]
            )
        )

    def test_preference_counts_must_match(self):
        self._rejects(
            engine_success_response(results=[eligible_result(preferences_met=1)])
        )

    def test_non_string_reason_code_rejected(self):
        findings = [
            {
                "rule": "PRODUCT_TYPE",
                "criterion_key": "product_type_code",
                "outcome": "FAIL",
                "reason_code": 123,
                "detail": "",
            }
        ]
        self._rejects(
            engine_success_response(
                results=[
                    eligible_result(
                        eligibility_result="NOT_ELIGIBLE",
                        mandatory_findings=findings,
                    )
                ]
            )
        )

    def test_unknown_rule_or_outcome_rejected(self):
        bad_rule = [
            {
                "rule": "SEMANTIC_SIMILARITY",
                "criterion_key": "x",
                "outcome": "PASS",
                "detail": "",
            }
        ]
        bad_outcome = [
            {"rule": "MOQ", "criterion_key": "x", "outcome": "MAYBE", "detail": ""}
        ]
        self._rejects(
            engine_success_response(
                results=[eligible_result(mandatory_findings=bad_rule)]
            )
        )
        self._rejects(
            engine_success_response(
                results=[eligible_result(mandatory_findings=bad_outcome)]
            )
        )

    def test_other_engines_and_rules_versions_rejected(self):
        """D-26: a body from any alternative engine or rule set is never stored."""
        self._rejects(engine_success_response(engine="hybrid"))
        self._rejects(engine_success_response(rules_version="v0-UNAPPROVED"))

    def test_failed_status_is_never_parsed_as_results(self):
        self._rejects(engine_success_response(status="failed"))

    def test_duplicate_candidate_rejected(self):
        self._rejects(
            engine_success_response(results=[eligible_result(), eligible_result()])
        )

    def test_result_without_findings_or_explanation_rejected(self):
        self._rejects(
            engine_success_response(results=[eligible_result(mandatory_findings=[])])
        )
        self._rejects(
            engine_success_response(results=[eligible_result(explanation=[])])
        )

    def test_zero_results_is_valid(self):
        """An honest empty result is a valid response."""
        self.assertEqual(
            MatchingResponsePayload.from_dict(
                engine_success_response(results=[])
            ).results,
            (),
        )

    # ISSUE #120: a malformed warnings field is a contract violation (D-26 failed run), not a crash.
    def test_malformed_candidate_warnings_rejected(self):
        for bad in (
            None,
            5,
            "text",
            {"flag": "x"},
            [None],
            ["text"],
            [{"flag": "MISSING", "field": "moq"}],
            [{"flag": "MISSING", "field": "moq", "message": None}],
        ):
            with self.subTest(warnings=bad):
                self._rejects(
                    engine_success_response(results=[eligible_result(warnings=bad)])
                )

    def test_malformed_run_warnings_rejected(self):
        for bad in (None, 5, "No ELIGIBLE candidates", {"a": 1}, [None], [3]):
            with self.subTest(run_warnings=bad):
                self._rejects(engine_success_response(run_warnings=bad))

    def test_well_formed_warnings_parsed_and_absent_warnings_default_to_empty(self):
        warning = {
            "flag": "MISSING",
            "field": "moq_value",
            "message": "MOQ not provided.",
        }
        parsed = MatchingResponsePayload.from_dict(
            engine_success_response(
                results=[eligible_result(warnings=[warning])],
                run_warnings=["No ELIGIBLE candidates"],
            )
        )
        self.assertEqual(parsed.results[0].warnings[0].field, "moq_value")
        self.assertEqual(parsed.run_warnings, ("No ELIGIBLE candidates",))
        body = engine_success_response()
        del body["run_warnings"]
        del body["results"][0]["warnings"]
        parsed = MatchingResponsePayload.from_dict(body)
        self.assertEqual((parsed.run_warnings, parsed.results[0].warnings), ((), ()))


def _not_included(**overrides) -> dict:
    item = {
        "candidate_id": "11111111-1111-4111-8111-000000000001",
        "supplier_id": "22222222-2222-4222-8222-000000000001",
        "reason_code": "category_not_active",
        "detail": "Phase 2 category.",
    }
    item.update(overrides)
    return item


class ResponseMatchesRequestTests(SimpleTestCase):
    """#119: a response must answer the exact request that was sent."""

    def test_candidate_reported_as_not_included_is_accounted_for(self):
        """v1.3: a candidate may be answered by a not-included entry instead of a result."""
        body = engine_success_response(results=[], not_included=[_not_included()])
        MatchingResponsePayload.from_dict(body).check_matches_request(self.request)

    def test_malformed_not_included_rejected(self):
        for bad in (None, 5, [None], [{"candidate_id": "x"}]):
            with (
                self.subTest(not_included=bad),
                self.assertRaises(InvalidMatchingPayloadError),
            ):
                MatchingResponsePayload.from_dict(
                    engine_success_response(not_included=bad)
                )

    def setUp(self):
        self.request = build_matching_request(
            requirement(), [candidate(1)], EVALUATION_DATE, "corr-1"
        )

    def _check(self, body=None, **result_overrides):
        body = body or engine_success_response(
            results=[eligible_result(**result_overrides)]
        )
        MatchingResponsePayload.from_dict(body).check_matches_request(self.request)

    def test_matching_response_accepted(self):
        self._check()

    def test_mismatches_rejected(self):
        cases = {
            "requirement": engine_success_response(
                requirement_id="00000000-0000-4000-8000-0000000000ff"
            ),
            "requirement version": engine_success_response(requirement_version=2),
            "evaluation date": engine_success_response(evaluation_date="2026-12-02"),
            "missing candidate": engine_success_response(results=[]),
            "unknown candidate": engine_success_response(
                results=[eligible_result(candidate_id="x")]
            ),
            "supplier": engine_success_response(
                results=[eligible_result(supplier_id="y")]
            ),
            "product version": engine_success_response(
                results=[eligible_result(product_version=2)]
            ),
            "assessment": engine_success_response(
                results=[eligible_result(assessment_id="a-1")]
            ),
            "readiness outcome": engine_success_response(
                results=[eligible_result(readiness_outcome="READY")]
            ),
            "both result and not included": engine_success_response(
                not_included=[_not_included()]
            ),
            "not included with another supplier": engine_success_response(
                results=[], not_included=[_not_included(supplier_id="someone-else")]
            ),
            "unknown not-included candidate": engine_success_response(
                not_included=[_not_included(candidate_id="x")]
            ),
        }
        for name, body in cases.items():
            with self.subTest(name), self.assertRaises(InvalidMatchingPayloadError):
                self._check(body)


@unittest.skipUnless(ENGINE_AVAILABLE, "FastAPI engine dependencies are not installed.")
class EvidenceTypeAgreesWithEngineTests(SimpleTestCase):
    """NEW-39: Django and the engine must agree on whether two evidence types are the same."""

    def test_every_spelling_gives_the_engine_token(self):
        from ai_matching.services.preprocessing import normalise_evidence_type

        for value in (
            "",
            "  ",
            "ISO_9001",
            "iso 9001",
            " Phytosanitary  certificate ",
            "Lab-report/COA",
            "A & B",
            "_x_",
            "tab\there",
            "\uff29\uff33\uff2f 9001",
            "caf\u00e9",
            "stra\u00dfe",
            "a\u00a0b",
            "zero\u200bwidth",
            "\u200blead",
            "\u8d28\u68c0\u62a5\u544a",
        ):
            with self.subTest(value=value):
                self.assertEqual(
                    evidence_type_token(value), normalise_evidence_type(value)
                )
