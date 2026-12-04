"""
Deterministic Mandatory Rules (Baseline v2.2 §9.2 rules 2–9, §9.3 result logic).

Rule 1 (requirement gate) runs in services/matching_pipeline.py before any
candidate is evaluated. This module evaluates, in order:

    2 Category fit ........... always: the requirement's category vs the product's.
    3 Technical specification  configured `spec.*` attributes; free text alone is Unknown.
    4 Quantity and capacity .. requested quantity vs declared capacity, same unit only.
    5 MOQ .................... requested quantity >= supplier MOQ, same unit only.
    6 Lead time and delivery . when the buyer sets a maximum lead time.
    7 Required evidence ...... expired, missing, discrepant or unrecognised -> Unknown.
    8 Commercial fit ......... when the buyer sets a maximum price; same currency AND basis.
    9 Export and language .... only when the buyer configured such a criterion.
    - Free-text mandatory criteria: always Unknown (a reviewer resolves them).

Findings are PASS, UNKNOWN or FAIL. Unknown is never a pass. Nothing is
converted: different units, currencies, bases or category lists give UNKNOWN
(AC-16, AC-17). The §9.3 result is computed by schemas.result.result_for().

A structurally invalid configured criterion (unknown key, unsupported operator,
bad value) fails the run with a validation error instead of being guessed.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Implemented for D-21 (30 Nov 2026). Rule interpretations are listed in
docs/ai/MATCHING_CONTRACT.md §6 for Adrika and BNCS to confirm.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from ai_matching.core.constants import (
    MANUAL_REVIEW_OPERATOR,
    UNVERIFIED_EVIDENCE_CONDITIONS,
    USABLE_EVIDENCE_CONDITIONS,
    CriterionOutcome,
    EvidenceCondition,
    MatchingRule,
)
from ai_matching.core.exceptions import InvalidRequestError, RequirementIncompleteError
from ai_matching.services.preprocessing import (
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
ATTRIBUTE_PREFIXES: dict[str, MatchingRule] = {
    "spec.": MatchingRule.TECHNICAL_SPECIFICATION,
    "export.": MatchingRule.EXPORT_LANGUAGE,
    "language.": MatchingRule.EXPORT_LANGUAGE,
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
    "product_category": FieldSpec(CODE, MatchingRule.CATEGORY_FIT, "product_category",
                                  normalise=_code_of(normalise_category)),
    "origin_country": FieldSpec(CODE, MatchingRule.EXPORT_LANGUAGE, "origin_country",
                                normalise=_code_of(normalise_country)),
    "supplier_country": FieldSpec(CODE, MatchingRule.EXPORT_LANGUAGE, "supplier_country",
                                  normalise=_code_of(normalise_country)),
    "moq": FieldSpec(MEASURED, MatchingRule.MOQ, "moq_value", unit_key="moq_unit"),
    "capacity": FieldSpec(MEASURED, MatchingRule.QUANTITY_CAPACITY, "capacity_quantity",
                          unit_key="capacity_unit", period_key="capacity_period"),
    "lead_time": FieldSpec(MEASURED, MatchingRule.LEAD_TIME_DELIVERY, "lead_time_value", unit_key="lead_time_unit"),
    "price_min": FieldSpec(MONEY, MatchingRule.COMMERCIAL_FIT, "price_min", unit_key="currency"),
    "price_max": FieldSpec(MONEY, MatchingRule.COMMERCIAL_FIT, "price_max", unit_key="currency"),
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

    @property
    def is_free_text(self) -> bool:
        return self.operator == MANUAL_REVIEW_OPERATOR


@dataclass(frozen=True)
class Finding:
    rule: MatchingRule
    criterion_key: str
    outcome: CriterionOutcome
    detail: str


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
    return InvalidRequestError("A matching criterion is invalid.", field_errors={path: [message]})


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


def _attribute_rule(criterion_key: str) -> MatchingRule | None:
    for prefix, rule in ATTRIBUTE_PREFIXES.items():
        if criterion_key.startswith(prefix) and len(criterion_key) > len(prefix):
            return rule
    return None


def _parse_attribute(rule: MatchingRule, key: str, operator: str, value: dict[str, Any], path: str) -> ParsedCriterion:
    if operator not in OPERATORS[ATTRIBUTE]:
        raise _invalid(path, f"Operator '{operator}' is not supported for attribute '{key}'.")
    if not isinstance(value, dict) or "value" not in value:
        raise _invalid(path, "Criterion value must be an object with a 'value' entry.")
    raw = value["value"]
    unit = _token(str(value["unit"])) if value.get("unit") else None
    if operator in ("lte", "gte"):
        return ParsedCriterion(rule, key, operator, target=_decimal(raw, path), unit=unit)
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
    if not items or not all(isinstance(i, (str, int, float, bool)) and str(i).strip() for i in items):
        raise _invalid(path, "'value' must be a non-empty string, number or boolean (or a list for 'in').")
    numbers = [None if isinstance(i, (str, bool)) else _decimal(i, path) for i in items]
    if all(n is not None for n in numbers):  # numeric equality / membership
        target = tuple(numbers) if operator == "in" else numbers[0]
    else:
        tokens = tuple(_token(str(i)) for i in items)
        target = tokens if operator == "in" else tokens[0]
    return ParsedCriterion(rule, key, operator, target=target, unit=unit)


def parse_criterion(criterion_key: str, operator: str, value: dict[str, Any], path: str) -> ParsedCriterion:
    """Validate one configured criterion against the comparison vocabulary. Raises InvalidRequestError."""
    if operator == MANUAL_REVIEW_OPERATOR:
        text = normalise_text(str(value.get("text", "")))[:200]
        return ParsedCriterion(MatchingRule.UNSTRUCTURED_CRITERION, criterion_key, operator, description=text)

    attribute_rule = _attribute_rule(criterion_key)
    if attribute_rule is not None:
        return _parse_attribute(attribute_rule, criterion_key, operator, value, path)

    field_spec = FIELD_REGISTRY.get(criterion_key)
    if field_spec is None:
        raise _invalid(path, f"Unsupported criterion key '{criterion_key}'.")
    if operator not in OPERATORS[field_spec.kind]:
        raise _invalid(path, f"Operator '{operator}' is not supported for '{criterion_key}'.")
    if not isinstance(value, dict) or "value" not in value:
        raise _invalid(path, "Criterion value must be an object with a 'value' entry.")

    raw = value["value"]
    if field_spec.kind in (MEASURED, MONEY):
        unit_raw = value.get("currency" if field_spec.kind == MONEY else "unit", "")
        unit = _UNIT_NORMALISERS[criterion_key](str(unit_raw)) if unit_raw else None
        if unit is None:
            label = "currency" if field_spec.kind == MONEY else "unit"
            raise _invalid(path, f"A recognised '{label}' is required for '{criterion_key}'.")
        period = None
        if field_spec.period_key and value.get("period"):
            period = normalise_capacity_period(str(value["period"])).code
            if period is None:
                raise _invalid(path, "Unrecognised capacity 'period'.")
        basis = normalise_price_basis(str(value["basis"])) if field_spec.kind == MONEY and value.get("basis") else None
        return ParsedCriterion(field_spec.rule, criterion_key, operator, field_spec, _decimal(raw, path),
                               unit, period, basis)

    raw_items = raw if isinstance(raw, list) else [raw]
    if operator in ("equals", "not_equals") and isinstance(raw, list):
        raise _invalid(path, f"Operator '{operator}' expects a single value.")
    if not raw_items or not all(isinstance(item, str) and item.strip() for item in raw_items):
        raise _invalid(path, "'value' must be a non-empty string or list of strings.")
    normalised = tuple(field_spec.normalise(item) for item in raw_items)
    if any(item is None for item in normalised):
        raise _invalid(path, f"'value' contains an unrecognised code for '{criterion_key}'.")
    target = normalised if operator == "in" else normalised[0]
    return ParsedCriterion(field_spec.rule, criterion_key, operator, field_spec, target)


def parse_mandatory_criteria(criteria: Sequence) -> tuple[ParsedCriterion, ...]:
    parsed = [
        parse_criterion(c.criterion_key, c.operator, c.value, f"requirement.mandatory_criteria.{i}")
        for i, c in enumerate(criteria)
    ]
    keys = [p.criterion_key for p in parsed]
    if len(keys) != len(set(keys)):
        raise _invalid("requirement.mandatory_criteria", "criterion_key values must be unique.")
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
    mandatory_evidence: tuple[str, ...]
    configured: tuple[ParsedCriterion, ...] = field(default_factory=tuple)

    def configured_for(self, rule: MatchingRule) -> tuple[ParsedCriterion, ...]:
        return tuple(c for c in self.configured if c.rule == rule)


def build_rule_plan(requirement: PreparedRequirement, mandatory_criteria: Sequence) -> RulePlan:
    """
    Validate the requirement once (v2.2 §9.1 minimum) and parse its configured criteria.
    A requirement missing a value that every candidate needs cannot be evaluated, so
    the run fails (RequirementIncompleteError) instead of producing results.
    """
    values = requirement.values
    configured = parse_mandatory_criteria(mandatory_criteria)

    errors: dict[str, list[str]] = {}
    category = values.get("product_category")
    if category is None:
        errors["requirement.product_category"] = ["A recognised product category code is required (§9.2 rule 2)."]
    if values.get("quantity_value") is None:
        errors["requirement.quantity_value"] = ["A requested quantity is required (§9.2 rules 4 and 5)."]
    has_spec_attributes = any(c.rule == MatchingRule.TECHNICAL_SPECIFICATION for c in configured)
    if not values.get("specification_text") and not has_spec_attributes:
        errors["requirement.specification_text"] = ["A required specification is required (§9.2 rule 3)."]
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


def _unit_mismatch(actual_unit: str | None, required_unit: str | None, what: str) -> str | None:
    """Reason for Unknown when units are not identical; None when they match. Nothing is converted."""
    if required_unit is None:
        return f"The requirement's unit for the {what} comparison is missing or not a recognised code."
    if actual_unit is None:
        return f"The supplier's {what} has no recognised unit."
    if actual_unit != required_unit:
        return f"Units differ ({actual_unit} vs {required_unit}); no conversion is applied."
    return None


def evaluate_criterion(criterion: ParsedCriterion, values: dict[str, Any]) -> Finding:
    """Evaluate one configured criterion (mandatory or preference) against a candidate."""
    key, op, rule = criterion.criterion_key, criterion.operator, criterion.rule

    def result(outcome: CriterionOutcome, detail: str) -> Finding:
        return Finding(rule, key, outcome, detail[:255])

    if criterion.is_free_text:
        label = f" ('{criterion.description}')" if criterion.description else ""
        return result(CriterionOutcome.UNKNOWN,
                      f"Free-text criterion{label} cannot be evaluated automatically; a reviewer must resolve it.")

    if criterion.field is None:  # attribute criterion
        raw = values.get("declared_attributes", {}).get(key)
        if isinstance(raw, dict):
            actual_raw, actual_unit = raw.get("value"), (_token(str(raw["unit"])) if raw.get("unit") else None)
        else:
            actual_raw, actual_unit = raw, None
        if actual_raw is None or (isinstance(actual_raw, str) and not actual_raw.strip()):
            return result(CriterionOutcome.UNKNOWN, f"The supplier has not declared '{key}'.")
        if criterion.unit is not None and actual_unit != criterion.unit:
            return result(CriterionOutcome.UNKNOWN,
                          f"'{key}' unit differs or is missing ({actual_unit or 'none'} vs {criterion.unit}); "
                          "no conversion is applied.")
        numeric_target = isinstance(criterion.target, Decimal) or (
            isinstance(criterion.target, tuple) and criterion.target and isinstance(criterion.target[0], Decimal)
        )
        if numeric_target:
            actual = _as_decimal(actual_raw)
            if actual is None:
                return result(CriterionOutcome.UNKNOWN, f"Declared '{key}' is not a number, so it cannot be compared.")
        else:
            actual = _token(str(actual_raw))
        unit = f" {criterion.unit}" if criterion.unit else ""
        passed = _compare(op, actual, criterion.target)
        return result(CriterionOutcome.PASS if passed else CriterionOutcome.FAIL,
                      f"{key} {op} {_fmt(criterion.target)}{unit}: declared {_fmt(actual)}{unit}.")

    spec = criterion.field
    actual = values.get(spec.value_key)
    if actual is None:
        return result(CriterionOutcome.UNKNOWN, f"Candidate value for '{key}' is unknown.")
    if spec.kind in (MEASURED, MONEY):
        actual_unit = values.get(spec.unit_key)
        reason = _unit_mismatch(actual_unit, criterion.unit, "currency" if spec.kind == MONEY else key)
        if reason:
            return result(CriterionOutcome.UNKNOWN, reason)
        if criterion.period is not None and values.get(spec.period_key) != criterion.period:
            return result(CriterionOutcome.UNKNOWN, f"Capacity period differs or is unknown (required {criterion.period}).")
        if criterion.basis is not None and values.get("price_basis") != criterion.basis:
            return result(CriterionOutcome.UNKNOWN,
                          f"Price basis differs or is unknown (required {criterion.basis}); prices are not compared.")
        actual = Decimal(str(actual))
    passed = _compare(op, actual, criterion.target)
    unit = f" {criterion.unit}" if criterion.unit else ""
    return result(CriterionOutcome.PASS if passed else CriterionOutcome.FAIL,
                  f"{key} {op} {_fmt(criterion.target)}{unit}: candidate value {_fmt(actual)}{unit}.")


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
}


@dataclass(frozen=True)
class EvidenceAssessment:
    usable: bool
    detail: str
    notes: tuple[EvidenceNote, ...]


def effective_condition(item: PreparedEvidence, evaluation_date: date) -> EvidenceCondition | None:
    """An item past its expiry date is EXPIRED whatever condition was recorded (§7)."""
    if item.expiry_date is not None and item.expiry_date < evaluation_date:
        return EvidenceCondition.EXPIRED
    return item.condition


def assess_evidence(evidence_type: str, items: Sequence[PreparedEvidence], evaluation_date: date) -> EvidenceAssessment:
    """Can any recorded item of this type satisfy a current requirement? Never a confirmed failure."""
    matching = [item for item in items if item.evidence_type == evidence_type]
    if not matching:
        return EvidenceAssessment(False, f"No {evidence_type} evidence is recorded (not proof of absence).", ())

    conditions = [(item, effective_condition(item, evaluation_date)) for item in matching]
    notes = tuple(EvidenceNote(evidence_type, c.value if c else "UNRECOGNISED") for _, c in conditions)
    usable = [(item, c) for item, c in conditions if c in USABLE_EVIDENCE_CONDITIONS]
    if usable:
        item, condition = min(usable, key=lambda pair: _CONDITION_PREFERENCE.index(pair[1]))
        detail = f"{evidence_type} recorded as {condition.value}"
        if condition in UNVERIFIED_EVIDENCE_CONDITIONS:
            detail += " (recorded, not verified)"
        if item.expiry_date is not None:
            detail += f", valid until {item.expiry_date.isoformat()}"
        return EvidenceAssessment(True, detail + ".", notes)

    reasons = sorted({_UNUSABLE_REASON.get(c, "condition not recognised") for _, c in conditions})
    return EvidenceAssessment(False, f"{evidence_type} cannot satisfy the requirement: {'; '.join(reasons)}.", notes)


# ---------------------------------------------------------------------------
# Built-in rules
# ---------------------------------------------------------------------------


def _category_fit(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.CATEGORY_FIT, "category_code"
    actual = values.get("product_category")
    if actual is None:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, "The product category is missing or not a recognised code.")
    if category_list(actual) != category_list(plan.category):
        return Finding(rule, key, CriterionOutcome.UNKNOWN,
                       f"Product category {actual} and required {plan.category} come from different reference "
                       "lists; no mapping between them is approved (D-23).")
    if actual == plan.category:
        return Finding(rule, key, CriterionOutcome.PASS, f"Product category {actual} matches the requirement.")
    return Finding(rule, key, CriterionOutcome.FAIL,
                   f"Product category {actual} differs from the required {plan.category}.")


def _specification_free_text() -> Finding:
    return Finding(MatchingRule.TECHNICAL_SPECIFICATION, "specification_text", CriterionOutcome.UNKNOWN,
                   "The required specification is free text with no configured attributes; "
                   "a reviewer must confirm it.")


def _quantity_capacity(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.QUANTITY_CAPACITY, "requested_quantity_vs_capacity"
    capacity = values.get("capacity_quantity")
    if capacity is None:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, "The supplier's declared capacity is not recorded.")
    reason = _unit_mismatch(values.get("capacity_unit"), plan.quantity_unit, "capacity")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    capacity = Decimal(str(capacity))
    period = f" per {values['capacity_period']}" if values.get("capacity_period") else ""
    stated = f"Declared capacity {_fmt(capacity)} {plan.quantity_unit}{period}"
    requested = f"the requested {_fmt(plan.quantity)} {plan.quantity_unit}"
    if capacity >= plan.quantity:
        return Finding(rule, key, CriterionOutcome.PASS, f"{stated} meets {requested}.")
    return Finding(rule, key, CriterionOutcome.FAIL, f"{stated} is below {requested}.")


def _moq(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.MOQ, "requested_quantity_vs_moq"
    moq = values.get("moq_value")
    if moq is None:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, "The supplier's MOQ is not recorded.")
    reason = _unit_mismatch(values.get("moq_unit"), plan.quantity_unit, "MOQ")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    moq = Decimal(str(moq))
    requested = f"Requested quantity {_fmt(plan.quantity)} {plan.quantity_unit}"
    if plan.quantity >= moq:
        return Finding(rule, key, CriterionOutcome.PASS, f"{requested} is at or above the supplier MOQ of {_fmt(moq)}.")
    return Finding(rule, key, CriterionOutcome.FAIL, f"{requested} is below the supplier MOQ of {_fmt(moq)}.")


def _lead_time(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.LEAD_TIME_DELIVERY, "max_lead_time"
    lead_time = values.get("lead_time_value")
    if lead_time is None:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, "The supplier's declared lead time is not recorded.")
    reason = _unit_mismatch(values.get("lead_time_unit"), plan.max_lead_time_unit, "lead-time")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    stated = f"Declared lead time {lead_time} {plan.max_lead_time_unit}"
    if lead_time <= plan.max_lead_time:
        return Finding(rule, key, CriterionOutcome.PASS,
                       f"{stated} is within the maximum of {plan.max_lead_time} {plan.max_lead_time_unit}.")
    return Finding(rule, key, CriterionOutcome.FAIL,
                   f"{stated} exceeds the maximum of {plan.max_lead_time} {plan.max_lead_time_unit}.")


def _commercial_fit(plan: RulePlan, values: dict[str, Any]) -> Finding:
    rule, key = MatchingRule.COMMERCIAL_FIT, "target_price_max"
    lowest = values.get("price_min") if values.get("price_min") is not None else values.get("price_max")
    if lowest is None:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, "The supplier's indicative price is not recorded.")
    reason = _unit_mismatch(values.get("currency"), plan.currency, "price currency")
    if reason:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, reason)
    actual_basis = values.get("price_basis")
    if plan.price_basis is None or actual_basis is None:
        return Finding(rule, key, CriterionOutcome.UNKNOWN, "The price basis is not recorded on both sides; "
                                                            "prices are not compared.")
    if actual_basis != plan.price_basis:
        return Finding(rule, key, CriterionOutcome.UNKNOWN,
                       f"Price bases differ ({actual_basis} vs {plan.price_basis}); prices are not compared.")
    lowest = Decimal(str(lowest))
    stated = f"Lowest indicative price {_fmt(lowest)} {plan.currency} {plan.price_basis}"
    target = f"the maximum target {_fmt(plan.target_price_max)} {plan.currency} {plan.price_basis}"
    if lowest <= plan.target_price_max:
        return Finding(rule, key, CriterionOutcome.PASS, f"{stated} is within {target}.")
    return Finding(rule, key, CriterionOutcome.FAIL, f"{stated} exceeds {target}.")


def evaluate_candidate(plan: RulePlan, values: dict[str, Any], evaluation_date: date) -> CandidateEvaluation:
    """Run v2.2 §9.2 rules 2–9 for one candidate, in order. Returns findings, never a partial set."""
    findings: list[Finding] = []
    notes: list[EvidenceNote] = []

    def configured(rule: MatchingRule) -> None:
        findings.extend(evaluate_criterion(c, values) for c in plan.configured_for(rule))

    # Rule 2 — category fit, always evaluated.
    findings.append(_category_fit(plan, values))
    configured(MatchingRule.CATEGORY_FIT)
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
    # Rule 7 — required evidence. Never a confirmed failure.
    for evidence_type in plan.mandatory_evidence:
        assessment = assess_evidence(evidence_type, values["evidence"], evaluation_date)
        findings.append(Finding(MatchingRule.REQUIRED_EVIDENCE, f"evidence.{evidence_type}",
                                CriterionOutcome.PASS if assessment.usable else CriterionOutcome.UNKNOWN,
                                assessment.detail[:255]))
        notes.extend(assessment.notes)
    # Rule 8 — commercial fit, when the buyer set a maximum price.
    if plan.target_price_max is not None:
        findings.append(_commercial_fit(plan, values))
    configured(MatchingRule.COMMERCIAL_FIT)
    # Rule 9 — export and language, only when configured.
    configured(MatchingRule.EXPORT_LANGUAGE)
    # Free-text mandatory criteria: always Unknown.
    configured(MatchingRule.UNSTRUCTURED_CRITERION)

    return CandidateEvaluation(tuple(findings), tuple(notes))
