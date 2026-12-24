"""
NEW-28 end to end (CFG-01): a Reviewer-confirmed evidence failure reaches the rules engine.

Unverified, expired or discrepant mandatory evidence is UNKNOWN (INFORMATION_REQUIRED) until a
Reviewer confirms an objective failure through POST /api/v1/evidence/{id}/confirm-failure/.
The next POST /api/v1/matching/runs/ sends reviewer_confirmed_failure to the engine, which then
gives FAIL (NOT_ELIGIBLE) with the reason and the audit event ID in the finding.

The real FastAPI rules engine runs in-process (no network). Unit tests at the end cover the
supplier_selector mapping on its own. All users and records are synthetic.
"""

import os
import unittest
from datetime import UTC, date, datetime
from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework import status

from apps.accounts.models import Role
from apps.matching.models import MatchRun
from apps.matching.schemas.matching_request import ConfirmedEvidenceFailurePayload
from apps.matching.schemas.matching_response import MatchingResponsePayload
from apps.matching.services.supplier_selector import _evidence_payload
from apps.matching.tests.test_api import MatchRunApiBase
from apps.registry.models import EvidenceItem

try:
    from fastapi.testclient import TestClient

    from ai_matching.main import app as engine_app
    from ai_matching.tests.factories import engine_auth_headers

    ENGINE_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    ENGINE_AVAILABLE = False

REQUIRE_ENGINE_TESTS = os.environ.get("REQUIRE_ENGINE_TESTS") == "1"
EVIDENCE_TYPE = "PHYTOSANITARY_CERTIFICATE"
REASON = "Issuing authority register shows this certificate number was revoked."


class _InProcessRulesEngine:
    """Sends each Django request to the real engine app and parses the reply like the HTTP client."""

    def __init__(self):
        self.requests = []

    def match(self, request):
        self.requests.append(request)
        response = TestClient(engine_app, headers=engine_auth_headers()).post(
            "/match", json=request.to_dict()
        )
        assert response.status_code == 200, response.text
        return MatchingResponsePayload.from_dict(response.json())


@unittest.skipUnless(
    ENGINE_AVAILABLE or REQUIRE_ENGINE_TESTS,
    "FastAPI engine dependencies are not installed.",
)
class ConfirmedFailureReachesTheEngineTests(MatchRunApiBase):
    def setUp(self):
        super().setUp()
        self.engine = _InProcessRulesEngine()
        self.reviewer = self.users[Role.REVIEWER]
        # A source check is required, so a received-but-unverified document cannot pass (CFG-01).
        self.requirement.required_evidence = [
            {
                "document_name": EVIDENCE_TYPE,
                "is_mandatory": True,
                "verification": "source_check",
            }
        ]
        self.requirement.save()

    def add_evidence(self, **fields):
        return EvidenceItem.objects.create(
            product=self.product,
            document_type=EVIDENCE_TYPE,
            evidence_reference="SYNTHETIC-PHYTO-NEW28",
            **fields,
        )

    def evidence_finding(self):
        response = self.start()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        body = response.json()
        self.assertEqual(body["status"], MatchRun.Status.COMPLETED, body)
        [result] = body["results"]
        [finding] = [
            f
            for f in result["mandatory_findings"]
            if EVIDENCE_TYPE in f["detail"].upper()
        ]
        return result, finding

    def confirm(self, evidence):
        response = self.client_as(self.reviewer).post(
            f"/api/v1/evidence/{evidence.pk}/confirm-failure/",
            {"criterion_id": "BUY-022", "reason": REASON},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        return response.json()

    def assert_unknown_then_fail(self, evidence):
        result, finding = self.evidence_finding()
        self.assertEqual(finding["outcome"], "UNKNOWN", finding)
        self.assertNotEqual(result["eligibility_result"], "NOT_ELIGIBLE", result)
        self.assertIsNone(
            self.engine.requests[-1]
            .candidates[0]
            .evidence[0]
            .reviewer_confirmed_failure
        )

        confirmed = self.confirm(evidence)

        result, finding = self.evidence_finding()
        self.assertEqual(finding["outcome"], "FAIL", finding)
        self.assertEqual(result["eligibility_result"], "NOT_ELIGIBLE", result)
        self.assertIn(REASON, finding["detail"])
        self.assertIn(confirmed["audit_event_id"], finding["detail"])
        self.assertTrue(
            any(confirmed["audit_event_id"] in line for line in result["explanation"]),
            result["explanation"],
        )
        sent = self.engine.requests[-1].candidates[0].evidence[0]
        self.assertEqual(
            sent.reviewer_confirmed_failure,
            ConfirmedEvidenceFailurePayload(
                reason=REASON, audit_event_id=confirmed["audit_event_id"]
            ),
        )

    def test_unverified_evidence_is_unknown_until_a_reviewer_confirms_a_failure(self):
        self.assert_unknown_then_fail(self.add_evidence())

    def test_expired_evidence_is_unknown_until_a_reviewer_confirms_a_failure(self):
        self.assert_unknown_then_fail(self.add_evidence(expiry_date=date(2020, 1, 31)))

    def test_discrepant_evidence_is_unknown_until_a_reviewer_confirms_a_failure(self):
        self.assert_unknown_then_fail(self.add_evidence(review_status="discrepancy"))

    def test_source_checked_evidence_with_a_confirmed_failure_fails(self):
        # APR-43 clarifications 1 and 2 (BNCS, 25 Dec 2026; rules v2.2-rules-r4): a document
        # with a Reviewer-confirmed failure never satisfies the criterion, and the failure
        # stays with that record.
        evidence = self.add_evidence(review_status="official_source_checked")
        confirmed = self.confirm(evidence)
        _, finding = self.evidence_finding()
        self.assertEqual(finding["outcome"], "FAIL", finding)
        self.assertIn(REASON, finding["detail"])
        self.assertIn(confirmed["audit_event_id"], finding["detail"])


def _failure(reason, audit_event_id, confirmed_at, failure_id):
    return SimpleNamespace(
        reason=reason,
        audit_event_id=audit_event_id,
        confirmed_at=confirmed_at,
        id=failure_id,
    )


class EvidencePayloadConfirmedFailureTests(SimpleTestCase):
    """supplier_selector._evidence_payload maps confirmed failures (seam with C7)."""

    def item(self, **extra):
        return SimpleNamespace(
            document_type=EVIDENCE_TYPE,
            presence_status="provided",
            review_status="document_received_unverified",
            expiry_date=None,
            **extra,
        )

    def test_items_without_the_relation_or_without_failures_send_none(self):
        self.assertIsNone(_evidence_payload(self.item()).reviewer_confirmed_failure)
        self.assertIsNone(
            _evidence_payload(
                self.item(confirmed_failures=[])
            ).reviewer_confirmed_failure
        )

    def test_the_latest_failure_is_sent(self):
        older = _failure("Old reason", "a1", datetime(2026, 12, 1, tzinfo=UTC), "1")
        newer = _failure("New reason", "b2", datetime(2026, 12, 5, tzinfo=UTC), "2")
        payload = _evidence_payload(self.item(confirmed_failures=[newer, older]))
        self.assertEqual(
            payload.reviewer_confirmed_failure,
            ConfirmedEvidenceFailurePayload(reason="New reason", audit_event_id="b2"),
        )
        self.assertEqual(payload.condition, "DOCUMENT_RECEIVED_UNVERIFIED")
