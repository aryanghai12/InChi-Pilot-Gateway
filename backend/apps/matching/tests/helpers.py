"""
Synthetic payload helpers for Django matching integration tests (contract 0.5.0).

All values are synthetic. The baseline requirement and candidate are ELIGIBLE
under the v2.2 rules, with the same product type (CUMIN_SEEDS) so the BNCS Q5
gate passes; criterion keys are examples of the data shape, not
approved business criteria.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
"""

from __future__ import annotations

import copy
from datetime import date
from decimal import Decimal

from apps.matching.schemas.matching_request import (
    CONTRACT_VERSION,
    RULES_VERSION,
    BuyerRequirementPayload,
    EvidenceCriterionPayload,
    EvidencePayload,
    MandatoryCriteriaPayload,
    PreferenceCriteriaPayload,
    SupplierCandidatePayload,
)

EVALUATION_DATE = date(2026, 12, 1)


def requirement(**overrides) -> BuyerRequirementPayload:
    fields = {
        "requirement_id": "00000000-0000-4000-8000-000000000004",
        "requirement_version": 1,
        "requirement_status": "ready_for_matching",
        "title": "Synthetic valve bodies",
        "product_category": "AGRICULTURE_FOOD",
        "product_type_code": "CUMIN_SEEDS",
        "specification_text": "Synthetic stainless steel valve body.",
        "target_market": "CN",
        "quantity_value": Decimal(8000),
        "quantity_unit": "PIECES",
        "price_unit": "PIECE",
        "required_lead_time_value": 45,
        "required_lead_time_unit": "days",
        "mandatory_criteria": (
            MandatoryCriteriaPayload(
                "spec.material_grade", "equals", {"value": "SS316"}
            ),
        ),
        "preference_criteria": (
            PreferenceCriteriaPayload("free_text_1", {"text": "Fast delivery"}),
        ),
        "evidence_criteria": (
            EvidenceCriterionPayload("TEST_REPORT", "mandatory", "presence"),
        ),
    }
    fields.update(overrides)
    return BuyerRequirementPayload(**fields)


def candidate(index: int = 1, **overrides) -> SupplierCandidatePayload:
    fields = {
        "candidate_id": f"11111111-1111-4111-8111-{index:012d}",
        "supplier_id": f"22222222-2222-4222-8222-{index:012d}",
        "supplier_version": 1,
        "product_version": 1,
        "assessment_id": f"33333333-3333-4333-8333-{index:012d}",
        "assessment_version": 1,
        "readiness_outcome": "ready_for_matching",
        "product_name": "Synthetic valve body",
        "supplier_name": "Synthetic Supplier",
        "supplier_country": "IN",
        "product_category": "Agriculture & Food",
        "product_type_code": "CUMIN_SEEDS",
        "description": "Synthetic stainless steel valve body.",
        "origin": "IN",
        "moq_value": Decimal("1000.00"),
        "moq_unit": "PIECES",
        "capacity_quantity": Decimal("10000.00"),
        "capacity_unit": "PIECES",
        "capacity_period": "MONTH",
        "lead_time_value": 28,
        "lead_time_unit": "DAYS",
        "declared_attributes": {"spec.material_grade": "SS316"},
        "evidence": (EvidencePayload("TEST_REPORT", "DOCUMENT_RECEIVED_UNVERIFIED"),),
    }
    fields.update(overrides)
    return SupplierCandidatePayload(**fields)


_ELIGIBLE_RESULT = {
    "candidate_id": "11111111-1111-4111-8111-000000000001",
    "supplier_id": "22222222-2222-4222-8222-000000000001",
    "supplier_version": 1,
    "product_version": 1,
    "assessment_id": "33333333-3333-4333-8333-000000000001",
    "assessment_version": 1,
    "readiness_outcome": "ready_for_matching",
    "eligibility_result": "ELIGIBLE",
    "mandatory_findings": [
        {
            "rule": "CATEGORY_FIT",
            "criterion_key": "category_code",
            "outcome": "PASS",
            "detail": "Synthetic.",
        },
        {
            "rule": "MOQ",
            "criterion_key": "requested_quantity_vs_moq",
            "outcome": "PASS",
            "detail": "Synthetic.",
        },
    ],
    "preferences_evaluated": True,
    "preference_findings": [
        {"preference_key": "free_text_1", "outcome": "UNKNOWN", "detail": "Synthetic."}
    ],
    "preferences_met": 0,
    "preferences_total": 1,
    "explanation": ["Result ELIGIBLE: all 2 mandatory criteria passed."],
    "warnings": [],
}


def eligible_result(**overrides) -> dict:
    result = copy.deepcopy(_ELIGIBLE_RESULT)
    result.update(overrides)
    return result


def engine_success_response(**overrides) -> dict:
    """A synthetic, contract-shaped success body from the v2.2 rules engine."""
    body = {
        "contract_version": CONTRACT_VERSION,
        "status": "completed",
        "engine": "deterministic_rules",
        "rules_version": RULES_VERSION,
        "evaluation_date": EVALUATION_DATE.isoformat(),
        "requirement_id": "00000000-0000-4000-8000-000000000004",
        "requirement_version": 1,
        "results": [eligible_result()],
        "run_warnings": [],
        "metrics": {
            "candidates_received": 1,
            "eligible": 1,
            "information_required": 0,
            "not_eligible": 0,
        },
    }
    body.update(overrides)
    return body
