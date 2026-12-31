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
Status: Contract 0.6.0 (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# declared_attributes holds supplier-declared technical attributes compared by
# configured `spec.*` criteria. The registry has no structured attribute store
# yet (Vishal, D-23; attribute dictionary CFG-06/CFG-11 pending BNCS), so Django
# currently sends an empty object and those criteria are Unknown.
# BNCS CFG-05: only a candidate whose latest Review Complete assessment has the
# outcome READY_FOR_MATCHING may enter a run. Django prefilters the others out
# and reports them; the engine refuses any that slips through (422), so such a
# candidate can never receive an eligibility result.
"""

from datetime import date
from typing import Annotated

from pydantic import Field, field_validator

from ai_matching.core.constants import (
    MAX_EVIDENCE_ITEMS_PER_CANDIDATE,
    READY_FOR_MATCHING,
)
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


class ConfirmedEvidenceFailure(ContractModel):
    """
    An objective failure an authorised Reviewer recorded for this evidence (BNCS CFG-01).

    Only Django may send it, and only from a Reviewer action that has a reason and an
    audit event. The engine never creates one: missing, expired or discrepant evidence
    without it stays Unknown, and an interpretation problem never becomes one (CFG-02).
    """

    reason: ShortText = Field(min_length=1)
    audit_event_id: Identifier


class EvidenceInput(ContractModel):
    """One evidence record (v2.2 EVD-003, EVD-004, EVD-007). Receipt is not verification (§7)."""

    evidence_type: Identifier
    condition: Code = Field(
        description="v2.2 §7 evidence condition code, e.g. DOCUMENT_RECEIVED_UNVERIFIED."
    )
    expiry_date: date | None = None
    test_date: date | None = Field(
        default=None,
        description="Laboratory report test date for the 90-day validity window (NEW-40, APR-48).",
    )
    lot_number: ShortText = Field(
        default="",
        description="Tested lot or batch identifier (NEW-40, APR-48).",
    )
    reviewer_confirmed_failure: ConfirmedEvidenceFailure | None = None


class SupplierCandidateInput(ContractModel):
    """A matching candidate: one product with its supplier's attributes and input versions."""

    candidate_id: Identifier = Field(description="Product ID (UUID string).")
    supplier_id: Identifier
    supplier_version: Version | None = None
    product_version: Version | None = None
    assessment_id: Code = Field(
        min_length=1,
        description="Latest Review Complete readiness assessment (CFG-05).",
    )
    assessment_version: Version
    readiness_outcome: Code = Field(description="Must be READY_FOR_MATCHING (CFG-05).")

    supplier_name: ShortText = ""
    supplier_country: Code = ""
    supplier_industry_description: LongText = ""

    product_name: ShortText
    product_category: Code = ""
    product_type_code: Code = Field(
        default="",
        description="BNCS Q5 product type of the registry product (CUMIN_SEEDS or BLACK_PEPPER).",
    )
    description: LongText = ""
    specifications: LongText = ""
    origin: Code = ""

    moq_value: PositiveDecimal | None = None
    moq_unit: Code = ""
    price_min: PositiveDecimal | None = None
    price_max: PositiveDecimal | None = None
    currency: Code = ""
    price_basis: Code = ""
    price_unit: Code = Field(
        default="", description="Quantity unit the price is per (CFG-07)."
    )
    capacity_quantity: PositiveDecimal | None = None
    capacity_unit: Code = ""
    capacity_period: Code = ""
    lead_time_value: Annotated[int, Field(gt=0)] | None = None
    lead_time_unit: Code = ""

    declared_attributes: BoundedJsonObject = Field(default_factory=dict)
    evidence: list[EvidenceInput] = Field(
        default_factory=list, max_length=MAX_EVIDENCE_ITEMS_PER_CANDIDATE
    )

    @field_validator("readiness_outcome")
    @classmethod
    def _ready_for_matching_only(cls, value: str) -> str:
        """CFG-05: a candidate that is not ready must be prefiltered by Django, never evaluated."""
        if (
            value.strip().upper().replace("-", "_").replace(" ", "_")
            != READY_FOR_MATCHING
        ):
            raise ValueError(
                "Only candidates with a READY_FOR_MATCHING readiness outcome may enter a match run."
            )
        return value
