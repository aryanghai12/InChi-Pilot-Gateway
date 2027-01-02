"""
Buyer requirement workflow transitions (v2.2 §8.2, ISSUE-007) and the Ready-for-Matching
gate conditions set by BNCS on 14 Dec 2026 (configuration v1.3, NEW-33).

Status changes only through these functions (AGENTS.md §C5: "change state only through
services.py transition functions"), never through PATCH. Each transition locks the row,
checks the allowed-transition table, saves, and writes its audit event in one transaction.

The v1.3 gate helpers below are shared by ``POST mark-ready/`` and by the serializer
(create as Ready, PATCH of a Ready requirement), so no path can bypass them.
"""

import json
import re
from decimal import Decimal, InvalidOperation

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_event
from apps.demand.models import (
    BuyerRequirement,
    BuyerRequirementVersion,
    RequirementStatus,
)
from apps.matching.services.request_builder import preferred_evidence_keys
from apps.registry.controlled_values import (
    APPROVED_LEAD_TIME_UNIT,
    APPROVED_UNITS,
    ProductCategoryCode,
    normalise_lead_time_unit,
    normalise_unit,
)
from apps.registry.dictionary_attributes import attribute_criterion_errors
from apps.registry.models import ProductTypeCode
from config.exceptions import InvalidTransition

# ---------------------------------------------------------------------------------------
# v1.3-C4 / CFG-04 (BNCS, 14 Dec 2026): only Agriculture & Food (AGRICULTURE_FOOD) is active.
# A requirement in an inactive Phase 2 category cannot reach Ready for Matching, and the
# block is recorded with its reason. The rule is decided; the accepted spellings are a
# bridge until Vishal's NEW-04 migration stores the code AGRICULTURE_FOOD (the current
# ProductCategory value is "Agriculture and Food"). Must equal
# apps.matching.schemas.matching_request.ACTIVE_CATEGORY_TOKENS (test_new33 checks it), so
# the Ready gate and the match-run precondition agree.
ACTIVE_CATEGORY_TOKENS = frozenset(
    {"AGRICULTURE_FOOD", "AGRICULTURE_AND_FOOD", "AGRI_FOOD"}
)
_CATEGORY_SEPARATORS = re.compile(r"[\s\-/&]+")

# APR-16 (BNCS, 23 Dec 2026): the approved reason text for an inactive-category block.
INACTIVE_CATEGORY_REASON = "Category is not active for the MVP demonstration (Phase 2)."

# ---------------------------------------------------------------------------------------
# v1.3-C3 / CFG-01 / APR-15 (BNCS, 23 Dec 2026; NEW-34): every mandatory evidence criterion
# states two separate things, or the requirement cannot reach Ready for Matching:
#   * "verification": the assurance level, "presence" or "source_check" (no default);
#   * "declaration_permitted": an explicit true or false. It never replaces "verification",
#     and "source_check" with true is refused (CFG-01).
# The keys mirror apps/matching/services/request_builder.py; a rename to "assurance_level"
# waits for BNCS approval of dictionary v0.9.2. The message wording stays UNAPPROVED (DEP-13).
EVIDENCE_PRESENCE = "presence"
EVIDENCE_SOURCE_CHECK = "source_check"
EVIDENCE_ASSURANCE_LEVELS = (EVIDENCE_PRESENCE, EVIDENCE_SOURCE_CHECK)
EVIDENCE_CLASSIFICATIONS = ("mandatory", "preferred")
EVIDENCE_TYPE_KEYS = ("evidence_type", "document_type", "document_name")


# ---------------------------------------------------------------------------------------
# CFG-04 (BNCS v1.3 confirmation, 14 Dec 2026): the active product types are CUMIN_SEEDS and
# BLACK_PEPPER (registry.ProductTypeCode, PR #159). A requirement must name one before it can
# reach Ready for Matching. The model allows "" only for legacy rows; the API requires the
# code on create and full update, and this gate keeps legacy blank rows out of matching.
PRODUCT_TYPE_REQUIRED_REASON = "Product type is required for matching: choose CUMIN_SEEDS or BLACK_PEPPER (CFG-04)."


