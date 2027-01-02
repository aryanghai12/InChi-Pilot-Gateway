from django.db import transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import RolePermission
from apps.audit.mixins import AtomicMutationMixin
from apps.audit.services import build_field_diff, capture_field_state, record_event
from apps.readiness.models import (
    AssessmentEvidence,
    ReadinessAssessment,
    ReadinessOutcome,
    WorkflowState,
)
from apps.readiness.serializers import (
    AssessmentCompleteReviewSerializer,
    AssessmentEvidenceSerializer,
    AssessmentRequestInfoSerializer,
    AssessmentSubmitSerializer,
    ReadinessAssessmentSerializer,
)
from apps.readiness.services import (
    evidence_warnings_for_assessment,
    ready_for_matching_errors,
)
from config.exceptions import InvalidTransition

# The 18 China Readiness questions, verbatim from Baseline v2.2 §6 (pp. 11-13); NEW-23.
# "response" and "required" are the baseline's Response and Required columns; "evidence_rule"
# is its "Evidence and validation rule" column. "category" is the frontend's display grouping
# (frontend/src/lib/readiness/evaluation.ts), not a baseline field. "in_submission_gate"
# mirrors the §6.1 gate enforced by ReadinessAssessment.evaluate_submission_gate()
# (CR-01, CR-02, CR-04, CR-06 to CR-18). Note: §6 marks CR-05 Required while §6.1 permits
# submission with CR-05 blank (APR-07); APR-47 (30 Dec 2026) blocks READY_FOR_MATCHING on
# complete-review/ until CR-05 is answered (explicit "None" is valid).
SUBMISSION_GATE_CRITERIA = {
    "CR-01",
    "CR-02",
    "CR-04",
    *(f"CR-{i:02d}" for i in range(6, 19)),
}

_QUESTIONNAIRE_V22 = [
    (
        "CR-01",
        "Legal & Business Identity",
        "What is the supplier legal name and registered Indian address?",
        "Text",
        "text",
        "yes",
        "No evidence required at draft; identity document may be referenced.",
        None,
    ),
    (
        "CR-02",
        "Legal & Business Identity",
        "What is the supplier type and its relationship to the product?",
        "Enum + text",
        "enum_text",
        "yes",
        "If not manufacturer, record authorisation or supply relationship as self-declared or document received.",
        None,
    ),
    (
        "CR-03",
        "Legal & Business Identity",
        "What GSTIN applies?",
        "Text / N/A",
        "text_or_na",
        "conditional",
        "Required when legally applicable. Syntax check only; no legal conclusion.",
        None,
    ),
    (
        "CR-04",
        "Export Authorization",
        "What IEC applies to the proposed export?",
        "Text / Unknown",
        "text_or_unknown",
        "yes",
        "Unknown permitted in draft; blocks Ready for Matching when export is proposed.",
        None,
    ),
    (
        "CR-05",
        "Export Authorization",
        "Which countries or regions has the supplier exported to in the last three years?",
        "List / None",
        "list_or_none",
        "yes",
        "Self-declaration is sufficient for MVP; optional document reference.",
        None,
    ),
    (
        "CR-06",
        "Product & Specification",
        "What specific product, model, grade or variant is being assessed?",
        "Linked product",
        "linked_product",
        "yes",
        "Must link at least one Product record.",
        None,
    ),
    (
        "CR-07",
        "Product & Specification",
        "What product category and declared HS code apply?",
        "Enum + text",
        "enum_text",
        "yes",
        "Category required. HS code may be Unknown and is never treated as customs confirmation.",
        None,
    ),
    (
        "CR-08",
        "Product & Specification",
        "Are the technical specifications complete enough for buyer comparison?",
        "Yes / No / Partial",
        "choice",
        "yes",
        "No or Partial produces Information Required.",
        ["Yes", "No", "Partial"],
    ),
    (
        "CR-09",
        "Production & Commercial Terms",
        "What available capacity can be supplied and over what period?",
        "Number + unit + period",
        "number_unit_period",
        "yes",
        "All three values required; value must be greater than zero.",
        None,
    ),
    (
        "CR-10",
        "Production & Commercial Terms",
        "What are the MOQ and declared lead time?",
        "Number + unit + days",
        "number_unit_days",
        "yes",
        "MOQ and lead time must be positive and use approved units.",
        None,
    ),
    (
        "CR-11",
        "Production & Commercial Terms",
        "What indicative price, currency and price basis apply?",
        "Amount + text / Unknown",
        "amount_text_unknown",
        "conditional",
        "Required only when the buyer requirement includes price as mandatory.",
        None,
    ),
    (
        "CR-12",
        "Packaging & Logistics",
        "What packaging and shipping configuration is offered?",
        "Text",
        "text",
        "yes",
        "Must state pack size and shipping unit.",
        None,
    ),
    (
        "CR-13",
        "Quality & Regulatory Evidence",
        "Which quality certificates, test reports or product documents are available?",
        "Multi-select",
        "multi_select",
        "yes",
        "None is allowed but must be explicit; each referenced item receives an evidence condition.",
        None,
    ),
    (
        "CR-14",
        "Quality & Regulatory Evidence",
        "Are any required documents expired, inconsistent or limited in scope?",
        "Yes / No / Unknown",
        "choice",
        "yes",
        "Yes requires a note and condition Expired or Discrepancy.",
        ["Yes", "No", "Unknown"],
    ),
    (
        "CR-15",
        "China Market Preparedness",
        "What is known about China-specific product or market requirements?",
        "Text / Unknown",
        "text_or_unknown",
        "yes",
        "A declaration only; no automatic regulatory or customs conclusion.",
        None,
    ),
    (
        "CR-16",
        "China Market Preparedness",
        "Are English product information and Mandarin-ready fields available?",
        "Status pair",
        "status_pair",
        "yes",
        "Mandarin may be Not Available, Draft or Human Reviewed. Machine output alone is Draft.",
        ["Not Available", "Draft", "Human Reviewed"],
    ),
    (
        "CR-17",
        "Packaging & Logistics",
        "What logistics route, dispatch point and proposed Incoterm are available?",
        "Text / Unknown",
        "text_or_unknown",
        "yes",
        "Unknown is allowed but may block a requirement with mandatory delivery terms.",
        None,
    ),
    (
        "CR-18",
        "Contributor Declaration",
        "Has the contributor declared all known limitations and discrepancies?",
        "Checkbox + text",
        "declaration_checkbox",
        "yes",
        "Submission blocked until checked. Notes required when any limitation exists.",
        None,
    ),
]

