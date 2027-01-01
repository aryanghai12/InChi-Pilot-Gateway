"""
Deterministic Mandatory Rules (Baseline v2.2 §9.2 rules 2–9, §9.3 result logic).

Rule 1 (requirement gate) runs in services/matching_pipeline.py before any
candidate is evaluated. This module evaluates, in order:

    2 Category fit ........... always: the requirement's category vs the product's.
      Product type ........... BNCS Q5 exact-match gate, for a category with approved product
                               types: missing, unrecognised or different gives FAIL.
    3 Technical specification  configured `spec.*` attributes; free text alone is Unknown.
    4 Quantity and capacity .. monthly capacity vs the one-month quantity, same unit (CFG-08).
    5 MOQ .................... requested quantity >= supplier MOQ, same unit only.
    6 Lead time and delivery . when the buyer sets a maximum; whole calendar days only (CFG-09).
    7 Required evidence ...... presence or source check; declaration only if permitted (CFG-01).
    8 Commercial fit ......... supplier price range vs buyer maximum (CFG-07).
    9 Export and language .... never mandatory in the MVP (CFG-10); preferences only.
    - Free-text mandatory criteria: always Unknown (a reviewer resolves them).

Findings are PASS, UNKNOWN or FAIL. Unknown is never a pass. CFG-02: only a
structured, comparable contradiction gives FAIL. Missing data, free text,
incompatible units or periods and non-comparable values give UNKNOWN, and are
never turned into a Reviewer-confirmed failure. Nothing is converted (AC-16,
AC-17, CFG-03). The one exception is the product type gate: BNCS (Q5) decided that a
missing or mismatched product_type_code gives NOT_ELIGIBLE, so it is FAIL, never UNKNOWN.
The §9.3 result is computed by schemas.result.result_for().

A structurally invalid configured criterion (unknown key, unsupported operator,
bad value) fails the run with a validation error instead of being guessed.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Rules v2.2-rules-r6: D-21 (30 Nov 2026), the BNCS CFG directions
(docs/ai/BNCS_CFG_DIRECTIONS.md) confirmed in configuration v1.3, the BNCS Q5
product type gate (December 2026), the APR-43 clarification 1 on several documents
of one evidence type (BNCS, 25 Dec 2026) and APR-15 (BNCS, 23 Dec 2026): permitting a
declaration never sets the assurance level.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from ai_matching.core.constants import (
    DICTIONARY_EXTRANEOUS_MATTER_FORMS,
    DICTIONARY_PACKAGING_TYPE_CODES,
    DICTIONARY_PCT_MAX,
    DICTIONARY_PCT_MIN,
    DICTIONARY_PCT_UNIT,
    DICTIONARY_PRODUCT_FORM_CODES,
    LAB_REPORT_MAX_AGE_DAYS,
    LEAD_TIME_UNIT_DAYS,
    MANUAL_REVIEW_OPERATOR,
    MONTHLY_CAPACITY_PERIOD,
    PRODUCT_TYPE_CODE_KEY,
    PRODUCT_TYPE_CODES_BY_CATEGORY,
    REASON_EVIDENCE_EXPIRED,
    REASON_EVIDENCE_SCOPE_MISMATCH,
    REASON_MISSING_EVIDENCE,
    REASON_PRODUCT_TYPE_MISMATCH,
    REASON_PRODUCT_TYPE_MISSING,
    REASON_UNIT_MISMATCH,
    REASON_VALUE_INVALID,
    REASON_VALUE_MATCH,
    REASON_VALUE_MISMATCH,
    REASON_VALUE_MISSING,
    RECEIVED_UNVERIFIED_EVIDENCE_CONDITIONS,
    SOURCE_CHECKED_EVIDENCE_CONDITIONS,
    CriterionOutcome,
    EvidenceCondition,
    EvidenceVerification,
    MatchingRule,
)
from ai_matching.core.exceptions import InvalidRequestError, RequirementIncompleteError
from ai_matching.services.preprocessing import (
    EvidenceRequirement,
    NormalisedCode,
    PreparedEvidence,
    PreparedRequirement,
    _token,
    category_list,
    normalise_capacity_period,
    normalise_category,
    normalise_country,
    normalise_currency,
    normalise_lead_time_unit,
    normalise_price_basis,
    normalise_quantity_unit,
    normalise_text,
)

# ---------------------------------------------------------------------------
# Comparison vocabulary for configured criteria (docs/ai/MATCHING_CONTRACT.md §6)
# ---------------------------------------------------------------------------

CODE, MEASURED, MONEY, ATTRIBUTE = "code", "measured", "money", "attribute"

OPERATORS: dict[str, frozenset[str]] = {
    CODE: frozenset({"equals", "not_equals", "in"}),
    MEASURED: frozenset({"equals", "lte", "gte"}),
    MONEY: frozenset({"equals", "lte", "gte"}),
    ATTRIBUTE: frozenset({"equals", "not_equals", "in", "lte", "gte", "between"}),
}

# Attribute criteria compare the candidate's declared_attributes[<criterion_key>].
# When MATCHING_DICTIONARY_ENABLED is active (NEW-54, APR-14), only the four
# conditionally approved non-grade v0.9.2 attributes are permitted.
ATTRIBUTE_PREFIXES: dict[str, MatchingRule] = {
    "spec.": MatchingRule.TECHNICAL_SPECIFICATION,
    "export.": MatchingRule.EXPORT_LANGUAGE,
    "language.": MatchingRule.EXPORT_LANGUAGE,
}

APPROVED_DICTIONARY_ATTRIBUTES: dict[
    str, tuple[str, frozenset[str], str | None, frozenset[str] | None]
] = {
    "spec.product_form": (
        "code",
        frozenset({"equals", "in"}),
        None,
        DICTIONARY_PRODUCT_FORM_CODES,
    ),
    "spec.packaging_type": (
        "code",
        frozenset({"equals", "in"}),
        None,
        DICTIONARY_PACKAGING_TYPE_CODES,
    ),
    "spec.moisture_content": (
        "pct_mass",
        frozenset({"equals", "lte", "gte", "between"}),
        DICTIONARY_PCT_UNIT,
        None,
    ),
    "spec.extraneous_matter": (
        "pct_mass",
        frozenset({"equals", "lte", "gte", "between"}),
        DICTIONARY_PCT_UNIT,
        None,
    ),
}


@dataclass(frozen=True)
class FieldSpec:
    """How a configured field criterion maps onto normalised candidate values."""

    kind: str
    rule: MatchingRule
    value_key: str
    unit_key: str | None = None
    period_key: str | None = None
    normalise: Callable[[str], str | None] | None = None


def _code_of(normaliser) -> Callable[[str], str | None]:
    return lambda raw: normaliser(raw).code


FIELD_REGISTRY: dict[str, FieldSpec] = {
    "product_category": FieldSpec(
        CODE,
        MatchingRule.CATEGORY_FIT,
        "product_category",
        normalise=_code_of(normalise_category),
    ),
    "origin_country": FieldSpec(
        CODE,
        MatchingRule.EXPORT_LANGUAGE,
        "origin_country",
        normalise=_code_of(normalise_country),
    ),
    "supplier_country": FieldSpec(
        CODE,
        MatchingRule.EXPORT_LANGUAGE,
        "supplier_country",
        normalise=_code_of(normalise_country),
    ),
    "moq": FieldSpec(MEASURED, MatchingRule.MOQ, "moq_value", unit_key="moq_unit"),
    "capacity": FieldSpec(
        MEASURED,
        MatchingRule.QUANTITY_CAPACITY,
        "capacity_quantity",
        unit_key="capacity_unit",
        period_key="capacity_period",
    ),
    "lead_time": FieldSpec(
        MEASURED,
        MatchingRule.LEAD_TIME_DELIVERY,
        "lead_time_value",
        unit_key="lead_time_unit",
    ),
    "price_min": FieldSpec(
        MONEY, MatchingRule.COMMERCIAL_FIT, "price_min", unit_key="currency"
    ),
    "price_max": FieldSpec(
        MONEY, MatchingRule.COMMERCIAL_FIT, "price_max", unit_key="currency"
    ),
}

_UNIT_NORMALISERS: dict[str, Callable[[str], str | None]] = {
    "moq": _code_of(normalise_quantity_unit),
    "capacity": _code_of(normalise_quantity_unit),
    "lead_time": _code_of(normalise_lead_time_unit),
    "price_min": _code_of(normalise_currency),
    "price_max": _code_of(normalise_currency),
}


@dataclass(frozen=True)
class ParsedCriterion:
    """A validated configured criterion ready for evaluation."""

    rule: MatchingRule
    criterion_key: str
    operator: str
    field: FieldSpec | None = None  # None for attribute and free-text criteria
    target: Any = None  # str | tuple | Decimal | (Decimal, Decimal)
    unit: str | None = None
    period: str | None = None
    basis: str | None = None
    description: str = ""
    price_unit: str | None = None

    @property
    def is_free_text(self) -> bool:
        return self.operator == MANUAL_REVIEW_OPERATOR


@dataclass(frozen=True)
class Finding:
    rule: MatchingRule
    criterion_key: str
    outcome: CriterionOutcome
    detail: str
    reason_code: str | None = None


@dataclass(frozen=True)
class EvidenceNote:
    """Which evidence condition affected a finding (v2.2 §9.4)."""

    evidence_type: str
    condition: str


@dataclass(frozen=True)
class CandidateEvaluation:
    findings: tuple[Finding, ...]
    evidence_notes: tuple[EvidenceNote, ...]


# ---------------------------------------------------------------------------
# Parsing / validation of configured criteria
# ---------------------------------------------------------------------------


def _invalid(path: str, message: str) -> InvalidRequestError:
    return InvalidRequestError(
        "A matching criterion is invalid.", field_errors={path: [message]}
    )


def _decimal(raw: Any, path: str) -> Decimal:
    if isinstance(raw, bool) or raw is None:
        raise _invalid(path, "A numeric 'value' is required.")
    try:
        value = Decimal(str(raw))
    except InvalidOperation as exc:
        raise _invalid(path, "'value' must be a number.") from exc
    if not value.is_finite():
        raise _invalid(path, "'value' must be finite.")
    return value


def _as_decimal(raw: Any) -> Decimal | None:
    """Lenient numeric reading of a candidate value; None when it is not a finite number."""
    if isinstance(raw, bool) or raw is None:
        return None
    try:
        value = Decimal(str(raw))
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def refuse_product_type_key(key: str, path: str) -> None:
    """
    BNCS Q5: product_type_code is a built-in exact-match gate read from the requirement and the
    product. It can never be configured as a mandatory criterion or a preference.
    """
    if _token(key) == PRODUCT_TYPE_CODE_KEY.upper():
        raise _invalid(
            path,
            "product_type_code is an exact-match eligibility gate set on the requirement (BNCS Q5); "
            "it cannot be configured as a criterion or a preference.",
        )


def _attribute_rule(criterion_key: str) -> MatchingRule | None:
    for prefix, rule in ATTRIBUTE_PREFIXES.items():
        if criterion_key.startswith(prefix) and len(criterion_key) > len(prefix):
            return rule
    return None


def _has_at_most_one_decimal(value: Decimal) -> bool:
    exp = value.normalize().as_tuple().exponent
    return not (isinstance(exp, int) and exp < -1)


def _pct_mass_decimal(raw: Any, path: str) -> Decimal:
    value = _decimal(raw, path)
    if value < DICTIONARY_PCT_MIN or value > DICTIONARY_PCT_MAX:
        raise _invalid(
            path,
            f"Percentage '{path}' must be between {DICTIONARY_PCT_MIN} and {DICTIONARY_PCT_MAX}.",
        )
    if not _has_at_most_one_decimal(value):
        raise _invalid(
            path,
            f"Percentage '{path}' must have at most 1 decimal place (no rounding).",
        )
    return value


def _parse_dictionary_attribute(
    rule: MatchingRule, key: str, operator: str, value: dict[str, Any], path: str
) -> ParsedCriterion:
    spec = APPROVED_DICTIONARY_ATTRIBUTES.get(key)
    if spec is None:
        raise _invalid(
            path,
            f"Attribute '{key}' is not an approved active dictionary v0.9.2 key "
            "(grade, foreign matter and unapproved keys are refused).",
        )
    kind, allowed_ops, required_unit, allowed_codes = spec
    if operator not in allowed_ops:
        raise _invalid(
            path,
            f"Operator '{operator}' is not supported for dictionary attribute '{key}'.",
        )
    if not isinstance(value, dict) or "value" not in value:
        raise _invalid(path, "Criterion value must be an object with a 'value' entry.")
    raw = value["value"]
    unit = _token(str(value["unit"])) if value.get("unit") else None

    if kind == "pct_mass":
        if unit != required_unit:
            raise _invalid(
                path,
                f"Unit for '{key}' must be '{required_unit}' (no conversion).",
            )
        if operator == "between":
            if not isinstance(raw, list) or len(raw) != 2:
                raise _invalid(path, "'between' expects 'value' as [minimum, maximum].")
            low = _pct_mass_decimal(raw[0], path)
            high = _pct_mass_decimal(raw[1], path)
            if low > high:
                raise _invalid(path, "'between' minimum must not exceed the maximum.")
            return ParsedCriterion(rule, key, operator, target=(low, high), unit=unit)
        return ParsedCriterion(
            rule, key, operator, target=_pct_mass_decimal(raw, path), unit=unit
        )

    items = raw if isinstance(raw, list) else [raw]
    if operator == "equals" and isinstance(raw, list):
        raise _invalid(path, "Operator 'equals' expects a single value.")
    if not items or not all(isinstance(i, str) and i.strip() for i in items):
        raise _invalid(
            path,
            "'value' must be a non-empty code string (or a list for 'in').",
        )
    tokens = tuple(_token(str(i)) for i in items)
    if allowed_codes is not None:
        invalid = [tok for tok in tokens if tok not in allowed_codes]
        if invalid:
            raise _invalid(
                path,
                f"Unsupported code(s) for '{key}': {', '.join(invalid)}.",
            )
    target = tokens if operator == "in" else tokens[0]
    return ParsedCriterion(rule, key, operator, target=target, unit=unit)


def _parse_attribute(
    rule: MatchingRule,
    key: str,
    operator: str,
    value: dict[str, Any],
    path: str,
    *,
    dictionary_enabled: bool = False,
) -> ParsedCriterion:
    if dictionary_enabled and rule == MatchingRule.TECHNICAL_SPECIFICATION:
        return _parse_dictionary_attribute(rule, key, operator, value, path)
    if operator not in OPERATORS[ATTRIBUTE]:
        raise _invalid(
            path, f"Operator '{operator}' is not supported for attribute '{key}'."
        )
    if not isinstance(value, dict) or "value" not in value:
        raise _invalid(path, "Criterion value must be an object with a 'value' entry.")
    raw = value["value"]
    unit = _token(str(value["unit"])) if value.get("unit") else None
    if operator in ("lte", "gte"):
        return ParsedCriterion(
            rule, key, operator, target=_decimal(raw, path), unit=unit
        )
    if operator == "between":
        if not isinstance(raw, list) or len(raw) != 2:
            raise _invalid(path, "'between' expects 'value' as [minimum, maximum].")
        low, high = _decimal(raw[0], path), _decimal(raw[1], path)
        if low > high:
            raise _invalid(path, "'between' minimum must not exceed the maximum.")
        return ParsedCriterion(rule, key, operator, target=(low, high), unit=unit)
    items = raw if isinstance(raw, list) else [raw]
    if operator in ("equals", "not_equals") and isinstance(raw, list):
        raise _invalid(path, f"Operator '{operator}' expects a single value.")
    if not items or not all(
        isinstance(i, (str, int, float, bool)) and str(i).strip() for i in items
    ):
        raise _invalid(
            path,
            "'value' must be a non-empty string, number or boolean (or a list for 'in').",
        )
    numbers = [None if isinstance(i, (str, bool)) else _decimal(i, path) for i in items]
    if all(n is not None for n in numbers):  # numeric equality / membership
        target = tuple(numbers) if operator == "in" else numbers[0]
    else:
        tokens = tuple(_token(str(i)) for i in items)
        target = tokens if operator == "in" else tokens[0]
    return ParsedCriterion(rule, key, operator, target=target, unit=unit)


def parse_criterion(
    criterion_key: str,
    operator: str,
    value: dict[str, Any],
    path: str,
    *,
    dictionary_enabled: bool = False,
) -> ParsedCriterion:
    """Validate one configured criterion against the comparison vocabulary. Raises InvalidRequestError."""
    refuse_product_type_key(criterion_key, path)
    if operator == MANUAL_REVIEW_OPERATOR:
        text = normalise_text(str(value.get("text", "")))[:200]
        return ParsedCriterion(
            MatchingRule.UNSTRUCTURED_CRITERION,
            criterion_key,
            operator,
            description=text,
        )

    attribute_rule = _attribute_rule(criterion_key)
    if attribute_rule is not None:
        return _parse_attribute(
            attribute_rule,
            criterion_key,
            operator,
            value,
            path,
            dictionary_enabled=dictionary_enabled,
        )

    field_spec = FIELD_REGISTRY.get(criterion_key)
    if field_spec is None:
        raise _invalid(path, f"Unsupported criterion key '{criterion_key}'.")
    if operator not in OPERATORS[field_spec.kind]:
        raise _invalid(
            path, f"Operator '{operator}' is not supported for '{criterion_key}'."
        )
    if not isinstance(value, dict) or "value" not in value:
        raise _invalid(path, "Criterion value must be an object with a 'value' entry.")

    raw = value["value"]
    if field_spec.kind in (MEASURED, MONEY):
        unit_raw = value.get("currency" if field_spec.kind == MONEY else "unit", "")
        unit = _UNIT_NORMALISERS[criterion_key](str(unit_raw)) if unit_raw else None
        if unit is None:
            label = "currency" if field_spec.kind == MONEY else "unit"
            raise _invalid(
                path, f"A recognised '{label}' is required for '{criterion_key}'."
            )
        if criterion_key == "lead_time" and unit != LEAD_TIME_UNIT_DAYS:
            raise _invalid(
                path,
                "Lead time must be given in whole calendar days (CFG-09); it is not converted.",
            )
        period = None
        if field_spec.period_key:
            period = normalise_capacity_period(
                str(value.get("period") or MONTHLY_CAPACITY_PERIOD)
            ).code
            if period != MONTHLY_CAPACITY_PERIOD:
                raise _invalid(
                    path, "Capacity is compared as monthly capacity only (CFG-08)."
                )
        basis = price_unit = None
        if field_spec.kind == MONEY:
            basis = normalise_price_basis(str(value.get("basis") or ""))
            price_unit = normalise_quantity_unit(
                str(value.get("price_unit") or "")
            ).code
            if basis is None or price_unit is None:
                raise _invalid(
                    path,
                    f"A 'basis' and a recognised 'price_unit' are required for '{criterion_key}' "
                    "(CFG-07).",
                )
        return ParsedCriterion(
            field_spec.rule,
            criterion_key,
            operator,
            field_spec,
            _decimal(raw, path),
            unit,
            period,
            basis,
            price_unit=price_unit,
        )

    raw_items = raw if isinstance(raw, list) else [raw]
    if operator in ("equals", "not_equals") and isinstance(raw, list):
        raise _invalid(path, f"Operator '{operator}' expects a single value.")
    if not raw_items or not all(
        isinstance(item, str) and item.strip() for item in raw_items
    ):
        raise _invalid(path, "'value' must be a non-empty string or list of strings.")
    normalised = tuple(field_spec.normalise(item) for item in raw_items)
    if any(item is None for item in normalised):
        raise _invalid(
            path, f"'value' contains an unrecognised code for '{criterion_key}'."
        )
    target = normalised if operator == "in" else normalised[0]
    return ParsedCriterion(field_spec.rule, criterion_key, operator, field_spec, target)


def parse_mandatory_criteria(
    criteria: Sequence, *, dictionary_enabled: bool = False
) -> tuple[ParsedCriterion, ...]:
    parsed = []
    for i, c in enumerate(criteria):
        path = f"requirement.mandatory_criteria.{i}"
        criterion = parse_criterion(
            c.criterion_key,
            c.operator,
            c.value,
            path,
            dictionary_enabled=dictionary_enabled,
        )
        if criterion.rule == MatchingRule.EXPORT_LANGUAGE:
            raise _invalid(
                path,
                "No export-market or language criterion is mandatory in the MVP (CFG-10); "
                "record it as a preference instead.",
            )
        parsed.append(criterion)
    keys = [p.criterion_key for p in parsed]
    if len(keys) != len(set(keys)):
        raise _invalid(
            "requirement.mandatory_criteria", "criterion_key values must be unique."
        )
    return tuple(parsed)


# ---------------------------------------------------------------------------
# Rule plan: everything derived from the requirement, validated once per run
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RulePlan:
    category: str
    quantity: Decimal
    quantity_unit: str | None
    max_lead_time: int | None
    max_lead_time_unit: str | None
    target_price_max: Decimal | None
    currency: str | None
    price_basis: str | None
    mandatory_evidence: tuple[EvidenceRequirement, ...]
    configured: tuple[ParsedCriterion, ...] = field(default_factory=tuple)
    price_unit: str | None = None
    delivery_window: tuple[date, date] | None = None
    # BNCS Q5: the required product type; None when the category has no approved product types.
    product_type: str | None = None
    dictionary_enabled: bool = False

    def configured_for(self, rule: MatchingRule) -> tuple[ParsedCriterion, ...]:
        return tuple(c for c in self.configured if c.rule == rule)


def _one_month_after(start: date) -> date:
    """The same day one calendar month later, clamped to the month's last day."""
    year, month = (
        (start.year + 1, 1) if start.month == 12 else (start.year, start.month + 1)
    )
    day = start.day
    while True:
        try:
            return date(year, month, day)
        except ValueError:
            day -= 1


