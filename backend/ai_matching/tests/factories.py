"""
Synthetic test payload factories (contract 0.5.0).

All values are synthetic and clearly fake. The baseline requirement and
candidate are built so that the candidate is ELIGIBLE under the v2.2 rules;
tests override one field at a time to exercise each rule.

The baseline requirement and candidate use the only active MVP category,
AGRICULTURE_FOOD (configuration v1.3), with the same product type, CUMIN_SEEDS, so the
BNCS Q5 product type gate passes. The worked_example_* builders encode
Baseline v2.2 §11 Examples A, B and C as synthetic payloads in their own v2.2
categories, which are Phase 2 for the MVP: run them with
active_categories=WORKED_EXAMPLE_CATEGORIES. Supplier and product names are the
baseline's illustrative names; every identifier and number not stated in §11 is
synthetic.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
"""

from __future__ import annotations

import copy
import os

from ai_matching.core.constants import (
    CONTRACT_VERSION,
    ENGINE_TOKEN_ENV,
    ENGINE_TOKEN_HEADER,
    RULES_VERSION,
)

EVALUATION_DATE = "2026-12-01"

# TD-13: a synthetic engine token for tests only. It is not a secret and never configures a
# real environment.
TEST_ENGINE_TOKEN = "dummy-test-token-not-a-secret"


def engine_auth_headers() -> dict[str, str]:
    """
    The X-Engine-Token header for an in-process call to POST /match (TD-13).

    Uses MATCHING_INTERNAL_TOKEN when the environment (for example CI) already sets a
    non-blank one; otherwise sets the synthetic TEST_ENGINE_TOKEN, so the engine and the
    caller always agree.
    """
    token = os.environ.get(ENGINE_TOKEN_ENV, "").strip()
    if not token:
        token = os.environ[ENGINE_TOKEN_ENV] = TEST_ENGINE_TOKEN
    return {ENGINE_TOKEN_HEADER: token}


# Categories of the v2.2 §11 worked examples (Phase 2 for the MVP).
WORKED_EXAMPLE_CATEGORIES = frozenset(
    {"ENG_COMPONENT", "SHELF_STABLE_FOOD", "INDUSTRIAL_INPUT"}
)

_REQUIREMENT = {
    "requirement_id": "00000000-0000-4000-8000-000000000004",
    "requirement_version": 1,
    "requirement_status": "ready_for_matching",
    "title": "Synthetic valve bodies",
    "product_category": "AGRICULTURE_FOOD",
    "product_type_code": "CUMIN_SEEDS",
    "specification_text": "Synthetic stainless steel valve body, grade and bore as configured.",
    "target_market": "CN",
    "quantity_value": "8000",
    "quantity_unit": "PIECE",
    "target_price_min": None,
    "target_price_max": None,
    "currency_code": "",
    "price_basis": "",
    "price_unit": "PIECE",
    "required_lead_time_value": 45,
    "required_lead_time_unit": "days",
    "mandatory_criteria": [
        {
            "criterion_key": "spec.material_grade",
            "operator": "equals",
            "value": {"value": "SS316"},
        },
    ],
    "preference_criteria": [],
    "evidence_criteria": [
        {
            "evidence_type": "TEST_REPORT",
            "classification": "mandatory",
            "verification": "presence",
        }
    ],
}

_CANDIDATE = {
    "candidate_id": "11111111-1111-4111-8111-000000000001",
    "supplier_id": "22222222-2222-4222-8222-000000000001",
    "supplier_version": 3,
    "product_version": 2,
    "assessment_id": "33333333-3333-4333-8333-000000000001",
    "assessment_version": 1,
    "readiness_outcome": "ready_for_matching",
    "supplier_name": "Synthetic Supplier One",
    "supplier_country": "IN",
    "supplier_industry_description": "Synthetic precision machining.",
    "product_name": "Synthetic valve body",
    "product_category": "Agriculture & Food",
    "product_type_code": "CUMIN_SEEDS",
    "description": "Synthetic stainless steel valve body.",
    "specifications": "Synthetic grade SS316.",
    "origin": "IN",
    "moq_value": "1000",
    "moq_unit": "PIECES",
    "price_min": "10",
    "price_max": "12",
    "currency": "usd",
    "price_basis": "FOB",
    "price_unit": "PIECES",
    "capacity_quantity": "10000",
    "capacity_unit": "PIECES",
    "capacity_period": "monthly",
    "lead_time_value": 28,
    "lead_time_unit": "Days",
    "declared_attributes": {"spec.material_grade": "SS316"},
    "evidence": [
        {
            "evidence_type": "TEST_REPORT",
            "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
        }
    ],
}


def requirement_payload(**overrides) -> dict:
    payload = copy.deepcopy(_REQUIREMENT)
    payload.update(overrides)
    return payload


def candidate_payload(index: int = 1, **overrides) -> dict:
    payload = copy.deepcopy(_CANDIDATE)
    payload["candidate_id"] = f"11111111-1111-4111-8111-{index:012d}"
    payload["supplier_id"] = f"22222222-2222-4222-8222-{index:012d}"
    payload.update(overrides)
    return payload


