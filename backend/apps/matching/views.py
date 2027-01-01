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

M7 dispositions (DEP-04), /api/v1/matching/dispositions/:

* Only a Reviewer records a disposition (M7-AC1; policy "disposition", APR-03, D-06);
  every role reads them. The run must be completed (D-26) and ACCEPT_FOR_FOLLOW_UP needs a
  current ELIGIBLE result whose inputs and matching rules have not changed since the run
  (M7-AC5, APR-20). The system never records one itself (M7-AC4).
* History is append-only (v2.2 AC-21): a new disposition on the same result gets the next
  version and supersedes the previous one; PUT, PATCH and DELETE return 405. The disposition
  and its audit event commit together (M7-AC2, ISSUE-006).

The engine, request building, prefilter and persistence belong to apps.matching.services
(Alok, C7) and apps.matching.models (Vishal, C6); this module only authorises, validates and
calls them.
"""

import uuid

from django.db import IntegrityError, transaction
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
from apps.audit.services import record_event
from apps.demand.models import BuyerRequirement
from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.models import MatchDisposition, MatchResult, MatchRun
from apps.matching.serializers import (
    MatchDispositionCreateSerializer,
    MatchDispositionSerializer,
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
DISPOSITION_OUTCOMES = {choice.value for choice in MatchDisposition.Outcome}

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
        description=(
            "conflict: the requirement version changed since the user loaded it, or a supplier or "
            "product changed while matching was running. No run is saved."
        )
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
            "evidence_items__confirmed_failures",
            "supplier__evidence_items",
            "supplier__evidence_items__confirmed_failures",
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


def _runs_with_results():
    """Runs with their results, snapshots and each result's dispositions, in a fixed number of queries."""
    return MatchRun.objects.select_related(
        "requirement", "requirement_snapshot", "actor"
    ).prefetch_related(
        "results",
        "results__supplier_snapshot",
        "results__product_snapshot",
        "results__dispositions",
        "results__dispositions__actor",
    )


