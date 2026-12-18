"""
M6 match-run API (IF-08): start, list, read and retry match runs.

* POST /api/v1/matching/runs/ runs the Baseline v2.2 rules engine (D-21) for one Ready for
  Matching requirement through apps.matching.services.matching_service.run_matching().
* A blocked precondition (not Ready, readiness blockers, inactive Phase 2 category; v2.2 AC-12,
  v1.3-C2/C4) is a 400 and creates no run and no audit event.
* An engine failure is a stored run with status "failed" (D-26): no results, the input and rules
  versions kept, the safe message and an error reference, and an audit event. It is returned
  with 201 like a completed run. There is no fallback engine.
* POST /api/v1/matching/runs/{id}/retry/ is the authorised retry (D-26): a new, independent run
  for the same requirement. The original run is never changed.
* Runs are immutable snapshots (v2.2 AC-21): PUT, PATCH and DELETE return 405.

The engine, request building, prefilter and persistence belong to apps.matching.services
(Alok, C7) and apps.matching.models (Vishal, C6); this module only authorises, validates and
calls them.
"""

import uuid

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import RolePermission
from apps.demand.models import BuyerRequirement
from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.models import MatchRun
from apps.matching.serializers import (
    MatchRunCreateSerializer,
    MatchRunRetrySerializer,
    MatchRunSerializer,
)
from apps.matching.services.matching_service import run_matching
from apps.matching.services.persister import DjangoMatchRunPersister
from apps.matching.services.supplier_selector import latest_review_complete_assessment
from apps.registry.models import Product
from config.exceptions import ConflictError

RUN_STATUSES = {choice.value for choice in MatchRun.Status}

_RUN_RESPONSES = {
    201: OpenApiResponse(
        MatchRunSerializer,
        description=(
            "The stored run. status is 'completed' with results, or 'failed' (D-26) with no "
            "results, the safe error_message and an error_reference. Both are audited."
        ),
    ),
    400: OpenApiResponse(
        description=(
            "validation_error: invalid input, or the requirement cannot be matched (not Ready for "
            "Matching, readiness blockers, or a Phase 2 category). No run is created."
        )
    ),
    404: OpenApiResponse(description="not_found: unknown requirement or run."),
    409: OpenApiResponse(
        description="conflict: the requirement version changed since the user loaded it."
    ),
}


class _CapturingPersister:
    """Delegates to DjangoMatchRunPersister and keeps the saved MatchRun for the response."""

    def __init__(self):
        self._inner = DjangoMatchRunPersister()
        self.saved = None

    def save_run(self, record):
        self.saved = self._inner.save_run(record)
        return self.saved


def _candidate_products():
    """Every candidate product with what the prefilter and request builder read, without N+1 queries."""
    return list(
        Product.objects.select_related("supplier")
        .prefetch_related(
            "evidence_items",
            "supplier__evidence_items",
            "readiness_assessments",
            "readiness_assessments__linked_products",
        )
        .order_by("id")
    )


def start_match_run(requirement, *, version, actor, correlation_id):
    """
    Run and store one match run for ``requirement`` and return the saved MatchRun.

    Raises ConflictError (409) for a stale ``version`` and ValidationError (400) for a blocked
    precondition; neither creates a run. Engine failures come back as a stored failed run.
    """
    if version is not None and version != requirement.version:
        raise ConflictError(
            "This requirement has been modified since you loaded it. Please refresh and try again."
        )

    products = _candidate_products()
    # v1.3-C1: readiness comes from the latest Review Complete assessment linked to the exact product.
    assessments_by_product = {}
    for product in products:
        assessment = latest_review_complete_assessment(
            product.readiness_assessments.all(), product.id
        )
        if assessment is not None:
            assessments_by_product[str(product.id)] = assessment

    persister = _CapturingPersister()
    try:
        run_matching(
            requirement,
            products,
            actor=actor,
            correlation_id=correlation_id,
            assessments_by_product=assessments_by_product,
            persister=persister,
        )
    except InvalidMatchingPayloadError as exc:
        # A caller error, not a run (v2.2 AC-12): nothing was stored or audited.
        raise ValidationError({"requirement_id": [str(exc)]}) from None
    return persister.saved