def window_shorter_than_a_month(window: tuple[date, date] | None) -> bool:
    """CFG-08: True when a stated fulfilment window ends before one full calendar month."""
    if window is None:
        return False
    start, end = window
    return end < _one_month_after(start) - timedelta(days=1)


def build_rule_plan(
    requirement: PreparedRequirement,
    mandatory_criteria: Sequence,
    *,
    dictionary_enabled: bool = False,
) -> RulePlan:
    """
    Validate the requirement once (v2.2 §9.1 minimum) and parse its configured criteria.
    A requirement missing a value that every candidate needs cannot be evaluated, so
    the run fails (RequirementIncompleteError) instead of producing results.
    """
    values = requirement.values
    configured = parse_mandatory_criteria(
        mandatory_criteria, dictionary_enabled=dictionary_enabled
    )

    errors: dict[str, list[str]] = {}
    category = values.get("product_category")
    if category is None:
        errors["requirement.product_category"] = [
            "A recognised product category code is required (§9.2 rule 2)."
        ]
    if values.get("quantity_value") is None:
        errors["requirement.quantity_value"] = [
            "A requested quantity is required (§9.2 rules 4 and 5)."
        ]
    has_spec_attributes = any(
        c.rule == MatchingRule.TECHNICAL_SPECIFICATION for c in configured
    )
    if not values.get("specification_text") and not has_spec_attributes:
        errors["requirement.specification_text"] = [
            "A required specification is required (§9.2 rule 3)."
        ]
    product_type, product_type_error = _required_product_type(
        category, values["product_type"]
    )
    if product_type_error:
        errors["requirement.product_type_code"] = [product_type_error]
    if errors:
        raise RequirementIncompleteError(field_errors=errors)

    return RulePlan(
        category=category,
        quantity=Decimal(str(values["quantity_value"])),
        quantity_unit=values.get("quantity_unit"),
        max_lead_time=values.get("required_lead_time_value"),
        max_lead_time_unit=values.get("required_lead_time_unit"),
        target_price_max=values.get("target_price_max"),
        currency=values.get("currency_code"),
        price_basis=values.get("price_basis"),
        mandatory_evidence=values["mandatory_evidence"],
        configured=configured,
        price_unit=values.get("price_unit"),
        delivery_window=(
            (values["delivery_window_start"], values["delivery_window_end"])
            if values.get("delivery_window_start") and values.get("delivery_window_end")
            else None
        ),
        product_type=product_type,
        dictionary_enabled=dictionary_enabled,
    )


