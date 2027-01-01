"""
Text Preprocessing and Input Sanitization Service (Stage 1).

Normalises the requirement and every candidate before the v2.2 rules run:

* normalise_text: Unicode NFKC, control characters removed, whitespace collapsed.
* normalise_* codes: units, currency, country, category, price basis and evidence
  condition aliases mapped to canonical codes. Unknown values stay unknown and
  are flagged; nothing is guessed and no unit or currency conversion is
  performed (v2.2 AC-16, AC-17).
* quality flags: missing values, missing units and unrecognised codes, used for
  missing-information warnings. Flags never decide eligibility.

No text is prepared for embedding: semantic similarity is not approved (BNCS,
8 Dec 2026, D-28; NEW-29).

All functions are pure and deterministic. Rules are documented in
docs/ai/PREPROCESSING.md.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.6.0.

NOTE ON ARCHITECTURE & DECISIONS:
# BNCS CFG-03 (approved): the canonical quantity units are PIECE, KILOGRAM,
# METRIC_TONNE, LITRE and CARTON. Spelling aliases (including the registry codes
# PIECES, KG and MT) map onto them; any other unit (e.g. BOXES, CONTAINERS) is
# unrecognised, so comparisons with it are Unknown. Nothing is converted.
# BNCS CFG-12: countries are ISO 3166-1 alpha-2 codes. A legacy free-text value
# ("India") is flagged for correction and never silently mapped.
# Categories: configuration v1.3 confirmed Agriculture & Food (AGRICULTURE_FOOD,
# from the "Field Dictionary v1.4" list used by apps.demand) as the only active
# MVP category (constants.ACTIVE_CATEGORY_CODES). The other v1.4 codes and the
# v2.2 §5.1 codes stay recognised so they can be identified as Phase 2; codes from
# different lists are never mapped onto each other (D-23, D-27).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ai_matching.core.constants import (
    PRODUCT_TYPE_CODES_BY_CATEGORY,
    EvidenceCondition,
    EvidenceVerification,
    QualityFlag,
)
from ai_matching.schemas.buyer import BuyerRequirementInput
from ai_matching.schemas.supplier import SupplierCandidateInput

# ---------------------------------------------------------------------------
# Alias tables. Keys are normalised lookup tokens (see _token()).
# ---------------------------------------------------------------------------

# CFG-03 (approved): canonical codes PIECE, KILOGRAM, METRIC_TONNE, LITRE, CARTON.
# Keys are spelling aliases of the same unit, including the registry codes PIECES,
# KG and MT. BOXES and CONTAINERS are not canonical and a BOX is not a CARTON, so
# they stay unrecognised. Every value must be in CANONICAL_QUANTITY_UNITS.
QUANTITY_UNIT_ALIASES: dict[str, str] = {
    "PIECE": "PIECE",
    "PIECES": "PIECE",
    "PCS": "PIECE",
    "PC": "PIECE",
    "KILOGRAM": "KILOGRAM",
    "KILOGRAMS": "KILOGRAM",
    "KILOGRAMME": "KILOGRAM",
    "KILOGRAMMES": "KILOGRAM",
    "KG": "KILOGRAM",
    "KGS": "KILOGRAM",
    "METRIC_TONNE": "METRIC_TONNE",
    "METRIC_TONNES": "METRIC_TONNE",
    "METRIC_TON": "METRIC_TONNE",
    "METRIC_TONS": "METRIC_TONNE",
    "TONNE": "METRIC_TONNE",
    "TONNES": "METRIC_TONNE",
    "MT": "METRIC_TONNE",
    "LITRE": "LITRE",
    "LITRES": "LITRE",
    "LITER": "LITRE",
    "LITERS": "LITRE",
    "CARTON": "CARTON",
    "CARTONS": "CARTON",
    "CTN": "CARTON",
    "CTNS": "CARTON",
}

# Recognised lead-time units (registry LeadTimeUnit; the demand seed stores "days").
# Only DAYS is comparable (CFG-09): WEEKS and MONTHS are recognised so the user can
# be told to correct them, and are never converted.
LEAD_TIME_UNIT_ALIASES: dict[str, str] = {
    "DAYS": "DAYS",
    "DAY": "DAYS",
    "D": "DAYS",
    "WEEKS": "WEEKS",
    "WEEK": "WEEKS",
    "WK": "WEEKS",
    "WKS": "WEEKS",
    "MONTHS": "MONTHS",
    "MONTH": "MONTHS",
}

# Recognised periods (registry CapacityPeriod, plus WEEK from v2.2 PRD-011). Only
# MONTH is comparable (CFG-08); the others are never converted.
CAPACITY_PERIOD_ALIASES: dict[str, str] = {
    "WEEK": "WEEK",
    "WEEKLY": "WEEK",
    "PER_WEEK": "WEEK",
    "MONTH": "MONTH",
    "MONTHLY": "MONTH",
    "PER_MONTH": "MONTH",
    "QUARTER": "QUARTER",
    "QUARTERLY": "QUARTER",
    "PER_QUARTER": "QUARTER",
    "YEAR": "YEAR",
    "YEARLY": "YEAR",
    "ANNUAL": "YEAR",
    "PER_YEAR": "YEAR",
}

# CFG-12: ISO 3166-1 alpha-2 shape only (IN = pilot supplier origin, CN = buyer
# destination). Names and alpha-3 codes are legacy free text: flagged, never mapped.
_COUNTRY_PATTERN = re.compile(r"^[A-Z]{2}$")

# Two category reference lists exist (D-23 open). Each canonical code belongs to one list.
# v2.2 §5.1 category_code values:
V22_CATEGORY_CODES = frozenset(
    {"ENG_COMPONENT", "INDUSTRIAL_INPUT", "SHELF_STABLE_FOOD"}
)
# "Field Dictionary v1.4" categories used by apps.demand, plus PETROLEUM_PRODUCTS, the one
# D-02 shortlist category (BNCS, 19 Nov) that v1.4 does not list. The five D-02 categories
# use the registry's codes (apps.registry.controlled_values.ProductCategoryCode; NEW-04,
# confirmed 25 Dec 2026, checked by test_contract.py): AGRICULTURE_FOOD, MINERALS_METALS,
# MARINE_PRODUCTS, CHEMICALS and PETROLEUM_PRODUCTS. AGRICULTURE_FOOD is the BNCS code
# confirmed in configuration v1.3 and the only active one; every other code is Phase 2 for
# the MVP, so it must be recognised to be excluded with a reason (v1.3-C4).
V14_CATEGORY_CODES = frozenset(
    {
        "AGRICULTURE_FOOD",
        "TEXTILES",
        "ENGINEERING",
        "ELECTRONICS",
        "CHEMICALS",
        "MINERALS_METALS",
        "MARINE_PRODUCTS",
        "PETROLEUM_PRODUCTS",
    }
)

CATEGORY_ALIASES: dict[str, str] = {
    # v2.2 §5.1
    "ENG_COMPONENT": "ENG_COMPONENT",
    "ENGINEERING_COMPONENT": "ENG_COMPONENT",
    "ENGINEERING_COMPONENTS": "ENG_COMPONENT",
    "INDUSTRIAL_INPUT": "INDUSTRIAL_INPUT",
    "INDUSTRIAL_INPUTS": "INDUSTRIAL_INPUT",
    "SHELF_STABLE_FOOD": "SHELF_STABLE_FOOD",
    "SHELF_STABLE_FOODS": "SHELF_STABLE_FOOD",
    # Field Dictionary v1.4 (apps.demand ProductCategory)
    # "Agriculture & Food" tokenises to AGRICULTURE_FOOD; the demand display value is
    # "Agriculture and Food".
    "AGRICULTURE_FOOD": "AGRICULTURE_FOOD",
    "AGRICULTURE_AND_FOOD": "AGRICULTURE_FOOD",
    "AGRI_FOOD": "AGRICULTURE_FOOD",
    "TEXTILES": "TEXTILES",
    "ENGINEERING": "ENGINEERING",
    "ENGINEERING_GOODS": "ENGINEERING",
    "ELECTRONICS": "ELECTRONICS",
    "ELECTRONIC_GOODS": "ELECTRONICS",
    "CHEMICALS": "CHEMICALS",
    # Seed display name is "Minerals and Metals"; frontend type uses "Minerals & Metals".
    # Canonical codes are the registry's (NEW-04); the shorter names stay accepted.
    "MINERALS_METALS": "MINERALS_METALS",
    "MINERALS": "MINERALS_METALS",
    "MINERALS_AND_METALS": "MINERALS_METALS",
    "MARINE_PRODUCTS": "MARINE_PRODUCTS",
    "MARINE": "MARINE_PRODUCTS",
    # D-02 shortlist category not in the v1.4 dictionary (Phase 2 for the MVP)
    "PETROLEUM_PRODUCTS": "PETROLEUM_PRODUCTS",
    "PETROLEUM_PRODUCT": "PETROLEUM_PRODUCTS",
    "PETROLEUM": "PETROLEUM_PRODUCTS",
}

# BNCS Q5 product type codes (every category's list). Exact code equality only: no case
# folding, alias, fuzzy or cross-code mapping, so "cumin_seeds" and "cumin" are both
# unrecognised. Only surrounding whitespace is ignored.
PRODUCT_TYPE_CODES = frozenset().union(*PRODUCT_TYPE_CODES_BY_CATEGORY.values())

# v2.2 §7 evidence conditions, accepted in any case or separator style
# (apps.readiness stores them lower-case, e.g. "document_received_unverified").
EVIDENCE_CONDITION_ALIASES: dict[str, EvidenceCondition] = {
    c.value: c for c in EvidenceCondition
}

_CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
_WHITESPACE = re.compile(r"\s+")
_TOKEN_SEPARATORS = re.compile(r"[\s\-/&]+")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class QualityIssue:
    """One data-quality observation about a field."""

    flag: QualityFlag
    field: str
    message: str


@dataclass(frozen=True)
class PreparedEvidence:
    """
    One evidence record after normalisation. condition is None when unrecognised.
    confirmed_failure is the Reviewer's reason and audit event ID, when one was recorded (CFG-01).
    """

    evidence_type: str
    condition: EvidenceCondition | None
    expiry_date: date | None
    confirmed_failure: tuple[str, str] | None = None
    test_date: date | None = None
    lot_number: str = ""


@dataclass(frozen=True)
class EvidenceRequirement:
    """
    One evidence type a requirement asks for, and what satisfies it (CFG-01).
    verification is None when the criterion does not define its accepted assurance
    level: configuration v1.3 makes that criterion incomplete, and its finding Unknown.
    """

    evidence_type: str
    verification: EvidenceVerification | None = None
    declaration_permitted: bool = False
    lot_number: str = ""
    conflicting_lots: bool = False  # listed twice with different lots: never satisfied


@dataclass(frozen=True)
class NormalisedCode:
    """Result of normalising a coded value. code is None when unknown or unrecognised."""

    code: str | None
    raw: str


@dataclass(frozen=True)
class PreparedCandidate:
    """A candidate after Stage 1: normalised values and quality issues."""

    candidate_id: str
    supplier_id: str
    values: dict[str, object]
    quality_issues: tuple[QualityIssue, ...]


@dataclass(frozen=True)
class PreparedRequirement:
    """A requirement after Stage 1."""

    requirement_id: str
    requirement_version: int
    values: dict[str, object]
    quality_issues: tuple[QualityIssue, ...]


@dataclass
class _IssueCollector:
    issues: list[QualityIssue] = field(default_factory=list)

    def add(self, flag: QualityFlag, field_name: str, message: str) -> None:
        self.issues.append(QualityIssue(flag=flag, field=field_name, message=message))


# ---------------------------------------------------------------------------
# Text and code normalisation
# ---------------------------------------------------------------------------


def normalise_text(value: str | None) -> str:
    """NFKC-normalise, replace control characters with spaces, collapse whitespace."""
    if not value:
        return ""
    text = unicodedata.normalize("NFKC", value)
    text = "".join(
        " " if unicodedata.category(ch).startswith("C") else ch for ch in text
    )
    return _WHITESPACE.sub(" ", text).strip()


def _token(value: str) -> str:
    """Lookup token: NFKC, upper-case, separators collapsed to underscores."""
    text = normalise_text(value).upper()
    return _TOKEN_SEPARATORS.sub("_", text).strip("_")


def _normalise_with_aliases(
    value: str | None, aliases: dict[str, str]
) -> NormalisedCode:
    raw = normalise_text(value)
    if not raw:
        return NormalisedCode(code=None, raw="")
    return NormalisedCode(code=aliases.get(_token(raw)), raw=raw)


def normalise_quantity_unit(value: str | None) -> NormalisedCode:
    return _normalise_with_aliases(value, QUANTITY_UNIT_ALIASES)


def normalise_lead_time_unit(value: str | None) -> NormalisedCode:
    return _normalise_with_aliases(value, LEAD_TIME_UNIT_ALIASES)


def normalise_capacity_period(value: str | None) -> NormalisedCode:
    return _normalise_with_aliases(value, CAPACITY_PERIOD_ALIASES)


def normalise_country(value: str | None) -> NormalisedCode:
    """An ISO 3166-1 alpha-2 code in any case (CFG-12). Anything else is unrecognised, never mapped."""
    raw = normalise_text(value)
    if not raw:
        return NormalisedCode(code=None, raw="")
    token = raw.upper()
    return NormalisedCode(
        code=token if _COUNTRY_PATTERN.match(token) else None, raw=raw
    )


def normalise_category(value: str | None) -> NormalisedCode:
    return _normalise_with_aliases(value, CATEGORY_ALIASES)


def normalise_currency(value: str | None) -> NormalisedCode:
    """Accept any three-letter alphabetic code (ISO 4217 shape). No conversion."""
    raw = normalise_text(value)
    if not raw:
        return NormalisedCode(code=None, raw="")
    token = raw.upper()
    return NormalisedCode(
        code=token if _CURRENCY_PATTERN.match(token) else None, raw=raw
    )


def normalise_product_type(value: str | None) -> NormalisedCode:
    """A BNCS Q5 product type code, matched exactly; code None when missing or unrecognised."""
    raw = normalise_text(value)
    if not raw:
        return NormalisedCode(code=None, raw="")
    return NormalisedCode(code=raw if raw in PRODUCT_TYPE_CODES else None, raw=raw)


def category_list(code: str | None) -> str | None:
    """Which reference list a canonical category code comes from ("v2.2" or "v1.4"); None if unknown."""
    if code in V22_CATEGORY_CODES:
        return "v2.2"
    if code in V14_CATEGORY_CODES:
        return "v1.4"
    return None


def normalise_evidence_type(value: str | None) -> str:
    """Evidence types are compared as upper-case tokens (e.g. QUALITY_CERTIFICATE)."""
    return _token(value or "")


def normalise_evidence_condition(value: str | None) -> EvidenceCondition | None:
    """A v2.2 §7 condition code in any case or separator style; None when unrecognised."""
    return EVIDENCE_CONDITION_ALIASES.get(_token(value or ""))


def normalise_price_basis(value: str | None) -> str | None:
    """Price basis (e.g. FOB, CIF) as a token. Bases are compared exactly; none is converted."""
    return _token(value or "") or None


def normalise_status(value: str | None) -> str:
    """Workflow status as a token: "ready_for_matching" -> "READY_FOR_MATCHING"."""
    return _token(value or "")


# ---------------------------------------------------------------------------
# Field-level helpers that record quality issues
# ---------------------------------------------------------------------------


def _coded_field(
    collector: _IssueCollector,
    field_name: str,
    result: NormalisedCode,
    unrecognised_flag: QualityFlag,
    *,
    required_for_quality: bool = True,
) -> str | None:
    if result.code is not None:
        return result.code
    if result.raw:
        collector.add(
            unrecognised_flag,
            field_name,
            f"Value for '{field_name}' is not a recognised code.",
        )
    elif required_for_quality:
        collector.add(
            QualityFlag.MISSING_VALUE, field_name, f"'{field_name}' is not provided."
        )
    return None


def _country_field(
    collector: _IssueCollector, field_name: str, value: str | None
) -> str | None:
    """CFG-12: an alpha-2 code, or None with a correction flag for legacy free text. Never mapped."""
    result = normalise_country(value)
    if result.code is None and result.raw:
        collector.add(
            QualityFlag.LEGACY_FREE_TEXT_VALUE,
            field_name,
            f"'{field_name}' is not an ISO 3166-1 alpha-2 code; correct it (e.g. IN, CN). It is not mapped.",
        )
    return result.code


def _measured_field(
    collector: _IssueCollector,
    value_field: str,
    value: Decimal | int | None,
    unit_field: str,
    unit: NormalisedCode,
) -> tuple[Decimal | int | None, str | None]:
    """A numeric value with a unit. Unknown stays None, never zero (M3-AC2)."""
    if value is None:
        collector.add(
            QualityFlag.MISSING_VALUE, value_field, f"'{value_field}' is not provided."
        )
        return None, unit.code
    if unit.code is None:
        flag = QualityFlag.UNRECOGNISED_UNIT if unit.raw else QualityFlag.MISSING_UNIT
        collector.add(flag, unit_field, f"'{value_field}' has no recognised unit.")
    return value, unit.code


def _range_field(
    collector: _IssueCollector,
    range_name: str,
    low: Decimal | None,
    high: Decimal | None,
) -> None:
    if low is None and high is None:
        collector.add(
            QualityFlag.MISSING_VALUE, range_name, f"'{range_name}' is not provided."
        )
    elif low is None or high is None:
        collector.add(
            QualityFlag.INCOMPLETE_RANGE,
            range_name,
            f"'{range_name}' has only one bound.",
        )


# ---------------------------------------------------------------------------
# Public Stage 1 entry points
# ---------------------------------------------------------------------------


def prepare_candidate(candidate: SupplierCandidateInput) -> PreparedCandidate:
    collector = _IssueCollector()

    values: dict[str, object] = {
        "product_name": normalise_text(candidate.product_name),
        "product_category": _coded_field(
            collector,
            "product_category",
            normalise_category(candidate.product_category),
            QualityFlag.UNRECOGNISED_CATEGORY,
        ),
        # BNCS Q5: judged by the product type gate (eligibility._product_type), not flagged here.
        "product_type": normalise_product_type(candidate.product_type_code),
        "origin_country": _country_field(collector, "origin", candidate.origin),
        "supplier_country": _country_field(
            collector, "supplier_country", candidate.supplier_country
        ),
    }

    values["moq_value"], values["moq_unit"] = _measured_field(
        collector,
        "moq_value",
        candidate.moq_value,
        "moq_unit",
        normalise_quantity_unit(candidate.moq_unit),
    )
    values["capacity_quantity"], values["capacity_unit"] = _measured_field(
        collector,
        "capacity_quantity",
        candidate.capacity_quantity,
        "capacity_unit",
        normalise_quantity_unit(candidate.capacity_unit),
    )
    values["capacity_period"] = (
        _coded_field(
            collector,
            "capacity_period",
            normalise_capacity_period(candidate.capacity_period),
            QualityFlag.UNRECOGNISED_UNIT,
        )
        if candidate.capacity_quantity is not None
        else None
    )
    values["lead_time_value"], values["lead_time_unit"] = _measured_field(
        collector,
        "lead_time_value",
        candidate.lead_time_value,
        "lead_time_unit",
        normalise_lead_time_unit(candidate.lead_time_unit),
    )

    _range_field(collector, "price_range", candidate.price_min, candidate.price_max)
    values["price_min"] = candidate.price_min
    values["price_max"] = candidate.price_max
    values["currency"] = (
        _coded_field(
            collector,
            "currency",
            normalise_currency(candidate.currency),
            QualityFlag.UNRECOGNISED_CURRENCY,
        )
        if candidate.price_min is not None or candidate.price_max is not None
        else normalise_currency(candidate.currency).code
    )
    values["price_basis"] = normalise_price_basis(candidate.price_basis)
    values["price_unit"] = normalise_quantity_unit(candidate.price_unit).code

    evidence = []
    for index, item in enumerate(candidate.evidence):
        condition = normalise_evidence_condition(item.condition)
        if condition is None:
            collector.add(
                QualityFlag.UNRECOGNISED_EVIDENCE_CONDITION,
                f"evidence[{index}].condition",
                "Evidence condition is missing or not a v2.2 condition code; it cannot satisfy a criterion.",
            )
        failure = item.reviewer_confirmed_failure
        evidence.append(
            PreparedEvidence(
                normalise_evidence_type(item.evidence_type),
                condition,
                item.expiry_date,
                (normalise_text(failure.reason), failure.audit_event_id)
                if failure
                else None,
                test_date=item.test_date,
                lot_number=normalise_text(item.lot_number),
            )
        )
    values["evidence"] = tuple(evidence)
    # Declared attributes are compared as given; keys are already bounded identifiers.
    values["declared_attributes"] = dict(candidate.declared_attributes)

    if not (
        normalise_text(candidate.description)
        or normalise_text(candidate.specifications)
    ):
        collector.add(
            QualityFlag.NO_DESCRIPTIVE_TEXT,
            "description",
            "No description or specifications are provided.",
        )

    return PreparedCandidate(
        candidate_id=candidate.candidate_id,
        supplier_id=candidate.supplier_id,
        values=values,
        quality_issues=tuple(collector.issues),
    )


def _evidence_requirements(criteria) -> tuple[EvidenceRequirement, ...]:
    """
    One EvidenceRequirement per evidence type, sorted by type. When a type is listed
    twice, the stricter reading wins: a source check if either asks for one; otherwise
    an undefined assurance level if either leaves it undefined (v1.3: incomplete);
    and a declaration only if every entry permits it (CFG-01). Two different lots are
    flagged as conflicting, so a report for one lot never passes for both (APR-48).
    """
    merged: dict[str, EvidenceRequirement] = {}
    for item in criteria:
        evidence_type = normalise_evidence_type(item.evidence_type)
        # APR-15 (BNCS, 23 Dec 2026; NEW-34; rules v2.2-rules-r5): the assurance level is always
        # stated in `verification`, and `declaration_permitted` is a separate Yes or No that never
        # replaces it. A criterion that only permits a declaration has no level, so it stays
        # undefined (Unknown). Before r5 it was read as "presence".
        verification = item.verification
        lot_number = normalise_text(item.lot_number)
        current = EvidenceRequirement(
            evidence_type,
            verification,
            item.declaration_permitted,
            lot_number=lot_number,
        )
        previous = merged.get(evidence_type)
        if previous is not None:
            levels = (previous.verification, current.verification)
            if EvidenceVerification.SOURCE_CHECK in levels:
                verification = EvidenceVerification.SOURCE_CHECK
            elif None in levels:
                verification = None
            else:
                verification = EvidenceVerification.PRESENCE
            conflicting_lots = previous.conflicting_lots or bool(
                previous.lot_number
                and lot_number
                and previous.lot_number.upper() != lot_number.upper()
            )
            current = EvidenceRequirement(
                evidence_type,
                verification,
                previous.declaration_permitted
                and current.declaration_permitted
                and verification != EvidenceVerification.SOURCE_CHECK,
                lot_number=previous.lot_number or lot_number,
                conflicting_lots=conflicting_lots,
            )
        merged[evidence_type] = current
    return tuple(merged[key] for key in sorted(merged))


def prepare_requirement(requirement: BuyerRequirementInput) -> PreparedRequirement:
    collector = _IssueCollector()

    values: dict[str, object] = {
        "requirement_status": normalise_status(requirement.requirement_status),
        "title": normalise_text(requirement.title),
        "specification_text": normalise_text(requirement.specification_text),
        "product_category": _coded_field(
            collector,
            "product_category",
            normalise_category(requirement.product_category),
            QualityFlag.UNRECOGNISED_CATEGORY,
        ),
        # BNCS Q5: validated against the requirement's category in eligibility.build_rule_plan.
        "product_type": normalise_product_type(requirement.product_type_code),
        "target_market": _country_field(
            collector, "target_market", requirement.target_market
        ),
    }
    values["quantity_value"], values["quantity_unit"] = _measured_field(
        collector,
        "quantity_value",
        requirement.quantity_value,
        "quantity_unit",
        normalise_quantity_unit(requirement.quantity_unit),
    )
    values["required_lead_time_value"], values["required_lead_time_unit"] = (
        (
            requirement.required_lead_time_value,
            normalise_lead_time_unit(requirement.required_lead_time_unit).code,
        )
        if requirement.required_lead_time_value is None
        else _measured_field(
            collector,
            "required_lead_time_value",
            requirement.required_lead_time_value,
            "required_lead_time_unit",
            normalise_lead_time_unit(requirement.required_lead_time_unit),
        )
    )
    values["target_price_min"] = requirement.target_price_min
    values["target_price_max"] = requirement.target_price_max
    values["currency_code"] = normalise_currency(requirement.currency_code).code
    values["price_basis"] = normalise_price_basis(requirement.price_basis)
    values["price_unit"] = normalise_quantity_unit(requirement.price_unit).code
    values["delivery_window_start"] = requirement.delivery_window_start
    values["delivery_window_end"] = requirement.delivery_window_end
    mandatory = _evidence_requirements(
        item
        for item in requirement.evidence_criteria
        if item.classification.strip().lower() == "mandatory"
    )
    values["mandatory_evidence"] = mandatory
    # An evidence type listed as both mandatory and preferred is treated as mandatory only.
    mandatory_types = {e.evidence_type for e in mandatory}
    values["preferred_evidence"] = tuple(
        e
        for e in _evidence_requirements(
            item
            for item in requirement.evidence_criteria
            if item.classification.strip().lower() != "mandatory"
        )
        if e.evidence_type not in mandatory_types
    )

    if not (
        normalise_text(requirement.title)
        or normalise_text(requirement.specification_text)
    ):
        collector.add(
            QualityFlag.NO_DESCRIPTIVE_TEXT,
            "specification_text",
            "No title or specification text is provided.",
        )

    return PreparedRequirement(
        requirement_id=requirement.requirement_id,
        requirement_version=requirement.requirement_version,
        values=values,
        quality_issues=tuple(collector.issues),
    )
