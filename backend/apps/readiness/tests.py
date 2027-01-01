"""
M4 China Readiness API tests (PR #109 review: B1, M4, #101, #102, #103, #87 diffs).

All users and records are synthetic.
"""

import uuid
from datetime import timedelta
from typing import ClassVar

from django.test import TestCase
from django.utils import timezone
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
from apps.registry.models import EvidenceItem, Product, Supplier

ASSESSMENTS = "/api/v1/assessments/"
MANDATORY = ["CR-01", "CR-02", "CR-04", *[f"CR-{i:02d}" for i in range(6, 19)]]


class ReadinessWorkflowTestBase(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="analyst-m4@example.test",
            password="Synthetic-Pass-1!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.reviewer = User.objects.create_user(
            email="reviewer-m4@example.test",
            password="Synthetic-Pass-2!",
            role=Role.REVIEWER,
            is_verified=True,
        )
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic M4 Supplier", country_of_registration="IN"
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic Valve",
            product_category="Engineering Goods",
        )

    def client_as(self, user):
        client = APIClient()
        client.force_login(user)
        return client

    def complete_answers(self):
        answers = {key: {"response": "Synthetic response"} for key in MANDATORY}
        answers["CR-05"] = {"response": "None"}
        answers["CR-14"] = {"response": "No"}
        answers["CR-18"] = {"response": "Confirmed"}
        return answers

    def make_assessment(self, state=WorkflowState.DRAFT, **kwargs):
        assessment = ReadinessAssessment.objects.create(
            supplier=self.supplier,
            answers=kwargs.pop("answers", self.complete_answers()),
            workflow_state=state,
            created_by=self.analyst,
            **kwargs,
        )
        assessment.linked_products.add(self.product)
        return assessment