def _uuid_param(params, name):
    value = params.get(name)
    if value in (None, ""):
        return None
    try:
        return uuid.UUID(str(value).strip())
    except ValueError:
        raise ValidationError({name: ["Enter a valid UUID."]}) from None


@extend_schema_view(
    list=extend_schema(
        summary="List match runs",
        description="Stored match runs, newest first, paginated. Read-only for every role.",
        parameters=[
            OpenApiParameter(
                "requirement_id",
                OpenApiTypes.UUID,
                description="Runs for one buyer requirement.",
            ),
            OpenApiParameter(
                "status",
                OpenApiTypes.STR,
                enum=sorted(RUN_STATUSES),
                description="completed or failed (case-insensitive).",
            ),
        ],
    ),
    retrieve=extend_schema(
        summary="Read a match run", description="One stored match run with its results."
    ),
)
class MatchRunViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    M6 match runs (IF-08). Policy resource "match_run" (UNAPPROVED, D-09): every role reads;
    Commercial Analyst and Reviewer create and retry.
    """

    serializer_class = MatchRunSerializer
    permission_classes = (RolePermission,)
    policy_resource = "match_run"
    # Runs are immutable snapshots (v2.2 AC-21): PUT, PATCH and DELETE give 405.
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        qs = (
            MatchRun.objects.select_related("requirement", "actor")
            .prefetch_related("results")
            .order_by("-started_at", "-id")
        )
        params = self.request.query_params
        requirement_id = _uuid_param(params, "requirement_id")
        if requirement_id is not None:
            qs = qs.filter(requirement_id=requirement_id)
        run_status = params.get("status")
        if run_status not in (None, ""):
            run_status = run_status.strip().lower()
            if run_status not in RUN_STATUSES:
                raise ValidationError(
                    {"status": [f"Must be one of: {', '.join(sorted(RUN_STATUSES))}."]}
                )
            qs = qs.filter(status=run_status)
        return qs

    def _respond(self, run):
        return Response(MatchRunSerializer(run).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Start a match run",
        description=(
            "Runs the Baseline v2.2 deterministic rules engine (D-21) for one Ready for Matching "
            "requirement against every candidate product. Candidates the CFG-05 prefilter leaves "
            "out, or in a Phase 2 category, are listed in excluded_candidates with a reason and "
            "get no eligibility result (NEW-31, v1.3-C4). An engine failure is stored as a failed "
            "run with an error reference and no results (D-26); there is no fallback engine."
        ),
        request=MatchRunCreateSerializer,
        responses=_RUN_RESPONSES,
    )
    def create(self, request, *args, **kwargs):
        data = MatchRunCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        requirement = BuyerRequirement.objects.filter(
            pk=data.validated_data["requirement_id"]
        ).first()
        if requirement is None:
            raise NotFound("Buyer requirement not found.")
        run = start_match_run(
            requirement,
            version=data.validated_data.get("version"),
            actor=request.user,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        return self._respond(run)

    @extend_schema(
        summary="Retry a match run",
        description=(
            "Authorised retry (D-26): runs the same requirement again as a new, independent run "
            "with the same preconditions. The original run is not changed."
        ),
        request=MatchRunRetrySerializer,
        responses=_RUN_RESPONSES,
    )
    @action(detail=True, methods=["post"], url_path="retry")
    def retry(self, request, pk=None):
        original = self.get_object()
        data = MatchRunRetrySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        requirement = BuyerRequirement.objects.get(pk=original.requirement_id)
        run = start_match_run(
            requirement,
            version=data.validated_data.get("version"),
            actor=request.user,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        return self._respond(run)
