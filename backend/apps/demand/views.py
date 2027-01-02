from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import RolePermission
from apps.audit.mixins import AtomicMutationMixin
from apps.audit.services import build_field_diff, capture_field_state, record_event
from apps.demand.models import (
    BuyerRequirement,
    BuyerRequirementVersion,
    RequirementStatus,
)
from apps.demand.serializers import BuyerRequirementSerializer
from apps.demand.services import mark_requirement_ready, transition_requirement
from apps.registry.views import PRODUCT_TYPE_CODE_PARAMETER, product_type_code_param

EDIT_DESCRIPTION = (
    "Saves the edit as a new version. Changing any field of a Ready for Matching requirement, "
    "except owner or requirement_notes, returns it to Draft; use mark-ready/ to check it again. "
    "An edit that breaks the Ready gate is saved as Draft, not refused (ISSUE-008, NEW-46)."
)


@extend_schema_view(
    list=extend_schema(parameters=[PRODUCT_TYPE_CODE_PARAMETER]),
    update=extend_schema(description=EDIT_DESCRIPTION),
    partial_update=extend_schema(description=EDIT_DESCRIPTION),
)
class BuyerRequirementViewSet(AtomicMutationMixin, viewsets.ModelViewSet):
    """
    M5: Buyer Demand ViewSet.
    Handles CRUD for procurement requirements, minimum draft saving,
    hard readiness gate validation, and closed status transition.
    Protected strictly by central RBAC policy (RolePermission).
    """

    queryset = BuyerRequirement.objects.all().order_by("-created_at")
    serializer_class = BuyerRequirementSerializer
    permission_classes = (RolePermission,)
    policy_resource = "requirement"

    filter_backends = (filters.SearchFilter,)
    search_fields = (
        "buyer_organisation_name",
        "requirement_title",
        "buyer_reference",
        "delivery_location",
        "product_category",
    )

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action in ("update", "partial_update"):
            # Two edits at once: the second waits, then sees the first one's version.
            qs = qs.select_for_update()
        status_param = self.request.query_params.get("status")
        category_param = self.request.query_params.get("category")
        market_param = self.request.query_params.get("market")

        if status_param:
            qs = qs.filter(requirement_status=status_param.lower().strip())
        if category_param:
            qs = qs.filter(product_category__iexact=category_param.strip())
        if market_param:
            qs = qs.filter(target_market__iexact=market_param.strip())
        product_type_code = product_type_code_param(self.request.query_params)
        if product_type_code:
            qs = qs.filter(product_type_code=product_type_code)

        return qs

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        req = serializer.save(created_by=user, owner=user)
        BuyerRequirementVersion.record(req)
        record_event(
            actor=user,
            action="create",
            obj=req,
            reason=f"Buyer requirement {req.requirement_title or req.id} recorded for {req.buyer_organisation_name}.",
            correlation_id=correlation_id,
        )

    def perform_update(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        before = capture_field_state(
            serializer.instance, [*serializer.validated_data, "requirement_status"]
        )
        was_ready = (
            serializer.instance.requirement_status
            == RequirementStatus.READY_FOR_MATCHING
        )
        req = serializer.save()
        BuyerRequirementVersion.record(req)
        returned = was_ready and req.requirement_status == RequirementStatus.DRAFT
        record_event(
            actor=user,
            action="update",
            obj=req,
            reason=(
                f"Buyer requirement {req.requirement_title or req.id} updated"
                f"{' and returned to Draft' if returned else ''}."
            ),
            changes=build_field_diff(before, req),
            correlation_id=correlation_id,
        )

    @extend_schema(
        summary="Mark Requirement Ready for Matching",
        description=(
            "Moves a Draft requirement to Ready for Matching (v2.2 §8.2) when the full gate passes: the "
            "BUY-032 completeness checks plus the BNCS configuration v1.3 conditions (NEW-33). "
            "v1.3-C4: only Agriculture & Food (AGRICULTURE_FOOD) is active; a requirement in any other "
            'category is blocked with the approved reason "Category is not active for the MVP '
            'demonstration (Phase 2)." (APR-16), recorded as a denied audit event. '
            "A product type (CUMIN_SEEDS or BLACK_PEPPER, CFG-04) is also required. "
            "v1.3-C3 / APR-15 (NEW-34): every mandatory required_evidence entry states both "
            "'verification' ('presence' or 'source_check'; no default) and 'declaration_permitted' "
            "(true or false). The declaration flag never replaces 'verification', and "
            "'source_check' with true is refused (CFG-01). "
            "UNAPPROVED (DEP-13): the assurance-level message wording."
        ),
        request=None,
        responses={
            200: BuyerRequirementSerializer,
            400: OpenApiResponse(
                description=(
                    "validation_error: field_errors.blocking_reasons lists every reason, with v1.3 details "
                    "under product_category (inactive category) and required_evidence (assurance level); "
                    "status and version are unchanged. invalid_transition: requirement is not Draft."
                )
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="mark-ready")
    def mark_ready(self, request, pk=None):
        """Draft -> Ready for Matching (v2.2 §8.2), only when the completeness and v1.3 gate passes."""
        req = mark_requirement_ready(
            self.get_object(),
            actor=request.user,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        return Response(
            {
                "message": f"Requirement '{req.requirement_title or req.id}' successfully marked as Ready for Matching.",
                "requirement": BuyerRequirementSerializer(req).data,
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        summary="Close Requirement",
        description=(
            "Closes a Ready for Matching requirement (v2.2 §8.2), removing it from candidate matching runs. "
            "A closed requirement cannot be reopened."
        ),
        request=None,
        responses={
            200: BuyerRequirementSerializer,
            400: OpenApiResponse(
                description="invalid_transition: requirement is not Ready for Matching."
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="close")
    def close(self, request, pk=None):
        """Ready for Matching -> Closed (v2.2 §8.2). A closed requirement cannot reopen."""
        req = self.get_object()
        req = transition_requirement(
            req,
            RequirementStatus.CLOSED,
            actor=request.user,
            action="close",
            reason=f"Requirement {req.requirement_title or req.id} closed.",
            correlation_id=getattr(request, "correlation_id", ""),
        )
        return Response(
            {
                "message": f"Requirement '{req.requirement_title or req.id}' has been closed.",
                "requirement": BuyerRequirementSerializer(req).data,
            },
            status=status.HTTP_200_OK,
        )
