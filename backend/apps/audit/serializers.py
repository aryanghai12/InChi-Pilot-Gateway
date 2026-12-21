"""M10 Audit history read serializers (IF-06 read side, Baseline v2.2 SCR-07)."""

from rest_framework import serializers

from apps.audit.models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    """
    Read-only view of one append-only audit event.

    Only the actor's id, email and role are exposed, never other account fields.
    record_event() never stores passwords, hashes or tokens (M10-AC3).

    user_email, event_type and summary are read-only compatibility aliases for the
    existing frontend reports page (AuditEventItem): user_email = actor_email,
    event_type = "<object_type>.<action>", summary = reason.
    """

    actor_email = serializers.EmailField(
        source="actor.email", read_only=True, allow_null=True
    )
    actor_role = serializers.CharField(
        source="actor.role", read_only=True, allow_null=True
    )
    user_email = serializers.EmailField(
        source="actor.email", read_only=True, allow_null=True
    )
    event_type = serializers.SerializerMethodField()
    summary = serializers.CharField(source="reason", read_only=True)

    class Meta:
        model = AuditEvent
        fields = (
            "id",
            "timestamp",
            "actor",
            "actor_email",
            "actor_role",
            "action",
            "object_type",
            "object_id",
            "outcome",
            "reason",
            "changes",
            "correlation_id",
            "user_email",
            "event_type",
            "summary",
        )
        read_only_fields = fields

    def get_event_type(self, obj) -> str:
        return f"{obj.object_type}.{obj.action}" if obj.object_type else obj.action
