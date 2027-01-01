"""
M9 Dashboard summary API (IF-07, Baseline v2.2 SCR-01).

Metric definitions (M9-AC2): D-08 is decided (SCR-01; readiness count APR-17, 23 Dec 2026).
Every figure is a live query on stored records; nothing is cached, estimated or hard-coded
(M9-AC3).

| Field                      | Source            | Filter / exclusion                                              |
|----------------------------|-------------------|-----------------------------------------------------------------|
| total_suppliers            | Supplier          | record_status != archived                                       |
| suppliers_by_status        | Supplier          | all records, grouped by record_status                           |
| total_products             | Product           | parent supplier record_status != archived                       |
| assessments_needing_review | ReadinessAssessment | workflow_state in (submitted, under_review); supplier not archived |
| assessments_by_state       | ReadinessAssessment | grouped by workflow_state; supplier not archived              |
| readiness_outcomes         | Product           | outcome of the product's latest review_complete assessment,     |
|                            |                   | grouped; never-reviewed products, archived suppliers and        |
|                            |                   | archived products excluded (APR-49)                             |
| readiness_outcomes_history | Product reviews   | outcome of every earlier review_complete assessment of a        |
|                            |                   | product, grouped; its latest one, archived suppliers and        |
|                            |                   | archived products excluded (APR-49)                             |
| open_requirements          | BuyerRequirement  | requirement_status in (draft, ready_for_matching)               |
| requirements_by_status     | BuyerRequirement  | all records, grouped by requirement_status                      |
| work_queue                 | both              | open assessments (submitted, under_review, information_required)|
|                            |                   | of non-archived suppliers, and open requirements (draft,        |
|                            |                   | ready_for_matching); newest                                     |
|                            |                   | update first; at most WORK_QUEUE_LIMIT rows                     |

Archived suppliers: every assessment figure and the work queue exclude assessments whose
supplier is archived, so they agree with total_suppliers and total_products. Only
suppliers_by_status reports archived suppliers (as its own "archived" count). Requirements
are not linked to suppliers and are unaffected.

readiness_outcomes counts products: each product once, by its latest completed review (APR-17,
BNCS, 23 Dec 2026; NEW-35). Earlier reviews are history: readiness_outcomes_history counts them
apart, once per product and review (review outcomes, not unique products), and they are never
added to current status. On 31 Dec 2026 BNCS approved this rule (APR-49): count only the latest
Review Complete assessment once per exact product, treat earlier results as separate audit
history, exclude archived suppliers and archived products, and do not backfill. Every other
assessment figure counts records: a supplier with two assessments adds two. Excluded by SCR-01 scope (Adrika, 29 Nov 2026): numeric readiness
averages, match percentages or counts, and opportunity counts (D-24).

Access (M9-AC4): every role allowed by policy "dashboard.view" may already list
suppliers, products, assessments and requirements, so the summary exposes no
record that the viewer could not list directly.
"""

from django.db.models import Count
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission
from apps.dashboard.queries import (
    earlier_completed_reviews,
    products_with_current_outcome,
)
from apps.dashboard.serializers import DashboardSummarySerializer
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.readiness.models import ReadinessAssessment, ReadinessOutcome, WorkflowState
from apps.registry.models import Product, ProductStatus, Supplier, SupplierStatus

WORK_QUEUE_LIMIT = 20  # D-08 / APR-17: 20 rows, newest first

NEEDS_REVIEW_STATES = (WorkflowState.SUBMITTED, WorkflowState.UNDER_REVIEW)
OPEN_ASSESSMENT_STATES = (*NEEDS_REVIEW_STATES, WorkflowState.INFORMATION_REQUIRED)
OPEN_REQUIREMENT_STATES = (
    RequirementStatus.DRAFT,
    RequirementStatus.READY_FOR_MATCHING,
)

# Suggested next step per state (SCR-01 "Action" column; D-08).
ASSESSMENT_ACTIONS = {
    WorkflowState.SUBMITTED: "start_review",
    WorkflowState.UNDER_REVIEW: "complete_review",
    WorkflowState.INFORMATION_REQUIRED: "submit_assessment",
}
REQUIREMENT_ACTIONS = {
    RequirementStatus.DRAFT: "mark_ready",
    RequirementStatus.READY_FOR_MATCHING: "ready_for_matching",
}


def counts_by(queryset, field, choices):
    """Return {choice_value: count} for every choice, with 0 for choices that have no rows."""
    counts = dict.fromkeys((value for value, _ in choices), 0)
    for row in queryset.order_by().values(field).annotate(total=Count("pk")):
        if row[field] in counts:
            counts[row[field]] = row["total"]
    return counts


def _email(user):
    return user.email if user is not None else None


