from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.readiness.models import (
    AssessmentEvidence,
    ReadinessAssessment,
    ReadinessOutcome,
)
from apps.readiness.services import evidence_warnings_for_assessment
from apps.registry.models import EvidenceSubjectType
from config.exceptions import ensure_version_current


class ReadinessEvidenceWarningSerializer(serializers.Serializer):
    """
    Expired/discrepant warning for linked readiness evidence (APR-47).

    A warning never blocks by itself; ``message`` says when the CR-14 gate blocks on the record.
    """

    assessment_evidence_id = serializers.UUIDField(read_only=True)
    criterion_id = serializers.CharField(read_only=True)
    document_name = serializers.CharField(read_only=True)
    flag = serializers.CharField(read_only=True)
    mandatory = serializers.BooleanField(
        allow_null=True,
        read_only=True,
        help_text=(
            "False when explicitly optional under Baseline v2.2 (CR-01, CR-05); "
            "null when mandatory applicability remains undetermined pending APR-14."
        ),
    )
    mandatory_status = serializers.ChoiceField(
        choices=(
            ("optional", "Explicitly optional"),
            (
                "undetermined_pending_apr14",
                "Mandatory applicability undetermined pending APR-14",
            ),
        ),
        read_only=True,
        help_text=(
            "Distinguishes explicitly optional evidence from unmapped evidence awaiting APR-14."
        ),
    )
    message = serializers.CharField(read_only=True)


