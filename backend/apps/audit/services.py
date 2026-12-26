import logging

from django.core.exceptions import FieldDoesNotExist
from django.db import connection, transaction

from apps.audit.models import AuditEvent

logger = logging.getLogger(__name__)

_OBJECT_TYPE_MAX = AuditEvent._meta.get_field("object_type").max_length
_OBJECT_ID_MAX = AuditEvent._meta.get_field("object_id").max_length

_JSON_SCALARS = (str, int, float, bool, type(None), dict, list)


def record_event(
    actor,
    action,
    obj=None,
    outcome="success",
    reason="",
    changes=None,
    correlation_id="",
    object_type=None,
    object_id=None,
    raise_on_error=None,
):
    """
    Record an append-only audit event.

    The audited object is identified either by a model instance (``obj``) or,
    for events with no model behind them (failed logins, access denials), by an
    explicit ``object_type``/``object_id`` pair. Explicit values take precedence.

    Failure handling (ISSUE-006):
    - ``raise_on_error=None`` (default): raise when called inside ``transaction.atomic()``,
      so the material change rolls back with its missing audit record; outside a
      transaction, log and return ``None``.
    - ``raise_on_error=True`` / ``False``: always raise / always swallow.
    The insert runs in its own savepoint, so a swallowed failure never leaves an
    enclosing PostgreSQL transaction unusable.
    """
    should_raise = (
        connection.in_atomic_block if raise_on_error is None else raise_on_error
    )
    try:
        if object_type is None:
            object_type = (
                obj.__class__.__name__.lower() if obj is not None else "unknown"
            )
        if object_id is None:
            object_id = getattr(obj, "pk", None) if obj is not None else None

        with transaction.atomic():
            return AuditEvent.objects.create(
                actor=actor if (actor and actor.is_authenticated) else None,
                action=action,
                object_type=str(object_type)[:_OBJECT_TYPE_MAX],
                object_id=("" if object_id is None else str(object_id))[
                    :_OBJECT_ID_MAX
                ],
                outcome=outcome,
                reason=reason or "",
                changes=changes or {},
                correlation_id=correlation_id or "",
            )
    except Exception as exc:
        if should_raise:
            raise
        logger.error("Failed to record audit event (action=%s): %s", action, exc)
        return None


def _json_safe(value):
    return value if isinstance(value, _JSON_SCALARS) else str(value)


def capture_field_state(instance, field_names):
    """
    Snapshot the current values of ``field_names`` on ``instance`` before an update.

    Foreign keys are captured as (primary key, display string) so that two related
    records with the same display name still produce a distinguishable diff.
    Many-to-many fields are captured as a sorted list of related primary keys.
    Names that are not model fields (serializer-only aliases) are ignored.
    """
    state = {}
    for name in field_names:
        try:
            field = instance._meta.get_field(name)
        except FieldDoesNotExist:
            continue

        if field.many_to_many:
            pks = (
                getattr(instance, name).values_list("pk", flat=True)
                if instance.pk
                else []
            )
            state[name] = ("m2m", sorted(str(pk) for pk in pks))
        elif field.is_relation:
            related = getattr(instance, name)
            pk = getattr(instance, field.attname)
            state[name] = (
                "fk",
                None if pk is None else str(pk),
                None if related is None else str(related),
            )
        else:
            state[name] = ("value", getattr(instance, name))
    return state


def build_field_diff(before_state, instance):
    """
    Compare a ``capture_field_state`` snapshot with the saved ``instance`` and return
    an audit ``changes`` dict containing only the fields whose value changed.
    """
    after_state = capture_field_state(instance, before_state.keys())
    changes = {}
    for name, before in before_state.items():
        after = after_state.get(name)
        if after is None or before[1:2] == after[1:2]:
            continue

        kind = before[0]
        if kind == "fk":
            changes[name] = {
                "before": before[1],
                "after": after[1],
                "before_display": before[2],
                "after_display": after[2],
            }
        elif kind == "m2m":
            changes[name] = {"before": before[1], "after": after[1]}
        else:
            changes[name] = {
                "before": _json_safe(before[1]),
                "after": _json_safe(after[1]),
            }
    return changes
