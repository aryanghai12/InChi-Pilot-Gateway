"""
Candidate Supplier Selection and Payload Preparation Service.

Transforms registry records into the candidate payload expected by the FastAPI
matching engine. candidate_from_product() maps one registry Product (with its
Supplier and evidence metadata) to a SupplierCandidatePayload, field for field,
without filtering, scoring or guessing. Unknown values stay unknown (M3-AC2).

Each candidate carries the exact input versions it was built from: the
supplier and product `version` columns and, when the caller supplies one, the
readiness assessment (ID, version, outcome) — v2.2 §9.4, AC-18.

Evidence condition mapping (registry EvidenceItem -> v2.2 §7 code):
* presence_status "not_provided" / "missing" / "absent"  -> NOT_PROVIDED
* review_status already a v2.2 condition code (set by the
  registry verify action, e.g. "official_source_checked") -> that code
* anything else (e.g. the default "provided"/"unreviewed") -> DOCUMENT_RECEIVED_UNVERIFIED
  (v2.2 §7.1 and AC-05: a recorded document defaults to Document Received Unverified)
The engine then judges expiry against the run's evaluation date.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.3.0-proposed (payload mapping only).

STRICT OWNERSHIP BOUNDARY:
- Vishal Chauhan (C6 — Data and Platform Services Engineer) owns all Django database
  models, migrations, PostgreSQL schemas and database-level candidate query design.
- This module defines NO candidate query and NO readiness query. Callers pass products
  obtained from Vishal's candidate query (select_related("supplier") and
  prefetch_related("evidence_items", "supplier__evidence_items")) and, optionally,
  the readiness assessment chosen for each supplier.
- No eligibility filtering happens here: the v2.2 rules are evaluated by the engine.
- The registry has no structured attribute store for v2.2 specification, export or
  language attributes yet (D-23, Vishal), so declared_attributes is sent empty and
  configured `spec.*`, `export.*` and `language.*` criteria are reported Unknown.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from apps.matching.schemas.matching_request import (
    EvidencePayload,
    SupplierCandidatePayload,
)

V22_EVIDENCE_CONDITIONS = frozenset({
    "NOT_PROVIDED", "SELF_DECLARED", "DOCUMENT_RECEIVED_UNVERIFIED", "OFFICIAL_SOURCE_CHECKED",
    "THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED", "THIRD_PARTY_REPORT_SOURCE_CHECKED", "EXPIRED",
    "DISCREPANCY", "NOT_APPLICABLE",
})
_NOT_PROVIDED_PRESENCE = frozenset({"NOT_PROVIDED", "MISSING", "ABSENT"})
DEFAULT_RECORDED_CONDITION = "DOCUMENT_RECEIVED_UNVERIFIED"


@dataclass(frozen=True)
class CandidateAssessment:
    """The readiness assessment version a caller chose for a supplier (from apps.readiness)."""

    assessment_id: str
    assessment_version: int | None
    readiness_outcome: str | None


def _code(value: str | None) -> str:
    return (value or "").strip().upper().replace("-", "_").replace(" ", "_")


def evidence_condition(item) -> str:
    """The v2.2 §7 condition for one registry evidence item (see module docstring)."""
    if _code(item.presence_status) in _NOT_PROVIDED_PRESENCE:
        return "NOT_PROVIDED"
    review = _code(item.review_status)
    return review if review in V22_EVIDENCE_CONDITIONS else DEFAULT_RECORDED_CONDITION


def _evidence_payload(item) -> EvidencePayload:
    return EvidencePayload(
        evidence_type=item.document_type or "",
        condition=evidence_condition(item),
        expiry_date=item.expiry_date.isoformat() if item.expiry_date else None,
    )


def candidate_from_product(product, assessment: CandidateAssessment | None = None) -> SupplierCandidatePayload:
    """Map a registry Product to the engine candidate payload. Unknown values stay None or empty."""
    supplier = product.supplier
    evidence = [item for item in (*product.evidence_items.all(), *supplier.evidence_items.all()) if item.document_type]

    return SupplierCandidatePayload(
        candidate_id=str(product.id),
        supplier_id=str(supplier.id),
        supplier_version=getattr(supplier, "version", None),
        product_version=getattr(product, "version", None),
        assessment_id=assessment.assessment_id if assessment else None,
        assessment_version=assessment.assessment_version if assessment else None,
        readiness_outcome=assessment.readiness_outcome if assessment else None,
        supplier_name=supplier.legal_name or supplier.trade_name or "",
        supplier_country=supplier.country_of_registration or "",
        supplier_industry_description=supplier.industry_description or "",
        product_name=product.product_name,
        product_category=product.product_category or "",
        description=product.description or "",
        specifications=product.specifications or "",
        origin=product.origin or "",
        moq_value=product.moq_value,
        moq_unit=product.moq_unit or "",
        price_min=product.price_min,
        price_max=product.price_max,
        currency=product.currency or "",
        price_basis=product.price_basis or "",
        capacity_quantity=product.capacity_quantity,
        capacity_unit=product.capacity_unit or "",
        capacity_period=product.capacity_period or "",
        lead_time_value=product.lead_time_value,
        lead_time_unit=product.lead_time_unit or "",
        declared_attributes={},
        evidence=tuple(_evidence_payload(item) for item in evidence),
    )


def build_candidate_payloads(
    products: Iterable, assessments_by_supplier: Mapping[str, CandidateAssessment] | None = None
) -> tuple[SupplierCandidatePayload, ...]:
    """Map every product in order. assessments_by_supplier maps supplier ID -> the assessment to cite."""
    assessments = assessments_by_supplier or {}
    return tuple(candidate_from_product(p, assessments.get(str(p.supplier_id))) for p in products)
