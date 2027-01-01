"""
Deterministic Matching Engine Evaluation Pack: application-level cases (BNCS review, December 2026).

These cases run through the real Django endpoints and the database, with the real
FastAPI rules engine in-process (no network). In CI they run on PostgreSQL. Each test is
one case of docs/ai/EVALUATION_PACK.md, with the same ID:

* EV-13: a mandatory evidence criterion without an accepted assurance level keeps the
  requirement out of READY_FOR_MATCHING, so no match run can be created (v1.3-C3). The
  engine's UNKNOWN is only the defence for legacy data that is already Ready.
* EV-25: D-26 through POST /api/v1/matching/runs/: a stored Failed run with no results, the
  input and rules versions, the engine's error reference, the safe message and an audit
  event; then an authorised retry that is a new, independent run.
* EV-27: the stored run keeps its true execution time (started_at, finished_at; UTC)
  separately from the as-of evaluation date.
* EV-18 (BNCS Q5, contract 0.5.0): the product and requirement product_type_code reach
  the engine; a mismatch or a missing product type is Product Type FAIL and NOT_ELIGIBLE.
* APR-19: an evidence item with no explicitly recorded condition cannot satisfy a
  criterion (UNKNOWN); recording the condition explicitly is what lets it pass.

The shared fixtures (MatchRunApiBase) create a product and a requirement without a
product type; setUp gives both CUMIN_SEEDS, as the demand Ready gate requires.

The engine adapter answers like AIEngineClient.match: a parsed response on 200, otherwise
MatchingEngineResponseError built from the engine's error envelope.

All users and records are synthetic.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
"""

import os
import unittest
from datetime import UTC
from unittest import mock

from django.utils import timezone
from rest_framework import status

from apps.demand.models import RequirementStatus
from apps.matching.exceptions.matching_exceptions import MatchingEngineResponseError
from apps.matching.models import MatchResult, MatchRun
from apps.matching.schemas.matching_request import RULES_VERSION
from apps.matching.schemas.matching_response import (
    EngineErrorPayload,
    MatchingResponsePayload,
)
from apps.matching.serializers import MandatoryFindingSerializer
from apps.matching.services.matching_service import SAFE_FAILURE_MESSAGE
from apps.matching.tests.test_api import MatchRunApiBase
from apps.registry.models import EvidenceItem

try:
    from fastapi.testclient import TestClient

    from ai_matching.main import app as engine_app
    from ai_matching.services import matching_pipeline
    from ai_matching.tests.factories import engine_auth_headers

    ENGINE_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    ENGINE_AVAILABLE = False

REQUIRE_ENGINE_TESTS = os.environ.get("REQUIRE_ENGINE_TESTS") == "1"
REQUIREMENTS = "/api/v1/requirements/"
EVIDENCE_TYPE = "PHYTOSANITARY_CERTIFICATE"
NO_ASSURANCE_LEVEL = [{"document_name": EVIDENCE_TYPE, "is_mandatory": True}]
CUMIN, PEPPER = "CUMIN_SEEDS", "BLACK_PEPPER"


class _InProcessEngine:
    """The real rules engine, called in-process and answered exactly like AIEngineClient.match."""

    def __init__(self):
        self.requests = []

    def match(self, request):
        self.requests.append(request)
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=request.to_dict()
        )
        if response.status_code != 200:
            error = EngineErrorPayload.from_dict(response.json())
            raise MatchingEngineResponseError(
                response.status_code,
                error.code,
                error.message,
                error.field_errors,
                error.error_reference,
            )
        return MatchingResponsePayload.from_dict(response.json())