def product_type_code_errors(product_type_code):
    """CFG-04: messages when the requirement names no active product type (empty when valid)."""
    if product_type_code in ProductTypeCode.values:
        return []
    return [PRODUCT_TYPE_REQUIRED_REASON]


def category_token(category):
    """Spelling-independent token, e.g. "Agriculture & Food" -> "AGRICULTURE_FOOD"."""
    return _CATEGORY_SEPARATORS.sub("_", str(category or "").strip().upper()).strip("_")


def category_is_active(category):
    """v1.3-C4: is this the active MVP category (any accepted spelling)?"""
    return category_token(category) in ACTIVE_CATEGORY_TOKENS


def inactive_category_reason(category):
    """The recorded block reason for an inactive category, or None when the category is active."""
    if category_is_active(category):
        return None
    return INACTIVE_CATEGORY_REASON


def _normalised_verification(value):
    return str(value).strip().lower().replace("-", "_").replace(" ", "_")


def _evidence_entry_errors(entry):
    """Problems with one required_evidence entry (empty list when it is acceptable)."""
    if not isinstance(entry, dict):
        return [
            (
                "must be an object with an evidence type, 'verification' and "
                "'declaration_permitted', not a plain value."
            )
        ]

    problems = []
    if not any(
        isinstance(entry.get(key), str) and entry[key].strip()
        for key in EVIDENCE_TYPE_KEYS
    ):
        problems.append(
            "must name the evidence type (evidence_type, document_type or document_name)."
        )

    if (
        "classification" in entry
        and entry["classification"] not in EVIDENCE_CLASSIFICATIONS
    ):
        problems.append("classification must be 'mandatory' or 'preferred'.")
    if "is_mandatory" in entry and not isinstance(entry["is_mandatory"], bool):
        problems.append("is_mandatory must be true or false.")
    if (
        entry.get("classification") == "mandatory"
        and entry.get("is_mandatory") is False
    ):
        problems.append("classification 'mandatory' contradicts is_mandatory false.")
    if entry.get("classification") == "preferred" and entry.get("is_mandatory") is True:
        problems.append("classification 'preferred' contradicts is_mandatory true.")

    verification = entry.get("verification")
    level = None
    if verification is not None:
        level = (
            _normalised_verification(verification)
            if isinstance(verification, str)
            else None
        )
        if level not in EVIDENCE_ASSURANCE_LEVELS:
            problems.append("verification must be 'presence' or 'source_check'.")
            level = None

    # APR-15: when the key is sent it must be a real boolean (null, "yes" or 1 are refused).
    declaration_sent = "declaration_permitted" in entry
    declaration = entry.get("declaration_permitted")
    if declaration_sent and not isinstance(declaration, bool):
        problems.append("declaration_permitted must be true or false.")
    if declaration is True and level == EVIDENCE_SOURCE_CHECK:
        problems.append(
            "a source-check criterion cannot also permit a self-declaration (CFG-01)."
        )

    # Same reading as request_builder._evidence: mandatory unless explicitly preferred.
    mandatory = (
        entry.get("classification") != "preferred"
        and entry.get("is_mandatory") is not False
    )
    if mandatory:
        if verification is None:
            problems.append(
                "mandatory evidence must state its assurance level in 'verification' "
                "('presence' or 'source_check'); 'declaration_permitted' never replaces "
                "it (APR-15)."
            )
        if not declaration_sent:
            problems.append(
                "mandatory evidence must state 'declaration_permitted' as true or false "
                "(APR-15)."
            )
    return problems


def required_evidence_errors(required_evidence):
    """v1.3-C3 / CFG-01 messages for required_evidence (empty list when it may reach Ready)."""
    if required_evidence in (None, ""):
        return []
    if not isinstance(required_evidence, list):
        return ["required_evidence must be a list of evidence criteria."]
    return [
        f"Evidence criterion {position}: {problem}"
        for position, entry in enumerate(required_evidence, start=1)
        for problem in _evidence_entry_errors(entry)
    ]