def _required_product_type(
    category: str | None, requested: NormalisedCode
) -> tuple[str | None, str | None]:
    """
    BNCS Q5 on the requirement side: (product type to enforce, error message or None).

    A category with approved product types needs one of them; the gate then runs for every
    candidate. A category without any must not name one (there is nothing to compare it with).
    """
    if category is None:  # already refused as a missing category
        return None, None
    allowed = PRODUCT_TYPE_CODES_BY_CATEGORY.get(category)
    if allowed is None:
        if requested.raw:
            return None, f"Category {category} has no approved product types (BNCS Q5)."
        return None, None
    if requested.code in allowed:
        return requested.code, None
    names = " or ".join(sorted(allowed))
    if requested.raw:
        return None, f"The product type is not {names} (BNCS Q5)."
    return (
        None,
        f"A product type ({names}) is required for category {category} (BNCS Q5).",
    )


# ---------------------------------------------------------------------------
# Evaluation helpers
# ---------------------------------------------------------------------------


def _fmt(value: Any) -> str:
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, tuple):
        return ", ".join(_fmt(v) for v in value)
    return str(value)


def _compare(operator: str, actual: Any, target: Any) -> bool:
    if operator == "equals":
        return actual == target
    if operator == "not_equals":
        return actual != target
    if operator == "in":
        return actual in target
    if operator == "lte":
        return actual <= target
    if operator == "gte":
        return actual >= target
    if operator == "between":
        return target[0] <= actual <= target[1]
    raise ValueError(operator)  # unreachable: operators validated at parse time


