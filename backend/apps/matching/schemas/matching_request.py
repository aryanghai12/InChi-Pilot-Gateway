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
Status: Contract 0.3.0-proposed (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# D-21: the engine is the Baseline v2.2 deterministic rules engine. D-05: no
# weights or weight keys travel. RULES_VERSION travels with every request and is
# stored on every run, including failed runs (AC-18, D-26).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any

# Must equal ai_matching.core.constants (checked by test_contract.py).
CONTRACT_VERSION = "0.3.0-proposed"
RULES_VERSION = "v2.2-rules-r1"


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


@dataclass(frozen=True)
class BuyerRequirementPayload:
    requirement_id: str
    requirement_version: int
    requirement_status: str
    title: str = ""
    product_category: str = ""
    specification_text: str = ""
    target_market: str = ""
    quantity_value: Decimal | None = None
    quantity_unit: str = ""
    target_price_min: Decimal | None = None
    target_price_max: Decimal | None = None
    currency_code: str = ""
    price_basis: str = ""
    required_lead_time_value: int | None = None
    required_lead_time_unit: str = ""
    mandatory_criteria: tuple[MandatoryCriteriaPayload, ...] = ()
    preference_criteria: tuple[PreferenceCriteriaPayload, ...] = ()
    evidence_criteria: tuple[EvidenceCriterionPayload, ...] = ()


@dataclass(frozen=True)
class EvidencePayload:
    """One evidence record: type, v2.2 §7 condition code, ISO expiry date (or None)."""

    evidence_type: str
    condition: str
    expiry_date: str | None = None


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
    description: str = ""
    specifications: str = ""
    origin: str = ""
    moq_value: Decimal | None = None
    moq_unit: str = ""
    price_min: Decimal | None = None
    price_max: Decimal | None = None
    currency: str = ""
    price_basis: str = ""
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
