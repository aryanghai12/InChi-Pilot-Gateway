import uuid

from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RolePermission
from apps.audit.mixins import AtomicMutationMixin
from apps.audit.services import build_field_diff, capture_field_state, record_event
from apps.registry.dictionary_attributes import describe_attributes
from apps.registry.models import (
    ConfirmedEvidenceFailure,
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductTypeCode,
    ProductVersion,
    Supplier,
    SupplierStatus,
    SupplierVersion,
)
from apps.registry.serializers import (
    ConfirmedEvidenceFailureSerializer,
    DictionaryAttributesSerializer,
    EvidenceConfirmFailureSerializer,
    EvidenceItemSerializer,
    EvidenceVerifySerializer,
    ProductSerializer,
    SupplierSerializer,
)


def product_type_code_param(params):
    """Validated ?product_type_code= (case-insensitive), or None when absent."""
    value = (params.get("product_type_code") or "").strip()
    if not value:
        return None
    code = value.upper()
    if code not in ProductTypeCode.values:
        raise ValidationError(
            {
                "product_type_code": [
                    f"Must be one of: {', '.join(ProductTypeCode.values)}."
                ]
            }
        )
    return code


PRODUCT_TYPE_CODE_PARAMETER = OpenApiParameter(
    "product_type_code",
    OpenApiTypes.STR,
    enum=list(ProductTypeCode.values),
    description="Only records of this product type (case-insensitive).",
)


def lock_for_change(queryset, action):
    """
    Lock the record a request is about to change, so a simultaneous change waits and then sees
    the first one. Only for actions that already run in a transaction.
    """
    if action in ("update", "partial_update", "complete", "archive"):
        return queryset.select_for_update(of=("self",))
    return queryset


class DictionaryAttributesView(APIView):
    """GET /api/v1/dictionary-attributes/: are the dictionary attributes active (NEW-54)?"""

    permission_classes = (RolePermission,)
    policy_resource = "product"
    action = "list"  # RolePermission policy action ("product.list")
    http_method_names = ("get", "head", "options")

    @extend_schema(
        summary="Dictionary Attributes",
        description=(
            "Whether the dictionary v0.9.2 attributes are active, and how to enter them. They "
            "are off until BNCS activates them (APR-14); the list is then empty and the API "
            "refuses these values."
        ),
        responses={200: DictionaryAttributesSerializer},
    )
    def get(self, request):
        return Response(describe_attributes())


