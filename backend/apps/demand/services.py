"""
Buyer requirement workflow transitions (v2.2 §8.2, ISSUE-007).

Status changes only through these functions (AGENTS.md §C5: "change state only through
services.py transition functions"), never through PATCH. Each transition locks the row,
checks the allowed-transition table, saves, and writes its audit event in one transaction.
"""

from django.db import transaction

from apps.audit.services import record_event
from apps.demand.models import BuyerRequirement, RequirementStatus
from config.exceptions import InvalidTransition

# v2.2 §8.2. "Ready for Matching -> Draft" (material edit creates a new version) is not
# offered yet: it needs requirement version history (ISSUE-008, Vishal). Closing a Draft
# is not in v2.2 §8.2; open question for Adrika before it is allowed.
ALLOWED_TRANSITIONS = {
    RequirementStatus.DRAFT: {RequirementStatus.READY_FOR_MATCHING},
    RequirementStatus.READY_FOR_MATCHING: {RequirementStatus.CLOSED},
    RequirementStatus.CLOSED: set(),
}


def _label(status):
    return RequirementStatus(status).label


def _check_allowed(requirement, target):
    if target not in ALLOWED_TRANSITIONS.get(requirement.requirement_status, set()):
        raise InvalidTransition(
            f"Cannot move a requirement from '{_label(requirement.requirement_status)}' to '{_label(target)}'."
        )


def transition_requirement(requirement, target, *, actor, action, reason, correlation_id="", gate=None):
    """
    Move ``requirement`` to ``target`` if the table allows it.

    ``gate`` is an optional callable run on the locked row before saving; it raises to block
    the transition (for example the Ready-for-Matching completeness gate). Returns the saved row.
    """
    with transaction.atomic():
        locked = BuyerRequirement.objects.select_for_update().get(pk=requirement.pk)
        _check_allowed(locked, target)
        if gate is not None:
            gate(locked)

        before = locked.requirement_status
        locked.requirement_status = target
        locked.version += 1
        locked.save(update_fields=["requirement_status", "version", "updated_at"])
        record_event(
            actor=actor,
            action=action,
            obj=locked,
            reason=reason,
            changes={"requirement_status": {"before": before, "after": target}},
            correlation_id=correlation_id,
            raise_on_error=True,
        )
    return locked