def record_disposition(result, *, outcome, reason, actor, correlation_id):
    """
    Store a new disposition version for ``result`` and its audit event in one transaction.

    The result row is locked so concurrent decisions get strictly increasing versions; the
    unique (match_result, version) constraint is the backstop, answered as 409.
    """
    try:
        with transaction.atomic():
            locked = MatchResult.objects.select_for_update().get(pk=result.pk)
            latest = locked.dispositions.order_by("-version").first()
            disposition = MatchDisposition.objects.create(
                match_result=locked,
                outcome=outcome,
                reason=reason,
                actor=actor,
                version=latest.version + 1 if latest else 1,
                supersedes=latest,
            )
            record_event(
                actor=actor,
                action="create",
                obj=disposition,
                outcome="success",
                reason=reason,
                changes={
                    "outcome": {
                        "before": latest.outcome if latest else None,
                        "after": outcome,
                    },
                    "version": {
                        "before": latest.version if latest else None,
                        "after": disposition.version,
                    },
                    "match_result_id": {"before": None, "after": str(locked.pk)},
                    "match_run_id": {"before": None, "after": str(locked.run_id)},
                    "candidate_id": {"before": None, "after": locked.candidate_id},
                    "eligibility_result": {
                        "before": None,
                        "after": locked.eligibility_result,
                    },
                },
                correlation_id=correlation_id,
                raise_on_error=True,
            )
    except IntegrityError:
        raise ConflictError(
            "Another disposition was recorded for this candidate at the same time. "
            "Reload and try again."
        ) from None
    return disposition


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
    M6 match runs (IF-08). Policy resource "match_run" (APR-02): every role reads;
    Commercial Analyst and Reviewer create and retry.
    """

    serializer_class = MatchRunSerializer
    permission_classes = (RolePermission,)
    policy_resource = "match_run"
    # Runs are immutable snapshots (v2.2 AC-21): PUT, PATCH and DELETE give 405.
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        qs = _runs_with_results().order_by("-started_at", "-id")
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
        # Reload with the result and disposition prefetches so the response has no N+1 queries.
        run = _runs_with_results().get(pk=run.pk)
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


@extend_schema_view(
    list=extend_schema(
        summary="List dispositions",
        description=(
            "Recorded dispositions, newest first, paginated. Read-only for every role. "
            "Filter by result, run, requirement or outcome."
        ),
        parameters=[
            OpenApiParameter(
                "match_result_id",
                OpenApiTypes.UUID,
                description="One evaluated candidate.",
            ),
            OpenApiParameter(
                "match_run_id", OpenApiTypes.UUID, description="One match run."
            ),
            OpenApiParameter(
                "requirement_id",
                OpenApiTypes.UUID,
                description="One buyer requirement.",
            ),
            OpenApiParameter(
                "outcome",
                OpenApiTypes.STR,
                enum=sorted(DISPOSITION_OUTCOMES),
                description="Disposition outcome (case-insensitive).",
            ),
        ],
    ),
    retrieve=extend_schema(summary="Read a disposition"),
)
class MatchDispositionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    M7 dispositions (DEP-04). Policy resource "disposition" (APR-03): every role
    reads; only the Reviewer records (M7-AC1).
    """

    serializer_class = MatchDispositionSerializer
    permission_classes = (RolePermission,)
    policy_resource = "disposition"
    # Append-only history (v2.2 AC-21): PUT, PATCH and DELETE give 405.
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        qs = MatchDisposition.objects.select_related(
            "match_result__run", "actor"
        ).order_by("-created_at", "-version", "-id")
        params = self.request.query_params
        for name, lookup in (
            ("match_result_id", "match_result_id"),
            ("match_run_id", "match_result__run_id"),
            ("requirement_id", "match_result__run__requirement_id"),
        ):
            value = _uuid_param(params, name)
            if value is not None:
                qs = qs.filter(**{lookup: value})
        outcome = params.get("outcome")
        if outcome not in (None, ""):
            outcome = outcome.strip().upper()
            if outcome not in DISPOSITION_OUTCOMES:
                raise ValidationError(
                    {
                        "outcome": [
                            f"Must be one of: {', '.join(sorted(DISPOSITION_OUTCOMES))}."
                        ]
                    }
                )
            qs = qs.filter(outcome=outcome)
        return qs

    @extend_schema(
        summary="Record a disposition",
        description=(
            "A Reviewer records a human decision with a mandatory reason on one evaluated "
            "candidate (M7). The run must be completed (D-26). ACCEPT_FOR_FOLLOW_UP is allowed "
            "only for an ELIGIBLE result from a current evaluation (M7-AC5, APR-20): if the "
            "requirement, supplier, product, readiness assessment, evidence or matching rules "
            "changed since the run, Accept returns 400 and asks for a new run. "
            "HOLD_FOR_INFORMATION and REJECT stay available for any completed result. A later "
            "disposition on the same result is a new version that supersedes the previous one; "
            "nothing is overwritten. The disposition and its audit event commit together."
        ),
        request=MatchDispositionCreateSerializer,
        responses={
            201: MatchDispositionSerializer,
            400: OpenApiResponse(
                description=(
                    "validation_error: unknown result, blank reason, unknown outcome, a failed "
                    "run (D-26), Accept for a candidate that is not ELIGIBLE (M7-AC5), or Accept "
                    "when inputs or matching rules changed since the run (APR-20)."
                )
            ),
            409: OpenApiResponse(
                description="conflict: another disposition for the same result was saved at the same time."
            ),
        },
    )
    def create(self, request, *args, **kwargs):
        data = MatchDispositionCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        disposition = record_disposition(
            data.validated_data["match_result"],
            outcome=data.validated_data["outcome"],
            reason=data.validated_data["reason"],
            actor=request.user,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        disposition = MatchDisposition.objects.select_related(
            "match_result__run", "actor"
        ).get(pk=disposition.pk)
        return Response(
            MatchDispositionSerializer(disposition).data, status=status.HTTP_201_CREATED
        )
