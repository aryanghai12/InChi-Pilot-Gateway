from rest_framework import serializers
from config.exceptions import ensure_version_current
from apps.readiness.models import (
    ReadinessAssessment,
    AssessmentEvidence,
    ReadinessOutcome,
)


class AssessmentEvidenceSerializer(serializers.ModelSerializer):
    condition_display = serializers.CharField(source="get_evidence_condition_display", read_only=True)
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
        fields = [
            "id",
            "assessment",
            "criterion_id",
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
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        condition_changes = (
            self.instance is not None
            and "evidence_condition" in attrs
            and attrs["evidence_condition"] != self.instance.evidence_condition
        )
        if condition_changes and not attrs.get("change_reason"):
            raise serializers.ValidationError(
                {"change_reason": ["A reason is required when the evidence condition changes."]}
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
    state_display = serializers.CharField(source="get_workflow_state_display", read_only=True)
    outcome_display = serializers.CharField(source="get_readiness_outcome_display", read_only=True)
    completeness = serializers.SerializerMethodField()
    evidence_items = AssessmentEvidenceSerializer(many=True, read_only=True)
    linked_product_details = serializers.SerializerMethodField()

    class Meta:
        model = ReadinessAssessment
        fields = [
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
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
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
        ]

    def get_completeness(self, obj) -> int:
        return obj.calculate_completion_percentage()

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
            self.instance, attrs.get("version"), "Assessment has been modified by another transaction. Please reload."
        )

        return attrs

    def update(self, instance, validated_data):
        # Increment version for optimistic concurrency
        validated_data["version"] = instance.version + 1
        return super().update(instance, validated_data)


class AssessmentSubmitSerializer(serializers.Serializer):
    submission_notes = serializers.CharField(required=False, allow_blank=True, default="")


class AssessmentRequestInfoSerializer(serializers.Serializer):
    request_notes = serializers.CharField(required=True, allow_blank=False)


class AssessmentCompleteReviewSerializer(serializers.Serializer):
    readiness_outcome = serializers.ChoiceField(choices=ReadinessOutcome.choices, required=True)
    reviewer_notes = serializers.CharField(required=True, allow_blank=False)
