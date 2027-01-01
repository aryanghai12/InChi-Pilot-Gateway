"""
Matching Request Payload Schemas.

Represents data payloads dispatched from Django to the FastAPI matching engine:
MatchingRequestPayload, BuyerRequirementPayload, SupplierCandidatePayload,
MandatoryCriteriaPayload, PreferenceCriteriaPayload, EvidenceCriterionPayload
and EvidencePayload.

Plain dataclasses (standard library only) so the Django process needs no extra
dependency. Keys match the engine's Pydantic schemas in backend/ai_matching/schemas/
exactly; apps/matching/tests/test_contract.py checks that the two sides agree.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.6.0 (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# D-21: the engine is the Baseline v2.2 deterministic rules engine. D-05: no
# weights or weight keys travel. RULES_VERSION travels with every request and is
# stored on every run, including failed runs (AC-18, D-26).
# 0.4.0 adds the BNCS CFG direction fields: evidence verification level and
# declaration permission (CFG-01), price unit (CFG-07), delivery window (CFG-08)
# and a Reviewer-confirmed evidence failure (CFG-01).
# 0.5.0 adds product_type_code on the requirement and the candidate: the BNCS Q5
# exact-match eligibility gate (rules v2.2-rules-r3).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any

# Must equal ai_matching.core.constants (checked by test_contract.py).
# 0.4.0 / r2 were finalised after PR #130 merged (v1.3-C8); 0.5.0 / r3 add the BNCS Q5
# product type gate. r4 (contract unchanged): APR-43 clarification 1 on documents with a
# Reviewer-confirmed failure (BNCS, 25 Dec 2026). r5 (contract unchanged): APR-15, a
# declaration permission never sets the assurance level (NEW-34).
# 0.6.0 / r6 (NEW-51, APR-20 A7, 30 Dec 2026): optional reason_code on mandatory_findings,
# with PRODUCT_TYPE_MISSING and PRODUCT_TYPE_MISMATCH. 0.7.0 / r7 (NEW-40, APR-48,
# 31 Dec 2026): test_date and lot_number on evidence records, lot_number on evidence
# criteria, 90-day lab validity, and MISSING_EVIDENCE / EVIDENCE_EXPIRED /
# EVIDENCE_SCOPE_MISMATCH reason codes.
# 0.8.0 / r8 (NEW-54, APR-14, 31 Dec 2026): optional dictionary_version on MatchResponse
# and conditionally approved v0.9.2 non-grade attribute controls (off by default).
CONTRACT_VERSION = "0.8.0"
RULES_VERSION = "v2.2-rules-r8"

EVIDENCE_PRESENCE = "presence"
EVIDENCE_SOURCE_CHECK = "source_check"

# Configuration v1.3 (BNCS): the only active MVP demonstration category. Must match
# ai_matching.core.constants.ACTIVE_CATEGORY_CODES (checked by test_contract.py).
# A requirement in any other category is blocked before a run is created.
ACTIVE_CATEGORY_CODE = "AGRICULTURE_FOOD"
# Spellings of the active category, as tokens (upper case, separators and "&" as "_"):
# the BNCS code, the apps.demand display value "Agriculture and Food" and "Agriculture & Food".
ACTIVE_CATEGORY_TOKENS = frozenset(
    {"AGRICULTURE_FOOD", "AGRICULTURE_AND_FOOD", "AGRI_FOOD"}
)


def _jsonable(value: Any) -> Any:
    """Decimals travel as strings so no precision is lost; None stays None (unknown)."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


@dataclass(frozen=True)
class MandatoryCriteriaPayload:
    criterion_key: str
    operator: str
    value: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PreferenceCriteriaPayload:
    preference_key: str
    value: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EvidenceCriterionPayload:
    evidence_type: str
    classification: str
    verification: str | None = (
        None  # None: assurance level undefined -> finding Unknown (v1.3)
    )
    declaration_permitted: bool = False
    lot_number: str = ""


@dataclass(frozen=True)
class BuyerRequirementPayload:
    requirement_id: str
    requirement_version: int
    requirement_status: str
    title: str = ""
    product_category: str = ""
    product_type_code: str = ""  # BNCS Q5 exact-match gate
    specification_text: str = ""
    target_market: str = ""
    quantity_value: Decimal | None = None
    quantity_unit: str = ""
    target_price_min: Decimal | None = None
    target_price_max: Decimal | None = None
    currency_code: str = ""
    price_basis: str = ""
    price_unit: str = ""
    required_lead_time_value: int | None = None
    required_lead_time_unit: str = ""
    delivery_window_start: str | None = None  # ISO date
    delivery_window_end: str | None = None  # ISO date
    mandatory_criteria: tuple[MandatoryCriteriaPayload, ...] = ()
    preference_criteria: tuple[PreferenceCriteriaPayload, ...] = ()
    evidence_criteria: tuple[EvidenceCriterionPayload, ...] = ()


@dataclass(frozen=True)
class ConfirmedEvidenceFailurePayload:
    """A Reviewer-recorded objective evidence failure with its reason and audit event (CFG-01)."""

    reason: str
    audit_event_id: str


@dataclass(frozen=True)
class EvidencePayload:
    """
    One evidence record: type, v2.2 §7 condition code, ISO expiry date (or None).
    condition is "" when no condition was explicitly recorded (APR-19: no default); the
    engine then treats it as unrecognised, so it cannot satisfy a criterion.
    """

    evidence_type: str
    condition: str
    expiry_date: str | None = None
    test_date: str | None = None
    lot_number: str = ""
    reviewer_confirmed_failure: ConfirmedEvidenceFailurePayload | None = None


@dataclass(frozen=True)
class SupplierCandidatePayload:
    candidate_id: str
    supplier_id: str
    product_name: str
    supplier_version: int | None = None
    product_version: int | None = None
    assessment_id: str | None = None
    assessment_version: int | None = None
    readiness_outcome: str | None = None
    supplier_name: str = ""
    supplier_country: str = ""
    supplier_industry_description: str = ""
    product_category: str = ""
    product_type_code: str = ""  # BNCS Q5 exact-match gate
    description: str = ""
    specifications: str = ""
    origin: str = ""
    moq_value: Decimal | None = None
    moq_unit: str = ""
    price_min: Decimal | None = None
    price_max: Decimal | None = None
    currency: str = ""
    price_basis: str = ""
    price_unit: str = ""
    capacity_quantity: Decimal | None = None
    capacity_unit: str = ""
    capacity_period: str = ""
    lead_time_value: int | None = None
    lead_time_unit: str = ""
    declared_attributes: dict[str, Any] = field(default_factory=dict)
    evidence: tuple[EvidencePayload, ...] = ()


@dataclass(frozen=True)
class MatchingRequestPayload:
    evaluation_date: str  # ISO date; evidence expiry is judged against it (v2.2 §9.4)
    requirement: BuyerRequirementPayload
    candidates: tuple[SupplierCandidatePayload, ...]
    correlation_id: str = ""
    rules_version: str = RULES_VERSION
    contract_version: str = CONTRACT_VERSION

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable body for POST /match."""
        return _jsonable(asdict(self))
