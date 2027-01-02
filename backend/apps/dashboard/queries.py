"""Reporting queries for the dashboard (M9)."""

from django.db.models import OuterRef, Subquery

from apps.readiness.models import ReadinessAssessment, WorkflowState
from apps.registry.models import Product, ProductStatus, SupplierStatus


def _latest_completed_review(product):
    """
    The Review Complete assessment that gives a product its current outcome.

    "Latest" is chosen as in matching (supplier_selector.latest_review_complete_assessment):
    the newest created, then the highest version, then the highest ID. The ID says nothing about
    which is newer; it only makes a tie give the same answer every time. The two must stay the
    same.
    """
    return ReadinessAssessment.objects.filter(
        linked_products=OuterRef(product),
        workflow_state=WorkflowState.REVIEW_COMPLETE,
    ).order_by("-created_at", "-version", "-id")


def products_with_current_outcome():
    """
    Non-archived products of non-archived suppliers, each with the outcome of its latest
    Review Complete assessment as ``current_outcome`` (APR-17, APR-49). Products never
    reviewed are left out.
    """
    latest = _latest_completed_review("pk").values("readiness_outcome")[:1]
    return (
        Product.objects.exclude(supplier__record_status=SupplierStatus.ARCHIVED)
        .exclude(record_status=ProductStatus.ARCHIVED)
        .annotate(current_outcome=Subquery(latest))
        .filter(current_outcome__isnull=False)
    )


def earlier_completed_reviews():
    """
    One row per non-archived product and Review Complete assessment, without each product's
    latest one.

    This is the history that APR-17 asks to show apart from current status. It counts review
    outcomes, not unique products: once per product and review. Approved by BNCS on
    31 Dec 2026 (APR-49): count only the latest Review Complete assessment once per exact
    product, treat earlier results as separate audit history, exclude archived suppliers and
    archived products, and do not backfill.
    """
    latest = _latest_completed_review("product_id").values("pk")[:1]
    return (
        ReadinessAssessment.linked_products.through.objects.filter(
            readinessassessment__workflow_state=WorkflowState.REVIEW_COMPLETE
        )
        .exclude(product__supplier__record_status=SupplierStatus.ARCHIVED)
        .exclude(product__record_status=ProductStatus.ARCHIVED)
        .exclude(readinessassessment_id=Subquery(latest))
    )