class AssessmentEvidenceSerializer(serializers.ModelSerializer):
    condition_display = serializers.CharField(
        source="get_evidence_condition_display", read_only=True
    )
    subject_type = serializers.ChoiceField(
        choices=EvidenceSubjectType.choices,
        read_only=True,
        allow_blank=True,
        help_text="Copied from the linked evidence record. Blank when none is linked.",
    )
    # NEW-25 / v2.2 §7.1: "Changing an evidence condition creates a new audit event with actor,
    # timestamp and reason." Not stored on the record; it goes into the audit event.
    change_reason = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        help_text="Required when evidence_condition changes on update; recorded in the audit event.",
    )

    class Meta:
        model = AssessmentEvidence
        fields = (
            "id",
            "assessment",
            "criterion_id",
            "evidence_item",
            "subject_type",
            "subject_id",
            "document_name",
            "evidence_condition",
            "condition_display",
            "issuer_source",
            "reference_number",
            "issue_date",
            "expiry_date",
            "notes",
            "change_reason",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "subject_type",
            "subject_id",
            "created_at",
            "updated_at",
        )

    def _link_evidence(self, attrs):
        """
        Copy the subject from the linked registry record (APR-18, NEW-36). The record must be
        about the assessment's supplier or one of its linked products.
        """
        if not {"evidence_item", "assessment"} & attrs.keys():
            return
        evidence = attrs.get(
            "evidence_item", getattr(self.instance, "evidence_item", None)
        )
        if evidence is None:
            attrs["subject_type"], attrs["subject_id"] = "", None
            return
        assessment = attrs.get("assessment") or self.instance.assessment
        if not assessment.covers_subject(evidence.subject_type, evidence.subject_id):
            raise serializers.ValidationError(
                {
                    "evidence_item": [
                        (
                            "This evidence is not about the assessment's supplier or one of its "
                            "linked products."
                        )
                    ]
                }
            )
        attrs["subject_type"] = evidence.subject_type
        attrs["subject_id"] = evidence.subject_id

    def validate(self, attrs):
        self._link_evidence(attrs)
        condition_changes = (
            self.instance is not None
            and "evidence_condition" in attrs
            and attrs["evidence_condition"] != self.instance.evidence_condition
        )
        if condition_changes and not attrs.get("change_reason"):
            raise serializers.ValidationError(
                {
                    "change_reason": [
                        "A reason is required when the evidence condition changes."
                    ]
                }
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop("change_reason", None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data.pop("change_reason", None)
        return super().update(instance, validated_data)


class ReadinessAssessmentSerializer(serializers.ModelSerializer):
    """
    Serializer for ReadinessAssessment with optimistic concurrency and nested relations.

    'status' and 'outcome' are read-only output aliases of 'workflow_state' and
    'readiness_outcome' for the frontend. All six workflow/review fields are read-only:
    state changes happen only through the action endpoints (submit, start-review,
    request-information, complete-review), never through PATCH/PUT.
    """

    supplier_name = serializers.CharField(source="supplier.legal_name", read_only=True)
    status = serializers.CharField(source="workflow_state", read_only=True)
    outcome = serializers.CharField(source="readiness_outcome", read_only=True)
    state_display = serializers.CharField(
        source="get_workflow_state_display", read_only=True
    )
    outcome_display = serializers.CharField(
        source="get_readiness_outcome_display", read_only=True
    )
    completeness = serializers.SerializerMethodField()
    evidence_items = AssessmentEvidenceSerializer(many=True, read_only=True)
    evidence_warnings = serializers.SerializerMethodField(
        help_text=(
            "Flags for expired or discrepant linked evidence (APR-47). A flag does not block by "
            "itself; the message says when the CR-14 gate blocks Ready for Matching on it."
        )
    )
    linked_product_details = serializers.SerializerMethodField()

    class Meta:
        model = ReadinessAssessment
        fields = (
            "id",
            "supplier",
            "supplier_name",
            "linked_products",
            "linked_product_details",
            "questionnaire_version",
            "workflow_state",
            "status",
            "state_display",
            "readiness_outcome",
            "outcome",
            "outcome_display",
            "assigned_analyst",
            "submitted_by",
            "reviewer",
            "answers",
            "submission_notes",
            "reviewer_notes",
            "information_request_notes",
            "version",
            "completeness",
            "evidence_items",
            "evidence_warnings",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "workflow_state",
            "status",
            "state_display",
            "readiness_outcome",
            "outcome",
            "outcome_display",
            "submitted_by",
            "reviewer",
            "created_by",
            "created_at",
            "updated_at",
            "evidence_items",
            "evidence_warnings",
        )

    def get_completeness(self, obj) -> int:
        return obj.calculate_completion_percentage()

    @extend_schema_field(ReadinessEvidenceWarningSerializer(many=True))
    def get_evidence_warnings(self, obj) -> list[dict]:
        return evidence_warnings_for_assessment(obj)

    def get_linked_product_details(self, obj) -> list[dict]:
        return [
            {
                "id": str(p.id),
                "product_name": p.product_name,
                "category": p.product_category,
            }
            for p in obj.linked_products.all()
        ]

    def validate(self, attrs):
        # Concurrency check
        # NEW-26: compare the validated integer ("1.0" is already 1; "abc" was rejected with 400),
        # never int() of the raw request value, which raised 500.
        ensure_version_current(
            self.instance,
            attrs.get("version"),
            "Assessment has been modified by another transaction. Please reload.",
        )

        return attrs

    @staticmethod
    def changed_fields(instance, validated_data):
        """
        Names of fields in ``validated_data`` whose value differs from ``instance``.

        ``version`` is the client's concurrency token, not data, so it never counts.
        Read-only fields (status, outcome, workflow_state, readiness_outcome,
        submitted_by, reviewer) are never in ``validated_data`` at all.
        """
        changed = []
        for name, value in validated_data.items():
            if name == "version":
                continue
            field = instance._meta.get_field(name)
            if field.many_to_many:
                current = set(getattr(instance, name).values_list("pk", flat=True))
                if current != {getattr(item, "pk", item) for item in value}:
                    changed.append(name)
            elif getattr(instance, name) != value:
                changed.append(name)
        return changed

    def update(self, instance, validated_data):
        # W4-06 (#112) contract: a PATCH that changes nothing (for example one carrying only
        # read-only workflow fields, which DRF ignores) is a no-op: 200, version unchanged,
        # nothing saved. Only a real change bumps the optimistic-concurrency version.
        if not self.changed_fields(instance, validated_data):
            return instance
        validated_data["version"] = instance.version + 1
        return super().update(instance, validated_data)


class AssessmentSubmitSerializer(serializers.Serializer):
    submission_notes = serializers.CharField(
        required=False, allow_blank=True, default=""
    )


class AssessmentRequestInfoSerializer(serializers.Serializer):
    request_notes = serializers.CharField(required=True, allow_blank=False)


class AssessmentCompleteReviewSerializer(serializers.Serializer):
    readiness_outcome = serializers.ChoiceField(
        choices=ReadinessOutcome.choices, required=True
    )
    reviewer_notes = serializers.CharField(required=True, allow_blank=False)
