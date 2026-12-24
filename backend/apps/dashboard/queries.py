"""Reporting queries for the dashboard (M9)."""

from django.db.models import OuterRef, Subquery

from apps.readiness.models import ReadinessAssessment, WorkflowState
from apps.registry.models import Product, SupplierStatus


def products_with_current_outcome():
    """
    Products of non-archived suppliers, each with the outcome of its latest Review Complete
    assessment as ``current_outcome`` (APR-17). Products never reviewed are left out.

    "Latest" is chosen as in matching (supplier_selector.latest_review_complete_assessment):
    the newest created, then the highest version. The two must stay the same.
    """
    latest = (
        ReadinessAssessment.objects.filter(
            linked_products=OuterRef("pk"),
            workflow_state=WorkflowState.REVIEW_COMPLETE,
        )
        .order_by("-created_at", "-version")
        .values("readiness_outcome")[:1]
    )
    return (
        Product.objects.exclude(supplier__record_status=SupplierStatus.ARCHIVED)
        .annotate(current_outcome=Subquery(latest))
        .filter(current_outcome__isnull=False)
    )