# ---------------------------------------------------------------------------------------
# ISSUE-046: one documented criteria format (docs/ai/MATCHING_CONTRACT.md §6). An entry is
# either readable text, which a Reviewer judges, or a structured comparison the engine knows.
# Must equal the engine's vocabulary (test_criteria_validation checks it).
CRITERION_TEXT_KEYS = ("name", "text", "description", "document_name", "label")
_CODE_OPERATORS = frozenset({"equals", "not_equals", "in"})
_NUMBER_OPERATORS = frozenset({"equals", "lte", "gte"})
CRITERION_OPERATORS = {
    "product_category": _CODE_OPERATORS,
    "origin_country": _CODE_OPERATORS,
    "supplier_country": _CODE_OPERATORS,
    "moq": _NUMBER_OPERATORS,
    "capacity": _NUMBER_OPERATORS,
    "lead_time": _NUMBER_OPERATORS,
    "price_min": _NUMBER_OPERATORS,
    "price_max": _NUMBER_OPERATORS,
}
# CFG-10: export-market and language conditions are preferences, never mandatory.
PREFERENCE_ONLY_KEYS = frozenset({"origin_country", "supplier_country"})
PREFERENCE_ONLY_PREFIXES = ("export.", "language.")
MANUAL_REVIEW_OPERATOR = "manual_review"
_PREFIXED_OPERATORS = _CODE_OPERATORS | _NUMBER_OPERATORS | {"between"}
# The engine's size limits (test_criteria_validation checks that they are equal).
MAX_CRITERIA = 50
MAX_CRITERION_KEY_LENGTH = 100
MAX_CRITERION_VALUE_CHARS = 4000
MAX_CRITERION_VALUE_DEPTH = 4


def _token(value):
    if not isinstance(value, str):
        return ""
    return _CATEGORY_SEPARATORS.sub("_", value.strip().upper()).strip("_")


def _is_number(raw):
    if isinstance(raw, bool) or raw is None:
        return False
    try:
        return Decimal(str(raw)).is_finite()
    except InvalidOperation:
        return False


def _is_category_code(raw):
    return (
        _token(raw) in ACTIVE_CATEGORY_TOKENS
        or _token(raw) in ProductCategoryCode.values
    )


def _is_letters(raw, length):
    return isinstance(raw, str) and bool(
        re.fullmatch(f"[A-Z]{{{length}}}", raw.strip().upper())
    )


def _depth(value):
    if isinstance(value, dict):
        value = list(value.values())
    elif not isinstance(value, list):
        return 0
    return 1 + max((_depth(item) for item in value), default=0)


def _code_value_errors(key, operator, raw):
    items = raw if operator == "in" and isinstance(raw, list) else [raw]
    if key == "product_category":
        valid, expected = _is_category_code, "an approved category code"
    else:
        valid, expected = (
            lambda item: _is_letters(item, 2),
            "a two-letter country code (CFG-12)",
        )
    if not items or not all(valid(item) for item in items):
        return [f"the value of '{key}' must be {expected}."]
    return []


def _number_value_errors(key, value):
    problems = []
    if not _is_number(value["value"]):
        problems.append(f"the value of '{key}' must be a number.")
    if key == "lead_time":
        if normalise_lead_time_unit(value.get("unit")) != APPROVED_LEAD_TIME_UNIT:
            problems.append("the unit of 'lead_time' must be DAYS (CFG-09).")
        return problems
    if key in ("price_min", "price_max"):
        if not _is_letters(value.get("currency"), 3):
            problems.append(f"'{key}' needs a three-letter 'currency' (CFG-07).")
        if not _token(value.get("basis")):
            problems.append(f"'{key}' needs a price 'basis' (CFG-07).")
        unit_key = "price_unit"
    else:
        unit_key = "unit"
    unit = value.get(unit_key)
    if not isinstance(unit, str) or normalise_unit(unit) not in APPROVED_UNITS:
        problems.append(f"'{key}' needs an approved '{unit_key}' (CFG-03).")
    if key == "capacity" and _token(value.get("period") or "MONTH") not in (
        "MONTH",
        "MONTHLY",
        "PER_MONTH",
    ):
        problems.append("the period of 'capacity' must be MONTH (CFG-08).")
    return problems