def match_request_payload(
    candidates: list[dict] | None = None, requirement: dict | None = None, **overrides
) -> dict:
    payload = {
        "contract_version": CONTRACT_VERSION,
        "correlation_id": "test-correlation-id",
        "rules_version": RULES_VERSION,
        "evaluation_date": EVALUATION_DATE,
        "requirement": requirement
        if requirement is not None
        else requirement_payload(),
        "candidates": candidates
        if candidates is not None
        else [candidate_payload(1), candidate_payload(2)],
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# Baseline v2.2 §11 worked examples
# ---------------------------------------------------------------------------


def worked_example_a() -> dict:
    """§11.1 Example A — eligible engineering component. Expected: ELIGIBLE; ISO preference Met (unverified)."""
    requirement = requirement_payload(
        title="Stainless steel valve bodies",
        product_category="ENG_COMPONENT",
        product_type_code="",  # no product types in Phase 2 categories
        specification_text="Required material grade and dimensions.",
        quantity_value="8000",
        quantity_unit="PIECE",
        required_lead_time_value=45,  # delivery within 45 days
        required_lead_time_unit="days",
        mandatory_criteria=[
            {
                "criterion_key": "spec.material_grade",
                "operator": "equals",
                "value": {"value": "SS316"},
            },
            {
                "criterion_key": "spec.bore_diameter",
                "operator": "equals",
                "value": {"value": 40, "unit": "MM"},
            },
        ],
        evidence_criteria=[
            {
                "evidence_type": "DIMENSIONAL_TEST_REPORT",
                "classification": "mandatory",
                "verification": "presence",
            },  # test report mandatory
            {
                "evidence_type": "ISO_CERTIFICATE",
                "classification": "preferred",
                "verification": "presence",
            },  # ISO preferred
        ],
    )
    candidate = candidate_payload(
        1,
        supplier_name="Bharat Precision Components Pvt Ltd",
        product_name="Stainless steel valve body VB-40",
        product_category="Engineering Component",
        product_type_code="",
        capacity_quantity="10000",
        capacity_unit="PIECE",
        capacity_period="month",  # 10,000 pieces/month
        moq_value="1000",
        moq_unit="PIECE",  # MOQ 1,000
        lead_time_value=28,
        lead_time_unit="days",  # lead time 28 days
        declared_attributes={
            "spec.material_grade": "SS316",
            "spec.bore_diameter": {"value": 40, "unit": "MM"},
        },
        evidence=[
            {
                "evidence_type": "ISO_CERTIFICATE",
                "condition": "DOCUMENT_RECEIVED_UNVERIFIED",
            },
            {
                "evidence_type": "DIMENSIONAL_TEST_REPORT",
                "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
            },
        ],  # no expired items
    )
    return match_request_payload(candidates=[candidate], requirement=requirement)


def worked_example_b() -> dict:
    """§11.2 Example B — shelf-stable food. Expected: INFORMATION_REQUIRED; preferences not evaluated."""
    requirement = requirement_payload(
        title="Shelf-stable mango pulp",
        product_category="SHELF_STABLE_FOOD",
        product_type_code="",
        specification_text="Specified Brix range.",
        quantity_value="10",
        quantity_unit="METRIC_TONNE",  # 10 tonnes
        required_lead_time_value=30,  # delivery within 30 days
        required_lead_time_unit="days",
        mandatory_criteria=[
            {
                "criterion_key": "spec.brix",
                "operator": "between",
                "value": {"value": [14, 16]},
            },
        ],
        preference_criteria=[
            {
                "preference_key": "language.mandarin_ready_label",
                "value": {"operator": "equals", "value": True},
            },
        ],
        evidence_criteria=[
            {
                "evidence_type": "PRODUCT_TEST_REPORT",
                "classification": "mandatory",
                "verification": "presence",
            }
        ],
    )
    candidate = candidate_payload(
        1,
        supplier_name="Southern Harvest Foods LLP",
        product_name="Shelf-stable mango pulp",
        product_category="SHELF_STABLE_FOOD",
        product_type_code="",
        capacity_quantity="20",
        capacity_unit="METRIC_TONNE",
        capacity_period="month",  # 20 MT/month
        moq_value="5",
        moq_unit="METRIC_TONNE",  # MOQ 5 tonnes
        lead_time_value=21,
        lead_time_unit="days",  # lead time 21 days
        declared_attributes={},  # Brix not confirmed: specification Partial
        evidence=[
            {"evidence_type": "PRODUCT_TEST_REPORT", "condition": "EXPIRED"},
            {"evidence_type": "PACKAGING_DECLARATION", "condition": "SELF_DECLARED"},
        ],
    )
    return match_request_payload(candidates=[candidate], requirement=requirement)


def worked_example_c() -> dict:
    """§11.3 Example C — MOQ above the trial order. Expected: NOT_ELIGIBLE for this requirement."""
    requirement = requirement_payload(
        title="Industrial additive trial order",
        product_category="INDUSTRIAL_INPUT",
        product_type_code="",
        specification_text="Synthetic industrial additive.",
        quantity_value="200",
        quantity_unit="KILOGRAM",  # 200 kg trial order
        required_lead_time_value=None,
        mandatory_criteria=[],  # MOQ is mandatory: always evaluated by rule 5
        evidence_criteria=[],
    )
    candidate = candidate_payload(
        1,
        product_name="Industrial additive",
        product_category="INDUSTRIAL_INPUT",
        product_type_code="",
        capacity_quantity="5000",
        capacity_unit="KG",
        capacity_period="month",
        moq_value="500",
        moq_unit="KG",  # offered only in 500 kg minimum lots
        declared_attributes={},
        evidence=[],
    )
    return match_request_payload(candidates=[candidate], requirement=requirement)
