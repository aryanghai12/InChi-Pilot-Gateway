"""
Buyer Requirement Schemas.

Defines BuyerRequirementInput, MandatoryCriteriaInput, PreferenceCriteriaInput
and EvidenceCriterionInput. Mandatory criteria and preferences are structurally
separate (v2.2 REQ-014, REQ-015; MVP_FEATURES M5-AC1).

The built-in v2.2 §9.2 rules read the requirement's own fields (category,
specification, quantity and unit, maximum lead time, target price with currency
and basis, required evidence). `mandatory_criteria` and `preference_criteria`
carry the buyer's configured attributes (docs/ai/MATCHING_CONTRACT.md §6).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.6.0 (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# BNCS Q5: product_type_code is a built-in exact-match gate, not a configured criterion.
# D-04 / D-05 are decided by Baseline v2.2: a fixed rule sequence and no weights.
# No weight or weight key travels in the requirement.
# BNCS CFG-01: each evidence criterion says whether presence is enough or a
# source check is needed, and whether a self-declaration is permitted.
# BNCS CFG-07: price_unit must match the supplier's exactly.
# BNCS CFG-08: the delivery window is the fulfilment window for monthly capacity.
"""

from datetime import date

from pydantic import Field, model_validator

from ai_matching.core.constants import (
    MAX_CRITERIA_PER_REQUIREMENT,
    EvidenceVerification,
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


class MandatoryCriteriaInput(ContractModel):
    """One buyer-configured mandatory criterion (v2.2 REQ-014)."""

    criterion_key: Identifier
    operator: Identifier
    value: BoundedJsonObject = Field(default_factory=dict)


class PreferenceCriteriaInput(ContractModel):
    """One buyer preference (v2.2 REQ-015). Shown as Met / Not Met / Unknown; never weighted."""

    preference_key: Identifier
    value: BoundedJsonObject = Field(default_factory=dict)


class EvidenceCriterionInput(ContractModel):
    """Required or preferred evidence type (v2.2 REQ-016)."""

    evidence_type: Identifier
    classification: Code = Field(description="'mandatory' or 'preferred'.")
    verification: EvidenceVerification | None = Field(
        default=None,
        description=(
            "CFG-01 accepted assurance level: 'presence' (an unverified document is enough) or "
            "'source_check'. Missing means undefined: the criterion is incomplete and its finding "
            "is Unknown (configuration v1.3), even when declaration_permitted is true (APR-15)."
        ),
    )
    declaration_permitted: bool = Field(
        default=False,
        description=(
            "CFG-01: a SELF_DECLARED item may satisfy this criterion only when true. A separate "
            "Yes or No that never sets the assurance level (APR-15)."
        ),
    )
    lot_number: ShortText = Field(
        default="",
        description=(
            "Optional required lot or batch identifier for tested evidence (NEW-40, APR-48)."
        ),
    )

    @model_validator(mode="after")
    def _declaration_needs_presence_only(self) -> "EvidenceCriterionInput":
        if (
            self.declaration_permitted
            and self.verification == EvidenceVerification.SOURCE_CHECK
        ):
            raise ValueError(
                "A source-check evidence criterion cannot also permit a self-declaration."
            )
        return self


class BuyerRequirementInput(ContractModel):
    """One exact version of a buyer requirement (v2.2 REQ-001 to REQ-017)."""

    requirement_id: Identifier
    requirement_version: int = Field(ge=1)
    requirement_status: Code = Field(
        description="Must be Ready for Matching (v2.2 §9.2 rule 1)."
    )
    title: ShortText = ""
    product_category: Code = ""
    product_type_code: Code = Field(
        default="",
        description=(
            "BNCS Q5 product type (CUMIN_SEEDS or BLACK_PEPPER). Required for a category with "
            "approved product types; compared by exact equality, never Preferred."
        ),
    )
    specification_text: LongText = ""
    target_market: Code = ""

    quantity_value: PositiveDecimal | None = None
    quantity_unit: Code = ""
    target_price_min: PositiveDecimal | None = None
    target_price_max: PositiveDecimal | None = None
    currency_code: Code = ""
    price_basis: Code = ""
    price_unit: Code = Field(
        default="", description="Quantity unit the target price is per (CFG-07)."
    )
    required_lead_time_value: int | None = Field(default=None, gt=0)
    required_lead_time_unit: Code = ""
    delivery_window_start: date | None = None
    delivery_window_end: date | None = None

    mandatory_criteria: list[MandatoryCriteriaInput] = Field(
        default_factory=list, max_length=MAX_CRITERIA_PER_REQUIREMENT
    )
    preference_criteria: list[PreferenceCriteriaInput] = Field(
        default_factory=list, max_length=MAX_CRITERIA_PER_REQUIREMENT
    )
    evidence_criteria: list[EvidenceCriterionInput] = Field(
        default_factory=list, max_length=MAX_CRITERIA_PER_REQUIREMENT
    )

    @model_validator(mode="after")
    def _delivery_window_ordered(self) -> "BuyerRequirementInput":
        start, end = self.delivery_window_start, self.delivery_window_end
        if start is not None and end is not None and end < start:
            raise ValueError(
                "delivery_window_end must not be before delivery_window_start."
            )
        return self