def _prefixed_value_errors(key, operator, raw):
    """`export.*` and `language.*` preferences."""
    if operator not in _PREFIXED_OPERATORS:
        return [f"operator '{operator}' is not supported for '{key}'."]
    if operator in ("lte", "gte"):
        return [] if _is_number(raw) else [f"the value of '{key}' must be a number."]
    if operator == "between":
        if (
            isinstance(raw, list)
            and len(raw) == 2
            and all(_is_number(item) for item in raw)
            and Decimal(str(raw[0])) <= Decimal(str(raw[1]))
        ):
            return []
        return [f"the value of '{key}' must be [minimum, maximum]."]
    items = raw if operator == "in" and isinstance(raw, list) else [raw]
    if items and all(
        (isinstance(item, str) and item.strip())
        or isinstance(item, bool)
        or (isinstance(item, (int, float)) and _is_number(item))
        for item in items
    ):
        return []
    return [f"the value of '{key}' must be text or a number."]


def _structured_criterion_errors(key, operator, value, preferred):
    if not isinstance(operator, str) or not isinstance(value, dict):
        return ["needs an 'operator' and a 'value' object."]
    if operator == MANUAL_REVIEW_OPERATOR:
        return []
    if key.startswith("spec."):
        return attribute_criterion_errors(key, operator, value)
    if key.startswith(PREFERENCE_ONLY_PREFIXES) or key in PREFERENCE_ONLY_KEYS:
        if not preferred:
            return [f"'{key}' can only be a preference (CFG-10)."]
        if key not in PREFERENCE_ONLY_KEYS and not key.endswith("."):
            if "value" not in value:
                return ["needs a 'value' entry."]
            return _prefixed_value_errors(key, operator, value["value"])
    if key not in CRITERION_OPERATORS:
        return [f"'{key}' is not a supported criterion."]
    if operator not in CRITERION_OPERATORS[key]:
        return [f"operator '{operator}' is not supported for '{key}'."]
    if "value" not in value:
        return ["needs a 'value' entry."]
    if CRITERION_OPERATORS[key] is _CODE_OPERATORS:
        return _code_value_errors(key, operator, value["value"])
    return _number_value_errors(key, value)


def _criterion_entry_errors(entry, preferred):
    if not isinstance(entry, dict):
        return ["must be an object."]
    key_name = "preference_key" if preferred else "criterion_key"
    key = entry.get(key_name)
    if key is not None:
        if not isinstance(key, str) or not key.strip():
            return [f"'{key_name}' must be text."]
        if len(key) > MAX_CRITERION_KEY_LENGTH:
            return [f"'{key_name}' is longer than {MAX_CRITERION_KEY_LENGTH}."]
        if _token(key) == "PRODUCT_TYPE_CODE":
            return ["the product type is set on the requirement, not as a criterion."]
        value = entry.get("value")
        operator = entry.get("operator")
        if (
            _depth(value) > MAX_CRITERION_VALUE_DEPTH
            or len(json.dumps(value, default=str)) > MAX_CRITERION_VALUE_CHARS
        ):
            return ["the 'value' object is too large."]
        if preferred and isinstance(value, dict):
            operator = value.get("operator")
            if operator is None and str(value.get("text") or "").strip():
                return []
        return _structured_criterion_errors(key, operator, value, preferred)
    if any(
        isinstance(entry.get(name), str) and entry[name].strip()
        for name in CRITERION_TEXT_KEYS
    ):
        return []
    return [f"needs a readable 'name' or a '{key_name}'."]


