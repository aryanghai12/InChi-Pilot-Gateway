"""
API Tests: FastAPI routes and error envelope.

Tests GET /health (ISSUE-048: reports the real state of the optional semantic
module), POST /match success with the v2.2 rules engine, the validation
envelope (no echoed values), and D-26 explicit failure: every error carries an
error reference and never any results. Uses FastAPI's TestClient (no network).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import unittest
from unittest import mock

from fastapi.testclient import TestClient

from ai_matching.core.constants import CONTRACT_VERSION, RULES_VERSION
from ai_matching.main import app
from ai_matching.services import matching_pipeline
from ai_matching.tests.factories import (
    candidate_payload,
    match_request_payload,
    requirement_payload,
)

ENVELOPE_KEYS = {"code", "message", "field_errors", "correlation_id", "error_reference"}


class HealthEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_reports_engine_and_versions(self):
        body = self.client.get("/health").json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["contract_version"], CONTRACT_VERSION)
        self.assertEqual((body["engine"], body["rules_version"]), ("deterministic_rules", RULES_VERSION))
        self.assertFalse(body["semantic_required"])

    def test_health_reports_whether_the_library_is_importable(self):
        """ISSUE-048: /health reflects reality, not just configuration."""
        for available in (True, False):
            spec = object() if available else None
            with self.subTest(available=available), \
                    mock.patch("ai_matching.providers.embedding_provider.importlib.util.find_spec", return_value=spec):
                self.assertIs(self.client.get("/health").json()["semantic_library_available"], available)

    def test_health_reports_no_model_by_default(self):
        body = self.client.get("/health").json()
        self.assertIn("embedding_model_configured", body)
        self.assertNotIn("embedding_model_name", body)

    def test_interactive_docs_disabled(self):
        self.assertEqual(self.client.get("/docs").status_code, 404)


class MatchEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_valid_request_completes_with_the_rules_engine(self):
        response = self.client.post("/match", json=match_request_payload(), headers={"X-Correlation-ID": "abc-123"})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual((body["status"], body["engine"], body["rules_version"]),
                         ("completed", "deterministic_rules", RULES_VERSION))
        self.assertEqual({r["eligibility_result"] for r in body["results"]}, {"ELIGIBLE"})

    def test_forced_engine_failure_returns_reference_and_no_results(self):
        """D-26 acceptance: an error with a reference and no partial results."""
        with mock.patch.object(matching_pipeline, "evaluate_candidate", side_effect=RuntimeError("synthetic")):
            response = self.client.post("/match", json=match_request_payload(), headers={"X-Correlation-ID": "f-1"})
        self.assertEqual(response.status_code, 500)
        body = response.json()
        self.assertEqual(set(body), ENVELOPE_KEYS)
        self.assertEqual(body["code"], "rule_evaluation_failed")
        self.assertEqual(body["correlation_id"], "f-1")
        self.assertRegex(body["error_reference"], r"^MER-[0-9A-F]{20}$")
        for key in ("mandatory_findings", "eligibility_result", "ELIGIBLE"):
            self.assertNotIn(key, response.text)  # only the envelope: no result of any kind
        self.assertNotIn("synthetic", response.text)  # internals never leak

    def test_error_references_are_unique(self):
        payload = match_request_payload(requirement=requirement_payload(requirement_status="draft"))
        first, second = (self.client.post("/match", json=payload).json() for _ in range(2))
        self.assertNotEqual(first["error_reference"], second["error_reference"])

    def test_requirement_not_ready_is_refused(self):
        """v2.2 AC-12: no match run is created."""
        response = self.client.post(
            "/match", json=match_request_payload(requirement=requirement_payload(requirement_status="draft")))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "requirement_not_ready")
        self.assertEqual(set(response.json()), ENVELOPE_KEYS)

    def test_incomplete_requirement_is_refused(self):
        response = self.client.post(
            "/match", json=match_request_payload(requirement=requirement_payload(product_category="")))
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["code"], "requirement_incomplete")

    def test_invalid_request_returns_validation_envelope_without_values(self):
        secret_like = "SYNTHETIC-SENSITIVE-VALUE"
        payload = match_request_payload(candidates=[candidate_payload(1, moq_value="-5", supplier_name=secret_like)])
        payload["candidates"][0]["unexpected"] = secret_like
        response = self.client.post("/match", json=payload)
        self.assertEqual(response.status_code, 422)
        body = response.json()
        self.assertEqual(set(body), ENVELOPE_KEYS)
        self.assertEqual(body["code"], "validation_error")
        self.assertIn("candidates.0.moq_value", body["field_errors"])
        self.assertNotIn(secret_like, response.text)

    def test_rules_version_mismatch_is_refused(self):
        response = self.client.post("/match", json=match_request_payload(rules_version="v0-UNAPPROVED"))
        self.assertEqual(response.status_code, 422)
        self.assertIn("rules_version", response.json()["field_errors"])

    def test_unsafe_correlation_id_is_replaced(self):
        response = self.client.post(
            "/match", json=match_request_payload(rules_version="bad"), headers={"X-Correlation-ID": "bad id;<script>"}
        )
        self.assertNotEqual(response.json()["correlation_id"], "bad id;<script>")


if __name__ == "__main__":
    unittest.main()