def _unit_mismatch(
    actual_unit: str | None, required_unit: str | None, what: str
) -> str | None:
    """Reason for Unknown when units are not identical; None when they match. Nothing is converted."""
    if required_unit is None:
        return f"The requirement's unit for the {what} comparison is missing or not a recognised code."
    if actual_unit is None:
        return f"The supplier's {what} has no recognised unit."
    if actual_unit != required_unit:
        return f"Units differ ({actual_unit} vs {required_unit}); no conversion is applied."
    return None


def _extraneous_matter_not_applicable(values: dict[str, Any]) -> str | None:
    """
    AGF-A-005 (dictionary v0.9.2 §6, §7): reason for Unknown when the candidate's product type
    and declared form are not an approved pair; None when they are. Nothing is inferred.
    """
    raw = values.get("declared_attributes", {}).get("spec.product_form")
    if isinstance(raw, dict):
        raw = raw.get("value")
    form = _token(str(raw)) if raw is not None else ""
    product_type = values["product_type"].code
    if form in DICTIONARY_EXTRANEOUS_MATTER_FORMS.get(product_type, frozenset()):
        return None
    return (
        "'spec.extraneous_matter' applies only to whole or cracked cumin and whole black pepper; "
        f"the product is {product_type or 'of no recognised type'} with form "
        f"{form or 'not declared'}."
    )