class SupplierViewSet(AtomicMutationMixin, viewsets.ModelViewSet):
    """
    M2: Supplier Registry ViewSet.
    Handles CRUD operations, Draft saving, Complete status transitions, and Archiving.
    Strictly protected by central RBAC policy (RolePermission).
    """

    queryset = Supplier.objects.all().order_by("-created_at")
    serializer_class = SupplierSerializer
    permission_classes = (RolePermission,)
    policy_resource = "supplier"

    filter_backends = (filters.SearchFilter,)
    search_fields = ("legal_name", "trade_name", "contact_name", "industry_description")

    def get_queryset(self):
        qs = lock_for_change(super().get_queryset(), self.action)
        status_param = self.request.query_params.get("status")
        country_param = self.request.query_params.get("country")
        type_param = self.request.query_params.get("type")

        if status_param:
            qs = qs.filter(record_status=status_param.lower().strip())
        if country_param:
            qs = qs.filter(country_of_registration=country_param.upper().strip())
        if type_param:
            qs = qs.filter(supplier_type=type_param.lower().strip())

        return qs

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        supplier = serializer.save(created_by=user)
        SupplierVersion.record(supplier)
        record_event(
            actor=user,
            action="create",
            obj=supplier,
            reason="Supplier record created.",
            correlation_id=correlation_id,
        )

    def perform_update(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        before = capture_field_state(serializer.instance, serializer.validated_data)
        supplier = serializer.save()
        SupplierVersion.record(supplier)
        changes = build_field_diff(before, supplier)

        record_event(
            actor=user,
            action="update",
            obj=supplier,
            reason="Supplier record updated.",
            changes=changes,
            correlation_id=correlation_id,
        )

    @extend_schema(
        summary="Mark Supplier Complete",
        description="Transitions a supplier from Draft to Complete after verifying all mandatory fields.",
        request=None,
        responses={
            200: SupplierSerializer,
            400: OpenApiResponse(description="Validation failed."),
        },
    )
    @action(detail=True, methods=["post"], url_path="complete")
    @transaction.atomic
    def complete(self, request, pk=None):
        supplier = self.get_object()

        # Validate complete gate fields
        errors = {}
        if not supplier.legal_name or not supplier.legal_name.strip():
            errors["legal_name"] = [
                "Legal / registered business name is required to mark supplier as Complete."
            ]
        if (
            not supplier.country_of_registration
            or not supplier.country_of_registration.strip()
        ):
            errors["country_of_registration"] = [
                "Country of registration is required to mark supplier as Complete."
            ]
        if not supplier.supplier_type or not supplier.supplier_type.strip():
            errors["supplier_type"] = [
                "Supplier type classification is required to mark supplier as Complete."
            ]

        if errors:
            return Response(
                {
                    "code": "validation_error",
                    "message": "Supplier cannot be marked Complete due to missing mandatory fields.",
                    "field_errors": errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        supplier.record_status = SupplierStatus.COMPLETE
        supplier.version += 1
        supplier.save(update_fields=["record_status", "version", "updated_at"])
        SupplierVersion.record(supplier)

        correlation_id = getattr(request, "correlation_id", "")
        record_event(
            actor=request.user,
            action="complete",
            obj=supplier,
            reason="Supplier transitioned to Complete.",
            correlation_id=correlation_id,
        )

        return Response(
            {
                "message": f"Supplier {supplier.legal_name} successfully marked as Complete.",
                "supplier": SupplierSerializer(supplier).data,
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        summary="Archive Supplier",
        description="Soft-archives a supplier record. Associated products are preserved but blocked from new actions.",
        request=None,
        responses={200: SupplierSerializer},
    )
    @action(detail=True, methods=["post"], url_path="archive")
    @transaction.atomic
    def archive(self, request, pk=None):
        supplier = self.get_object()
        supplier.record_status = SupplierStatus.ARCHIVED
        supplier.version += 1
        supplier.save(update_fields=["record_status", "version", "updated_at"])
        SupplierVersion.record(supplier)

        correlation_id = getattr(request, "correlation_id", "")
        record_event(
            actor=request.user,
            action="archive",
            obj=supplier,
            reason="Supplier record archived.",
            correlation_id=correlation_id,
        )

        return Response(
            {
                "message": f"Supplier {supplier.legal_name or supplier.id} has been archived.",
                "supplier": SupplierSerializer(supplier).data,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema_view(list=extend_schema(parameters=[PRODUCT_TYPE_CODE_PARAMETER]))
class ProductViewSet(AtomicMutationMixin, viewsets.ModelViewSet):
    """
    M3: Product Catalogue ViewSet.
    Handles product creation linked to suppliers, Mandarin attributes, and technical/commercial parameters.
    """

    queryset = Product.objects.select_related("supplier").all().order_by("-created_at")
    serializer_class = ProductSerializer
    permission_classes = (RolePermission,)
    policy_resource = "product"

    filter_backends = (filters.SearchFilter,)
    search_fields = (
        "product_name",
        "product_category",
        "description",
        "product_name_zh",
    )

    def get_queryset(self):
        qs = lock_for_change(super().get_queryset(), self.action)
        supplier_id = self.request.query_params.get("supplier_id")
        category = self.request.query_params.get("category")
        translation_status = self.request.query_params.get("translation_status")

        if supplier_id:
            qs = qs.filter(supplier__id=supplier_id)
        if category:
            qs = qs.filter(product_category__iexact=category.strip())
        if translation_status:
            qs = qs.filter(translation_status=translation_status.strip())
        product_type_code = product_type_code_param(self.request.query_params)
        if product_type_code:
            qs = qs.filter(product_type_code=product_type_code)

        return qs

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        product = serializer.save(created_by=user)
        ProductVersion.record(product)
        record_event(
            actor=user,
            action="create",
            obj=product,
            reason=f"Product {product.product_name} created under supplier {product.supplier_id}.",
            correlation_id=correlation_id,
        )

    def perform_update(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        before = capture_field_state(serializer.instance, serializer.validated_data)
        product = serializer.save()
        ProductVersion.record(product)
        changes = build_field_diff(before, product)

        record_event(
            actor=user,
            action="update",
            obj=product,
            reason=f"Product {product.product_name} updated.",
            changes=changes,
            correlation_id=correlation_id,
        )


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                "subject_type",
                OpenApiTypes.STR,
                enum=list(EvidenceSubjectType.values),
                description="Canonical link type: supplier or product.",
            ),
            OpenApiParameter(
                "subject_id",
                OpenApiTypes.UUID,
                description="Evidence of this supplier or product.",
            ),
        ]
    )
)
class EvidenceItemViewSet(AtomicMutationMixin, viewsets.ModelViewSet):
    """
    Evidence metadata viewset (EVD-01 to EVD-10).
    Allows linking supporting evidence references to suppliers or products.
    Restricts verification to Reviewers with mandatory reason and audit event logging (v2.2 §7.1, AC-06).
    """

    queryset = EvidenceItem.objects.all().order_by("-created_at")
    serializer_class = EvidenceItemSerializer
    permission_classes = (RolePermission,)
    policy_resource = "evidence"

    def get_queryset(self):
        qs = lock_for_change(super().get_queryset(), self.action)
        supplier_id = self.request.query_params.get("supplier_id")
        product_id = self.request.query_params.get("product_id")

        if supplier_id:
            qs = qs.filter(supplier__id=supplier_id)
        if product_id:
            qs = qs.filter(product__id=product_id)

        params = self.request.query_params
        subject_type = (params.get("subject_type") or "").strip().lower()
        if subject_type:
            if subject_type not in EvidenceSubjectType.values:
                raise ValidationError(
                    {"subject_type": ["Must be one of: supplier, product."]}
                )
            qs = qs.filter(subject_type=subject_type)
        subject_id = (params.get("subject_id") or "").strip()
        if subject_id:
            try:
                qs = qs.filter(subject_id=uuid.UUID(subject_id))
            except ValueError:
                raise ValidationError({"subject_id": ["Enter a valid UUID."]}) from None

        return qs

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        evidence = serializer.save()
        record_event(
            actor=user,
            action="create",
            obj=evidence,
            outcome="success",
            reason=f"Evidence item {evidence.document_name} created.",
            changes={
                "document_type": {"before": None, "after": evidence.document_type}
            },
            correlation_id=correlation_id,
        )

    def perform_update(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        correlation_id = getattr(self.request, "correlation_id", "")
        before = capture_field_state(serializer.instance, serializer.validated_data)
        evidence = serializer.save()
        changes = build_field_diff(before, evidence)

        record_event(
            actor=user,
            action="update",
            obj=evidence,
            outcome="success",
            reason=f"Evidence item {evidence.document_name} updated.",
            changes=changes,
            correlation_id=correlation_id,
        )

    @extend_schema(
        summary="Verify Evidence Item",
        description=(
            "Records an evidence condition with a mandatory reason. The condition must always be "
            "stated in condition (or evidence_condition); there is no default (APR-19, NEW-37). "
            "Commercial Analyst and Platform Admin only (v2.2 §4.2, §7.1; APR-02); Reviewers are denied. "
            "The status change and its audit event commit together."
        ),
        request=EvidenceVerifySerializer,
        responses={
            200: EvidenceItemSerializer,
            400: OpenApiResponse(
                description=(
                    "validation_error: missing or blank reason, missing condition, or an unknown "
                    "condition. Nothing is stored."
                )
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="verify")
    def verify(self, request, pk=None):
        evidence = self.get_object()

        verify_serializer = EvidenceVerifySerializer(data=request.data)
        verify_serializer.is_valid(raise_exception=True)
        reason = verify_serializer.validated_data["reason"]
        condition = verify_serializer.validated_data["resolved_condition"]

        user = request.user if request.user.is_authenticated else None
        with transaction.atomic():
            locked = EvidenceItem.objects.select_for_update().get(pk=evidence.pk)
            old_status = locked.review_status
            locked.review_status = condition
            # Write only the changed column so a concurrent metadata edit is not overwritten.
            locked.save(update_fields=["review_status", "updated_at"])
            record_event(
                actor=user,
                action="verify",
                obj=locked,
                outcome="success",
                reason=reason,
                changes={"review_status": {"before": old_status, "after": condition}},
                correlation_id=getattr(request, "correlation_id", ""),
                raise_on_error=True,
            )

        locked.refresh_from_db()
        return Response(EvidenceItemSerializer(locked).data)

    @extend_schema(
        summary="Confirm an evidence failure",
        description=(
            "NEW-28 / CFG-01 / NEW-40: a Reviewer records an objective confirmed failure of this "
            "mandatory evidence for one buyer requirement and one structured evidence criterion, "
            "with a mandatory reason and optional tested lot_number (defaults to the evidence item's "
            "lot_number when recorded). It applies only to that requirement and tested lot, while "
            "the evidence keeps the same supplier or product. It stays with the evidence record: it "
            "does not end on expiry or when the dates are corrected, and a renewed document is added "
            "as a new evidence record (APR-43). Reviewer only (APR-02). Free-text or non-evidence "
            "criteria (category, MOQ, capacity, lead time, price, country, spec.*, export.*, "
            "language.*) are refused (CFG-02). The audit event and the record commit together; the "
            "record is append-only. Later match runs of that requirement send it to the engine: a "
            "document with a confirmed failure can no longer satisfy the criterion, and the result is "
            "Fail only when every document of that type has one in scope (APR-43, rules r4 and later)."
        ),
        request=EvidenceConfirmFailureSerializer,
        responses={
            201: ConfirmedEvidenceFailureSerializer,
            400: OpenApiResponse(
                description=(
                    "validation_error: blank or free-text criterion_id, a non-evidence criterion, "
                    "blank or over-long reason, evidence without a usable document type, a "
                    "lot_number mismatch against the evidence item, or a requirement that is "
                    "unknown or does not ask for this evidence."
                )
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="confirm-failure")
    def confirm_failure(self, request, pk=None):
        evidence = self.get_object()
        data = EvidenceConfirmFailureSerializer(
            data=request.data, context={"evidence": evidence}
        )
        data.is_valid(raise_exception=True)
        criterion_id = data.validated_data["criterion_id"]
        requirement = data.validated_data["requirement"]
        reason = data.validated_data["reason"]
        requested_lot = data.validated_data.get("lot_number", "")

        with transaction.atomic():
            locked = EvidenceItem.objects.select_for_update().get(pk=evidence.pk)
            # A failure for a lot the evidence does not state would never apply to it (APR-43).
            if requested_lot and requested_lot != locked.lot_number:
                raise ValidationError(
                    {
                        "lot_number": [
                            (
                                "Tested lot must match this evidence item's recorded lot number "
                                f"({locked.lot_number or 'none recorded'})."
                            )
                        ]
                    }
                )
            scope = {
                "subject_type": locked.subject_type,
                "subject_id": locked.subject_id,
                "issue_date": locked.issue_date,
                "expiry_date": locked.expiry_date,
                "lot_number": locked.lot_number,
            }
            audit_changes = {
                "criterion_id": {"before": None, "after": criterion_id},
                "document_type": {"before": None, "after": locked.document_type},
                "requirement": {"before": None, "after": str(requirement.pk)},
                **{
                    name: {"before": None, "after": str(value) if value else None}
                    for name, value in scope.items()
                    if name != "lot_number"
                },
            }
            if scope["lot_number"]:
                audit_changes["lot_number"] = {
                    "before": None,
                    "after": scope["lot_number"],
                }
            # The audit event comes first: the record must point at it (NOT NULL), and both
            # roll back together if either write fails (ISSUE-006).
            audit_event = record_event(
                actor=request.user,
                action="confirm_evidence_failure",
                obj=locked,
                outcome="success",
                reason=reason,
                changes=audit_changes,
                correlation_id=getattr(request, "correlation_id", ""),
                raise_on_error=True,
            )
            failure = ConfirmedEvidenceFailure.objects.create(
                evidence_item=locked,
                requirement=requirement,
                **scope,
                criterion_id=criterion_id,
                reviewer=request.user,
                reason=reason,
                audit_event=audit_event,
            )

        failure = ConfirmedEvidenceFailure.objects.select_related("reviewer").get(
            pk=failure.pk
        )
        return Response(
            ConfirmedEvidenceFailureSerializer(failure).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        summary="List confirmed evidence failures",
        description="Reviewer-confirmed failures recorded for this evidence item, newest first (NEW-28).",
        responses={200: ConfirmedEvidenceFailureSerializer(many=True)},
    )
    @action(detail=True, methods=["get"], url_path="confirmed-failures")
    def confirmed_failures(self, request, pk=None):
        evidence = self.get_object()
        failures = (
            ConfirmedEvidenceFailure.objects.filter(evidence_item=evidence)
            .select_related("reviewer")
            .order_by("-confirmed_at", "-id")
        )
        return Response(ConfirmedEvidenceFailureSerializer(failures, many=True).data)
