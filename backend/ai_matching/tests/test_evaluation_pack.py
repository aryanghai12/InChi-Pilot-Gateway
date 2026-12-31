"""
Deterministic Matching Engine Evaluation Pack: engine-level cases (M6-AC7, M11-AC8).

Each test is one case of docs/ai/EVALUATION_PACK.md, with the same ID. The expected
outcome is written in the case before the run and is checked by the run. All data is
synthetic. The cases that need the Django endpoint and database (EV-13 gate, D-26
through the API, execution timestamps) are in
apps/matching/tests/test_evaluation_pack_api.py.

Status (BNCS review, December 2026): interim engine-level test evidence, not final
acceptance evidence. The engine is the Baseline v2.2 deterministic rules engine; no AI
capability is evaluated.

Scope (configuration v1.3): the only active category is Agriculture & Food
(AGRICULTURE_FOOD), product types cumin seeds and black pepper. The CFG-06/CFG-11
attribute dictionary is not approved yet (D-29), so these cases configure no `spec.*`
attribute: the specification is free text and always UNKNOWN, and no cumin or black
pepper candidate can be ELIGIBLE yet. Pending in the pack, not tested here: the
ELIGIBLE cases with preferences and the per-attribute PASS/FAIL/UNKNOWN cases (after the
dictionary is approved).

EV-18, product type (BNCS Q5), is tested here from contract 0.5.0 / rules v2.2-rules-r3:
a missing, unrecognised or different product type is Product Type FAIL and NOT_ELIGIBLE,
and product type can never be configured as a criterion or a preference. Each buyer and
supplier below carries the product type of its product.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import itertools
import unittest
from unittest import mock

from fastapi.testclient import TestClient
from pydantic import ValidationError

from ai_matching.core.constants import (
    CONTRACT_VERSION,
    RULES_VERSION,
    CriterionOutcome,
    EligibilityResult,
    MatchingRule,
    QualityFlag,
)
from ai_matching.core.exceptions import (
    CategoryNotActiveError,
    InvalidRequestError,
    RequirementIncompleteError,
    RequirementNotReadyError,
    RuleEvaluationError,
)
from ai_matching.main import app
from ai_matching.schemas.matching import MatchRequest
from ai_matching.services import matching_pipeline
from ai_matching.services.matching_pipeline import run_pipeline
from ai_matching.tests.factories import (
    EVALUATION_DATE,
    candidate_payload,
    engine_auth_headers,
    match_request_payload,
    requirement_payload,
)

R = MatchingRule
PASS, UNKNOWN, FAIL = (
    CriterionOutcome.PASS,
    CriterionOutcome.UNKNOWN,
    CriterionOutcome.FAIL,
)
ELIGIBLE = EligibilityResult.ELIGIBLE
INFORMATION_REQUIRED = EligibilityResult.INFORMATION_REQUIRED
NOT_ELIGIBLE = EligibilityResult.NOT_ELIGIBLE

_PRODUCTS = {
    "CUMIN_SEEDS": ("Synthetic whole cumin seeds", "Synthetic Spice Exporter One"),
    "BLACK_PEPPER": ("Synthetic black pepper", "Synthetic Spice Exporter Two"),
}


def buyer(product: str = "CUMIN_SEEDS", **overrides) -> dict:
    """10 METRIC_TONNE within 30 days, a mandatory test report (presence). No spec attribute (D-29 pending)."""
    name, _ = _PRODUCTS[product]
    payload = {
        "title": f"{name}, trial order",
        "product_category": "AGRICULTURE_FOOD",
        "product_type_code": product,
        "specification_text": f"{name}; grade and purity per buyer specification (attributes pending D-29).",
        "target_market": "CN",
        "quantity_value": "10",
        "quantity_unit": "METRIC_TONNE",
        "price_unit": "METRIC_TONNE",
        "required_lead_time_value": 30,
        "required_lead_time_unit": "DAYS",
        "mandatory_criteria": [],
        "preference_criteria": [],
        "evidence_criteria": [
            {
                "evidence_type": "TEST_REPORT",
                "classification": "mandatory",
                "verification": "presence",
            }
        ],
    }
    payload.update(overrides)
    return requirement_payload(**payload)


def supplier(index: int = 1, product: str = "CUMIN_SEEDS", **overrides) -> dict:
    """20 METRIC_TONNE a month, MOQ 5, 21 days, USD 2,500–2,800 FOB per tonne, source-checked test report."""
    name, supplier_name = _PRODUCTS[product]
    payload = {
        "supplier_name": supplier_name,
        "supplier_industry_description": "Synthetic spice processing and export.",
        "product_name": name,
        "product_category": "Agriculture & Food",
        "product_type_code": product,
        "description": f"{name}, synthetic record.",
        "specifications": "Synthetic: grade to be confirmed.",
        "origin": "IN",
        "moq_value": "5",
        "moq_unit": "METRIC_TONNE",
        "capacity_quantity": "20",
        "capacity_unit": "METRIC_TONNE",
        "capacity_period": "MONTH",
        "lead_time_value": 21,
        "lead_time_unit": "DAYS",
        "price_min": "2500",
        "price_max": "2800",
        "currency": "USD",
        "price_basis": "FOB",
        "price_unit": "METRIC_TONNE",
        "declared_attributes": {},
        "evidence": [
            {
                "evidence_type": "TEST_REPORT",
                "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
            }
        ],
    }
    payload.update(overrides)
    return candidate_payload(index, **payload)


def run(candidates: list[dict], requirement: dict | None = None):
    return run_pipeline(
        MatchRequest(**match_request_payload(candidates, requirement or buyer()))
    )


def only(candidates: list[dict], requirement: dict | None = None):
    response = run(candidates, requirement)
    assert len(response.results) == 1
    return response.results[0]


def outcomes(result) -> dict:
    found: dict = {}
    for finding in result.mandatory_findings:
        found.setdefault(finding.rule, []).append(finding.outcome)
    return found


ENVELOPE_KEYS = {"code", "message", "field_errors", "correlation_id", "error_reference"}


PRICED = {"target_price_max": "3000", "currency_code": "USD", "price_basis": "FOB"}
REVIEWER_FAILURE = {
    "reason": "Synthetic: report batch number does not match the lot",
    "audit_event_id": "evt-ev-11",
}


# (case ID, requirement overrides, candidate overrides, expected result, expected outcome per rule)
OUTCOME_CASES = [
    (
        "EV-01",
        {},
        {},
        INFORMATION_REQUIRED,
        {
            R.CATEGORY_FIT: [PASS],
            R.TECHNICAL_SPECIFICATION: [UNKNOWN],
            R.QUANTITY_CAPACITY: [PASS],
            R.MOQ: [PASS],
            R.LEAD_TIME_DELIVERY: [PASS],
            R.REQUIRED_EVIDENCE: [PASS],
        },
    ),
    ("EV-03", {}, {"moq_value": "15"}, NOT_ELIGIBLE, {R.MOQ: [FAIL]}),
    (
        "EV-04",
        {},
        {"capacity_quantity": "8"},
        NOT_ELIGIBLE,
        {R.QUANTITY_CAPACITY: [FAIL]},
    ),
    (
        "EV-05",
        {},
        {"lead_time_value": 45},
        NOT_ELIGIBLE,
        {R.LEAD_TIME_DELIVERY: [FAIL]},
    ),
    (
        "EV-06",
        PRICED,
        {"price_min": "3200", "price_max": "3500"},
        NOT_ELIGIBLE,
        {R.COMMERCIAL_FIT: [FAIL]},
    ),
    (
        "EV-07",
        {},
        {
            "evidence": [
                {
                    "evidence_type": "TEST_REPORT",
                    "condition": "EXPIRED",
                    "reviewer_confirmed_failure": REVIEWER_FAILURE,
                }
            ]
        },
        NOT_ELIGIBLE,
        {R.REQUIRED_EVIDENCE: [FAIL]},
    ),
    (
        "EV-08",
        {},
        {"capacity_period": "YEAR"},
        INFORMATION_REQUIRED,
        {R.QUANTITY_CAPACITY: [UNKNOWN]},
    ),
    (
        "EV-09",
        {},
        {"moq_value": "5000", "moq_unit": "KILOGRAM"},
        INFORMATION_REQUIRED,
        {R.MOQ: [UNKNOWN]},
    ),
    (
        "EV-10",
        {},
        {"lead_time_value": 3, "lead_time_unit": "WEEKS"},
        INFORMATION_REQUIRED,
        {R.LEAD_TIME_DELIVERY: [UNKNOWN]},
    ),
    (
        "EV-11",
        {},
        {"evidence": [{"evidence_type": "TEST_REPORT", "condition": "EXPIRED"}]},
        INFORMATION_REQUIRED,
        {R.REQUIRED_EVIDENCE: [UNKNOWN]},
    ),
    (
        "EV-12",
        {
            "evidence_criteria": [
                {
                    "evidence_type": "TEST_REPORT",
                    "classification": "mandatory",
                    "verification": "source_check",
                }
            ]
        },
        {
            "evidence": [
                {
                    "evidence_type": "TEST_REPORT",
                    "condition": "DOCUMENT_RECEIVED_UNVERIFIED",
                }
            ]
        },
        INFORMATION_REQUIRED,
        {R.REQUIRED_EVIDENCE: [UNKNOWN]},
    ),
    (
        "EV-13 legacy defence",
        {
            "evidence_criteria": [
                {"evidence_type": "TEST_REPORT", "classification": "mandatory"}
            ]
        },
        {},
        INFORMATION_REQUIRED,
        {R.REQUIRED_EVIDENCE: [UNKNOWN]},
    ),
    (
        "EV-14",
        {
            "evidence_criteria": [
                {
                    "evidence_type": "TEST_REPORT",
                    "classification": "mandatory",
                    # APR-15 (rules r5): the level is stated; the declaration is a separate Yes.
                    "verification": "presence",
                    "declaration_permitted": True,
                }
            ]
        },
        {"evidence": [{"evidence_type": "TEST_REPORT", "condition": "SELF_DECLARED"}]},
        INFORMATION_REQUIRED,
        {R.REQUIRED_EVIDENCE: [PASS]},
    ),
    ("EV-15", PRICED, {}, INFORMATION_REQUIRED, {R.COMMERCIAL_FIT: [PASS]}),
    (
        "EV-16",
        PRICED,
        {"price_min": "2800", "price_max": "3200"},
        INFORMATION_REQUIRED,
        {R.COMMERCIAL_FIT: [UNKNOWN]},
    ),
    (
        "EV-17",
        PRICED,
        {"currency": "EUR"},
        INFORMATION_REQUIRED,
        {R.COMMERCIAL_FIT: [UNKNOWN]},
    ),
]


class EvaluationOutcomeCases(unittest.TestCase):
    """EV-01 to EV-17: one change from the baseline per case; expected result and finding written first.

    EV-13 here is only the engine's defence for legacy data that reaches it without an assurance
    level (UNKNOWN). The EV-13 acceptance case is the Ready gate in test_evaluation_pack_api.py.
    """

    def test_outcome_cases_for_both_products(self):
        for product in _PRODUCTS:
            for (
                case_id,
                buyer_overrides,
                supplier_overrides,
                expected,
                expected_rules,
            ) in OUTCOME_CASES:
                with self.subTest(case=case_id, product=product):
                    result = only(
                        [supplier(1, product, **supplier_overrides)],
                        buyer(product, **buyer_overrides),
                    )
                    self.assertEqual(result.eligibility_result, expected)
                    found = outcomes(result)
                    for rule, rule_outcomes in expected_rules.items():
                        self.assertEqual(found.get(rule), rule_outcomes, rule)
                    # Preferences are evaluated for ELIGIBLE results only (AC-15).
                    self.assertFalse(result.preferences_evaluated)

    def test_ev02_no_cumin_or_black_pepper_candidate_is_eligible_before_the_dictionary(
        self,
    ):
        """EV-02: the specification stays UNKNOWN until D-29, so the best result is INFORMATION_REQUIRED."""
        for index, product in enumerate(_PRODUCTS, start=1):
            with self.subTest(product=product):
                result = only([supplier(index, product)], buyer(product))
                self.assertEqual(result.eligibility_result, INFORMATION_REQUIRED)
                finding = next(
                    f
                    for f in result.mandatory_findings
                    if f.rule == R.TECHNICAL_SPECIFICATION
                )
                self.assertIn("free text", finding.detail)
                self.assertEqual(outcomes(result)[R.PRODUCT_TYPE], [PASS])


class ProductTypeCases(unittest.TestCase):
    """EV-18 (BNCS Q5): product type is an exact-match eligibility gate, never Preferred."""

    def product_type_finding(self, result):
        [finding] = [f for f in result.mandatory_findings if f.rule == R.PRODUCT_TYPE]
        return finding

    def test_ev18_mismatched_product_type_is_fail_and_not_eligible(self):
        """EV-18: a black pepper product against a cumin seeds requirement, and the reverse."""
        for wanted, offered in (
            ("CUMIN_SEEDS", "BLACK_PEPPER"),
            ("BLACK_PEPPER", "CUMIN_SEEDS"),
        ):
            with self.subTest(wanted=wanted, offered=offered):
                response = run([supplier(1, offered)], buyer(wanted))
                self.assertEqual(response.not_included, [])
                [result] = response.results
                self.assertEqual(result.eligibility_result, NOT_ELIGIBLE)
                finding = self.product_type_finding(result)
                self.assertEqual(finding.outcome, FAIL)
                self.assertEqual(finding.reason_code, "PRODUCT_TYPE_MISMATCH")
                self.assertEqual(finding.criterion_key, "product_type_code")
                self.assertIn(offered, finding.detail)
                self.assertIn(wanted, finding.detail)
                self.assertFalse(result.preferences_evaluated)
                self.assertTrue(
                    any("Product type" in line for line in result.explanation),
                    result.explanation,
                )

    def test_ev18_missing_or_unrecognised_product_type_is_fail_never_unknown(self):
        """BNCS exception to "missing = Unknown": missing or unrecognised is FAIL, so NOT_ELIGIBLE."""
        for value, expected_reason in (
            ("", "PRODUCT_TYPE_MISSING"),
            ("   ", "PRODUCT_TYPE_MISSING"),
            ("CUMIN", "PRODUCT_TYPE_MISMATCH"),
            ("cumin_seeds", "PRODUCT_TYPE_MISMATCH"),
            ("Black Pepper", "PRODUCT_TYPE_MISMATCH"),
        ):
            with self.subTest(value=value):
                response = run([supplier(1, product_type_code=value)])
                self.assertEqual(response.not_included, [])
                [result] = response.results
                self.assertEqual(result.eligibility_result, NOT_ELIGIBLE)
                finding = self.product_type_finding(result)
                self.assertEqual(finding.outcome, FAIL)
                self.assertEqual(finding.reason_code, expected_reason)

    def test_ev18_same_product_type_passes_the_gate(self):
        for product in _PRODUCTS:
            with self.subTest(product=product):
                result = only([supplier(1, product)], buyer(product))
                finding = self.product_type_finding(result)
                self.assertEqual(finding.outcome, PASS)
                self.assertIsNone(finding.reason_code)

    def test_ev18_a_mismatch_is_not_eligible_even_when_every_preference_is_met(self):
        """AC-13: no preference can override the gate; preferences are not even evaluated."""
        preference = {
            "preference_key": "origin_country",
            "value": {"operator": "equals", "value": "IN"},
        }
        result = only(
            [supplier(1, "BLACK_PEPPER")],
            buyer("CUMIN_SEEDS", preference_criteria=[preference]),
        )
        self.assertEqual(result.eligibility_result, NOT_ELIGIBLE)
        self.assertEqual(result.preference_findings, [])

    def test_ev18_requirement_must_name_a_valid_product_type(self):
        """The requirement side: missing or invalid in AGRICULTURE_FOOD is an incomplete requirement (422)."""
        for value in ("", "CUMIN", "cumin_seeds"):
            with self.subTest(value=value):
                with self.assertRaises(RequirementIncompleteError) as raised:
                    run([supplier(1)], buyer(product_type_code=value))
                self.assertIn(
                    "requirement.product_type_code", raised.exception.field_errors
                )
                response = TestClient(app, headers=engine_auth_headers()).post(
                    "/match",
                    json=match_request_payload(
                        [supplier(1)], buyer(product_type_code=value)
                    ),
                )
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["code"], "requirement_incomplete")
                self.assertNotIn("eligibility_result", response.text)

    def test_ev18_product_type_can_never_be_a_criterion_or_a_preference(self):
        """BNCS: never Preferred. Mandatory, structured preference and free-text preference are all refused."""
        criterion = {
            "criterion_key": "product_type_code",
            "operator": "equals",
            "value": {"value": "CUMIN_SEEDS"},
        }
        structured = {
            "preference_key": "product_type_code",
            "value": {"operator": "equals", "value": "CUMIN_SEEDS"},
        }
        free_text = {"preference_key": "PRODUCT_TYPE_CODE", "value": {"text": "cumin"}}
        for overrides in (
            {"mandatory_criteria": [criterion]},
            {"preference_criteria": [structured]},
            {"preference_criteria": [free_text]},
        ):
            with (
                self.subTest(overrides=list(overrides)),
                self.assertRaises(InvalidRequestError),
            ):
                run([supplier(1)], buyer(**overrides))


class EvaluationScopeAndInputCases(unittest.TestCase):
    """EV-19 to EV-24: category scope, gates and manipulated input."""

    def test_ev19_phase2_candidate_is_not_included(self):
        response = run(
            [
                supplier(1),
                supplier(
                    2,
                    product_name="Synthetic frozen shrimp",
                    product_category="Marine Products",
                ),
            ]
        )
        self.assertEqual(
            [n.reason_code for n in response.not_included], ["category_not_active"]
        )
        self.assertEqual(len(response.results), 1)

    def test_ev20_phase2_requirement_is_blocked(self):
        with self.assertRaises(CategoryNotActiveError):
            run([supplier(1)], buyer(product_category="Marine Products"))

    def test_ev21_requirement_not_ready_creates_no_run(self):
        with self.assertRaises(RequirementNotReadyError):
            run([supplier(1)], buyer(requirement_status="draft"))

    def test_ev22_mandatory_origin_criterion_is_refused_by_the_engine(self):
        """EV-22, engine level: the rule plan refuses it (CFG-10); no result is produced."""
        criterion = {
            "criterion_key": "origin_country",
            "operator": "equals",
            "value": {"value": "IN"},
        }
        with self.assertRaises(InvalidRequestError):
            run([supplier(1)], buyer(mandatory_criteria=[criterion]))

    def test_ev22_mandatory_origin_criterion_is_refused_by_the_engine_api(self):
        """EV-22, engine HTTP API level: POST /match returns 422 with the error envelope and no result."""
        criterion = {
            "criterion_key": "origin_country",
            "operator": "equals",
            "value": {"value": "IN"},
        }
        response = TestClient(app, headers=engine_auth_headers()).post(
            "/match",
            json=match_request_payload(
                [supplier(1)], buyer(mandatory_criteria=[criterion])
            ),
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json()), ENVELOPE_KEYS)
        self.assertEqual(response.json()["code"], "validation_error")
        self.assertNotIn("eligibility_result", response.text)

    def test_ev23_unknown_field_is_rejected_by_the_engine_contract(self):
        """EV-23, engine level: the request schema forbids unknown fields."""
        candidate = supplier(1)
        candidate["synthetic_injected_field"] = "x"
        with self.assertRaises(ValidationError):
            MatchRequest(**match_request_payload([candidate], buyer()))

    def test_ev23_unknown_field_is_rejected_by_the_engine_api_without_echo(self):
        """EV-23, engine HTTP API level: 422 with the error envelope; the injected value is never echoed."""
        candidate = supplier(1)
        candidate["synthetic_injected_field"] = "SYNTHETIC-INJECTED-VALUE"
        response = TestClient(app, headers=engine_auth_headers()).post(
            "/match", json=match_request_payload([candidate], buyer())
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json()), ENVELOPE_KEYS)
        self.assertEqual(response.json()["code"], "validation_error")
        self.assertNotIn("SYNTHETIC-INJECTED-VALUE", response.text)

    def test_ev24_free_text_country_is_flagged_not_mapped(self):
        result = only([supplier(1, origin="India")])
        self.assertIn(
            (QualityFlag.LEGACY_FREE_TEXT_VALUE, "origin"),
            {(w.flag, w.field) for w in result.warnings},
        )
        self.assertEqual(result.eligibility_result, INFORMATION_REQUIRED)


class EvaluationRunCases(unittest.TestCase):
    """EV-25 to EV-27: failure handling, order and the recorded versions."""

    def test_ev25_forced_failure_returns_no_results(self):
        with (
            mock.patch.object(
                matching_pipeline,
                "evaluate_candidate",
                side_effect=RuntimeError("synthetic"),
            ),
            self.assertRaises(RuleEvaluationError),
        ):
            run([supplier(1), supplier(2, "BLACK_PEPPER")])

    def test_ev26_order_is_neutral_and_independent_of_input_order(self):
        """EV-26: every shuffled input order gives the same output: grouped by result, then supplier ID, then candidate ID.

        Two candidates share each group, so the order within a group is checked too. No ranking (D-05).
        """
        candidates = [
            supplier(1),
            supplier(2, supplier_name="Synthetic Spice Exporter Two"),
            supplier(3, moq_value="15"),
            supplier(4, lead_time_value=45),
        ]
        expected_ids = [c["candidate_id"] for c in candidates]
        baseline = run(candidates).model_dump()
        permutations = list(itertools.permutations(candidates))
        self.assertEqual(len(permutations), 24)
        for order in permutations:
            with self.subTest(order=[c["candidate_id"][-1] for c in order]):
                response = run(list(order))
                self.assertEqual(response.model_dump(), baseline)
                self.assertEqual(
                    [r.candidate_id for r in response.results], expected_ids
                )
                self.assertEqual(
                    [r.eligibility_result for r in response.results],
                    [
                        INFORMATION_REQUIRED,
                        INFORMATION_REQUIRED,
                        NOT_ELIGIBLE,
                        NOT_ELIGIBLE,
                    ],
                )

    def test_ev27_run_records_versions_and_evaluation_date(self):
        """EV-27: contract and rules versions, and the as-of evaluation date the request fixes.

        EVALUATION_DATE (2026-12-01) is a fixed fixture as-of date, so the case is repeatable.
        It is not an execution timestamp: the true execution time of a stored run is
        MatchRun.started_at / finished_at (UTC), shown in test_evaluation_pack_api.py.
        """
        response = run([supplier(1)])
        self.assertEqual(
            (
                response.contract_version,
                response.rules_version,
                response.evaluation_date.isoformat(),
            ),
            (CONTRACT_VERSION, RULES_VERSION, EVALUATION_DATE),
        )


if __name__ == "__main__":
    unittest.main()
