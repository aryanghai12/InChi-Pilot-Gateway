"""
M10 Audit history read API (IF-06 read side, Baseline v2.2 SCR-07).

GET only. There is no create, update or delete path (M10-AC2): unsupported methods
return 405.

Access (D-09, approved as built, APR-02): policy "audit_event" lets Platform Admin, Commercial Analyst and
Reviewer read. Platform Admin sees every event. Other roles see only events on business
records (policy.BUSINESS_AUDIT_OBJECT_TYPES). Authentication ("login"), account-management
("user") and access-denial ("access_control") events are never returned to them, in the list
or by id (M10-AC3, M10-AC4).
"""

import uuid
from datetime import UTC, datetime, time

from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import filters, viewsets
from rest_framework.exceptions import ValidationError

from apps.accounts.permissions import RolePermission
from apps.accounts.policy import BUSINESS_AUDIT_OBJECT_TYPES, sees_all_audit_events
from apps.audit.models import AuditEvent
from apps.audit.serializers import AuditEventSerializer

_DATE_HELP = (
    "ISO 8601 date (YYYY-MM-DD, whole UTC day) or datetime (YYYY-MM-DDTHH:MM:SSZ). "
    "URL-encode '+' in a timezone offset as %2B."
)

AUDIT_LIST_PARAMETERS = [
    OpenApiParameter(
        "object_type",
        OpenApiTypes.STR,
        description="Exact object type, case-insensitive (e.g. readinessassessment).",
    ),
    OpenApiParameter("object_id", OpenApiTypes.STR, description="Exact object id."),
    OpenApiParameter(
        "action",
        OpenApiTypes.STR,
        description="Exact action, case-insensitive (e.g. submit, verify, denied).",
    ),
    OpenApiParameter(
        "outcome",
        OpenApiTypes.STR,
        description="Exact outcome, case-insensitive (success, failure, denied).",
    ),
    OpenApiParameter(
        "actor",
        OpenApiTypes.STR,
        description="Actor user id (UUID) or email (case-insensitive).",
    ),
    OpenApiParameter(
        "date_from",
        OpenApiTypes.STR,
        description=f"Events at or after this point. {_DATE_HELP}",
    ),
    OpenApiParameter(
        "date_to",
        OpenApiTypes.STR,
        description=f"Events at or before this point. {_DATE_HELP}",
    ),
]


def parse_date_bound(value, param, *, end_of_day):
    """
    Parse an ISO date or datetime query value into an aware datetime.

    A bare date covers the whole UTC day: date_from starts at 00:00, date_to ends at
    23:59:59.999999. A naive datetime is read as UTC. Anything else is a 400.
    """
    value = value.strip()
    try:
        # Check for a bare date first: on Python 3.11+ parse_datetime() also accepts
        # "YYYY-MM-DD" and returns midnight, which would cut date_to off at 00:00.
        day = parse_date(value)
        if day is not None:
            parsed = datetime.combine(day, time.max if end_of_day else time.min)
        else:
            parsed = parse_datetime(value)
    except ValueError:  # well-formed but impossible, e.g. 2026-02-30
        parsed = None
    if parsed is None:
        raise ValidationError(
            {param: [f"Enter a valid ISO 8601 date or datetime. {_DATE_HELP}"]}
        )
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, UTC)
    return parsed


@extend_schema_view(
    list=extend_schema(
        summary="List Audit Events",
        description=(
            "Newest first (ties broken by id), 25 per page. Platform Admin sees every event. "
            "Commercial Analyst and Reviewer see only business-record events (supplier, product, "
            "evidenceitem, readinessassessment, assessmentevidence, buyerrequirement, and the planned "
            "matching types); login, user and access_control events are Platform Admin only and are "
            "never returned to other roles. Role scoping follows the approved matrix (APR-02)."
        ),
        parameters=AUDIT_LIST_PARAMETERS,
    ),
    retrieve=extend_schema(
        summary="Retrieve Audit Event",
        description=(
            "Same role scoping as the list: a non-admin requesting a login, user or "
            "access_control event gets 404."
        ),
    ),
)
class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    # "-id" breaks timestamp ties so pages never overlap or skip events.
    queryset = AuditEvent.objects.select_related("actor").order_by("-timestamp", "-id")
    serializer_class = AuditEventSerializer
    permission_classes = (RolePermission,)
    policy_resource = "audit_event"
    # Read-only: any other method is answered 405 (RolePermission defers unsupported methods).
    http_method_names = ("get", "head", "options")

    filter_backends = (filters.SearchFilter,)
    search_fields = ("reason", "object_type", "object_id", "action", "actor__email")

    def get_queryset(self):
        qs = super().get_queryset()
        if getattr(
            self, "swagger_fake_view", False
        ):  # OpenAPI generation: no real user
            return qs
        # Role scoping first: list and retrieve both use this queryset, so a hidden event is
        # absent from every filter result and returns 404 by id.
        if not sees_all_audit_events(self.request.user.role):
            qs = qs.filter(object_type__in=BUSINESS_AUDIT_OBJECT_TYPES)
        params = self.request.query_params

        for param in ("object_type", "action", "outcome"):
            value = params.get(param, "").strip()
            if value:
                qs = qs.filter(**{f"{param}__iexact": value})

        object_id = params.get("object_id", "").strip()
        if object_id:
            qs = qs.filter(object_id=object_id)

        actor = params.get("actor", "").strip()
        if actor:
            try:
                qs = qs.filter(actor_id=uuid.UUID(actor))
            except ValueError:
                qs = qs.filter(actor__email__iexact=actor)

        date_from = params.get("date_from", "").strip()
        date_to = params.get("date_to", "").strip()
        start = (
            parse_date_bound(date_from, "date_from", end_of_day=False)
            if date_from
            else None
        )
        end = parse_date_bound(date_to, "date_to", end_of_day=True) if date_to else None
        if start and end and start > end:
            raise ValidationError(
                {"date_to": ["date_to must not be earlier than date_from."]}
            )
        if start:
            qs = qs.filter(timestamp__gte=start)
        if end:
            qs = qs.filter(timestamp__lte=end)

        return qs