@unittest.skipUnless(
    ENGINE_AVAILABLE or REQUIRE_ENGINE_TESTS,
    "FastAPI engine dependencies are not installed.",
)
class EvaluationPackApplicationCases(MatchRunApiBase):
    def setUp(self):
        super().setUp()
        self.engine = _InProcessEngine()
        self.set_product_type(self.product, CUMIN)
        self.set_product_type(self.requirement, CUMIN)

    @staticmethod
    def set_product_type(record, code):
        type(record).objects.filter(pk=record.pk).update(product_type_code=code)
        record.refresh_from_db()

    def make_requirement(self, **overrides):
        overrides.setdefault("product_type_code", CUMIN)
        return super().make_requirement(**overrides)

    def only_result(self, requirement=None):
        response = self.start(requirement)
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        body = response.json()
        self.assertEqual(body["status"], "completed", body)
        [result] = body["results"]
        return result

    def mark_ready(self, requirement):
        return self.client_as(self.analyst).post(
            f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json"
        )

    # EV-13 -------------------------------------------------------------------------------

    def test_ev13_no_assurance_level_blocks_ready_and_creates_no_run(self):
        """EV-13 (v1.3-C3): the requirement cannot become Ready, so no match run is created."""
        requirement = self.make_requirement(
            requirement_status=RequirementStatus.DRAFT,
            product_type_code="CUMIN_SEEDS",
            required_evidence=NO_ASSURANCE_LEVEL,
        )

        response = self.mark_ready(requirement)
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.content
        )
        self.assertIn("required_evidence", response.json()["field_errors"])
        requirement.refresh_from_db()
        self.assertEqual(requirement.requirement_status, RequirementStatus.DRAFT)

        response = self.start(requirement)
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.content
        )
        self.assertFalse(MatchRun.objects.exists())
        self.assertFalse(self.run_events().exists())
        self.assertEqual(self.engine.requests, [])

    def test_ev13_with_an_assurance_level_the_same_requirement_becomes_ready(self):
        """EV-13 control: stating the assurance level is what lets the requirement reach Ready."""
        requirement = self.make_requirement(
            requirement_status=RequirementStatus.DRAFT,
            product_type_code="CUMIN_SEEDS",
            required_evidence=[
                {
                    "document_name": EVIDENCE_TYPE,
                    "is_mandatory": True,
                    "verification": "presence",
                    "declaration_permitted": False,
                }
            ],
        )
        response = self.mark_ready(requirement)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        requirement.refresh_from_db()
        self.assertEqual(
            requirement.requirement_status, RequirementStatus.READY_FOR_MATCHING
        )

    def test_ev13_legacy_ready_requirement_reaching_the_engine_gives_unknown(self):
        """EV-13 defence: legacy data already Ready without an assurance level is UNKNOWN, never PASS."""
        EvidenceItem.objects.create(
            product=self.product,
            document_type=EVIDENCE_TYPE,
            evidence_reference="SYNTHETIC-PHYTO-EV13",
            review_status="official_source_checked",
        )
        legacy = self.make_requirement(required_evidence=NO_ASSURANCE_LEVEL)

        response = self.start(legacy)
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        [result] = response.json()["results"]
        [finding] = [
            f for f in result["mandatory_findings"] if EVIDENCE_TYPE in f["detail"]
        ]
        self.assertEqual(finding["outcome"], "UNKNOWN", finding)
        self.assertIn("assurance level", finding["detail"])
        self.assertNotEqual(result["eligibility_result"], "ELIGIBLE")

    # EV-25 -------------------------------------------------------------------------------

    def test_ev25_d26_failed_run_through_the_endpoint_then_authorised_retry(self):
        """EV-25 (D-26): Failed run stored with versions, error reference, safe message and audit event."""
        with mock.patch.object(
            matching_pipeline,
            "evaluate_candidate",
            side_effect=RuntimeError("synthetic rule failure"),
        ):
            response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        failed = response.json()

        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["results"], [])
        self.assertEqual(failed["error_message"], SAFE_FAILURE_MESSAGE)
        self.assertEqual(failed["error_code"], "matching_engine_rejected")
        self.assertRegex(failed["error_reference"], r"^MER-[0-9A-F]{20}$")
        self.assertNotIn("synthetic rule failure", response.content.decode())
        self.assertEqual(
            (failed["requirement_version"], failed["rules_version"]),
            (self.requirement.version, RULES_VERSION),
        )
        [versions] = failed["input_versions"]
        self.assertEqual(versions["candidate_id"], str(self.product.pk))

        stored = MatchRun.objects.get(pk=failed["id"])
        self.assertEqual(stored.status, MatchRun.Status.FAILED)
        self.assertEqual(stored.error_reference, failed["error_reference"])
        self.assertFalse(MatchResult.objects.filter(run=stored).exists())
        event = self.run_events().get(object_id=failed["id"])
        self.assertEqual(event.outcome, "failure")
        self.assertIn(failed["error_reference"], event.reason)

        retry = self.retry(failed["id"])
        self.assertEqual(retry.status_code, status.HTTP_201_CREATED, retry.content)
        retried = retry.json()
        self.assertEqual(retried["status"], "completed")
        self.assertNotEqual(retried["id"], failed["id"])
        self.assertEqual(len(retried["results"]), 1)

        stored.refresh_from_db()
        self.assertEqual(
            (stored.status, stored.error_reference),
            (MatchRun.Status.FAILED, failed["error_reference"]),
        )
        self.assertFalse(MatchResult.objects.filter(run=stored).exists())
        self.assertEqual(self.run_events().count(), 2)

    # EV-27 -------------------------------------------------------------------------------

    def test_ev27_execution_time_is_recorded_separately_from_the_as_of_date(self):
        """EV-27: started_at/finished_at are the true execution time in UTC; evaluation_date is the as-of date."""
        before = timezone.now()
        response = self.start()
        after = timezone.now()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        run = MatchRun.objects.get(pk=response.json()["id"])

        self.assertTrue(before <= run.started_at <= run.finished_at <= after)
        self.assertEqual(run.started_at.utcoffset(), UTC.utcoffset(None))
        self.assertEqual(run.evaluation_date, timezone.localdate(run.started_at))
        self.assertEqual(run.rules_version, RULES_VERSION)

    # EV-18 -------------------------------------------------------------------------------

    def product_type_finding(self, result):
        [finding] = [
            f for f in result["mandatory_findings"] if f["rule"] == "PRODUCT_TYPE"
        ]
        return finding

    def test_ev18_product_types_reach_the_engine_and_a_match_passes(self):
        result = self.only_result()
        [request] = self.engine.requests
        self.assertEqual(request.requirement.product_type_code, CUMIN)
        self.assertEqual(request.candidates[0].product_type_code, CUMIN)
        finding = self.product_type_finding(result)
        self.assertEqual(finding["outcome"], "PASS")
        self.assertIsNone(finding["reason_code"])
        stored = MatchResult.objects.get(candidate_id=str(self.product.pk))
        [stored_pt] = [
            f for f in stored.mandatory_findings if f["rule"] == "PRODUCT_TYPE"
        ]
        self.assertIsNone(stored_pt["reason_code"])

    def test_ev18_mismatched_product_type_is_not_eligible_through_the_endpoint(self):
        """EV-18: a black pepper product against a cumin seeds requirement; stored with its finding."""
        self.set_product_type(self.product, PEPPER)
        result = self.only_result()
        self.assertEqual(result["eligibility_result"], "NOT_ELIGIBLE")
        finding = self.product_type_finding(result)
        self.assertEqual(finding["outcome"], "FAIL")
        self.assertEqual(finding["reason_code"], "PRODUCT_TYPE_MISMATCH")
        self.assertIn(PEPPER, finding["detail"])
        stored = MatchResult.objects.get(candidate_id=str(self.product.pk))
        self.assertEqual(stored.eligibility_result, "NOT_ELIGIBLE")
        [stored_pt] = [
            f for f in stored.mandatory_findings if f["rule"] == "PRODUCT_TYPE"
        ]
        self.assertEqual(stored_pt["reason_code"], "PRODUCT_TYPE_MISMATCH")

    def test_ev18_product_without_a_product_type_is_not_eligible(self):
        """BNCS: a missing product type is NOT_ELIGIBLE, never INFORMATION_REQUIRED."""
        self.set_product_type(self.product, "")
        response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        body = response.json()
        self.assertEqual(body["excluded_candidates"], [])
        [result] = body["results"]
        self.assertEqual(result["eligibility_result"], "NOT_ELIGIBLE")
        finding = self.product_type_finding(result)
        self.assertEqual(finding["outcome"], "FAIL")
        self.assertEqual(finding["reason_code"], "PRODUCT_TYPE_MISSING")
        stored = MatchResult.objects.get(candidate_id=str(self.product.pk))
        [stored_pt] = [
            f for f in stored.mandatory_findings if f["rule"] == "PRODUCT_TYPE"
        ]
        self.assertEqual(stored_pt["reason_code"], "PRODUCT_TYPE_MISSING")

    def test_mandatory_finding_serializer_returns_null_reason_code_for_legacy_rows(
        self,
    ):
        serialized = MandatoryFindingSerializer(
            {
                "rule": "CATEGORY_FIT",
                "criterion_key": "category_code",
                "outcome": "PASS",
                "detail": "Legacy stored finding without reason_code key.",
            }
        ).data
        self.assertIsNone(serialized["reason_code"])

    # APR-19 ------------------------------------------------------------------------------

    def evidence_outcome(self, **evidence):
        EvidenceItem.objects.create(
            product=self.product,
            document_type=EVIDENCE_TYPE,
            evidence_reference="SYNTHETIC-PHYTO-APR19",
            **evidence,
        )
        result = self.only_result()
        [finding] = [
            f for f in result["mandatory_findings"] if EVIDENCE_TYPE in f["detail"]
        ]
        return finding["outcome"], self.engine.requests[-1].candidates[0].evidence[0]

    def test_apr19_unreviewed_evidence_has_no_default_condition(self):
        """APR-19: the registry default "unreviewed" is not a condition, so it cannot pass even presence."""
        # review_status is left at the registry default, "unreviewed".
        outcome, sent = self.evidence_outcome()
        self.assertEqual(sent.condition, "")
        self.assertEqual(outcome, "UNKNOWN")

    def test_apr19_an_explicitly_recorded_condition_is_used(self):
        outcome, sent = self.evidence_outcome(
            review_status="document_received_unverified"
        )
        self.assertEqual(sent.condition, "DOCUMENT_RECEIVED_UNVERIFIED")
        self.assertEqual(outcome, "PASS")  # the requirement asks for presence only