def evaluate_criterion(
    criterion: ParsedCriterion,
    values: dict[str, Any],
    *,
    dictionary_enabled: bool = False,
) -> Finding:
    """Evaluate one configured criterion (mandatory or preference) against a candidate."""
    key, op, rule = criterion.criterion_key, criterion.operator, criterion.rule

    def result(
        outcome: CriterionOutcome, detail: str, reason_code: str | None = None
    ) -> Finding:
        return Finding(rule, key, outcome, detail[:255], reason_code=reason_code)

    if criterion.is_free_text:
        label = f" ('{criterion.description}')" if criterion.description else ""
        return result(
            CriterionOutcome.UNKNOWN,
            f"Free-text criterion{label} cannot be evaluated automatically; a reviewer must resolve it.",
        )

    if criterion.field is None:  # attribute criterion
        dict_spec = (
            APPROVED_DICTIONARY_ATTRIBUTES.get(key)
            if dictionary_enabled and rule == MatchingRule.TECHNICAL_SPECIFICATION
            else None
        )
        raw = values.get("declared_attributes", {}).get(key)
        if isinstance(raw, dict):
            actual_raw, actual_unit = (
                raw.get("value"),
                (_token(str(raw["unit"])) if raw.get("unit") else None),
            )
        else:
            actual_raw, actual_unit = raw, None
        if actual_raw is None or (
            isinstance(actual_raw, str) and not actual_raw.strip()
        ):
            return result(
                CriterionOutcome.UNKNOWN,
                f"The supplier has not declared '{key}'.",
                reason_code=REASON_VALUE_MISSING if dict_spec else None,
            )
        if dict_spec and key == "spec.extraneous_matter":
            not_applicable = _extraneous_matter_not_applicable(values)
            if not_applicable:
                return result(CriterionOutcome.UNKNOWN, not_applicable)
        if criterion.unit is not None and actual_unit != criterion.unit:
            return result(
                CriterionOutcome.UNKNOWN,
                f"'{key}' unit differs or is missing ({actual_unit or 'none'} vs {criterion.unit}); "
                "no conversion is applied.",
                reason_code=REASON_UNIT_MISMATCH if dict_spec else None,
            )
        numeric_target = isinstance(criterion.target, Decimal) or (
            isinstance(criterion.target, tuple)
            and criterion.target
            and isinstance(criterion.target[0], Decimal)
        )
        if numeric_target:
            actual = _as_decimal(actual_raw)
            if actual is None:
                return result(
                    CriterionOutcome.UNKNOWN,
                    f"Declared '{key}' is not a number, so it cannot be compared.",
                    reason_code=REASON_VALUE_INVALID if dict_spec else None,
                )
            if dict_spec and (
                actual < DICTIONARY_PCT_MIN
                or actual > DICTIONARY_PCT_MAX
                or not _has_at_most_one_decimal(actual)
            ):
                return result(
                    CriterionOutcome.UNKNOWN,
                    f"Declared '{key}' must be between {DICTIONARY_PCT_MIN} and "
                    f"{DICTIONARY_PCT_MAX} with at most 1 decimal place.",
                    reason_code=REASON_VALUE_INVALID,
                )
        else:
            actual = _token(str(actual_raw))
            if dict_spec and dict_spec[3] is not None and actual not in dict_spec[3]:
                return result(
                    CriterionOutcome.UNKNOWN,
                    f"Declared '{key}' code '{actual}' is not in the approved v0.9.2 vocabulary.",
                    reason_code=REASON_VALUE_INVALID,
                )
        unit = f" {criterion.unit}" if criterion.unit else ""
        passed = _compare(op, actual, criterion.target)
        compared_code = REASON_VALUE_MATCH if passed else REASON_VALUE_MISMATCH
        return result(
            CriterionOutcome.PASS if passed else CriterionOutcome.FAIL,
            f"{key} {op} {_fmt(criterion.target)}{unit}: declared {_fmt(actual)}{unit}.",
            reason_code=compared_code if dict_spec else None,
        )

    spec = criterion.field
    actual = values.get(spec.value_key)
    if actual is None:
        return result(
            CriterionOutcome.UNKNOWN, f"Candidate value for '{key}' is unknown."
        )
    if spec.kind in (MEASURED, MONEY):
        actual_unit = values.get(spec.unit_key)
        reason = _unit_mismatch(
            actual_unit, criterion.unit, "currency" if spec.kind == MONEY else key
        )
        if reason:
            return result(CriterionOutcome.UNKNOWN, reason)
        if (
            criterion.period is not None
            and values.get(spec.period_key) != criterion.period
        ):
            return result(
                CriterionOutcome.UNKNOWN,
                f"Capacity period differs or is unknown (required {criterion.period}).",
            )
        if criterion.basis is not None and values.get("price_basis") != criterion.basis:
            return result(
                CriterionOutcome.UNKNOWN,
                f"Price basis differs or is unknown (required {criterion.basis}); prices are not compared.",
            )
        if (
            criterion.price_unit is not None
            and values.get("price_unit") != criterion.price_unit
        ):
            return result(
                CriterionOutcome.UNKNOWN,
                f"Price unit differs or is unknown (required per "
                f"{criterion.price_unit}); prices are not compared.",
            )
        actual = Decimal(str(actual))
    passed = _compare(op, actual, criterion.target)
    unit = f" {criterion.unit}" if criterion.unit else ""
    return result(
        CriterionOutcome.PASS if passed else CriterionOutcome.FAIL,
        f"{key} {op} {_fmt(criterion.target)}{unit}: candidate value {_fmt(actual)}{unit}.",
    )


# ---------------------------------------------------------------------------
# Evidence (v2.2 §7 and §9.2 rule 7)
# ---------------------------------------------------------------------------

_CONDITION_PREFERENCE = (
    EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
    EvidenceCondition.THIRD_PARTY_REPORT_SOURCE_CHECKED,
    EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
    EvidenceCondition.THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED,
    EvidenceCondition.SELF_DECLARED,
)

_UNUSABLE_REASON = {
    EvidenceCondition.NOT_PROVIDED: "not provided",
    EvidenceCondition.EXPIRED: "expired; a current document is needed",
    EvidenceCondition.DISCREPANCY: "has an unresolved discrepancy that needs reviewer resolution",
    EvidenceCondition.NOT_APPLICABLE: "marked Not Applicable, which needs a recorded reason and reviewer confirmation",
    EvidenceCondition.SELF_DECLARED: "self-declared, and this criterion does not permit a declaration",
    EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED: "received but not source-checked, and this criterion "
    "requires a source check",
    EvidenceCondition.THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED: "received but not source-checked, and this "
    "criterion requires a source check",
}


@dataclass(frozen=True)
class EvidenceAssessment:
    outcome: CriterionOutcome
    detail: str
    notes: tuple[EvidenceNote, ...]
    reason_code: str | None = None


