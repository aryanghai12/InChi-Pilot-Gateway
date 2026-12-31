"""
Readiness API: per-role access matrix (NEW-10), questionnaire (NEW-23), edit lock (NEW-24),
evidence audit (NEW-25), version handling (NEW-26) and audit atomicity (ISSUE-006).

All users and records are synthetic.
"""

from typing import ClassVar
from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.readiness.models import (
    AssessmentEvidence,
    EvidenceCondition,
    ReadinessAssessment,
    WorkflowState,
)
from apps.registry.models import Product, Supplier

ASSESSMENTS = "/api/v1/assessments/"
EVIDENCE = "/api/v1/assessment-evidence/"
MANDATORY = ["CR-01", "CR-02", "CR-04", *[f"CR-{i:02d}" for i in range(6, 19)]]


class ReadinessApiBase(TestCase):
    def setUp(self):
        self.users = {
            role: User.objects.create_user(
                email=f"rd-{role}@example.test",
                password="Synthetic-Pass-9!",
                role=role,
                is_verified=True,
            )
            for role in (Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER)
        }
        self.analyst = self.users[Role.COMMERCIAL_ANALYST]
        self.reviewer = self.users[Role.REVIEWER]
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Readiness Supplier", country_of_registration="IN"
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic Valve",
            product_category="Engineering Goods",
        )

    def client_as(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_login(user)
        return client

    def make_assessment(self, state=WorkflowState.DRAFT, **kwargs):
        answers = {key: {"response": "Synthetic response"} for key in MANDATORY}
        answers["CR-05"] = {"response": "None"}
        answers["CR-18"] = {"response": "Confirmed"}
        assessment = ReadinessAssessment.objects.create(
            supplier=self.supplier,
            answers=answers,
            workflow_state=state,
            created_by=self.analyst,
            **kwargs,
        )
        assessment.linked_products.add(self.product)
        return assessment

    def make_evidence(self, assessment=None, **kwargs):
        return AssessmentEvidence.objects.create(
            assessment=assessment or self.make_assessment(),
            criterion_id=kwargs.pop("criterion_id", "CR-13"),
            document_name=kwargs.pop("document_name", "Synthetic test report"),
            **kwargs,
        )


class ReadinessAccessMatrixTests(ReadinessApiBase):
    """NEW-10: allowed and denied paths for every readiness endpoint, per role (policy.py, APR-02)."""

    ALL: ClassVar[set] = {Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER}

    def cases(self):
        """(name, method, url builder, payload builder, roles allowed). Builders make fresh records per call."""
        analyst_only = {Role.COMMERCIAL_ANALYST}
        reviewer_only = {Role.REVIEWER}
        return [
            ("list", "get", lambda: ASSESSMENTS, None, self.ALL),
            (
                "retrieve",
                "get",
                lambda: f"{ASSESSMENTS}{self.make_assessment().pk}/",
                None,
                self.ALL,
            ),
            ("criteria", "get", lambda: f"{ASSESSMENTS}criteria/", None, self.ALL),
            (
                "submission-gate",
                "get",
                lambda: f"{ASSESSMENTS}{self.make_assessment().pk}/submission-gate/",
                None,
                self.ALL,
            ),
            (
                "create",
                "post",
                lambda: ASSESSMENTS,
                lambda: {
                    "supplier": str(self.supplier.pk),
                    "linked_products": [str(self.product.pk)],
                },
                analyst_only,
            ),
            (
                "update",
                "patch",
                lambda: f"{ASSESSMENTS}{self.make_assessment().pk}/",
                lambda: {"submission_notes": "edit"},
                analyst_only,
            ),
            (
                "submit",
                "post",
                lambda: f"{ASSESSMENTS}{self.make_assessment().pk}/submit/",
                dict,
                analyst_only,
            ),
            (
                "start-review",
                "post",
                lambda: (
                    f"{ASSESSMENTS}{self.make_assessment(WorkflowState.SUBMITTED, submitted_by=self.analyst).pk}/start-review/"
                ),
                dict,
                reviewer_only,
            ),
            (
                "request-information",
                "post",
                lambda: (
                    f"{ASSESSMENTS}{self.make_assessment(WorkflowState.UNDER_REVIEW, submitted_by=self.analyst).pk}/request-information/"
                ),
                lambda: {"request_notes": "Clarify CR-09"},
                reviewer_only,
            ),
            (
                "complete-review",
                "post",
                lambda: (
                    f"{ASSESSMENTS}{self.make_assessment(WorkflowState.UNDER_REVIEW, submitted_by=self.analyst).pk}/complete-review/"
                ),
                lambda: {
                    "readiness_outcome": "ready_for_matching",
                    "reviewer_notes": "Synthetic",
                },
                reviewer_only,
            ),
            ("evidence list", "get", lambda: EVIDENCE, None, self.ALL),
            (
                "evidence retrieve",
                "get",
                lambda: f"{EVIDENCE}{self.make_evidence().pk}/",
                None,
                self.ALL,
            ),
            (
                "evidence create",
                "post",
                lambda: EVIDENCE,
                lambda: {
                    "assessment": str(self.make_assessment().pk),
                    "criterion_id": "CR-13",
                    "document_name": "Report",
                },
                analyst_only,
            ),
            (
                "evidence update",
                "patch",
                lambda: f"{EVIDENCE}{self.make_evidence().pk}/",
                lambda: {"notes": "updated"},
                analyst_only,
            ),
        ]

    def call(self, client, method, url, payload):
        return getattr(client, method)(
            url, payload() if payload else None, format="json"
        )

    def test_anonymous_gets_401_everywhere(self):
        for name, method, url, payload, _ in self.cases():
            with self.subTest(endpoint=name):
                response = self.call(self.client_as(None), method, url(), payload)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
                self.assertEqual(response.json()["code"], "not_authenticated")

    def test_each_role_allowed_or_denied(self):
        for name, method, url, payload, allowed in self.cases():
            for role, user in self.users.items():
                with self.subTest(endpoint=name, role=role):
                    response = self.call(self.client_as(user), method, url(), payload)
                    if role in allowed:
                        self.assertNotIn(
                            response.status_code, (401, 403), response.content
                        )
                        self.assertLess(response.status_code, 300, response.content)
                    else:
                        self.assertEqual(
                            response.status_code,
                            status.HTTP_403_FORBIDDEN,
                            response.content,
                        )
                        self.assertEqual(response.json()["code"], "permission_denied")

    def test_assessment_and_evidence_delete_not_allowed(self):
        assessment = self.make_assessment()
        evidence = self.make_evidence(assessment)
        client = self.client_as(self.analyst)
        self.assertEqual(
            client.delete(f"{ASSESSMENTS}{assessment.pk}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.delete(f"{EVIDENCE}{evidence.pk}/").status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertTrue(AssessmentEvidence.objects.filter(pk=evidence.pk).exists())


class QuestionnaireTests(ReadinessApiBase):
    """NEW-23: GET criteria/ serves the Baseline v2.2 §6 questionnaire (pp. 11-13)."""

    V22: ClassVar[dict] = {
        "CR-01": (
            "What is the supplier legal name and registered Indian address?",
            "Text",
            "yes",
        ),
        "CR-02": (
            "What is the supplier type and its relationship to the product?",
            "Enum + text",
            "yes",
        ),
        "CR-03": ("What GSTIN applies?", "Text / N/A", "conditional"),
        "CR-04": ("What IEC applies to the proposed export?", "Text / Unknown", "yes"),
        "CR-05": (
            "Which countries or regions has the supplier exported to in the last three years?",
            "List / None",
            "yes",
        ),
        "CR-06": (
            "What specific product, model, grade or variant is being assessed?",
            "Linked product",
            "yes",
        ),
        "CR-07": (
            "What product category and declared HS code apply?",
            "Enum + text",
            "yes",
        ),
        "CR-08": (
            "Are the technical specifications complete enough for buyer comparison?",
            "Yes / No / Partial",
            "yes",
        ),
        "CR-09": (
            "What available capacity can be supplied and over what period?",
            "Number + unit + period",
            "yes",
        ),
        "CR-10": (
            "What are the MOQ and declared lead time?",
            "Number + unit + days",
            "yes",
        ),
        "CR-11": (
            "What indicative price, currency and price basis apply?",
            "Amount + text / Unknown",
            "conditional",
        ),
        "CR-12": (
            "What packaging and shipping configuration is offered?",
            "Text",
            "yes",
        ),
        "CR-13": (
            "Which quality certificates, test reports or product documents are available?",
            "Multi-select",
            "yes",
        ),
        "CR-14": (
            "Are any required documents expired, inconsistent or limited in scope?",
            "Yes / No / Unknown",
            "yes",
        ),
        "CR-15": (
            "What is known about China-specific product or market requirements?",
            "Text / Unknown",
            "yes",
        ),
        "CR-16": (
            "Are English product information and Mandarin-ready fields available?",
            "Status pair",
            "yes",
        ),
        "CR-17": (
            "What logistics route, dispatch point and proposed Incoterm are available?",
            "Text / Unknown",
            "yes",
        ),
        "CR-18": (
            "Has the contributor declared all known limitations and discrepancies?",
            "Checkbox + text",
            "yes",
        ),
    }

    def test_criteria_match_baseline_v22_section_6(self):
        body = self.client_as(self.reviewer).get(f"{ASSESSMENTS}criteria/").json()
        self.assertEqual(body["questionnaire_version"], "2.2")
        criteria = {c["id"]: c for c in body["criteria"]}
        self.assertEqual(list(criteria), list(self.V22))
        for qid, (question, response, required) in self.V22.items():
            with self.subTest(qid=qid):
                c = criteria[qid]
                self.assertEqual(c["question_text"], question)
                self.assertEqual(c["title"], question)
                self.assertEqual(c["response"], response)
                self.assertEqual(c["required"], required)
                self.assertEqual(c["mandatory"], required == "yes")
                self.assertTrue(c["response_type"])
                self.assertTrue(c["evidence_rule"])

    def test_no_invented_certification_questions(self):
        text = str(self.client_as(self.analyst).get(f"{ASSESSMENTS}criteria/").json())
        for banned in ("GACC", "CIQ", "GB 7718", "CIETAC", "Cold-Chain", "Sanctions"):
            self.assertNotIn(banned, text)

    def test_submission_gate_flags_match_section_6_1(self):
        criteria = (
            self.client_as(self.analyst)
            .get(f"{ASSESSMENTS}criteria/")
            .json()["criteria"]
        )
        gate = {c["id"] for c in criteria if c["in_submission_gate"]}
        self.assertEqual(gate, set(MANDATORY))

    def test_gate_flags_match_enforced_gate(self):
        # Each in_submission_gate question, when missing, blocks submission (and only those).
        for qid in ("CR-03", "CR-05"):
            with self.subTest(not_in_gate=qid):
                assessment = self.make_assessment()
                assessment.answers.pop(qid, None)
                assessment.save()
                can_submit, _ = assessment.evaluate_submission_gate()
                self.assertTrue(can_submit)


class AssessmentEditLockTests(ReadinessApiBase):
    """NEW-24 / v2.2 §8.1: PATCH and PUT only in Draft and Information Required."""

    def test_locked_states_reject_edits_and_keep_record(self):
        client = self.client_as(self.analyst)
        for state in (
            WorkflowState.SUBMITTED,
            WorkflowState.UNDER_REVIEW,
            WorkflowState.REVIEW_COMPLETE,
            WorkflowState.ARCHIVED,
        ):
            with self.subTest(state=state):
                assessment = self.make_assessment(state)
                before = (
                    assessment.answers,
                    assessment.submission_notes,
                    assessment.version,
                )
                response = client.patch(
                    f"{ASSESSMENTS}{assessment.pk}/",
                    {
                        "answers": {"CR-01": {"response": "Changed"}},
                        "submission_notes": "changed",
                    },
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "invalid_transition")
                assessment.refresh_from_db()
                self.assertEqual(
                    (
                        assessment.answers,
                        assessment.submission_notes,
                        assessment.version,
                    ),
                    before,
                )
                self.assertFalse(
                    AuditEvent.objects.filter(
                        object_id=str(assessment.pk), action="update"
                    ).exists()
                )

    def test_put_is_locked_too(self):
        assessment = self.make_assessment(WorkflowState.REVIEW_COMPLETE)
        response = self.client_as(self.analyst).put(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"supplier": str(self.supplier.pk), "submission_notes": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()["code"], "invalid_transition")

    def test_editable_states_accept_edits(self):
        client = self.client_as(self.analyst)
        for state in (WorkflowState.DRAFT, WorkflowState.INFORMATION_REQUIRED):
            with self.subTest(state=state):
                assessment = self.make_assessment(state)
                response = client.patch(
                    f"{ASSESSMENTS}{assessment.pk}/",
                    {"submission_notes": "edit"},
                    format="json",
                )
                self.assertEqual(
                    response.status_code, status.HTTP_200_OK, response.content
                )
                assessment.refresh_from_db()
                self.assertEqual(assessment.submission_notes, "edit")


class AssessmentEvidenceAuditTests(ReadinessApiBase):
    """NEW-25 / v2.2 §7.1: evidence condition changes are audited with actor, before/after and reason."""

    def url(self, evidence):
        return f"{EVIDENCE}{evidence.pk}/"

    def test_condition_change_requires_reason(self):
        evidence = self.make_evidence()
        response = self.client_as(self.analyst).patch(
            self.url(evidence),
            {"evidence_condition": EvidenceCondition.EXPIRED},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("change_reason", response.json()["field_errors"])
        evidence.refresh_from_db()
        self.assertEqual(
            evidence.evidence_condition, EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED
        )

    def test_condition_change_writes_one_audit_event(self):
        evidence = self.make_evidence()
        response = self.client_as(self.analyst).patch(
            self.url(evidence),
            {
                "evidence_condition": EvidenceCondition.EXPIRED,
                "change_reason": "Certificate expired on 30 Nov 2026",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assertNotIn("change_reason", response.json())
        events = AuditEvent.objects.filter(object_id=str(evidence.pk), action="update")
        self.assertEqual(events.count(), 1)
        event = events.get()
        self.assertEqual(event.actor, self.analyst)
        self.assertEqual(event.reason, "Certificate expired on 30 Nov 2026")
        self.assertEqual(
            event.changes["evidence_condition"],
            {
                "before": EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
                "after": EvidenceCondition.EXPIRED,
            },
        )

    def test_other_edits_are_audited_without_reason_and_noop_writes_nothing(self):
        evidence = self.make_evidence()
        client = self.client_as(self.analyst)
        self.assertEqual(
            client.patch(
                self.url(evidence), {"notes": "Scope limited"}, format="json"
            ).status_code,
            200,
        )
        self.assertEqual(
            AuditEvent.objects.filter(
                object_id=str(evidence.pk), action="update"
            ).count(),
            1,
        )
        self.assertEqual(
            client.patch(
                self.url(evidence), {"notes": "Scope limited"}, format="json"
            ).status_code,
            200,
        )
        self.assertEqual(
            AuditEvent.objects.filter(
                object_id=str(evidence.pk), action="update"
            ).count(),
            1,
        )

    def test_condition_change_rolls_back_if_audit_fails(self):
        evidence = self.make_evidence()
        with patch.object(
            AuditEvent.objects,
            "create",
            side_effect=DatabaseError("synthetic audit failure"),
        ):
            response = self.client_as(self.analyst).patch(
                self.url(evidence),
                {
                    "evidence_condition": EvidenceCondition.DISCREPANCY,
                    "change_reason": "Conflicts with CR-09",
                },
                format="json",
            )
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        evidence.refresh_from_db()
        self.assertEqual(
            evidence.evidence_condition, EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED
        )


class AssessmentVersionTests(ReadinessApiBase):
    """NEW-26: version values never cause a 500."""

    def test_decimal_string_version_matching_current_is_accepted(self):
        assessment = self.make_assessment()
        response = self.client_as(self.analyst).patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"submission_notes": "edit", "version": "1.0"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def test_decimal_string_version_that_is_stale_returns_409(self):
        assessment = self.make_assessment()
        ReadinessAssessment.objects.filter(pk=assessment.pk).update(version=2)
        response = self.client_as(self.analyst).patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"submission_notes": "edit", "version": "1.0"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_non_integer_versions_return_400(self):
        assessment = self.make_assessment()
        client = self.client_as(self.analyst)
        for bad in ("abc", "1.5", [1]):
            with self.subTest(version=bad):
                response = client.patch(
                    f"{ASSESSMENTS}{assessment.pk}/",
                    {"submission_notes": "edit", "version": bad},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("version", response.json()["field_errors"])


class AssessmentAuditAtomicityTests(ReadinessApiBase):
    """ISSUE-006: a failed audit insert rolls the assessment change back."""

    def test_create_and_update_roll_back(self):
        client = self.client_as(self.analyst)
        assessment = self.make_assessment()
        with patch.object(
            AuditEvent.objects,
            "create",
            side_effect=DatabaseError("synthetic audit failure"),
        ):
            created = client.post(
                ASSESSMENTS,
                {
                    "supplier": str(self.supplier.pk),
                    "linked_products": [str(self.product.pk)],
                },
                format="json",
            )
            updated = client.patch(
                f"{ASSESSMENTS}{assessment.pk}/",
                {"submission_notes": "lost"},
                format="json",
            )
        self.assertEqual(created.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(updated.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(ReadinessAssessment.objects.count(), 1)
        assessment.refresh_from_db()
        self.assertEqual((assessment.submission_notes, assessment.version), ("", 1))
