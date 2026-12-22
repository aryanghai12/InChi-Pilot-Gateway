"""
Integration Tests: Matching request payload building (Component A).

Covers pre-flight validation, versioning metadata (rules version, evaluation
date, requirement and candidate input versions — v2.2 AC-18), JSON
serialisation (Decimals as strings, unknown as null) and mandatory/preference
separation.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
"""

import json

from django.test import SimpleTestCase

from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.schemas.matching_request import CONTRACT_VERSION, RULES_VERSION
from apps.matching.services.request_builder import (
    MAX_CANDIDATES_PER_REQUEST,
    build_matching_request,
)
from apps.matching.tests.helpers import EVALUATION_DATE, candidate, requirement


class RequestBuilderTests(SimpleTestCase):
    def _body(self, candidates=None, **kw):
        return build_matching_request(
            requirement(), candidates or [candidate(1)], EVALUATION_DATE, **kw
        ).to_dict()

    def test_builds_versioned_request(self):
        body = self._body(correlation_id="corr-1")
        self.assertEqual(body["contract_version"], CONTRACT_VERSION)
        self.assertEqual(body["rules_version"], RULES_VERSION)
        self.assertEqual(body["evaluation_date"], "2026-12-01")
        self.assertEqual(body["correlation_id"], "corr-1")
        self.assertEqual(body["requirement"]["requirement_version"], 1)
        self.assertEqual(
            body["requirement"]["requirement_status"], "ready_for_matching"
        )
        self.assertEqual(
            (
                body["candidates"][0]["supplier_version"],
                body["candidates"][0]["product_version"],
            ),
            (1, 1),
        )

    def test_no_weights_or_scoring_fields_travel(self):
        """D-05: there is nothing to weight."""
        encoded = json.dumps(self._body())
        for forbidden in ("weight", "criteria_version", "unknown_policy"):
            self.assertNotIn(forbidden, encoded)

    def test_body_is_json_serialisable_with_decimals_as_strings(self):
        encoded = json.loads(json.dumps(self._body()))
        self.assertEqual(encoded["candidates"][0]["moq_value"], "1000.00")

    def test_unknown_values_stay_null(self):
        self.assertIsNone(
            self._body([candidate(1, moq_value=None)])["candidates"][0]["moq_value"]
        )

    def test_mandatory_and_preference_criteria_are_separate(self):
        body = self._body()
        self.assertEqual(
            body["requirement"]["mandatory_criteria"][0]["criterion_key"],
            "spec.material_grade",
        )
        self.assertEqual(
            body["requirement"]["preference_criteria"][0]["preference_key"],
            "free_text_1",
        )

    def test_missing_rules_version_rejected(self):
        with self.assertRaises(InvalidMatchingPayloadError):
            build_matching_request(
                requirement(), [candidate(1)], EVALUATION_DATE, rules_version="  "
            )

    def test_missing_evaluation_date_rejected(self):
        with self.assertRaises(InvalidMatchingPayloadError):
            build_matching_request(requirement(), [candidate(1)], "2026-12-01")

    def test_invalid_requirement_version_rejected(self):
        with self.assertRaises(InvalidMatchingPayloadError):
            build_matching_request(
                requirement(requirement_version=0), [candidate(1)], EVALUATION_DATE
            )

    def test_duplicate_candidates_rejected(self):
        with self.assertRaises(InvalidMatchingPayloadError):
            build_matching_request(
                requirement(), [candidate(1), candidate(1)], EVALUATION_DATE
            )

    def test_candidate_pool_bounded(self):
        too_many = [candidate(i) for i in range(MAX_CANDIDATES_PER_REQUEST + 1)]
        with self.assertRaises(InvalidMatchingPayloadError):
            build_matching_request(requirement(), too_many, EVALUATION_DATE)

    def test_empty_candidate_pool_allowed(self):
        """Zero candidates is a legitimate, honest outcome, not a builder error."""
        self.assertEqual(
            build_matching_request(requirement(), [], EVALUATION_DATE).candidates, ()
        )
