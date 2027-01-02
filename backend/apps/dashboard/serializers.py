"""
M9 Dashboard summary response serializers (IF-07, Baseline v2.2 SCR-01).

These serializers describe the output only; the dashboard is read-only. Every
per-status count object is built from the model's own choices, so the schema
always lists every status (with 0 when there are no records).

Excluded by design (Adrika's SCR-01 scope, 29 Nov 2026): no numeric readiness
score or average, no match percentages, no match counts and no opportunity
counts. Baseline v2.2 §1 and §9.4 forbid numeric readiness scores and
confidence percentages; opportunities are pending D-24.
"""

from rest_framework import serializers

from apps.demand.models import RequirementStatus
from apps.readiness.models import ReadinessOutcome, WorkflowState
from apps.registry.models import SupplierStatus


def _choice_count_serializer(name, choices, doc):
    """Build a serializer with one non-negative integer field per choice value."""
    fields = {
        value: serializers.IntegerField(min_value=0, help_text=f"Count of '{label}'.")
        for value, label in choices
    }
    fields["__doc__"] = doc
    return type(name, (serializers.Serializer,), fields)


SuppliersByStatusSerializer = _choice_count_serializer(
    "SuppliersByStatus",
    SupplierStatus.choices,
    "Supplier records per record_status, including archived.",
)
AssessmentsByStateSerializer = _choice_count_serializer(
    "AssessmentsByState",
    WorkflowState.choices,
    "Readiness assessments per workflow_state, excluding archived suppliers.",
)
ReadinessOutcomesSerializer = _choice_count_serializer(
    "ReadinessOutcomeCounts",
    ReadinessOutcome.choices,
    "Products per current readiness outcome: each product counts once, by its latest Review "
    "Complete assessment. Products of archived suppliers and archived products are excluded. "
    "Categorical counts only; no percentage or score.",
)
ReadinessOutcomesHistorySerializer = _choice_count_serializer(
    "ReadinessOutcomeHistoryCounts",
    ReadinessOutcome.choices,
    "History, not current status: earlier Review Complete assessments per outcome, counted once "
    "per product and review. Each product's latest review is left out (it is in "
    "readiness_outcomes), and so are archived products and products of archived suppliers. Show it in a separate, "
    "labelled section and never add it to readiness_outcomes.",
)
RequirementsByStatusSerializer = _choice_count_serializer(
    "RequirementsByStatus",
    RequirementStatus.choices,
    "Buyer requirements per requirement_status.",
)


class WorkQueueItemSerializer(serializers.Serializer):
    """One SCR-01 work-queue row: Record ID | Type | State | Owner | Age | Action."""

    record_id = serializers.UUIDField()
    type = serializers.ChoiceField(
        choices=["readiness_assessment", "buyer_requirement"]
    )
    title = serializers.CharField()
    state = serializers.CharField(
        help_text="Machine state code (workflow_state or requirement_status)."
    )
    state_display = serializers.CharField()
    owner = serializers.CharField(
        allow_null=True, help_text="Owner email, or null when unassigned."
    )
    age_days = serializers.IntegerField(
        min_value=0, help_text="Whole days since the record was last updated (UTC)."
    )
    updated_at = serializers.DateTimeField()
    action = serializers.ChoiceField(
        choices=[
            "start_review",
            "complete_review",
            "submit_assessment",
            "mark_ready",
            "ready_for_matching",
        ],
        help_text=(
            "Suggested next step. 'ready_for_matching' means the requirement is waiting for a match run; "
            "no matching endpoint exists yet (M6)."
        ),
    )
    route = serializers.ChoiceField(
        choices=["/readiness", "/requirements"],
        help_text="Frontend route for the record.",
    )


class DashboardSummarySerializer(serializers.Serializer):
    """GET /api/v1/dashboard/summary/ response."""

    generated_at = serializers.DateTimeField(
        help_text="UTC time the counts were computed."
    )
    total_suppliers = serializers.IntegerField(
        min_value=0, help_text="Suppliers whose record_status is not archived."
    )
    suppliers_by_status = SuppliersByStatusSerializer()
    total_products = serializers.IntegerField(
        min_value=0, help_text="Products whose parent supplier is not archived."
    )
    assessments_needing_review = serializers.IntegerField(
        min_value=0,
        help_text="Assessments in submitted or under_review whose supplier is not archived.",
    )
    assessments_by_state = AssessmentsByStateSerializer()
    readiness_outcomes = ReadinessOutcomesSerializer()
    readiness_outcomes_history = ReadinessOutcomesHistorySerializer()
    open_requirements = serializers.IntegerField(
        min_value=0, help_text="Buyer requirements in draft or ready_for_matching."
    )
    requirements_by_status = RequirementsByStatusSerializer()
    work_queue = WorkQueueItemSerializer(
        many=True,
        help_text="Up to 20 open items (assessments of non-archived suppliers and open requirements), most recently updated first.",
    )
