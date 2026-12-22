"""
NEW-28 / CFG-01 / CFG-02: POST /api/v1/evidence/{id}/confirm-failure/ and
GET /api/v1/evidence/{id}/confirmed-failures/.

A Reviewer records an objective failure of mandatory evidence for one structured evidence
criterion, with a mandatory reason and an audit event in the same transaction. Free text and
non-evidence criteria are refused (CFG-02). Policy "evidence.confirm_failure" is Reviewer only
and UNAPPROVED (D-09).

All users and records are synthetic.
"""

import unittest
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.registry.models import ConfirmedEvidenceFailure, EvidenceItem, Supplier
from apps.registry.serializers import (
    NON_EVIDENCE_CRITERION_KEYS,
    NON_EVIDENCE_CRITERION_PREFIXES,
)

try:
    from ai_matching.services import eligibility as engine_eligibility

    ENGINE_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    ENGINE_AVAILABLE = False

REASON = "Official register shows the certificate was withdrawn."


class ConfirmFailureApiBase(TestCase):
    def setUp(self):
        self.users = {
            role: User.objects.create_user(
                email=f"cf-{role}@example.test",
                password="Synthetic-Pass-7!",
                role=role,
                is_verified=True,
            )
            for role in (Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER)
        }
        self.reviewer = self.users[Role.REVIEWER]
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Spice Exporter", country_of_registration="IN"
        )
        self.evidence = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="PHYTOSANITARY_CERTIFICATE",
            evidence_reference="SYNTHETIC-PHYTO-001",
        )

    def client_as(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_login(user)
        return client

    def url(self, evidence=None, suffix="confirm-failure"):
        return f"/api/v1/evidence/{(evidence or self.evidence).pk}/{suffix}/"

    def confirm(self, user=None, evidence=None, **payload):
        body = {"criterion_id": "BUY-022", "reason": REASON, **payload}
        body = {k: v for k, v in body.items() if v is not None}
        return self.client_as(user or self.reviewer).post(
            self.url(evidence), body, format="json"
        )

    def failure_events(self):
        return AuditEvent.objects.filter(action="confirm_evidence_failure")


class ConfirmFailureAccessTests(ConfirmFailureApiBase):
    def test_anonymous_gets_401(self):
        self.assertEqual(
            self.client_as(None)
            .post(
                self.url(), {"criterion_id": "BUY-022", "reason": REASON}, format="json"
            )
            .status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client_as(None).get(self.url(suffix="confirmed-failures")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertFalse(ConfirmedEvidenceFailure.objects.exists())

    def test_analyst_and_admin_get_403(self):
        for role in (Role.COMMERCIAL_ANALYST, Role.PLATFORM_ADMIN):
            with self.subTest(role=role):
                response = self.confirm(user=self.users[role])
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
                self.assertEqual(response.json()["code"], "permission_denied")
        self.assertFalse(ConfirmedEvidenceFailure.objects.exists())
        self.assertFalse(self.failure_events().exists())

    def test_unknown_evidence_is_404(self):
        response = self.client_as(self.reviewer).post(
            "/api/v1/evidence/00000000-0000-0000-0000-000000000000/confirm-failure/",
            {"criterion_id": "BUY-022", "reason": REASON},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ConfirmFailureCreateTests(ConfirmFailureApiBase):
    def test_reviewer_confirms_a_failure_with_its_audit_event(self):
        response = self.confirm(reason=f"  {REASON}  ")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        body = response.json()
        failure = ConfirmedEvidenceFailure.objects.get(pk=body["id"])
        event = self.failure_events().get()

        self.assertEqual(body["evidence_item"], str(self.evidence.pk))
        self.assertEqual(body["criterion_id"], "BUY-022")
        self.assertEqual(body["reviewer"], str(self.reviewer.pk))
        self.assertEqual(body["reviewer_email"], self.reviewer.email)
        self.assertEqual(body["reason"], REASON)
        self.assertEqual(body["audit_event_id"], str(event.pk))
        self.assertTrue(body["confirmed_at"])

        self.assertEqual(failure.audit_event, event)
        self.assertEqual(event.object_type, "evidenceitem")
        self.assertEqual(event.object_id, str(self.evidence.pk))
        self.assertEqual(event.actor, self.reviewer)
        self.assertEqual(event.outcome, "success")
        self.assertEqual(event.reason, REASON)
        self.assertEqual(
            event.changes,
            {
                "criterion_id": {"before": None, "after": "BUY-022"},
                "document_type": {"before": None, "after": "PHYTOSANITARY_CERTIFICATE"},
            },
        )
        # The evidence record itself is not changed.
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.review_status, "unreviewed")

    def test_structured_criterion_ids_are_accepted(self):
        for criterion_id in (
            "BUY-022",
            "CR-07",
            "ISO_9001",
            "REQUIRED_EVIDENCE:ISO_9001",
            "evidence.phytosanitary",
            "A",
            "X" * 100,
        ):
            with self.subTest(criterion_id=criterion_id):
                response = self.confirm(criterion_id=criterion_id)
                self.assertEqual(
                    response.status_code, status.HTTP_201_CREATED, response.json()
                )
                self.assertEqual(response.json()["criterion_id"], criterion_id)

    def test_free_text_and_non_evidence_criteria_are_refused(self):
        """CFG-02: what the engine cannot interpret never becomes a confirmed failure."""
        for criterion_id in (
            "",
            "   ",
            "certificate looks wrong",
            "ISO 9001",
            "X" * 101,
            "-BUY-022",
            "BUY-022:",
            "BUY/022",
            123,
            "moq",
            "MOQ",
            "price_max",
            "lead_time",
            "capacity",
            "category_code",
            "origin_country",
            "spec.grade",
            "export.licence",
            "language.mandarin",
        ):
            with self.subTest(criterion_id=criterion_id):
                response = self.confirm(criterion_id=criterion_id)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertIn("criterion_id", response.json()["field_errors"])
        self.assertFalse(ConfirmedEvidenceFailure.objects.exists())
        self.assertFalse(self.failure_events().exists())

    def test_missing_criterion_or_blank_reason_is_400(self):
        cases = (
            ({"criterion_id": None}, "criterion_id"),
            ({"reason": None}, "reason"),
            ({"reason": ""}, "reason"),
            ({"reason": "  \n "}, "reason"),
            ({"reason": "x" * 256}, "reason"),
            ({"reason": 42}, "reason"),
        )
        for override, field in cases:
            with self.subTest(override=override):
                response = self.confirm(**override)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.json()["field_errors"])
        self.assertEqual(
            self.confirm(reason="x" * 255).status_code, status.HTTP_201_CREATED
        )

    def test_evidence_without_a_usable_document_type_is_refused(self):
        evidence = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="   ",
            evidence_reference="SYNTHETIC-NO-TYPE",
        )
        response = self.confirm(evidence=evidence)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("document_type", response.json()["field_errors"])
        self.assertFalse(ConfirmedEvidenceFailure.objects.exists())

    def test_audit_failure_rolls_back_and_stores_nothing(self):
        with patch(
            "apps.registry.views.record_event", side_effect=RuntimeError("audit down")
        ):
            response = self.confirm()
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertFalse(ConfirmedEvidenceFailure.objects.exists())

    def test_record_failure_rolls_back_the_audit_event(self):
        with patch(
            "apps.registry.views.ConfirmedEvidenceFailure.objects.create",
            side_effect=RuntimeError("storage down"),
        ):
            response = self.confirm()
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertNotIn("storage down", response.content.decode())
        self.assertFalse(self.failure_events().exists())
        self.assertFalse(ConfirmedEvidenceFailure.objects.exists())


class ConfirmedFailureReadTests(ConfirmFailureApiBase):
    def test_every_role_lists_failures_newest_first(self):
        first = self.confirm(criterion_id="BUY-022").json()
        second = self.confirm(criterion_id="CR-07").json()
        other = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="ISO_9001",
            evidence_reference="SYNTHETIC-ISO",
        )
        self.confirm(evidence=other)
        for role, user in self.users.items():
            with self.subTest(role=role):
                response = self.client_as(user).get(
                    self.url(suffix="confirmed-failures")
                )
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    [item["id"] for item in response.json()],
                    [second["id"], first["id"]],
                )

    def test_confirmation_is_visible_in_the_audit_history_of_business_roles(self):
        self.confirm()
        for role in (Role.COMMERCIAL_ANALYST, Role.REVIEWER, Role.PLATFORM_ADMIN):
            with self.subTest(role=role):
                response = self.client_as(self.users[role]).get(
                    f"/api/v1/audit/events/?object_id={self.evidence.pk}"
                )
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                actions = [event["action"] for event in response.json()["results"]]
                self.assertIn("confirm_evidence_failure", actions)


@unittest.skipUnless(ENGINE_AVAILABLE, "FastAPI engine dependencies are not installed.")
class NonEvidenceCriteriaAgreeWithEngineTests(SimpleTestCase):
    """The CFG-02 refusal list covers every structured, non-evidence engine criterion."""

    def test_every_engine_field_criterion_is_refused(self):
        self.assertLessEqual(
            set(engine_eligibility.FIELD_REGISTRY), NON_EVIDENCE_CRITERION_KEYS
        )

    def test_every_engine_attribute_prefix_is_refused(self):
        self.assertEqual(
            set(engine_eligibility.ATTRIBUTE_PREFIXES),
            set(NON_EVIDENCE_CRITERION_PREFIXES),
        )