def _lot_matches(requirement: EvidenceRequirement, item: PreparedEvidence) -> bool:
    """True when no tested lot is required or the item's lot matches (case-insensitive)."""
    if not requirement.lot_number:
        return True
    return bool(
        item.lot_number
        and item.lot_number.strip().upper() == requirement.lot_number.strip().upper()
    )


def _has_future_test_date(item: PreparedEvidence, evaluation_date: date) -> bool:
    return item.test_date is not None and item.test_date > evaluation_date


def _is_laboratory_report(evidence_type: str) -> bool:
    """
    The 90-day rule covers laboratory reports only (APR-45). Types are free text, so they are
    read by word: LAB_REPORT, LABORATORY_ANALYSIS, and TEST_REPORT (the registry screen's
    value for "Lab Test / Purity Report"), including longer forms such as PRODUCT_TEST_REPORT.
    """
    words = set(evidence_type.split("_"))
    return bool(words & {"LAB", "LABORATORY"}) or {"TEST", "REPORT"} <= words


def _test_date_expired(item: PreparedEvidence, evaluation_date: date) -> bool:
    if item.test_date is None or not _is_laboratory_report(item.evidence_type):
        return False
    age_days = (evaluation_date - item.test_date).days
    return age_days > LAB_REPORT_MAX_AGE_DAYS


def effective_condition(
    item: PreparedEvidence, evaluation_date: date
) -> EvidenceCondition | None:
    """
    An item past its expiry date, or a laboratory report past the 90-day test_date
    window, is EXPIRED whatever condition was recorded (§7, APR-45, APR-48).
    """
    if item.expiry_date is not None and item.expiry_date < evaluation_date:
        return EvidenceCondition.EXPIRED
    if _test_date_expired(item, evaluation_date):
        return EvidenceCondition.EXPIRED
    return item.condition


def satisfies(
    condition: EvidenceCondition | None, requirement: EvidenceRequirement
) -> bool:
    """CFG-01: can an item in this condition satisfy this evidence criterion?"""
    if (
        requirement.verification is None
    ):  # no accepted assurance level: nothing can satisfy it (v1.3)
        return False
    if condition in SOURCE_CHECKED_EVIDENCE_CONDITIONS:
        return True
    if condition in RECEIVED_UNVERIFIED_EVIDENCE_CONDITIONS:
        return requirement.verification == EvidenceVerification.PRESENCE
    if condition == EvidenceCondition.SELF_DECLARED:
        return requirement.declaration_permitted
    return False


def assess_evidence(
    requirement: EvidenceRequirement,
    items: Sequence[PreparedEvidence],
    evaluation_date: date,
) -> EvidenceAssessment:
    """
    CFG-01 for one evidence criterion, with the APR-43 clarification 1 (BNCS, 25 Dec 2026):
    * UNKNOWN when the criterion does not define its accepted assurance level: the
      requirement is incomplete (configuration v1.3), whatever evidence is recorded;
    * an item with a Reviewer-confirmed failure can never satisfy the criterion, whatever
      its recorded condition;
    * PASS when another item satisfies it (the condition is always shown: receipt is not
      verification);
    * UNKNOWN when the requirement names two different lots for this type, or when every
      item is for another lot than the required one (EVIDENCE_SCOPE_MISMATCH, APR-48);
    * otherwise FAIL only when every item of that evidence type for the required lot has a
      Reviewer-confirmed failure, each with a reason and an audit event;
    * otherwise UNKNOWN: at least one item has no confirmed failure (missing, expired,
      discrepant or not acceptable for this criterion), so a person can still verify it
      or a Reviewer can confirm a failure on it (APR-43: other evidence is assessed on its
      own; CFG-01: unresolved evidence stays Unknown).
    Django sends a confirmed failure only where it applies to this requirement and candidate.
    """
    evidence_type = requirement.evidence_type
    matching = [item for item in items if item.evidence_type == evidence_type]
    conditions = [
        (item, effective_condition(item, evaluation_date)) for item in matching
    ]
    notes = tuple(
        EvidenceNote(evidence_type, c.value if c else "UNRECOGNISED")
        for _, c in conditions
    )

    if requirement.verification is None:
        detail = (
            f"The {evidence_type} criterion does not define its accepted assurance level (presence or source "
            "check), so the requirement is incomplete and this cannot be evaluated."
        )
        if requirement.declaration_permitted:
            detail += " Permitting a declaration does not set the level (APR-15)."
        return EvidenceAssessment(CriterionOutcome.UNKNOWN, detail, notes)

    if requirement.conflicting_lots:
        return EvidenceAssessment(
            CriterionOutcome.UNKNOWN,
            f"The requirement names more than one lot for {evidence_type}, so one report "
            "cannot cover it and this cannot be evaluated.",
            notes,
        )

    accepted = [
        (item, c)
        for item, c in conditions
        if item.confirmed_failure is None
        and _lot_matches(requirement, item)
        and not _has_future_test_date(item, evaluation_date)
        and satisfies(c, requirement)
    ]
    if accepted:
        item, condition = min(
            accepted, key=lambda pair: _CONDITION_PREFERENCE.index(pair[1])
        )
        detail = f"{evidence_type} recorded as {condition.value}"
        if condition not in SOURCE_CHECKED_EVIDENCE_CONDITIONS:
            detail += " (recorded, not verified)"
        if item.test_date is not None:
            detail += f", tested on {item.test_date.isoformat()}"
        if item.lot_number:
            detail += f" (lot {item.lot_number})"
        if item.expiry_date is not None:
            detail += f", valid until {item.expiry_date.isoformat()}"
        return EvidenceAssessment(CriterionOutcome.PASS, detail + ".", notes)

    if not matching:
        return EvidenceAssessment(
            CriterionOutcome.UNKNOWN,
            f"No {evidence_type} evidence is recorded (not proof of absence).",
            (),
            reason_code=REASON_MISSING_EVIDENCE,
        )

    # Documents for another lot are not in the applicable set (M6-AC1, APR-20 A1): they
    # neither satisfy the criterion nor count as a confirmed failure on it.
    applicable = [
        (item, c) for item, c in conditions if _lot_matches(requirement, item)
    ]
    if not applicable:
        lots = ", ".join(
            sorted({item.lot_number or "not recorded" for item in matching})
        )
        return EvidenceAssessment(
            CriterionOutcome.UNKNOWN,
            f"{evidence_type} does not cover the required lot {requirement.lot_number} "
            f"(tested lot: {lots}).",
            notes,
            reason_code=REASON_EVIDENCE_SCOPE_MISMATCH,
        )

    failures = [
        item.confirmed_failure for item, _ in applicable if item.confirmed_failure
    ]
    open_items = [(item, c) for item, c in applicable if item.confirmed_failure is None]
    if not open_items:
        if len(failures) == 1:
            reason, audit_event_id = failures[0]
            detail = f"{evidence_type}: a Reviewer confirmed a failure ({reason}; audit event {audit_event_id})."
        else:
            events = ", ".join(audit_event_id for _, audit_event_id in failures)
            detail = (
                f"{evidence_type}: a Reviewer confirmed a failure on every document "
                f"({len(failures)}; audit events {events})."
            )
        return EvidenceAssessment(CriterionOutcome.FAIL, detail, notes)

    reasons: set[str] = set()
    open_reason_codes: set[str | None] = set()
    for item, c in open_items:
        if _has_future_test_date(item, evaluation_date):
            reasons.add(
                f"test date {item.test_date.isoformat()} is in the future (invalid)"
            )
            open_reason_codes.add(None)
        elif c == EvidenceCondition.EXPIRED:
            if _test_date_expired(item, evaluation_date):
                reasons.add(
                    f"test date {item.test_date.isoformat()} is older than {LAB_REPORT_MAX_AGE_DAYS} days"
                )
            else:
                reasons.add(_UNUSABLE_REASON[EvidenceCondition.EXPIRED])
            open_reason_codes.add(REASON_EVIDENCE_EXPIRED)
        elif c == EvidenceCondition.NOT_PROVIDED:
            reasons.add(_UNUSABLE_REASON[EvidenceCondition.NOT_PROVIDED])
            open_reason_codes.add(REASON_MISSING_EVIDENCE)
        else:
            reasons.add(_UNUSABLE_REASON.get(c, "condition not recognised"))
            open_reason_codes.add(None)

    reason_code = next(iter(open_reason_codes)) if len(open_reason_codes) == 1 else None
    causes = "; ".join(sorted(reasons))
    detail = f"{evidence_type} cannot satisfy the requirement: {causes}."
    if failures:
        events = ", ".join(audit_event_id for _, audit_event_id in failures)
        detail = (
            f"{evidence_type}: a Reviewer confirmed a failure on {len(failures)} of "
            f"{len(applicable)} documents (audit event {events}); the others cannot satisfy "
            f"the requirement: {causes}."
        )
    return EvidenceAssessment(
        CriterionOutcome.UNKNOWN, detail, notes, reason_code=reason_code
    )


