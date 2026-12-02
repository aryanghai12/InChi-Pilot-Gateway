"""
Contract Tests: Django payloads vs the FastAPI engine's Pydantic schemas (0.3.0-proposed).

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
from unittest import mock

from django.test import SimpleTestCase

from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.schemas import matching_request
from apps.matching.schemas.matching_response import (
    EngineErrorPayload,
    MatchingResponsePayload,
)
from apps.matching.services import request_builder
from apps.matching.services.request_builder import build_matching_request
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
        candidates = candidates if candidates is not None else [candidate(1), candidate(2)]
        return build_matching_request(requirement(), candidates, EVALUATION_DATE, "corr-1").to_dict()

    def test_shared_constants_agree(self):
        self.assertEqual(matching_request.CONTRACT_VERSION, engine_constants.CONTRACT_VERSION)
        self.assertEqual(matching_request.RULES_VERSION, engine_constants.RULES_VERSION)
        self.assertEqual(request_builder.MAX_CANDIDATES_PER_REQUEST, engine_constants.MAX_CANDIDATES_PER_REQUEST)
        self.assertEqual(request_builder.MAX_LONG_TEXT_LENGTH, engine_constants.MAX_LONG_TEXT_LENGTH)
        self.assertEqual(request_builder.MANUAL_REVIEW_OPERATOR, engine_constants.MANUAL_REVIEW_OPERATOR)

    def test_django_request_validates_against_engine_schema(self):
        validated = MatchRequest.model_validate(self._request_body())
        self.assertEqual(len(validated.candidates), 2)
        self.assertEqual(validated.rules_version, engine_constants.RULES_VERSION)
        self.assertEqual(validated.requirement.mandatory_criteria[0].operator, "equals")

    def test_full_round_trip_through_real_rules_engine(self):
        """Django request -> real v2.2 rules engine (no model, no weights) -> Django parse."""
        body = self._request_body([candidate(1), candidate(2, product_category="SHELF_STABLE_FOOD"),
                                   candidate(3, lead_time_value=None)])
        response = TestClient(engine_app).post("/match", json=body)
        self.assertEqual(response.status_code, 200, response.text)
        parsed = MatchingResponsePayload.from_dict(response.json())
        by_id = {r.candidate_id: r.eligibility_result for r in parsed.results}
        self.assertEqual(by_id, {
            candidate(1).candidate_id: "ELIGIBLE",
            candidate(2).candidate_id: "NOT_ELIGIBLE",
            candidate(3).candidate_id: "INFORMATION_REQUIRED",
        })
        self.assertEqual((parsed.engine, parsed.rules_version), ("deterministic_rules", matching_request.RULES_VERSION))

    def test_forced_engine_failure_answers_with_parseable_envelope_and_reference(self):
        with mock.patch.object(matching_pipeline, "evaluate_candidate", side_effect=RuntimeError("synthetic")):
            response = TestClient(engine_app).post(
                "/match", json=self._request_body(), headers={"X-Correlation-ID": "corr-1"}
            )
        self.assertEqual(response.status_code, 500)
        error = EngineErrorPayload.from_dict(response.json())
        self.assertEqual((error.code, error.correlation_id), ("rule_evaluation_failed", "corr-1"))
        self.assertTrue(error.error_reference.startswith("MER-"))

    def test_synthetic_success_body_is_valid_on_both_sides(self):
        body = engine_success_response()
        MatchResponse.model_validate(body)
        MatchingResponsePayload.from_dict(body)


class ResponseValidationTests(SimpleTestCase):
    def _rejects(self, body):
        with self.assertRaises(InvalidMatchingPayloadError):
            MatchingResponsePayload.from_dict(body)

    def test_result_contradicting_its_findings_rejected(self):
        """v2.2 §9.3 is re-checked on the Django side."""
        findings = [{"rule": "MOQ", "criterion_key": "moq", "outcome": "FAIL", "detail": ""}]
        self._rejects(engine_success_response(results=[eligible_result(mandatory_findings=findings)]))

    def test_preferences_on_a_non_eligible_result_rejected(self):
        findings = [{"rule": "MOQ", "criterion_key": "moq", "outcome": "UNKNOWN", "detail": ""}]
        self._rejects(engine_success_response(results=[
            eligible_result(eligibility_result="INFORMATION_REQUIRED", mandatory_findings=findings)]))

    def test_preference_counts_must_match(self):
        self._rejects(engine_success_response(results=[eligible_result(preferences_met=1)]))

    def test_unknown_rule_or_outcome_rejected(self):
        bad_rule = [{"rule": "SEMANTIC_SIMILARITY", "criterion_key": "x", "outcome": "PASS", "detail": ""}]
        bad_outcome = [{"rule": "MOQ", "criterion_key": "x", "outcome": "MAYBE", "detail": ""}]
        self._rejects(engine_success_response(results=[eligible_result(mandatory_findings=bad_rule)]))
        self._rejects(engine_success_response(results=[eligible_result(mandatory_findings=bad_outcome)]))

    def test_other_engines_and_rules_versions_rejected(self):
        """D-26: a body from any alternative engine or rule set is never stored."""
        self._rejects(engine_success_response(engine="hybrid"))
        self._rejects(engine_success_response(rules_version="v0-UNAPPROVED"))

    def test_failed_status_is_never_parsed_as_results(self):
        self._rejects(engine_success_response(status="failed"))

    def test_duplicate_candidate_rejected(self):
        self._rejects(engine_success_response(results=[eligible_result(), eligible_result()]))

    def test_result_without_findings_or_explanation_rejected(self):
        self._rejects(engine_success_response(results=[eligible_result(mandatory_findings=[])]))
        self._rejects(engine_success_response(results=[eligible_result(explanation=[])]))

    def test_zero_results_is_valid(self):
        """An honest empty result is a valid response."""
        self.assertEqual(MatchingResponsePayload.from_dict(engine_success_response(results=[])).results, ())
