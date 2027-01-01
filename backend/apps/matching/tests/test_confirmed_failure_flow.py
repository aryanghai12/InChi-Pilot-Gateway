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
import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework import status

from apps.accounts.models import Role
from apps.demand.models import BuyerRequirement
from apps.matching.models import MatchRun
from apps.matching.schemas.matching_request import ConfirmedEvidenceFailurePayload
from apps.matching.schemas.matching_response import MatchingResponsePayload
from apps.matching.services.supplier_selector import _evidence_payload
from apps.matching.tests.test_api import MatchRunApiBase
from apps.registry.models import ConfirmedEvidenceFailure, EvidenceItem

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

    def confirm(self, evidence, requirement=None):
        response = self.client_as(self.reviewer).post(
            f"/api/v1/evidence/{evidence.pk}/confirm-failure/",
            {
                "criterion_id": "BUY-022",
                "requirement_id": str((requirement or self.requirement).pk),
                "reason": REASON,
            },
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

    def test_another_requirement_for_the_same_evidence_type_is_not_affected(self):
        """APR-43 / NEW-39: only the requirement the Reviewer chose changes."""
        evidence = self.add_evidence()
        other = BuyerRequirement.objects.get(pk=self.requirement.pk)
        other.pk = uuid.uuid4()
        other._state.adding = True
        other.save()

        self.confirm(evidence, other)
        result, finding = self.evidence_finding()
        self.assertEqual(finding["outcome"], "UNKNOWN", finding)
        self.assertNotEqual(result["eligibility_result"], "NOT_ELIGIBLE", result)

        self.requirement, chosen = other, self.requirement
        self.assertEqual(self.evidence_finding()[1]["outcome"], "FAIL")
        self.requirement = chosen

    def test_correcting_the_dates_does_not_remove_the_failure(self):
        """APR-43, BNCS 25 Dec 2026: the failure stays with its evidence record."""
        dates = {"issue_date": date(2019, 2, 1), "expiry_date": date(2020, 1, 31)}
        evidence = self.add_evidence(**dates)
        self.confirm(evidence)
        self.assertEqual(self.evidence_finding()[1]["outcome"], "FAIL")
        for corrected in (
            {"issue_date": date(2026, 2, 1)},
            {"expiry_date": date(2099, 1, 31)},
        ):
            with self.subTest(corrected=corrected):
                EvidenceItem.objects.filter(pk=evidence.pk).update(
                    **{**dates, **corrected}
                )
                self.assertEqual(self.evidence_finding()[1]["outcome"], "FAIL")

    def test_editing_the_lot_does_not_remove_the_failure(self):
        evidence = self.add_evidence(
            review_status="OFFICIAL_SOURCE_CHECKED", lot_number="LOT-1"
        )
        self.confirm(evidence)
        analyst = self.client_as(self.users[Role.COMMERCIAL_ANALYST])
        for lot_number in ("", "lot-1", "LOT-2"):
            with self.subTest(lot_number=lot_number):
                response = analyst.patch(
                    f"/api/v1/evidence/{evidence.pk}/",
                    {"lot_number": lot_number},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("lot_number", response.json()["field_errors"])
        # Other edits, and sending the same lot again, still work.
        response = analyst.patch(
            f"/api/v1/evidence/{evidence.pk}/",
            {"lot_number": "LOT-1", "document_name": "Renamed"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        result, finding = self.evidence_finding()
        self.assertEqual(result["eligibility_result"], "NOT_ELIGIBLE")
        self.assertEqual(finding["outcome"], "FAIL")

    def test_a_renewed_document_is_a_new_record_judged_on_its_own(self):
        self.confirm(self.add_evidence(expiry_date=date(2020, 1, 31)))
        self.assertEqual(self.evidence_finding()[1]["outcome"], "FAIL")
        self.add_evidence(
            review_status="official_source_checked", expiry_date=date(2099, 1, 31)
        )
        self.assertEqual(self.evidence_finding()[1]["outcome"], "PASS")

    def test_evidence_moved_to_the_supplier_is_judged_afresh(self):
        evidence = self.add_evidence()
        self.confirm(evidence)
        evidence.subject_type, evidence.subject_id = (
            "supplier",
            self.product.supplier_id,
        )
        evidence.save()
        self.assertEqual(self.evidence_finding()[1]["outcome"], "UNKNOWN")

    def test_a_confirmation_without_a_scope_no_longer_applies(self):
        """Rows stored before NEW-39 cannot say which requirement they were about."""
        evidence = self.add_evidence()
        failure = ConfirmedEvidenceFailure.objects.filter(
            pk=self.confirm(evidence)["id"]
        )
        failure.update(
            requirement=None,
            subject_type="",
            subject_id=None,
            issue_date=None,
            expiry_date=None,
        )
        self.assertEqual(self.evidence_finding()[1]["outcome"], "UNKNOWN")


REQUIREMENT_ID = uuid.uuid4()
SUBJECT = {"subject_type": "product", "subject_id": uuid.uuid4()}


def _failure(reason, audit_event_id, confirmed_at, requirement_id=REQUIREMENT_ID):
    return ConfirmedEvidenceFailure(
        reason=reason,
        audit_event_id=audit_event_id,
        confirmed_at=confirmed_at,
        requirement_id=requirement_id,
        **SUBJECT,
    )


class EvidencePayloadConfirmedFailureTests(SimpleTestCase):
    """supplier_selector._evidence_payload maps confirmed failures (seam with C7)."""

    def item(self, **extra):
        return SimpleNamespace(
            document_type=EVIDENCE_TYPE,
            presence_status="provided",
            review_status="document_received_unverified",
            issue_date=None,
            expiry_date=None,
            **SUBJECT,
            **extra,
        )

    def test_items_without_the_relation_or_without_failures_send_none(self):
        for item in (self.item(), self.item(confirmed_failures=[])):
            self.assertIsNone(
                _evidence_payload(item, REQUIREMENT_ID).reviewer_confirmed_failure
            )

    def test_nothing_is_sent_when_the_requirement_is_not_given(self):
        failure = _failure("Reason", "a1", datetime(2026, 12, 1, tzinfo=UTC))
        item = self.item(confirmed_failures=[failure])
        self.assertIsNone(_evidence_payload(item).reviewer_confirmed_failure)

    def test_the_latest_failure_for_this_requirement_is_sent(self):
        older = _failure("Old reason", "a1", datetime(2026, 12, 1, tzinfo=UTC))
        newer = _failure("New reason", "b2", datetime(2026, 12, 5, tzinfo=UTC))
        other = _failure(
            "Other buyer", "c3", datetime(2026, 12, 9, tzinfo=UTC), uuid.uuid4()
        )
        payload = _evidence_payload(
            self.item(confirmed_failures=[newer, older, other]), str(REQUIREMENT_ID)
        )
        self.assertEqual(
            payload.reviewer_confirmed_failure,
            ConfirmedEvidenceFailurePayload(reason="New reason", audit_event_id="b2"),
        )
        self.assertEqual(payload.condition, "DOCUMENT_RECEIVED_UNVERIFIED")

    def test_confirmed_failure_with_lot_number_applies_only_to_matching_lot(self):
        failure = ConfirmedEvidenceFailure(
            reason="Lot failed",
            audit_event_id="evt-lot",
            confirmed_at=datetime(2026, 12, 5, tzinfo=UTC),
            requirement_id=REQUIREMENT_ID,
            lot_number="LOT-1",
            **SUBJECT,
        )
        same_lot = _evidence_payload(
            self.item(lot_number="LOT-1", confirmed_failures=[failure]),
            str(REQUIREMENT_ID),
        )
        other_lot = _evidence_payload(
            self.item(lot_number="LOT-2", confirmed_failures=[failure]),
            str(REQUIREMENT_ID),
        )
        self.assertEqual(
            same_lot.reviewer_confirmed_failure,
            ConfirmedEvidenceFailurePayload(
                reason="Lot failed", audit_event_id="evt-lot"
            ),
        )
        self.assertIsNone(other_lot.reviewer_confirmed_failure)