def _repeated_keys(entries, preferred):
    """Keys used more than once. Text entries get the key that request_builder gives them."""
    key_name, text_key = (
        ("preference_key", "free_text")
        if preferred
        else ("criterion_key", "manual_review")
    )
    seen, repeated = set(), []
    for position, entry in enumerate(entries, start=1):
        key = entry.get(key_name) if isinstance(entry, dict) else None
        if not isinstance(key, str):
            key = f"{text_key}_{position}"
        if key in seen and key not in repeated:
            repeated.append(key)
        seen.add(key)
    return repeated


def evidence_preference_errors(preferred_criteria, required_evidence):
    """
    Preferences whose key the engine also makes from a preferred evidence entry. Both together
    fail the run, although each is valid alone.
    """
    if not isinstance(preferred_criteria, list):
        return {}
    used = {
        entry["preference_key"]
        for entry in preferred_criteria
        if isinstance(entry, dict) and isinstance(entry.get("preference_key"), str)
    }
    repeated = sorted(used & preferred_evidence_keys(required_evidence))
    if not repeated:
        return {}
    return {
        "preferred_criteria": [
            f"'{key}' is already preferred in required_evidence. Keep only one of them."
            for key in repeated
        ]
    }


def requirement_criteria_errors(requirement):
    """All criteria errors of a stored requirement."""
    errors = criteria_errors(
        requirement.mandatory_criteria, requirement.preferred_criteria
    )
    for field, messages in evidence_preference_errors(
        requirement.preferred_criteria, requirement.required_evidence
    ).items():
        errors.setdefault(field, []).extend(messages)
    return errors


def criteria_errors(mandatory_criteria, preferred_criteria):
    """Field errors for the two criteria lists (empty when both are valid)."""
    errors = {}
    for field, entries, preferred in (
        ("mandatory_criteria", mandatory_criteria, False),
        ("preferred_criteria", preferred_criteria, True),
    ):
        if entries in (None, ""):
            continue
        if not isinstance(entries, list):
            errors[field] = ["Send a list of criteria."]
            continue
        if len(entries) > MAX_CRITERIA:
            errors[field] = [f"Send at most {MAX_CRITERIA} criteria."]
            continue
        problems = [
            f"Criterion {position}: {problem}"
            for position, entry in enumerate(entries, start=1)
            for problem in _criterion_entry_errors(entry, preferred)
        ]
        problems += [
            f"'{key}' is used more than once. Send one entry per key."
            for key in _repeated_keys(entries, preferred)
        ]
        if problems:
            errors[field] = problems
    return errors


def ready_gate_errors(product_category, required_evidence, product_type_code):
    """
    The v1.3 Ready-for-Matching conditions as field errors: C4 (active category) under
    ``product_category``, CFG-04 (active product type) under ``product_type_code`` and C3
    (evidence assurance level) under ``required_evidence``.
    """
    errors = {}
    reason = inactive_category_reason(product_category)
    if reason:
        errors["product_category"] = [reason]
    product_type = product_type_code_errors(product_type_code)
    if product_type:
        errors["product_type_code"] = product_type
    evidence = required_evidence_errors(required_evidence)
    if evidence:
        errors["required_evidence"] = evidence
    return errors


class ReadyGateBlocked(ValidationError):
    """
    400 validation_error from the Ready gate. Remembers an inactive-category block, and the
    category read from the locked row, so the denied audit event records what was checked.
    """

    def __init__(self, detail, inactive_reason=None, category=None):
        super().__init__(detail)
        self.inactive_reason = inactive_reason
        self.category = category