# ---------------------------------------------------------------------------
# Built-in rules
# ---------------------------------------------------------------------------


def _category_fit(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.CATEGORY_FIT, "category_code"
    actual = values.get("product_category")
    if actual is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            "The product category is missing or not a recognised code.",
        )
    if category_list(actual) != category_list(plan.category):
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"Product category {actual} and required {plan.category} come from different reference "
            "lists; no mapping between them is approved (D-23).",
        )
    if actual == plan.category:
        return Finding(
            rule,
            key,
            CriterionOutcome.PASS,
            f"Product category {actual} matches the requirement.",
        )
    return Finding(
        rule,
        key,
        CriterionOutcome.FAIL,
        f"Product category {actual} differs from the required {plan.category}.",
    )


def _product_type(plan: RulePlan, values: dict[str, Any]) -> Finding:
    """
    BNCS Q5 / APR-20 A7 exact-match gate. Exact code equality only: no alias, fuzzy, semantic or
    cross-code matching. A missing, unrecognised or different candidate value is FAIL,
    so the candidate is NOT_ELIGIBLE: BNCS made this an explicit exception to
    "missing = Unknown". Missing emits PRODUCT_TYPE_MISSING; unrecognised or different
    emits PRODUCT_TYPE_MISMATCH (NEW-51). It is never a preference.
    """
    rule, key = MatchingRule.PRODUCT_TYPE, PRODUCT_TYPE_CODE_KEY
    actual: NormalisedCode = values["product_type"]
    if not actual.raw:
        return Finding(
            rule,
            key,
            CriterionOutcome.FAIL,
            f"The product type is not recorded; {plan.product_type} is required and product type "
            "is an exact-match eligibility gate (BNCS).",
            reason_code=REASON_PRODUCT_TYPE_MISSING,
        )
    if actual.code is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.FAIL,
            f"The product type is not a recognised product type code; {plan.product_type} is "
            "required (exact match, BNCS).",
            reason_code=REASON_PRODUCT_TYPE_MISMATCH,
        )
    if actual.code != plan.product_type:
        return Finding(
            rule,
            key,
            CriterionOutcome.FAIL,
            f"Product type {actual.code} differs from the required {plan.product_type} "
            "(exact match, BNCS).",
            reason_code=REASON_PRODUCT_TYPE_MISMATCH,
        )
    return Finding(
        rule,
        key,
        CriterionOutcome.PASS,
        f"Product type {actual.code} matches the requirement.",
    )


def _specification_free_text() -> Finding:
    return Finding(
        MatchingRule.TECHNICAL_SPECIFICATION,
        "specification_text",
        CriterionOutcome.UNKNOWN,
        "The required specification is free text with no configured attributes; "
        "a reviewer must confirm it.",
    )


def _quantity_capacity(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.QUANTITY_CAPACITY, "requested_quantity_vs_capacity"
    capacity = values.get("capacity_quantity")
    if capacity is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            "The supplier's declared capacity is not recorded.",
        )
    reason = _unit_mismatch(values.get("capacity_unit"), plan.quantity_unit, "capacity")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    # CFG-08: only monthly capacity is compared, against a one-month quantity. No period conversion.
    period = values.get("capacity_period")
    if period != MONTHLY_CAPACITY_PERIOD:
        stated_period = period or "not recorded"
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"Capacity period is {stated_period}; only monthly capacity is compared (CFG-08), "
            "and no period is converted.",
        )
    if window_shorter_than_a_month(plan.delivery_window):
        start, end = plan.delivery_window
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"The fulfilment window ({start.isoformat()} to {end.isoformat()}) is shorter than one "
            "month, so monthly capacity cannot be compared (CFG-08).",
        )
    capacity = Decimal(str(capacity))
    stated = f"Declared capacity {_fmt(capacity)} {plan.quantity_unit} per month"
    requested = f"the requested one-month quantity of {_fmt(plan.quantity)} {plan.quantity_unit}"
    if capacity >= plan.quantity:
        return Finding(rule, key, CriterionOutcome.PASS, f"{stated} meets {requested}.")
    return Finding(rule, key, CriterionOutcome.FAIL, f"{stated} is below {requested}.")