class ReviewStateMachineTests(ReadinessWorkflowTestBase):
    """B1: the review path is reachable through the API alone (no direct DB state writes)."""

    def test_api_only_workflow_create_submit_start_review_complete_review(self):
        analyst = self.client_as(self.analyst)
        reviewer = self.client_as(self.reviewer)

        created = analyst.post(
            ASSESSMENTS,
            {
                "supplier": str(self.supplier.pk),
                "linked_products": [str(self.product.pk)],
                "answers": self.complete_answers(),
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.content)
        assessment_id = created.json()["id"]

        submitted = analyst.post(
            f"{ASSESSMENTS}{assessment_id}/submit/", {}, format="json"
        )
        self.assertEqual(submitted.status_code, status.HTTP_200_OK, submitted.content)
        self.assertEqual(submitted.json()["workflow_state"], WorkflowState.SUBMITTED)

        started = reviewer.post(
            f"{ASSESSMENTS}{assessment_id}/start-review/", {}, format="json"
        )
        self.assertEqual(started.status_code, status.HTTP_200_OK, started.content)
        self.assertEqual(started.json()["workflow_state"], WorkflowState.UNDER_REVIEW)
        self.assertEqual(started.json()["reviewer"], str(self.reviewer.pk))

        completed = reviewer.post(
            f"{ASSESSMENTS}{assessment_id}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "All mandatory criteria answered.",
            },
            format="json",
        )
        self.assertEqual(completed.status_code, status.HTTP_200_OK, completed.content)
        self.assertEqual(
            completed.json()["workflow_state"], WorkflowState.REVIEW_COMPLETE
        )
        self.assertEqual(completed.json()["readiness_outcome"], "ready_for_matching")

        start_event = AuditEvent.objects.get(
            action="start_review", object_id=assessment_id
        )
        self.assertEqual(start_event.actor, self.reviewer)
        self.assertEqual(
            start_event.changes["workflow_state"],
            {"before": WorkflowState.SUBMITTED, "after": WorkflowState.UNDER_REVIEW},
        )
        review_event = AuditEvent.objects.get(action="review", object_id=assessment_id)
        self.assertEqual(
            review_event.changes["readiness_outcome"]["after"], "ready_for_matching"
        )
        self.assertEqual(
            list(
                AuditEvent.objects.filter(object_id=assessment_id)
                .order_by("timestamp")
                .values_list("action", flat=True)
            ),
            ["create", "submit", "start_review", "review"],
        )

    def test_request_information_reachable_after_start_review(self):
        assessment = self.make_assessment(
            WorkflowState.SUBMITTED, submitted_by=self.analyst
        )
        reviewer = self.client_as(self.reviewer)
        self.assertEqual(
            reviewer.post(
                f"{ASSESSMENTS}{assessment.pk}/start-review/", {}, format="json"
            ).status_code,
            status.HTTP_200_OK,
        )
        response = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/request-information/",
            {"request_notes": "Clarify CR-09 capacity."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.INFORMATION_REQUIRED)

    def test_start_review_rejected_outside_submitted_state(self):
        reviewer = self.client_as(self.reviewer)
        for state in (
            WorkflowState.DRAFT,
            WorkflowState.UNDER_REVIEW,
            WorkflowState.INFORMATION_REQUIRED,
            WorkflowState.REVIEW_COMPLETE,
            WorkflowState.ARCHIVED,
        ):
            with self.subTest(state=state):
                assessment = self.make_assessment(state)
                response = reviewer.post(
                    f"{ASSESSMENTS}{assessment.pk}/start-review/", {}, format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "invalid_transition")
                assessment.refresh_from_db()
                self.assertEqual(assessment.workflow_state, state)
                self.assertEqual(assessment.version, 1)
                self.assertFalse(
                    AuditEvent.objects.filter(
                        action="start_review", object_id=str(assessment.pk)
                    ).exists()
                )

    def test_start_review_denied_for_analyst(self):
        assessment = self.make_assessment(
            WorkflowState.SUBMITTED, submitted_by=self.analyst
        )
        response = self.client_as(self.analyst).post(
            f"{ASSESSMENTS}{assessment.pk}/start-review/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.SUBMITTED)

    def test_start_review_denied_for_own_submission(self):
        # deny_self_review: a reviewer cannot start review of an assessment they submitted.
        assessment = self.make_assessment(
            WorkflowState.SUBMITTED, submitted_by=self.reviewer
        )
        response = self.client_as(self.reviewer).post(
            f"{ASSESSMENTS}{assessment.pk}/start-review/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.json()["code"], "permission_denied")
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.SUBMITTED)

    def test_review_actions_require_under_review(self):
        # #102: complete-review and request-information reject every other state.
        reviewer = self.client_as(self.reviewer)
        payloads = {
            "complete-review": {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Synthetic",
            },
            "request-information": {"request_notes": "Synthetic"},
        }
        for state in (
            WorkflowState.DRAFT,
            WorkflowState.SUBMITTED,
            WorkflowState.REVIEW_COMPLETE,
        ):
            for action, payload in payloads.items():
                with self.subTest(state=state, action=action):
                    assessment = self.make_assessment(state)
                    response = reviewer.post(
                        f"{ASSESSMENTS}{assessment.pk}/{action}/",
                        payload,
                        format="json",
                    )
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertEqual(response.json()["code"], "invalid_transition")
                    assessment.refresh_from_db()
                    self.assertEqual(
                        (assessment.workflow_state, assessment.version), (state, 1)
                    )


class ReadOnlyWorkflowFieldTests(ReadinessWorkflowTestBase):
    """#101: workflow and review fields cannot be changed through PATCH."""

    def test_patch_cannot_set_state_outcome_or_reviewer(self):
        assessment = self.make_assessment(WorkflowState.DRAFT)
        response = self.client_as(self.analyst).patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {
                "status": "review_complete",
                "workflow_state": "review_complete",
                "outcome": "ready_for_matching",
                "readiness_outcome": "ready_for_matching",
                "submitted_by": str(self.reviewer.pk),
                "reviewer": str(self.analyst.pk),
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.DRAFT)
        self.assertIsNone(assessment.readiness_outcome)
        self.assertIsNone(assessment.submitted_by)
        self.assertIsNone(assessment.reviewer)

    def test_update_audit_records_field_diff_including_m2m(self):
        # #87 follow-up: assessment updates now record before/after changes.
        assessment = self.make_assessment(WorkflowState.DRAFT)
        second = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic Flange",
            product_category="Engineering Goods",
        )
        response = self.client_as(self.analyst).patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {
                "submission_notes": "Updated note",
                "linked_products": [str(self.product.pk), str(second.pk)],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        event = AuditEvent.objects.get(action="update", object_id=str(assessment.pk))
        self.assertEqual(
            event.changes["submission_notes"], {"before": "", "after": "Updated note"}
        )
        self.assertEqual(
            event.changes["linked_products"]["before"], [str(self.product.pk)]
        )
        self.assertEqual(
            event.changes["linked_products"]["after"],
            sorted([str(self.product.pk), str(second.pk)]),
        )


class NoOpPatchTests(ReadinessWorkflowTestBase):
    """
    #112 (W4-06): a PATCH that changes nothing must not bump version or write an update audit event.
    Contract: protected workflow fields are read-only and ignored, so such a PATCH returns 200 as a no-op.
    """

    PROTECTED: ClassVar[dict] = {
        "readiness_outcome": "ready_for_matching",
        "outcome": "ready_for_matching",
        "workflow_state": "review_complete",
        "status": "review_complete",
    }

    def assert_noop(self, assessment, response):
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        assessment.refresh_from_db()
        self.assertEqual(assessment.version, 1)
        self.assertEqual(response.json()["version"], 1)
        self.assertFalse(
            AuditEvent.objects.filter(
                object_id=str(assessment.pk), action="update"
            ).exists()
        )

    def test_protected_field_only_patch_is_noop(self):
        analyst = self.client_as(self.analyst)
        for field, value in self.PROTECTED.items():
            with self.subTest(field=field):
                assessment = self.make_assessment(WorkflowState.DRAFT)
                response = analyst.patch(
                    f"{ASSESSMENTS}{assessment.pk}/", {field: value}, format="json"
                )
                self.assert_noop(assessment, response)
                self.assertEqual(assessment.workflow_state, WorkflowState.DRAFT)
                self.assertIsNone(assessment.readiness_outcome)

    def test_forged_actor_patch_is_noop(self):
        analyst = self.client_as(self.analyst)
        for field in ("submitted_by", "reviewer"):
            with self.subTest(field=field):
                assessment = self.make_assessment(WorkflowState.DRAFT)
                response = analyst.patch(
                    f"{ASSESSMENTS}{assessment.pk}/",
                    {field: str(self.reviewer.pk)},
                    format="json",
                )
                self.assert_noop(assessment, response)
                self.assertIsNone(getattr(assessment, f"{field}_id"))

    def test_unchanged_values_and_version_only_are_noop(self):
        assessment = self.make_assessment(WorkflowState.DRAFT, submission_notes="Same")
        analyst = self.client_as(self.analyst)
        for payload in (
            {"version": 1},
            {"submission_notes": "Same", "version": 1},
            {"answers": assessment.answers},
            {"linked_products": [str(self.product.pk)]},
        ):
            with self.subTest(payload=list(payload)):
                self.assert_noop(
                    assessment,
                    analyst.patch(
                        f"{ASSESSMENTS}{assessment.pk}/", payload, format="json"
                    ),
                )

    def test_second_client_edit_is_not_blocked_by_a_noop(self):
        # Step 4 of the issue: a client still holding version 1 must not get a false 409.
        assessment = self.make_assessment(WorkflowState.DRAFT)
        analyst = self.client_as(self.analyst)
        analyst.patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"readiness_outcome": "ready_for_matching"},
            format="json",
        )
        response = analyst.patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"submission_notes": "edit", "version": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assertEqual(response.json()["version"], 2)

    def test_real_edit_still_bumps_version_and_audits_diff(self):
        assessment = self.make_assessment(WorkflowState.DRAFT)
        response = self.client_as(self.analyst).patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {
                "submission_notes": "Real change",
                "readiness_outcome": "ready_for_matching",
                "version": 1,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        assessment.refresh_from_db()
        self.assertEqual(assessment.version, 2)
        self.assertIsNone(assessment.readiness_outcome)  # protected field still ignored
        event = AuditEvent.objects.get(object_id=str(assessment.pk), action="update")
        self.assertEqual(
            event.changes["submission_notes"], {"before": "", "after": "Real change"}
        )
        self.assertEqual(event.changes["version"], {"before": 1, "after": 2})
        self.assertNotIn("readiness_outcome", event.changes)

    def test_stale_version_still_conflicts(self):
        assessment = self.make_assessment(WorkflowState.DRAFT)
        analyst = self.client_as(self.analyst)
        analyst.patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"submission_notes": "first", "version": 1},
            format="json",
        )
        response = analyst.patch(
            f"{ASSESSMENTS}{assessment.pk}/",
            {"submission_notes": "second", "version": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)


class Apr47ReadinessControlsTests(ReadinessWorkflowTestBase):
    """APR-47 (30 Dec 2026): NEW-44 CR-05 review gate, CR-14 unresolved block, and optional warnings."""

    def test_submit_permits_blank_cr05_but_ready_for_matching_blocks_until_answered(
        self,
    ):
        analyst = self.client_as(self.analyst)
        reviewer = self.client_as(self.reviewer)

        for blank_cr05 in (
            None,
            {"response": ""},
            {"response": "   "},
            {"response": []},
        ):
            with self.subTest(cr05=blank_cr05):
                answers = self.complete_answers()
                if blank_cr05 is None:
                    answers.pop("CR-05")
                else:
                    answers["CR-05"] = blank_cr05
                assessment = self.make_assessment(answers=answers)

                self.assertEqual(
                    analyst.post(
                        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
                    ).status_code,
                    status.HTTP_200_OK,
                )
                self.assertEqual(
                    reviewer.post(
                        f"{ASSESSMENTS}{assessment.pk}/start-review/", {}, format="json"
                    ).status_code,
                    status.HTTP_200_OK,
                )

                blocked = reviewer.post(
                    f"{ASSESSMENTS}{assessment.pk}/complete-review/",
                    {
                        "readiness_outcome": "ready_for_matching",
                        "reviewer_notes": "Attempt ready with blank CR-05.",
                    },
                    format="json",
                )
                self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(blocked.json()["code"], "validation_error")
                self.assertIn("CR-05", blocked.json()["field_errors"])
                assessment.refresh_from_db()
                self.assertEqual(assessment.workflow_state, WorkflowState.UNDER_REVIEW)
                self.assertIsNone(assessment.readiness_outcome)
                self.assertFalse(
                    AuditEvent.objects.filter(
                        action="review", object_id=str(assessment.pk)
                    ).exists()
                )

                # Reviewer may still choose Information Required while CR-05 is blank.
                info_req = reviewer.post(
                    f"{ASSESSMENTS}{assessment.pk}/complete-review/",
                    {
                        "readiness_outcome": "information_required",
                        "reviewer_notes": "Need CR-05 export history.",
                    },
                    format="json",
                )
                self.assertEqual(info_req.status_code, status.HTTP_200_OK)

        # Explicit "None" and country lists are valid for Ready for Matching.
        for valid_cr05 in ({"response": "None"}, {"response": ["CN", "SG"]}, "None"):
            with self.subTest(valid_cr05=valid_cr05):
                answers = self.complete_answers()
                answers["CR-05"] = valid_cr05
                assessment = self.make_assessment(
                    WorkflowState.UNDER_REVIEW,
                    answers=answers,
                    submitted_by=self.analyst,
                )
                ok = reviewer.post(
                    f"{ASSESSMENTS}{assessment.pk}/complete-review/",
                    {
                        "readiness_outcome": "ready_for_matching",
                        "reviewer_notes": "CR-05 explicitly answered.",
                    },
                    format="json",
                )
                self.assertEqual(ok.status_code, status.HTTP_200_OK, ok.content)

    def test_optional_expired_evidence_is_flagged_without_blocking(self):
        assessment = self.make_assessment(
            WorkflowState.UNDER_REVIEW, submitted_by=self.analyst
        )
        registry_item = EvidenceItem.objects.create(
            product=self.product,
            document_type="EXPORT_HISTORY_NOTE",
            evidence_reference="OPT-CR05-001",
            document_name="Optional export declaration",
            expiry_date=timezone.localdate() - timedelta(days=5),
        )
        AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-05",
            evidence_item=registry_item,
            subject_type="product",
            subject_id=self.product.pk,
            document_name="Optional export declaration",
            evidence_condition=EvidenceCondition.EXPIRED,
        )

        gate = self.client_as(self.analyst).get(
            f"{ASSESSMENTS}{assessment.pk}/submission-gate/"
        )
        self.assertEqual(gate.status_code, status.HTTP_200_OK)
        self.assertTrue(gate.json()["can_submit"])
        warnings = gate.json()["evidence_warnings"]
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0]["flag"], "expired_evidence")
        self.assertFalse(warnings[0]["mandatory"])
        self.assertEqual(warnings[0]["mandatory_status"], "optional")

        detail = self.client_as(self.reviewer).get(f"{ASSESSMENTS}{assessment.pk}/")
        self.assertEqual(len(detail.json()["evidence_warnings"]), 1)

        completed = self.client_as(self.reviewer).post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "CR-05 evidence is optional; flagged only.",
            },
            format="json",
        )
        self.assertEqual(completed.status_code, status.HTTP_200_OK, completed.content)

    def test_unmapped_expired_evidence_warns_as_undetermined_without_blocking(self):
        assessment = self.make_assessment(
            WorkflowState.UNDER_REVIEW, submitted_by=self.analyst
        )
        registry_item = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="COMPANY_REGISTRATION",
            evidence_reference="UNMAPPED-CR06-001",
            document_name="Supplier registration extract",
            expiry_date=timezone.localdate() - timedelta(days=2),
        )
        AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-06",
            evidence_item=registry_item,
            subject_type="supplier",
            subject_id=self.supplier.pk,
            document_name="Supplier registration extract",
            evidence_condition=EvidenceCondition.EXPIRED,
        )

        gate = self.client_as(self.analyst).get(
            f"{ASSESSMENTS}{assessment.pk}/submission-gate/"
        )
        self.assertEqual(gate.status_code, status.HTTP_200_OK)
        warnings = gate.json()["evidence_warnings"]
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0]["flag"], "expired_evidence")
        self.assertIsNone(warnings[0]["mandatory"])
        self.assertEqual(warnings[0]["mandatory_status"], "undetermined_pending_apr14")

        # Still non-blocking while CR-14 == "No" and APR-14 commodity mappings await approval.
        completed = self.client_as(self.reviewer).post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Unmapped warning remains non-blocking pending APR-14.",
            },
            format="json",
        )
        self.assertEqual(completed.status_code, status.HTTP_200_OK, completed.content)

    def test_cr14_yes_blocks_ready_for_matching_unless_discrepancy_resolved_by_audit(
        self,
    ):
        answers = self.complete_answers()
        answers["CR-14"] = {
            "response": "Yes",
            "notes": "Required report shows discrepancy",
        }
        assessment = self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )
        ev = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-14",
            document_name="Required lab report",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        reviewer = self.client_as(self.reviewer)
        blocked = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Unresolved CR-14 discrepancy.",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", blocked.json()["field_errors"])

        # Resolving the discrepancy via an audited evidence update permits review completion.
        patch = self.client_as(self.analyst).patch(
            f"/api/v1/assessment-evidence/{ev.pk}/",
            {
                "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                "change_reason": "Clarified certificate scope with issuing body.",
            },
            format="json",
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK, patch.content)
        ok = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Discrepancy resolved and audited.",
            },
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK, ok.content)

    def test_unrelated_evidence_audit_event_does_not_clear_cr14_block(self):
        analyst = self.client_as(self.analyst)
        reviewer = self.client_as(self.reviewer)

        # Case 1: resolving an optional CR-05 or unrelated CR-06 discrepancy must not clear CR-14.
        answers = self.complete_answers()
        answers["CR-14"] = {
            "response": "Yes",
            "notes": "CR-14 report still has unresolved discrepancy history",
        }
        assessment = self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )
        ev_optional = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-05",
            document_name="Optional note",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        ev_unrelated = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-06",
            document_name="Registration certificate",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-14",
            document_name="Required lab report",
            evidence_condition=EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
        )
        for unrelated_ev in (ev_optional, ev_unrelated):
            res = analyst.patch(
                f"/api/v1/assessment-evidence/{unrelated_ev.pk}/",
                {
                    "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                    "change_reason": "Resolved unrelated record only.",
                },
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK, res.content)

        blocked = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Attempt ready after unrelated evidence resolution.",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", blocked.json()["field_errors"])

        # Case 2: when CR-14 identifies a specific evidence_id, another CR-14 audit must not clear it.
        target_item = EvidenceItem.objects.create(
            product=self.product,
            document_type="LAB_REPORT",
            evidence_reference="LAB-TARGET-001",
            document_name="Target lab report",
        )
        other_item = EvidenceItem.objects.create(
            product=self.product,
            document_type="SANITARY_CERT",
            evidence_reference="CERT-OTHER-002",
            document_name="Other CR-14 cert",
        )
        scoped_answers = self.complete_answers()
        scoped_answers["CR-14"] = {
            "response": "Yes",
            "evidence_id": str(target_item.pk),
            "notes": "Discrepancy on LAB-TARGET-001",
        }
        scoped = self.make_assessment(
            WorkflowState.UNDER_REVIEW,
            answers=scoped_answers,
            submitted_by=self.analyst,
        )
        AssessmentEvidence.objects.create(
            assessment=scoped,
            criterion_id="CR-14",
            evidence_item=target_item,
            subject_type="product",
            subject_id=self.product.pk,
            document_name="Target lab report",
            evidence_condition=EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
        )
        ev_other_cr14 = AssessmentEvidence.objects.create(
            assessment=scoped,
            criterion_id="CR-14",
            evidence_item=other_item,
            subject_type="product",
            subject_id=self.product.pk,
            document_name="Other CR-14 cert",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        res_other = analyst.patch(
            f"/api/v1/assessment-evidence/{ev_other_cr14.pk}/",
            {
                "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                "change_reason": "Resolved other CR-14 item, not target.",
            },
            format="json",
        )
        self.assertEqual(res_other.status_code, status.HTTP_200_OK, res_other.content)

        still_blocked = reviewer.post(
            f"{ASSESSMENTS}{scoped.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Attempt ready when only other item was resolved.",
            },
            format="json",
        )
        self.assertEqual(still_blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", still_blocked.json()["field_errors"])

    def test_resolved_cr14_evidence_allows_ready_despite_unrelated_discrepancy(self):
        target_item = EvidenceItem.objects.create(
            product=self.product,
            document_type="LAB_REPORT",
            evidence_reference="LAB-SCOPED-001",
            document_name="Referenced CR-14 report",
        )
        unrelated_item = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="COMPANY_REGISTRATION",
            evidence_reference="UNRELATED-CR06-002",
            document_name="Unmapped CR-06 record",
        )
        answers = self.complete_answers()
        answers["CR-14"] = {
            "response": "Yes",
            "evidence_id": str(target_item.pk),
            "notes": "Discrepancy on referenced LAB-SCOPED-001",
        }
        assessment = self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )
        ev_target = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-14",
            evidence_item=target_item,
            subject_type="product",
            subject_id=self.product.pk,
            document_name="Referenced CR-14 report",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-06",
            evidence_item=unrelated_item,
            subject_type="supplier",
            subject_id=self.supplier.pk,
            document_name="Unmapped CR-06 record",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )

        reviewer = self.client_as(self.reviewer)
        blocked = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Attempt ready while target CR-14 item is discrepant.",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", blocked.json()["field_errors"])

        # Resolve only the referenced CR-14 record; leave unrelated unmapped CR-06 discrepant.
        patched = self.client_as(self.analyst).patch(
            f"/api/v1/assessment-evidence/{ev_target.pk}/",
            {
                "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                "change_reason": "Referenced lab report discrepancy verified and resolved.",
            },
            format="json",
        )
        self.assertEqual(patched.status_code, status.HTTP_200_OK, patched.content)

        gate = reviewer.get(f"{ASSESSMENTS}{assessment.pk}/submission-gate/")
        warnings = gate.json()["evidence_warnings"]
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0]["criterion_id"], "CR-06")
        self.assertEqual(warnings[0]["flag"], "evidence_discrepancy")
        self.assertIsNone(warnings[0]["mandatory"])
        self.assertEqual(warnings[0]["mandatory_status"], "undetermined_pending_apr14")

        allowed = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Referenced CR-14 resolved; unmapped CR-06 remains non-blocking warning.",
            },
            format="json",
        )
        self.assertEqual(allowed.status_code, status.HTTP_200_OK, allowed.content)

    def test_changing_cr14_discrepancy_to_not_provided_still_blocks_ready_for_matching(
        self,
    ):
        analyst = self.client_as(self.analyst)
        reviewer = self.client_as(self.reviewer)
        answers = self.complete_answers()
        answers["CR-14"] = {
            "response": "Yes",
            "notes": "CR-14 discrepancy later marked not provided",
        }

        # Direct transition discrepancy -> not_provided with a reason must still block.
        direct = self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )
        ev_direct = AssessmentEvidence.objects.create(
            assessment=direct,
            criterion_id="CR-14",
            document_name="Missing lab certificate",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        res_missing = analyst.patch(
            f"/api/v1/assessment-evidence/{ev_direct.pk}/",
            {
                "evidence_condition": EvidenceCondition.NOT_PROVIDED,
                "change_reason": "Superseded file withdrawn and not provided.",
            },
            format="json",
        )
        self.assertEqual(
            res_missing.status_code, status.HTTP_200_OK, res_missing.content
        )
        blocked_direct = reviewer.post(
            f"{ASSESSMENTS}{direct.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Attempt ready after moving to not_provided.",
            },
            format="json",
        )
        self.assertEqual(blocked_direct.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", blocked_direct.json()["field_errors"])

        # Resolving discrepancy cleanly then subsequently changing to not_provided also blocks.
        reopened = self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )
        ev_reopened = AssessmentEvidence.objects.create(
            assessment=reopened,
            criterion_id="CR-14",
            document_name="Withdrawn lab certificate",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        self.assertEqual(
            analyst.patch(
                f"/api/v1/assessment-evidence/{ev_reopened.pk}/",
                {
                    "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                    "change_reason": "Temporarily clarified.",
                },
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            analyst.patch(
                f"/api/v1/assessment-evidence/{ev_reopened.pk}/",
                {
                    "evidence_condition": EvidenceCondition.NOT_PROVIDED,
                    "change_reason": "Supplier later withdrew certificate.",
                },
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        blocked_later = reviewer.post(
            f"{ASSESSMENTS}{reopened.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Attempt ready while current condition is not_provided.",
            },
            format="json",
        )
        self.assertEqual(blocked_later.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", blocked_later.json()["field_errors"])

    def test_open_cr14_defect_blocks_ready_for_matching_even_when_cr14_is_no_or_unknown(
        self,
    ):
        analyst = self.client_as(self.analyst)
        reviewer = self.client_as(self.reviewer)

        for cr14_answer in ("No", "Unknown"):
            for condition in (
                EvidenceCondition.DISCREPANCY,
                EvidenceCondition.EXPIRED,
                EvidenceCondition.NOT_PROVIDED,
            ):
                with self.subTest(cr14_answer=cr14_answer, condition=condition):
                    answers = self.complete_answers()
                    answers["CR-14"] = {"response": cr14_answer}
                    assessment = self.make_assessment(
                        WorkflowState.UNDER_REVIEW,
                        answers=answers,
                        submitted_by=self.analyst,
                    )
                    AssessmentEvidence.objects.create(
                        assessment=assessment,
                        criterion_id="CR-14",
                        document_name="CR-14 evidence",
                        evidence_condition=condition,
                    )
                    blocked = reviewer.post(
                        f"{ASSESSMENTS}{assessment.pk}/complete-review/",
                        {
                            "readiness_outcome": "ready_for_matching",
                            "reviewer_notes": "Attempt ready despite open CR-14 defect.",
                        },
                        format="json",
                    )
                    self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("CR-14", blocked.json()["field_errors"])

            # Also block when linked registry EvidenceItem status is discrepancy/expired via verify/.
            for review_status in (
                EvidenceCondition.DISCREPANCY,
                EvidenceCondition.EXPIRED,
            ):
                with self.subTest(cr14_answer=cr14_answer, verify_status=review_status):
                    registry_item = EvidenceItem.objects.create(
                        product=self.product,
                        document_type="LAB_REPORT",
                        evidence_reference=f"CR14-{cr14_answer}-{review_status}",
                        document_name="Linked CR-14 report",
                    )
                    self.assertEqual(
                        analyst.post(
                            f"/api/v1/evidence/{registry_item.pk}/verify/",
                            {
                                "condition": review_status,
                                "reason": f"Recorded {review_status} via verify.",
                            },
                            format="json",
                        ).status_code,
                        status.HTTP_200_OK,
                    )
                    answers = self.complete_answers()
                    answers["CR-14"] = {"response": cr14_answer}
                    assessment = self.make_assessment(
                        WorkflowState.UNDER_REVIEW,
                        answers=answers,
                        submitted_by=self.analyst,
                    )
                    AssessmentEvidence.objects.create(
                        assessment=assessment,
                        criterion_id="CR-14",
                        evidence_item=registry_item,
                        subject_type="product",
                        subject_id=self.product.pk,
                        document_name="Linked CR-14 report",
                    )
                    blocked = reviewer.post(
                        f"{ASSESSMENTS}{assessment.pk}/complete-review/",
                        {
                            "readiness_outcome": "ready_for_matching",
                            "reviewer_notes": "Attempt ready despite verify() status defect.",
                        },
                        format="json",
                    )
                    self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("CR-14", blocked.json()["field_errors"])

    def test_cr14_discrepancy_resolved_via_registry_verify_clears_ready_for_matching(
        self,
    ):
        analyst = self.client_as(self.analyst)
        reviewer = self.client_as(self.reviewer)
        registry_item = EvidenceItem.objects.create(
            product=self.product,
            document_type="LAB_REPORT",
            evidence_reference="CR14-VERIFY-FLOW-001",
            document_name="Verified CR-14 lab report",
        )
        answers = self.complete_answers()
        answers["CR-14"] = {
            "response": "Yes",
            "notes": "CR-14 discrepancy recorded via verify endpoint",
        }
        assessment = self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )
        AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-14",
            evidence_item=registry_item,
            subject_type="product",
            subject_id=self.product.pk,
            document_name="Verified CR-14 lab report",
        )

        # Setting discrepancy through verify/ blocks Ready for Matching.
        self.assertEqual(
            analyst.post(
                f"/api/v1/evidence/{registry_item.pk}/verify/",
                {
                    "condition": EvidenceCondition.DISCREPANCY,
                    "reason": "Lab batch number mismatch found.",
                },
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        blocked = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Attempt ready before verify resolution.",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("CR-14", blocked.json()["field_errors"])

        # Resolving the discrepancy through verify/ with a reason unlocks Ready for Matching.
        resolved = analyst.post(
            f"/api/v1/evidence/{registry_item.pk}/verify/",
            {
                "condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                "reason": "Confirmed batch identifier with issuing lab.",
            },
            format="json",
        )
        self.assertEqual(resolved.status_code, status.HTTP_200_OK, resolved.content)
        allowed = reviewer.post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Discrepancy resolved via verify() audit event.",
            },
            format="json",
        )
        self.assertEqual(allowed.status_code, status.HTTP_200_OK, allowed.content)


class Cr14EvidenceGateTests(ReadinessWorkflowTestBase):
    """PR #202 review: the CR-14 gate follows the evidence, not only the record the answer names."""

    def review_case(self, response="No"):
        answers = self.complete_answers()
        answers["CR-14"] = {"response": response}
        return self.make_assessment(
            WorkflowState.UNDER_REVIEW, answers=answers, submitted_by=self.analyst
        )

    def link(self, assessment, criterion_id="CR-14", **item_fields):
        """Link a new registry record the way the UI does (no evidence_condition)."""
        item = EvidenceItem.objects.create(
            product=self.product,
            document_type="LAB_REPORT",
            document_name="Synthetic lab report",
            **item_fields,
        )
        response = self.client_as(self.analyst).post(
            "/api/v1/assessment-evidence/",
            {
                "assessment": str(assessment.pk),
                "criterion_id": criterion_id,
                "evidence_item": str(item.pk),
                "document_name": item.document_name,
            },
            format="json",
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        return item

    def name_in_answer(self, assessment, evidence_id, key="evidence_id"):
        assessment.answers["CR-14"] = {
            "response": assessment.answers["CR-14"]["response"],
            key: str(evidence_id),
        }
        assessment.save(update_fields=["answers"])

    def verify(self, item, condition):
        response = self.client_as(self.analyst).post(
            f"/api/v1/evidence/{item.pk}/verify/",
            {"condition": condition, "reason": f"Synthetic reason for {condition}."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def assert_ready(self, assessment, allowed):
        response = self.client_as(self.reviewer).post(
            f"{ASSESSMENTS}{assessment.pk}/complete-review/",
            {"readiness_outcome": "ready_for_matching", "reviewer_notes": "Synthetic."},
            format="json",
        )
        if allowed:
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
            return
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST, response.content
        )
        self.assertIn("CR-14", response.json()["field_errors"])
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.UNDER_REVIEW)

    def test_naming_another_record_does_not_hide_an_open_discrepancy(self):
        assessment = self.review_case()
        disputed = self.link(assessment)
        self.verify(disputed, "discrepancy")
        clean = self.link(assessment)
        self.name_in_answer(assessment, clean.pk)
        self.assert_ready(assessment, allowed=False)
        self.verify(disputed, "official_source_checked")
        self.assert_ready(assessment, allowed=True)

    def test_reference_that_matches_no_linked_record_does_not_hide_a_defect(self):
        for reference in ("none", uuid.uuid4()):
            for condition in ("discrepancy", "expired", "not_provided"):
                with self.subTest(reference=str(reference)[:4], condition=condition):
                    assessment = self.review_case()
                    self.verify(self.link(assessment), condition)
                    self.name_in_answer(assessment, reference)
                    self.assert_ready(assessment, allowed=False)

    def test_renewed_document_named_in_the_answer_replaces_the_expired_one(self):
        assessment = self.review_case()
        past = timezone.localdate() - timedelta(days=1)
        self.link(assessment, expiry_date=past)
        renewed = self.link(
            assessment, expiry_date=timezone.localdate() + timedelta(days=90)
        )
        self.assert_ready(assessment, allowed=False)
        self.name_in_answer(assessment, renewed.pk)
        self.assert_ready(assessment, allowed=True)

    def test_expired_condition_resolved_with_a_reason_clears_a_yes_answer(self):
        assessment = self.review_case("Yes")
        item = self.link(assessment)
        self.verify(item, "expired")
        self.assert_ready(assessment, allowed=False)
        self.verify(item, "official_source_checked")
        self.assert_ready(assessment, allowed=True)

    def test_resolution_after_an_intermediate_defect_clears_a_yes_answer(self):
        for intermediate in ("not_provided", "expired"):
            with self.subTest(intermediate=intermediate):
                assessment = self.review_case("Yes")
                item = self.link(assessment)
                self.verify(item, "discrepancy")
                self.verify(item, intermediate)
                self.assert_ready(assessment, allowed=False)
                self.verify(item, "official_source_checked")
                self.assert_ready(assessment, allowed=True)

    def test_yes_is_not_cleared_by_a_check_that_resolved_nothing(self):
        for first in (None, "not_provided"):
            with self.subTest(first=first):
                assessment = self.review_case("Yes")
                item = self.link(assessment)
                if first:
                    self.verify(item, first)
                self.verify(item, "official_source_checked")
                self.assert_ready(assessment, allowed=False)

    def test_not_applicable_recorded_through_verify_clears_a_past_expiry_date(self):
        assessment = self.review_case()
        item = self.link(
            assessment, expiry_date=timezone.localdate() - timedelta(days=1)
        )
        self.assert_ready(assessment, allowed=False)
        self.verify(item, "not_applicable")
        self.assert_ready(assessment, allowed=True)

    def test_warning_says_when_the_record_blocks_ready_for_matching(self):
        assessment = self.review_case()
        self.verify(self.link(assessment), "discrepancy")
        detail = self.client_as(self.reviewer).get(f"{ASSESSMENTS}{assessment.pk}/")
        (warning,) = detail.json()["evidence_warnings"]
        self.assertIn("blocks Ready for Matching", warning["message"])

    def references_to(self, assessment, item):
        """Both ways an answer can name a linked record."""
        link = assessment.evidence_items.get(evidence_item=item)
        return {"assessment_evidence_id": link.pk, "evidence_id": item.pk}

    def test_record_of_another_criterion_does_not_hide_a_cr14_defect(self):
        for key in ("assessment_evidence_id", "evidence_id"):
            for defect in ("past_expiry_date", "expired", "not_provided"):
                with self.subTest(key=key, defect=defect):
                    assessment = self.review_case()
                    if defect == "past_expiry_date":
                        past = timezone.localdate() - timedelta(days=1)
                        self.link(assessment, expiry_date=past)
                    else:
                        self.verify(self.link(assessment), defect)
                    valid = self.link(assessment, criterion_id="CR-06")
                    self.verify(valid, "official_source_checked")
                    self.name_in_answer(
                        assessment, self.references_to(assessment, valid)[key], key
                    )
                    self.assert_ready(assessment, allowed=False)

    def test_record_of_another_criterion_does_not_replace_absent_cr14_evidence(self):
        """With no CR-14 record at all, a problem resolved on CR-06 does not clear a "Yes"."""
        for key in ("assessment_evidence_id", "evidence_id"):
            with self.subTest(key=key):
                assessment = self.review_case("Yes")
                other = self.link(assessment, criterion_id="CR-06")
                self.verify(other, "expired")
                self.verify(other, "official_source_checked")
                self.name_in_answer(
                    assessment, self.references_to(assessment, other)[key], key
                )
                self.assert_ready(assessment, allowed=False)

    def test_reference_outside_cr14_is_refused_for_every_answer(self):
        """Also with sound CR-14 evidence: the answer itself is wrong and must be corrected."""
        foreign = self.review_case()
        foreign_link = self.references_to(foreign, self.link(foreign))
        for response in ("No", "Unknown"):
            for case in ("other_criterion", "other_assessment", "not_an_id"):
                with self.subTest(response=response, case=case):
                    assessment = self.review_case(response)
                    sound = self.link(assessment)
                    reference = "not-an-id"
                    if case == "other_criterion":
                        item = self.link(assessment, criterion_id="CR-06")
                        reference = self.references_to(assessment, item)[
                            "assessment_evidence_id"
                        ]
                    elif case == "other_assessment":
                        reference = foreign_link["assessment_evidence_id"]
                    self.name_in_answer(assessment, reference, "assessment_evidence_id")
                    self.assert_ready(assessment, allowed=False)

                    own = self.references_to(assessment, sound)
                    self.name_in_answer(
                        assessment,
                        own["assessment_evidence_id"],
                        "assessment_evidence_id",
                    )
                    self.assert_ready(assessment, allowed=True)

    def test_same_document_linked_to_two_criteria_counts_for_cr14(self):
        """evidence_id names the document; its CR-14 link is the one that is used."""
        assessment = self.review_case()
        item = self.link(assessment)
        AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-06",
            evidence_item=item,
            subject_type="product",
            subject_id=self.product.pk,
            document_name=item.document_name,
        )
        self.name_in_answer(assessment, item.pk.hex)
        self.assert_ready(assessment, allowed=True)


class LabReport90DayReadinessTests(Cr14EvidenceGateTests):
    """NEW-40 / APR-45 / APR-48 (BNCS 31 Dec §2): 90-day lab report test_date limit at readiness."""

    def test_lab_report_day_90_passes_and_day_91_warns_and_blocks_ready_for_matching(
        self,
    ):
        today = timezone.localdate()

        # Day 90 is current: no warning and Ready for Matching succeeds.
        current_assessment = self.review_case()
        current_item = self.link(
            current_assessment,
            test_date=today - timedelta(days=90),
            expiry_date=today + timedelta(days=180),
            evidence_reference="LAB-90D",
        )
        self.verify(current_item, "third_party_report_source_checked")
        detail_ok = self.client_as(self.reviewer).get(
            f"{ASSESSMENTS}{current_assessment.pk}/"
        )
        self.assertEqual(detail_ok.json()["evidence_warnings"], [])
        self.assert_ready(current_assessment, allowed=True)

        # Day 91 is expired against the readiness-check date even with a future expiry_date
        # or verified review_status, and can only be replaced by a fresh report or not_applicable.
        stale_assessment = self.review_case()
        stale_item = self.link(
            stale_assessment,
            test_date=today - timedelta(days=91),
            expiry_date=today + timedelta(days=180),
            evidence_reference="LAB-91D",
        )
        self.verify(stale_item, "third_party_report_source_checked")

        detail_stale = self.client_as(self.reviewer).get(
            f"{ASSESSMENTS}{stale_assessment.pk}/"
        )
        (warning,) = detail_stale.json()["evidence_warnings"]
        self.assertEqual(warning["flag"], "expired_evidence")
        self.assertIn("older than 90 days", warning["message"])
        self.assertIn("blocks Ready for Matching", warning["message"])
        self.assert_ready(stale_assessment, allowed=False)

        # Naming a renewed fresh lab report clears the CR-14 block.
        renewed = self.link(
            stale_assessment,
            test_date=today,
            evidence_reference="LAB-NEW",
        )
        self.name_in_answer(stale_assessment, renewed.pk)
        self.assert_ready(stale_assessment, allowed=True)

    def test_other_lab_report_names_expire_after_90_days_while_non_lab_docs_do_not(
        self,
    ):
        today = timezone.localdate()
        old_test_date = today - timedelta(days=91)

        for doc_type, expected_allowed in (
            ("Test Report", False),
            ("PRODUCT_TEST_REPORT", False),
            ("Laboratory Analysis", False),
            ("ISO_9001", True),
        ):
            with self.subTest(document_type=doc_type):
                assessment = self.review_case()
                item = EvidenceItem.objects.create(
                    product=self.product,
                    document_type=doc_type,
                    evidence_reference=f"DOC-{doc_type[:12]}",
                    document_name=f"Synthetic {doc_type}",
                    test_date=old_test_date,
                )
                link_resp = self.client_as(self.analyst).post(
                    "/api/v1/assessment-evidence/",
                    {
                        "assessment": str(assessment.pk),
                        "criterion_id": "CR-14",
                        "evidence_item": str(item.pk),
                        "document_name": item.document_name,
                    },
                    format="json",
                )
                self.assertEqual(
                    link_resp.status_code, status.HTTP_201_CREATED, link_resp.content
                )
                self.verify(item, "official_source_checked")
                self.assert_ready(assessment, allowed=expected_allowed)

    def test_not_applicable_clears_91_day_lab_report_on_readiness(self):
        today = timezone.localdate()
        assessment = self.review_case()
        stale_item = self.link(
            assessment,
            test_date=today - timedelta(days=91),
            evidence_reference="LAB-91D-NA",
        )
        self.assert_ready(assessment, allowed=False)
        self.verify(stale_item, "not_applicable")
        self.assert_ready(assessment, allowed=True)

    def test_future_test_date_warns_and_blocks_cr14_ready_for_matching(self):
        today = timezone.localdate()
        future_date = today + timedelta(days=1)
        assessment = self.review_case()
        future_item = self.link(
            assessment,
            test_date=future_date,
            evidence_reference="LAB-FUTURE",
        )
        self.verify(future_item, "third_party_report_source_checked")

        detail = self.client_as(self.reviewer).get(f"{ASSESSMENTS}{assessment.pk}/")
        (warning,) = detail.json()["evidence_warnings"]
        self.assertEqual(warning["flag"], "evidence_discrepancy")
        self.assertIn("future test date", warning["message"])
        self.assertIn("blocks Ready for Matching", warning["message"])
        self.assert_ready(assessment, allowed=False)

    def test_optional_91_day_lab_report_warns_without_blocking(self):
        today = timezone.localdate()
        assessment = self.review_case()
        self.link(
            assessment,
            criterion_id="CR-05",
            test_date=today - timedelta(days=91),
            evidence_reference="LAB-OPT-91D",
        )
        detail = self.client_as(self.reviewer).get(f"{ASSESSMENTS}{assessment.pk}/")
        (warning,) = detail.json()["evidence_warnings"]
        self.assertEqual(warning["flag"], "expired_evidence")
        self.assertFalse(warning["mandatory"])
        self.assertEqual(warning["mandatory_status"], "optional")
        self.assertIn(
            "older than 90 days; flagged without blocking", warning["message"]
        )
        self.assert_ready(assessment, allowed=True)
