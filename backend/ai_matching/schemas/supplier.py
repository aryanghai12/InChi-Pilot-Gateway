"""
Supplier Candidate Schemas.

Defines SupplierCandidateInput (one product together with its supplier: the
candidate is a supplier–product combination, v2.2 §2.2 "Disposition") and
EvidenceInput (evidence metadata only, D-10).

Each candidate carries the exact input versions it was built from (supplier,
product and readiness assessment) so every result can show them (v2.2 §9.4,
AC-18; MCH-003).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.3.0-proposed (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# declared_attributes holds supplier-declared technical, export and language
# attributes compared by configured criteria (`spec.*`, `export.*`, `language.*`).
# The registry has no structured attribute store yet (Vishal, D-23), so Django
# currently sends an empty object and those criteria are Unknown.
"""

from datetime import date
from typing import Annotated

from pydantic import Field

from ai_matching.core.constants import MAX_EVIDENCE_ITEMS_PER_CANDIDATE
from ai_matching.schemas.common import (
    BoundedJsonObject,
    Code,
    ContractModel,
    Identifier,
    LongText,
    PositiveDecimal,
    ShortText,
)

Version = Annotated[int, Field(ge=1)]


class EvidenceInput(ContractModel):
    """One evidence record (v2.2 EVD-003, EVD-004, EVD-007). Receipt is not verification (§7)."""

    evidence_type: Identifier
    condition: Code = Field(description="v2.2 §7 evidence condition code, e.g. DOCUMENT_RECEIVED_UNVERIFIED.")
    expiry_date: date | None = None


class SupplierCandidateInput(ContractModel):
    """A matching candidate: one product with its supplier's attributes and input versions."""

    candidate_id: Identifier = Field(description="Product ID (UUID string).")
    supplier_id: Identifier
    supplier_version: Version | None = None
    product_version: Version | None = None
    assessment_id: Code | None = Field(default=None, description="Readiness assessment used, if any.")
    assessment_version: Version | None = None
    readiness_outcome: Code | None = Field(default=None, description="Reviewed readiness outcome; None if unknown.")

    supplier_name: ShortText = ""
    supplier_country: Code = ""
    supplier_industry_description: LongText = ""

    product_name: ShortText
    product_category: Code = ""
    description: LongText = ""
    specifications: LongText = ""
    origin: Code = ""

    moq_value: PositiveDecimal | None = None
    moq_unit: Code = ""
    price_min: PositiveDecimal | None = None
    price_max: PositiveDecimal | None = None
    currency: Code = ""
    price_basis: Code = ""
    capacity_quantity: PositiveDecimal | None = None
    capacity_unit: Code = ""
    capacity_period: Code = ""
    lead_time_value: Annotated[int, Field(gt=0)] | None = None
    lead_time_unit: Code = ""

    declared_attributes: BoundedJsonObject = Field(default_factory=dict)
    evidence: list[EvidenceInput] = Field(default_factory=list, max_length=MAX_EVIDENCE_ITEMS_PER_CANDIDATE)