CRITERIA_METADATA = [
    {
        "id": qid,
        "category": category,
        "question_text": question,
        "title": question,  # kept for older clients; same as question_text
        "response": response,
        "response_type": response_type,
        "options": options or [],
        "required": required,
        "mandatory": required == "yes",
        "in_submission_gate": qid in SUBMISSION_GATE_CRITERIA,
        "evidence_rule": evidence_rule,
        "description": evidence_rule,  # kept for older clients; same as evidence_rule
    }
    for qid, category, question, response, response_type, required, evidence_rule, options in _QUESTIONNAIRE_V22
]


class ReadinessAssessmentViewSet(AtomicMutationMixin, viewsets.ModelViewSet):
    """
    M4: China Readiness Assessment ViewSet.
    Manages assessment questionnaires, submission gate validation,
    information requests, and reviewer dispositions with strict RBAC.
    """

    queryset = (
        ReadinessAssessment.objects.all()
        .select_related(
            "supplier", "assigned_analyst", "submitted_by", "reviewer", "created_by"
        )
        .prefetch_related("linked_products", "evidence_items__evidence_item")
    )
    serializer_class = ReadinessAssessmentSerializer
    permission_classes = (RolePermission,)
    policy_resource = "assessment"

    filter_backends = (filters.SearchFilter,)
    search_fields = (
        "supplier__legal_name",
        "supplier__trade_name",
        "submission_notes",
        "reviewer_notes",
    )

    def initial(self, request, *args, **kwargs):
        # Map custom view actions to policy.py actions before check_permissions runs in super().initial()
        action_mapping = {
            "list_criteria": "list",
            "check_submission_gate": "retrieve",
            "complete_review": "review",
            # start-review is a Reviewer action, so the deny_self_review object rule applies
            # (approved as built, APR-02).
            "start_review": "review",
            "request_information": "request_info",
        }
        if getattr(self, "action", None) in action_mapping:
            self.action = action_mapping[self.action]
        super().initial(request, *args, **kwargs)

    def get_queryset(self):
        qs = super().get_queryset()
        supplier_id = self.request.query_params.get("supplier")
        state_param = (
            self.request.query_params.get("state")
            or self.request.query_params.get("workflow_state")
            or self.request.query_params.get("status")
        )
        outcome_param = self.request.query_params.get(
            "outcome"
        ) or self.request.query_params.get("readiness_outcome")

        if supplier_id:
            qs = qs.filter(supplier_id=supplier_id)
        if state_param:
            qs = qs.filter(
                workflow_state__iexact=state_param.strip().lower().replace(" ", "_")
            )
        if outcome_param:
            norm_outcome = (
                outcome_param.strip().lower().replace("-", "_").replace(" ", "_")
            )
            qs = qs.filter(readiness_outcome__iexact=norm_outcome)

        return qs

    # NEW-24 / v2.2 §8.1 "Lock assessment version": answers and links can change only while the
    # contributor owns the record. Submitted, Under Review, Review Complete and Archived are locked.
    EDITABLE_STATES = (WorkflowState.DRAFT, WorkflowState.INFORMATION_REQUIRED)

    @extend_schema(
        responses={
            200: ReadinessAssessmentSerializer,
            400: OpenApiResponse(
                description="invalid_transition: assessment is locked in its current state."
            ),
        }
    )
    def update(self, request, *args, **kwargs):
        """PUT/PATCH an assessment. Allowed only in Draft or Information Required (400 invalid_transition otherwise)."""
        with transaction.atomic():
            locked = self._lock(self.get_object())
            if locked.workflow_state not in self.EDITABLE_STATES:
                raise InvalidTransition(
                    f"Assessment is locked in state '{locked.get_workflow_state_display()}'. "
                    "It can be edited only in Draft or Information Required."
                )
            return super().update(request, *args, **kwargs)

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        assessment = serializer.save(created_by=user, assigned_analyst=user)
        supplier_name = (
            assessment.supplier.legal_name
            or assessment.supplier.trade_name
            or "Supplier"
        )
        record_event(
            actor=user,
            action="create",
            obj=assessment,
            reason=f"Readiness assessment initialized for supplier {supplier_name}.",
            correlation_id=correlation_id,
        )

    def perform_update(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        before = capture_field_state(serializer.instance, serializer.validated_data)
        assessment = serializer.save()
        changes = build_field_diff(before, assessment)
        if not changes:
            # W4-06 (#112): nothing was stored, so there is no material edit to audit.
            return
        record_event(
            actor=user,
            action="update",
            obj=assessment,
            reason=f"Readiness assessment updated (Version {assessment.version}).",
            changes=changes,
            correlation_id=correlation_id,
        )

    @action(detail=False, methods=["get"], url_path="criteria")
    def list_criteria(self, request):
        """Returns the full 18-question criteria baseline per Mentor Baseline v2.2 §6."""
        return Response({"questionnaire_version": "2.2", "criteria": CRITERIA_METADATA})

    @action(detail=True, methods=["get"], url_path="submission-gate")
    def check_submission_gate(self, request, pk=None):
        """Evaluates whether the assessment meets all Section 6.1 submission requirements."""
        assessment = self.get_object()
        can_submit, reasons = assessment.evaluate_submission_gate()
        return Response(
            {
                "can_submit": can_submit,
                "blocking_reasons": reasons,
                "evidence_warnings": evidence_warnings_for_assessment(assessment),
                "completeness": assessment.calculate_completion_percentage(),
                "workflow_state": assessment.workflow_state,
            }
        )

    # ------------------------------------------------------------------
    # Workflow transitions (Baseline v2.2 §8.1)
    # Each transition locks the row, re-checks the source state on the locked copy,
    # and writes the audit event inside the same transaction, so two concurrent
    # requests cannot both act and a failed audit write rolls the transition back.
    # ------------------------------------------------------------------

    @staticmethod
    def _lock(assessment):
        return ReadinessAssessment.objects.select_for_update().get(pk=assessment.pk)

    @staticmethod
    def _invalid_transition(request, message):
        return Response(
            {
                "code": "invalid_transition",
                "message": message,
                "field_errors": {},
                "correlation_id": getattr(request, "correlation_id", ""),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    @staticmethod
    def _record_transition(
        request, assessment, action_name, from_state, reason, extra_changes=None
    ):
        changes = {
            "workflow_state": {"before": from_state, "after": assessment.workflow_state}
        }
        changes.update(extra_changes or {})
        record_event(
            actor=request.user,
            action=action_name,
            obj=assessment,
            reason=reason,
            changes=changes,
            correlation_id=getattr(request, "correlation_id", ""),
            raise_on_error=True,
        )

    @action(detail=True, methods=["post"], url_path="submit")
    def submit(self, request, pk=None):
        """
        Transitions assessment from Draft or Information Required to Submitted.
        Enforces Section 6.1 Submission Gate.
        """
        with transaction.atomic():
            assessment = self._lock(self.get_object())
            from_state = assessment.workflow_state
            if from_state not in (
                WorkflowState.DRAFT,
                WorkflowState.INFORMATION_REQUIRED,
            ):
                return self._invalid_transition(
                    request,
                    f"Cannot submit assessment in state '{assessment.get_workflow_state_display()}'.",
                )

            can_submit, reasons = assessment.evaluate_submission_gate()
            if not can_submit:
                return Response(
                    {
                        "code": "submission_gate_failed",
                        "message": "Assessment failed Section 6.1 submission gate criteria.",
                        "blocking_reasons": reasons,
                        "field_errors": {"submission": reasons},
                        "correlation_id": getattr(request, "correlation_id", ""),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            submit_serializer = AssessmentSubmitSerializer(data=request.data)
            submit_serializer.is_valid(raise_exception=True)

            assessment.workflow_state = WorkflowState.SUBMITTED
            assessment.submitted_by = request.user
            if submit_serializer.validated_data.get("submission_notes"):
                assessment.submission_notes = submit_serializer.validated_data[
                    "submission_notes"
                ]
            assessment.version += 1
            assessment.save()

            self._record_transition(
                request,
                assessment,
                "submit",
                from_state,
                "Readiness assessment submitted for reviewer evaluation.",
            )

        return Response(ReadinessAssessmentSerializer(assessment).data)

    @extend_schema(
        summary="Start Assessment Review",
        description=(
            "Moves a Submitted assessment to Under Review and records the current user as reviewer. "
            "Reviewer only; a reviewer cannot start review of an assessment they submitted (deny_self_review)."
        ),
        request=None,
        responses={
            200: ReadinessAssessmentSerializer,
            400: OpenApiResponse(
                description="Assessment is not in the Submitted state (invalid_transition)."
            ),
            403: OpenApiResponse(
                description="Role not permitted, or self-review attempted."
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="start-review")
    def start_review(self, request, pk=None):
        """Reviewer accepts a submitted assessment for review (Submitted -> Under Review)."""
        with transaction.atomic():
            assessment = self._lock(self.get_object())
            # Re-check deny_self_review against the locked row.
            self.check_object_permissions(request, assessment)
            from_state = assessment.workflow_state
            if from_state != WorkflowState.SUBMITTED:
                return self._invalid_transition(
                    request,
                    f"Cannot start review in state '{assessment.get_workflow_state_display()}'. "
                    "Assessment must be in 'Submitted'.",
                )

            previous_reviewer = assessment.reviewer_id
            assessment.workflow_state = WorkflowState.UNDER_REVIEW
            assessment.reviewer = request.user
            assessment.version += 1
            assessment.save()

            self._record_transition(
                request,
                assessment,
                "start_review",
                from_state,
                "Reviewer started review of the submitted assessment.",
                extra_changes={
                    "reviewer": {
                        "before": None
                        if previous_reviewer is None
                        else str(previous_reviewer),
                        "after": str(request.user.pk),
                    }
                },
            )

        return Response(ReadinessAssessmentSerializer(assessment).data)

    @action(detail=True, methods=["post"], url_path="request-information")
    def request_information(self, request, pk=None):
        """
        Reviewer requests additional evidence or clarified questionnaire answers.
        Transitions state to Information Required.
        """
        with transaction.atomic():
            assessment = self._lock(self.get_object())
            from_state = assessment.workflow_state
            if from_state != WorkflowState.UNDER_REVIEW:
                return self._invalid_transition(
                    request,
                    f"Cannot request information in state '{assessment.get_workflow_state_display()}'. "
                    "Assessment must be in 'Under Review'.",
                )

            serializer = AssessmentRequestInfoSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            assessment.workflow_state = WorkflowState.INFORMATION_REQUIRED
            assessment.information_request_notes = serializer.validated_data[
                "request_notes"
            ]
            assessment.version += 1
            assessment.save()

            self._record_transition(
                request,
                assessment,
                "request_info",
                from_state,
                f"Reviewer requested information: {assessment.information_request_notes}",
            )

        return Response(ReadinessAssessmentSerializer(assessment).data)

    @extend_schema(
        summary="Complete Assessment Review",
        description=(
            "Reviewer records final readiness outcome (Section 8.1) with deny_self_review. "
            "Per APR-47 (30 Dec 2026) and APR-45 / APR-48 (31 Dec 2026, NEW-40), ready_for_matching "
            "is refused (400 validation_error) if CR-05 is unanswered ('None' is valid) or "
            "responsible CR-14 evidence is missing, expired (including a laboratory report whose "
            "test_date is older than 90 days on the check date or has a future test_date), or has an "
            "unresolved discrepancy (resolved via assessment-evidence update or evidence verify/ with "
            "a reason and audit event), or if the CR-14 answer names evidence not linked to CR-14 "
            "on this assessment; information_required and not_currently_eligible remain permitted."
        ),
        request=AssessmentCompleteReviewSerializer,
        responses={
            200: ReadinessAssessmentSerializer,
            400: OpenApiResponse(
                description=(
                    "validation_error: CR-05 unanswered or CR-14 unresolved before ready_for_matching; "
                    "invalid_transition: assessment is not Under Review."
                )
            ),
            403: OpenApiResponse(
                description="Role not permitted, or self-review attempted."
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="complete-review")
    def complete_review(self, request, pk=None):
        """
        Reviewer records final readiness outcome (Section 8.1) and APR-47 Ready controls.
        Enforces deny_self_review policy: reviewer cannot approve their own submitted assessment.
        """
        with transaction.atomic():
            assessment = self._lock(self.get_object())
            from_state = assessment.workflow_state
            if from_state != WorkflowState.UNDER_REVIEW:
                return self._invalid_transition(
                    request,
                    f"Cannot complete review in state '{assessment.get_workflow_state_display()}'. "
                    "Assessment must be in 'Under Review'.",
                )

            # Enforce Object-level authorization (deny_self_review) on the locked row
            self.check_object_permissions(request, assessment)

            serializer = AssessmentCompleteReviewSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            target_outcome = serializer.validated_data["readiness_outcome"]
            if target_outcome == ReadinessOutcome.READY_FOR_MATCHING:
                gate_errors = ready_for_matching_errors(assessment)
                if gate_errors:
                    raise ValidationError(gate_errors)

            previous_outcome = assessment.readiness_outcome
            assessment.workflow_state = WorkflowState.REVIEW_COMPLETE
            assessment.readiness_outcome = target_outcome
            assessment.reviewer_notes = serializer.validated_data["reviewer_notes"]
            assessment.reviewer = request.user
            assessment.version += 1
            assessment.save()

            self._record_transition(
                request,
                assessment,
                "review",
                from_state,
                f"Assessment review completed with outcome: {assessment.get_readiness_outcome_display()}.",
                extra_changes={
                    "readiness_outcome": {
                        "before": previous_outcome,
                        "after": assessment.readiness_outcome,
                    }
                },
            )

        return Response(ReadinessAssessmentSerializer(assessment).data)


class AssessmentEvidenceViewSet(AtomicMutationMixin, viewsets.ModelViewSet):
    """
    CRUD ViewSet for AssessmentEvidence items.
    """

    queryset = AssessmentEvidence.objects.all().order_by("criterion_id", "-created_at")
    serializer_class = AssessmentEvidenceSerializer
    permission_classes = (RolePermission,)
    policy_resource = "evidence"
    # NEW-25: evidence history is never deleted (v2.2 §4.2 "cannot silently alter ... evidence
    # history"), so DELETE is not an allowed method (405).
    http_method_names = ("get", "post", "put", "patch", "head", "options")

    def get_queryset(self):
        qs = super().get_queryset()
        assessment_id = self.request.query_params.get("assessment")
        criterion_id = self.request.query_params.get("criterion")
        if assessment_id:
            qs = qs.filter(assessment_id=assessment_id)
        if criterion_id:
            qs = qs.filter(criterion_id__iexact=criterion_id)
        return qs

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        evidence = serializer.save()
        record_event(
            actor=user,
            action="create",
            obj=evidence,
            reason=f"Evidence {evidence.document_name} attached to criterion {evidence.criterion_id}.",
            correlation_id=getattr(self.request, "correlation_id", ""),
        )

    def perform_update(self, serializer):
        """
        NEW-25 / v2.2 §7.1: every evidence change writes one audit event with a before/after
        diff. A changed evidence_condition needs change_reason (enforced by the serializer),
        recorded as the event reason. Runs inside the AtomicMutationMixin transaction.
        """
        user = self.request.user if self.request.user.is_authenticated else None
        reason = serializer.validated_data.get("change_reason", "")
        before = capture_field_state(serializer.instance, serializer.validated_data)
        evidence = serializer.save()
        changes = build_field_diff(before, evidence)
        if not changes:
            return
        record_event(
            actor=user,
            action="update",
            obj=evidence,
            reason=reason
            or f"Evidence {evidence.document_name} on criterion {evidence.criterion_id} updated.",
            changes=changes,
            correlation_id=getattr(self.request, "correlation_id", ""),
            raise_on_error=True,
        )