def check_ready_gate(requirement):
    """
    Full Ready-for-Matching gate on a saved row: the BUY-032 completeness checks
    (``evaluate_readiness``) plus v1.3-C3, C4 and the CFG-04 product type. Raises ``ReadyGateBlocked`` with every
    reason in ``blocking_reasons`` and the v1.3 field errors alongside.
    """
    _, reasons = requirement.evaluate_readiness()
    errors = ready_gate_errors(
        requirement.product_category,
        requirement.required_evidence,
        requirement.product_type_code,
    )
    # An invalid stored buyer input blocks readiness (BNCS, 31 Dec 2026, record §2).
    errors.update(requirement_criteria_errors(requirement))
    if reasons or errors:
        blocking = list(reasons) + [
            message for messages in errors.values() for message in messages
        ]
        raise ReadyGateBlocked(
            {"blocking_reasons": blocking, **errors},
            inactive_reason=inactive_category_reason(requirement.product_category),
            category=requirement.product_category,
        )


# v2.2 §8.2. "Ready for Matching -> Draft" happens only through a material edit (see
# edit_returns_to_draft, ISSUE-008); there is no endpoint for it. Closing a Draft is not in
# v2.2 §8.2; open question for Adrika before it is allowed.
ALLOWED_TRANSITIONS = {
    RequirementStatus.DRAFT: {RequirementStatus.READY_FOR_MATCHING},
    RequirementStatus.READY_FOR_MATCHING: {
        RequirementStatus.DRAFT,
        RequirementStatus.CLOSED,
    },
    RequirementStatus.CLOSED: set(),
}

# ISSUE-042 (Adrika, 24 Dec 2026): only these can be edited without returning a Ready
# requirement to Draft. Every other field counts, so a field added later cannot be missed.
NON_MATERIAL_FIELDS = frozenset({"owner", "requirement_notes", "version"})


def _differs(before, after):
    if isinstance(before, (dict, list)) or isinstance(after, (dict, list)):
        # Compared as JSON, because Python treats 1 and True as equal.
        return json.dumps(before, sort_keys=True) != json.dumps(after, sort_keys=True)
    return before != after


def edit_returns_to_draft(requirement, values):
    """Does saving ``values`` change a Ready requirement in a way that needs a new check?"""
    return (
        requirement.requirement_status == RequirementStatus.READY_FOR_MATCHING
        and any(
            _differs(getattr(requirement, name), value)
            for name, value in values.items()
            if name not in NON_MATERIAL_FIELDS
        )
    )


def _label(status):
    return RequirementStatus(status).label


def _check_allowed(requirement, target):
    if target not in ALLOWED_TRANSITIONS.get(requirement.requirement_status, set()):
        raise InvalidTransition(
            f"Cannot move a requirement from '{_label(requirement.requirement_status)}' to '{_label(target)}'."
        )


def transition_requirement(
    requirement, target, *, actor, action, reason, correlation_id="", gate=None
):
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
        BuyerRequirementVersion.record(locked)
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


def mark_requirement_ready(requirement, *, actor, correlation_id=""):
    """
    Draft -> Ready for Matching (v2.2 §8.2) through the full gate (``check_ready_gate``).

    The transition table is checked first, so a Closed or already-Ready requirement gets
    400 ``invalid_transition`` and no block is recorded. When the gate blocks a Draft in an
    inactive category (v1.3-C4), the rolled-back transition leaves the row unchanged and a
    ``denied`` audit event with the reason is written afterwards, in its own transaction, so
    the record survives the 400 response.
    """
    try:
        return transition_requirement(
            requirement,
            RequirementStatus.READY_FOR_MATCHING,
            actor=actor,
            action="mark_ready",
            reason=f"Requirement {requirement.requirement_title or requirement.id} transitioned to Ready for Matching.",
            correlation_id=correlation_id,
            gate=check_ready_gate,
        )
    except ReadyGateBlocked as blocked:
        if blocked.inactive_reason:
            record_event(
                actor=actor,
                action="mark_ready",
                obj=requirement,
                outcome="denied",
                reason=blocked.inactive_reason,
                changes={
                    # The category the gate read on the locked row, not the pre-lock copy.
                    "product_category": blocked.category,
                    "requirement_status": {
                        "before": requirement.requirement_status,
                        "after": requirement.requirement_status,
                    },
                },
                correlation_id=correlation_id,
                raise_on_error=True,
            )
        raise