def _moq(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.MOQ, "requested_quantity_vs_moq"
    moq = values.get("moq_value")
    if moq is None:
        return Finding(
            rule, key, CriterionOutcome.UNKNOWN, "The supplier's MOQ is not recorded."
        )
    reason = _unit_mismatch(values.get("moq_unit"), plan.quantity_unit, "MOQ")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    moq = Decimal(str(moq))
    requested = f"Requested quantity {_fmt(plan.quantity)} {plan.quantity_unit}"
    if plan.quantity >= moq:
        return Finding(
            rule,
            key,
            CriterionOutcome.PASS,
            f"{requested} is at or above the supplier MOQ of {_fmt(moq)}.",
        )
    return Finding(
        rule,
        key,
        CriterionOutcome.FAIL,
        f"{requested} is below the supplier MOQ of {_fmt(moq)}.",
    )


def _lead_time(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.LEAD_TIME_DELIVERY, "max_lead_time"
    # CFG-09: whole calendar days only. Weeks or months are corrected by the user, never converted.
    if plan.max_lead_time_unit != LEAD_TIME_UNIT_DAYS:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"The required lead time is recorded in {plan.max_lead_time_unit or 'no recognised unit'}; "
            "it must be corrected to whole calendar days (CFG-09).",
        )
    lead_time = values.get("lead_time_value")
    if lead_time is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            "The supplier's declared lead time is not recorded.",
        )
    if values.get("lead_time_unit") != LEAD_TIME_UNIT_DAYS:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"The supplier's lead time is recorded in {values.get('lead_time_unit') or 'no recognised unit'}"
            "; it must be corrected to whole calendar days and is not converted (CFG-09).",
        )
    stated = f"Declared lead time {lead_time} {plan.max_lead_time_unit}"
    if lead_time <= plan.max_lead_time:
        return Finding(
            rule,
            key,
            CriterionOutcome.PASS,
            f"{stated} is within the maximum of {plan.max_lead_time} {plan.max_lead_time_unit}.",
        )
    return Finding(
        rule,
        key,
        CriterionOutcome.FAIL,
        f"{stated} exceeds the maximum of {plan.max_lead_time} {plan.max_lead_time_unit}.",
    )


def _commercial_fit(plan: RulePlan, values: dict[str, Any]) -> Finding:
    """
    CFG-07: supplier range vs buyer maximum, with currency, price unit and basis identical.
    Supplier minimum above the maximum -> FAIL; supplier maximum within it -> PASS;
    otherwise (ranges overlap, or the bound that would decide is unknown) -> UNKNOWN.
    The lowest price alone never produces a PASS.
    """
    rule, key = MatchingRule.COMMERCIAL_FIT, "target_price_max"
    price_min, price_max = values.get("price_min"), values.get("price_max")
    if price_min is None and price_max is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            "The supplier's indicative price is not recorded.",
        )
    reason = _unit_mismatch(values.get("currency"), plan.currency, "price currency")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    if plan.price_unit is None or values.get("price_unit") is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            "The price unit is not recorded on both sides; "
            "prices are not compared (CFG-07).",
        )
    if values["price_unit"] != plan.price_unit:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"Price units differ (per {values['price_unit']} vs per {plan.price_unit}); "
            "prices are not compared.",
        )
    actual_basis = values.get("price_basis")
    if plan.price_basis is None or actual_basis is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            "The price basis is not recorded on both sides; prices are not compared.",
        )
    if actual_basis != plan.price_basis:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"Price bases differ ({actual_basis} vs {plan.price_basis}); prices are not compared.",
        )

    terms = f"{plan.currency} per {plan.price_unit} {plan.price_basis}"
    target = f"the buyer maximum of {_fmt(plan.target_price_max)} {terms}"
    if price_min is not None and Decimal(str(price_min)) > plan.target_price_max:
        return Finding(
            rule,
            key,
            CriterionOutcome.FAIL,
            f"Supplier minimum price {_fmt(Decimal(str(price_min)))} {terms} exceeds {target}.",
        )
    if price_max is not None and Decimal(str(price_max)) <= plan.target_price_max:
        return Finding(
            rule,
            key,
            CriterionOutcome.PASS,
            f"Supplier maximum price {_fmt(Decimal(str(price_max)))} {terms} is within {target}.",
        )
    if price_max is None:
        return Finding(
            rule,
            key,
            CriterionOutcome.UNKNOWN,
            f"Only the supplier minimum ({_fmt(Decimal(str(price_min)))} {terms}) is recorded and it is "
            f"within {target}; the maximum is needed to confirm a pass (CFG-07).",
        )
    low = _fmt(Decimal(str(price_min))) if price_min is not None else "unknown"
    return Finding(
        rule,
        key,
        CriterionOutcome.UNKNOWN,
        f"Supplier price range {low} to {_fmt(Decimal(str(price_max)))} {terms} overlaps {target} "
        "(CFG-07).",
    )


def evaluate_candidate(
    plan: RulePlan,
    values: dict[str, Any],
    evaluation_date: date,
) -> CandidateEvaluation:
    """Run v2.2 §9.2 rules 2–9 for one candidate, in order. Returns findings, never a partial set."""
    findings: list[Finding] = []
    notes: list[EvidenceNote] = []

    def configured(rule: MatchingRule) -> None:
        findings.extend(
            evaluate_criterion(c, values, dictionary_enabled=plan.dictionary_enabled)
            for c in plan.configured_for(rule)
        )

    # Rule 2 — category fit, always evaluated.
    findings.append(_category_fit(plan, values))
    configured(MatchingRule.CATEGORY_FIT)
    # BNCS Q5 — product type exact-match gate, for a category with approved product types.
    if plan.product_type is not None:
        findings.append(_product_type(plan, values))
    # Rule 3 — technical specification.
    if plan.configured_for(MatchingRule.TECHNICAL_SPECIFICATION):
        configured(MatchingRule.TECHNICAL_SPECIFICATION)
    else:
        findings.append(_specification_free_text())
    # Rules 4 and 5 — quantity/capacity and MOQ.
    findings.append(_quantity_capacity(plan, values))
    configured(MatchingRule.QUANTITY_CAPACITY)
    findings.append(_moq(plan, values))
    configured(MatchingRule.MOQ)
    # Rule 6 — lead time, when the buyer set a maximum.
    if plan.max_lead_time is not None:
        findings.append(_lead_time(plan, values))
    configured(MatchingRule.LEAD_TIME_DELIVERY)
    # Rule 7 — required evidence (CFG-01). FAIL only when every document of the type has a
    # Reviewer-confirmed failure (APR-43 clarification 1).
    for requirement in plan.mandatory_evidence:
        assessment = assess_evidence(requirement, values["evidence"], evaluation_date)
        findings.append(
            Finding(
                MatchingRule.REQUIRED_EVIDENCE,
                f"evidence.{requirement.evidence_type}",
                assessment.outcome,
                assessment.detail[:255],
                reason_code=assessment.reason_code,
            )
        )
        notes.extend(assessment.notes)
    # Rule 8 — commercial fit, when the buyer set a maximum price.
    if plan.target_price_max is not None:
        findings.append(_commercial_fit(plan, values))
    configured(MatchingRule.COMMERCIAL_FIT)
    # Rule 9 — export and language: never mandatory in the MVP (CFG-10); refused at parse time.
    # Free-text mandatory criteria: always Unknown.
    configured(MatchingRule.UNSTRUCTURED_CRITERION)

    return CandidateEvaluation(tuple(findings), tuple(notes))