def _queue_item(
    *, record, record_type, title, state, state_display, owner, action, route, now
):
    return {
        "record_id": record.pk,
        "type": record_type,
        "title": title,
        "state": state,
        "state_display": state_display,
        "owner": _email(owner),
        "age_days": max((now - record.updated_at).days, 0),
        "updated_at": record.updated_at,
        "action": action,
        "route": route,
    }


def active_assessments():
    """Assessments whose supplier is not archived: the base for every assessment figure."""
    return ReadinessAssessment.objects.exclude(
        supplier__record_status=SupplierStatus.ARCHIVED
    )


def build_work_queue(now, limit=WORK_QUEUE_LIMIT):
    """Open assessments and requirements, most recently updated first, at most ``limit`` rows."""
    assessments = (
        active_assessments()
        .filter(workflow_state__in=OPEN_ASSESSMENT_STATES)
        .select_related(
            "supplier", "assigned_analyst", "submitted_by", "reviewer", "created_by"
        )
        .order_by("-updated_at")[:limit]
    )
    requirements = (
        BuyerRequirement.objects.filter(requirement_status__in=OPEN_REQUIREMENT_STATES)
        .select_related("owner", "created_by")
        .order_by("-updated_at")[:limit]
    )

    items = [
        _queue_item(
            record=a,
            record_type="readiness_assessment",
            title=f"Readiness assessment: {a.supplier.legal_name or a.supplier.trade_name or 'Supplier'}",
            state=a.workflow_state,
            state_display=a.get_workflow_state_display(),
            # Under review, the reviewer holds the item; otherwise the analyst who owns it.
            owner=(
                a.reviewer if a.workflow_state == WorkflowState.UNDER_REVIEW else None
            )
            or a.assigned_analyst
            or a.created_by,
            action=ASSESSMENT_ACTIONS[a.workflow_state],
            route="/readiness",
            now=now,
        )
        for a in assessments
    ]
    items += [
        _queue_item(
            record=r,
            record_type="buyer_requirement",
            title=r.requirement_title or f"Requirement for {r.buyer_organisation_name}",
            state=r.requirement_status,
            state_display=r.get_requirement_status_display(),
            owner=r.owner or r.created_by,
            action=REQUIREMENT_ACTIONS[r.requirement_status],
            route="/requirements",
            now=now,
        )
        for r in requirements
    ]
    items.sort(key=lambda item: item["updated_at"], reverse=True)
    return items[:limit]


def build_dashboard_summary(now=None):
    """Compute the SCR-01 summary from live records (see module docstring for definitions)."""
    now = now or timezone.now()
    assessments = active_assessments()
    requirements = BuyerRequirement.objects.all()

    return {
        "generated_at": now,
        "total_suppliers": Supplier.objects.exclude(
            record_status=SupplierStatus.ARCHIVED
        ).count(),
        "suppliers_by_status": counts_by(
            Supplier.objects.all(), "record_status", SupplierStatus.choices
        ),
        "total_products": Product.objects.exclude(
            supplier__record_status=SupplierStatus.ARCHIVED
        ).count(),
        "assessments_needing_review": assessments.filter(
            workflow_state__in=NEEDS_REVIEW_STATES
        ).count(),
        "assessments_by_state": counts_by(
            assessments, "workflow_state", WorkflowState.choices
        ),
        "readiness_outcomes": counts_by(
            products_with_current_outcome().exclude(
                record_status=ProductStatus.ARCHIVED
            ),
            "current_outcome",
            ReadinessOutcome.choices,
        ),
        "readiness_outcomes_history": counts_by(
            earlier_completed_reviews().exclude(
                product__record_status=ProductStatus.ARCHIVED
            ),
            "readinessassessment__readiness_outcome",
            ReadinessOutcome.choices,
        ),
        "open_requirements": requirements.filter(
            requirement_status__in=OPEN_REQUIREMENT_STATES
        ).count(),
        "requirements_by_status": counts_by(
            requirements, "requirement_status", RequirementStatus.choices
        ),
        "work_queue": build_work_queue(now),
    }


class DashboardSummaryView(APIView):
    """GET /api/v1/dashboard/summary/: read-only operational counts and work queue (M9, SCR-01)."""

    permission_classes = (RolePermission,)
    policy_resource = "dashboard"
    action = "view"  # RolePermission policy action ("dashboard.view")
    http_method_names = ("get", "head", "options")

    @extend_schema(
        summary="Dashboard Summary",
        description=(
            "Current-state counts and a bounded work queue built from live records (Baseline v2.2 SCR-01). "
            "Metric definitions follow D-08 (SCR-01, APR-17). No readiness score, match percentage, match count or "
            "opportunity count is returned."
        ),
        responses={
            200: DashboardSummarySerializer,
            401: OpenApiResponse(description="Not authenticated."),
            403: OpenApiResponse(
                description="Role not permitted by policy 'dashboard.view'."
            ),
        },
    )
    def get(self, request):
        return Response(DashboardSummarySerializer(build_dashboard_summary()).data)
