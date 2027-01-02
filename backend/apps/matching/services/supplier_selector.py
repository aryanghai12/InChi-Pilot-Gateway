"""
Candidate Supplier Selection and Payload Preparation Service.

Transforms registry records into the candidate payload expected by the FastAPI
matching engine. candidate_from_product() maps one registry Product (with its
Supplier and evidence metadata) to a SupplierCandidatePayload, field for field,
without filtering, scoring or guessing. Unknown values stay unknown (M3-AC2).

Each candidate carries the exact input versions it was built from: the
supplier and product `version` columns and the readiness assessment (ID,
version, outcome) — v2.2 §9.4, AC-18.

Candidate inclusion (BNCS CFG-05, confirmed in configuration v1.3).
prefilter_candidates() admits a product only when:
* its supplier is Active. The registry has no "active" state; configuration v1.3
  allows its "complete" state to be treated as Active for the MVP only, through the
  explicit, versioned SUPPLIER_STATUS_MAPPING (version SUPPLIER_STATUS_MAPPING_VERSION,
  stored on every run record);
* the product is not archived;
* the latest Review Complete readiness assessment LINKED TO THAT PRODUCT has the
  outcome READY_FOR_MATCHING (v1.3: not merely the supplier's latest assessment;
  latest_review_complete_assessment(assessments, product_id)).
Every other product is returned as an ExcludedCandidate with a reason code, so
the run can report it as not included. Excluded products are never sent to the
engine and never receive an eligibility result. (Products in a Phase 2 category
are identified by the engine, which owns category normalisation, and reported in
its `not_included` list.)

Evidence condition mapping (registry EvidenceItem -> v2.2 §7 code):
* presence_status "not_provided" / "missing" / "absent"  -> NOT_PROVIDED
* review_status already a v2.2 condition code (set explicitly through the registry
  verify action, e.g. "official_source_checked" or "document_received_unverified")
  -> that code
* anything else (e.g. the registry default "unreviewed") -> "" (no condition)
APR-19 (BNCS, December 2026): the evidence condition must be explicit and has no
default. An item with no explicitly recorded condition is sent with an empty
condition, which the engine flags as unrecognised: it cannot satisfy any criterion,
so the finding is Unknown until a user records the condition. (Earlier, AC-05, such
an item defaulted to Document Received Unverified.)
The engine then judges expiry against the run's evaluation date.

The product's product_type_code (BNCS Q5) is sent as recorded; the engine applies the
exact-match gate (missing or different gives NOT_ELIGIBLE).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.8.0 (payload mapping and CFG-05 inclusion logic).

STRICT OWNERSHIP BOUNDARY:
- Vishal Chauhan (C6 — Data and Platform Services Engineer) owns all Django database
  models, migrations, PostgreSQL schemas and database-level candidate query design.
- This module defines NO candidate query and NO readiness query. Callers pass products
  obtained from Vishal's candidate query (select_related("supplier") and
  prefetch_related("evidence_items", "supplier__evidence_items")) and, per product,
  the readiness assessment to cite (latest_review_complete_assessment() picks it from
  the assessments the caller loaded, e.g. prefetch_related("readiness_assessments")).
- No eligibility filtering happens here: the v2.2 rules are evaluated by the engine.
  The CFG-05 prefilter only decides which candidates may enter the run at all.
- Dictionary v0.9.2 attributes (NEW-54, APR-14) are stored on the product, but they are
  sent only while MATCHING_DICTIONARY_ENABLED is on. It is off until BNCS activates them.
- Product price units are stored on the registry model and passed through without conversion.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from apps.matching.schemas.matching_request import (
    ConfirmedEvidenceFailurePayload,
    EvidencePayload,
    SupplierCandidatePayload,
)
from apps.registry.dictionary_attributes import dictionary_enabled

V22_EVIDENCE_CONDITIONS = frozenset(
    {
        "NOT_PROVIDED",
        "SELF_DECLARED",
        "DOCUMENT_RECEIVED_UNVERIFIED",
        "OFFICIAL_SOURCE_CHECKED",
        "THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED",
        "THIRD_PARTY_REPORT_SOURCE_CHECKED",
        "EXPIRED",
        "DISCREPANCY",
        "NOT_APPLICABLE",
    }
)
_NOT_PROVIDED_PRESENCE = frozenset({"NOT_PROVIDED", "MISSING", "ABSENT"})
# APR-19: no default evidence condition. Sent when none was explicitly recorded.
NO_RECORDED_CONDITION = ""

# CFG-05 supplier status mapping. Configuration v1.3 (BNCS): the registry "complete"
# state may be treated as Active for this MVP only, recorded as an explicit,
# versioned mapping. Any status not listed is not Active. Bump the version whenever
# the mapping changes; it is stored on every run record and audit event.
SUPPLIER_STATUS_MAPPING_VERSION = "mvp-supplier-status-v1"
SUPPLIER_STATUS_MAPPING: Mapping[str, str] = {
    "ACTIVE": "ACTIVE",
    "COMPLETE": "ACTIVE",  # MVP only (configuration v1.3)
}
REVIEW_COMPLETE = "REVIEW_COMPLETE"
READY_FOR_MATCHING = "READY_FOR_MATCHING"

# Reason codes for candidates not included in a run (CFG-05 prefilter report).
SUPPLIER_NOT_ACTIVE = "supplier_not_active"
PRODUCT_ARCHIVED = "product_archived"
NO_REVIEW_COMPLETE_ASSESSMENT = "no_review_complete_assessment"
ASSESSMENT_NOT_READY_FOR_MATCHING = "assessment_not_ready_for_matching"


@dataclass(frozen=True)
class CandidateAssessment:
    """The readiness assessment version cited for one candidate product (from apps.readiness)."""

    assessment_id: str
    assessment_version: int | None
    readiness_outcome: str | None
    workflow_state: str = ""


@dataclass(frozen=True)
class ExcludedCandidate:
    """A product that did not enter the run, and why (CFG-05). It has no eligibility result."""

    candidate_id: str
    supplier_id: str
    reason_code: str
    detail: str


def _code(value: str | None) -> str:
    return (value or "").strip().upper().replace("-", "_").replace(" ", "_")


def _linked_product_ids(assessment) -> set[str]:
    """IDs of the products an assessment is linked to (ReadinessAssessment.linked_products)."""
    ids = getattr(assessment, "linked_product_ids", None)
    if ids is None:
        ids = [product.id for product in assessment.linked_products.all()]
    return {str(product_id) for product_id in ids}


def latest_review_complete_assessment(
    assessments: Iterable, product_id
) -> CandidateAssessment | None:
    """
    The latest Review Complete readiness assessment linked to the exact candidate product, or None.

    Configuration v1.3: readiness is judged per product, not by the supplier's latest assessment.
    `assessments` are apps.readiness ReadinessAssessment rows the caller loaded (for example the
    product's `readiness_assessments`, or all of the supplier's). Only those whose
    `linked_products` include `product_id` count. "Latest" is the newest created_at, then the
    highest version, then the highest ID (only so that a tie always gives the same answer; the
    dashboard uses the same order). Its outcome is returned as recorded; prefilter_candidates()
    decides whether it is ready.
    """
    wanted = str(product_id)
    complete = [
        a
        for a in assessments
        if _code(a.workflow_state) == REVIEW_COMPLETE
        and wanted in _linked_product_ids(a)
    ]
    if not complete:
        return None
    latest = max(complete, key=lambda a: (a.created_at, a.version or 0, str(a.id)))
    return CandidateAssessment(
        str(latest.id), latest.version, latest.readiness_outcome, latest.workflow_state
    )


def supplier_is_active(supplier) -> bool:
    """CFG-05 through the versioned SUPPLIER_STATUS_MAPPING (v1.3: Complete = Active, MVP only)."""
    return (
        SUPPLIER_STATUS_MAPPING.get(_code(getattr(supplier, "record_status", "")))
        == "ACTIVE"
    )


def _exclusion(
    product, assessment: CandidateAssessment | None
) -> tuple[str, str] | None:
    """(reason_code, detail) when a product may not enter a run (CFG-05, v1.3); None when it may."""
    if not supplier_is_active(product.supplier):
        status = (
            _code(getattr(product.supplier, "record_status", "")).lower() or "unknown"
        )
        return (
            SUPPLIER_NOT_ACTIVE,
            f"Supplier status is '{status}', not Active (mapping {SUPPLIER_STATUS_MAPPING_VERSION}).",
        )
    if _code(getattr(product, "record_status", "")) == "ARCHIVED":
        return PRODUCT_ARCHIVED, "The product is archived."
    if assessment is None or _code(assessment.workflow_state) != REVIEW_COMPLETE:
        return (
            NO_REVIEW_COMPLETE_ASSESSMENT,
            "No Review Complete readiness assessment is linked to this product.",
        )
    if _code(assessment.readiness_outcome) != READY_FOR_MATCHING:
        outcome = (assessment.readiness_outcome or "none").lower()
        return (
            ASSESSMENT_NOT_READY_FOR_MATCHING,
            f"The product's latest Review Complete assessment outcome is '{outcome}', not Ready for Matching.",
        )
    return None


def prefilter_candidates(
    products: Iterable,
    assessments_by_product: Mapping[str, CandidateAssessment] | None = None,
) -> tuple[list, tuple[ExcludedCandidate, ...]]:
    """
    Split products into those that may enter the run and those reported as not included (CFG-05).
    assessments_by_product maps product ID -> that product's latest Review Complete assessment.
    """
    assessments = assessments_by_product or {}
    included, excluded = [], []
    for product in products:
        reason = _exclusion(product, assessments.get(str(product.id)))
        if reason is None:
            included.append(product)
        else:
            excluded.append(
                ExcludedCandidate(str(product.id), str(product.supplier_id), *reason)
            )
    return included, tuple(excluded)


def evidence_condition(item) -> str:
    """The v2.2 §7 condition for one registry evidence item (see module docstring)."""
    if _code(item.presence_status) in _NOT_PROVIDED_PRESENCE:
        return "NOT_PROVIDED"
    review = _code(item.review_status)
    return review if review in V22_EVIDENCE_CONDITIONS else NO_RECORDED_CONDITION


def _confirmed_failure(item, requirement_id) -> ConfirmedEvidenceFailurePayload | None:
    """
    The latest Reviewer-confirmed failure of this evidence whose stored scope covers this
    requirement (NEW-28, CFG-01; APR-43, NEW-39), or None.
    """
    failures = getattr(item, "confirmed_failures", None)
    if failures is None:
        return None
    records = [
        failure
        for failure in (failures.all() if hasattr(failures, "all") else failures)
        if failure.applies_to(requirement_id, item)
    ]
    if not records:
        return None
    latest = max(records, key=lambda f: (f.confirmed_at, str(f.id)))
    return ConfirmedEvidenceFailurePayload(
        reason=latest.reason, audit_event_id=str(latest.audit_event_id)
    )


def _evidence_payload(item, requirement_id=None) -> EvidencePayload:
    return EvidencePayload(
        evidence_type=item.document_type or "",
        condition=evidence_condition(item),
        expiry_date=item.expiry_date.isoformat() if item.expiry_date else None,
        test_date=(
            item.test_date.isoformat() if getattr(item, "test_date", None) else None
        ),
        lot_number=getattr(item, "lot_number", "") or "",
        reviewer_confirmed_failure=_confirmed_failure(item, requirement_id),
    )


def evidence_item_snapshot(item, requirement_id=None) -> dict:
    """
    Plain-JSON snapshot of one EvidenceItem at evaluation time (NEW-50, APR-46).
    Preserves lot, test/expiry dates, review status, and scoped confirmed failure.
    """
    confirmed = _confirmed_failure(item, requirement_id)
    subject_type = getattr(item, "subject_type", "") or (
        "product" if getattr(item, "product_id", None) else "supplier"
    )
    subject_id = (
        getattr(item, "subject_id", None)
        or getattr(item, "product_id", None)
        or getattr(item, "supplier_id", None)
    )
    return {
        "id": str(item.id),
        "subject_type": subject_type,
        "subject_id": str(subject_id) if subject_id is not None else "",
        "document_type": item.document_type or "",
        "evidence_reference": getattr(item, "evidence_reference", "") or "",
        "presence_status": getattr(item, "presence_status", "") or "",
        "review_status": getattr(item, "review_status", "") or "",
        "condition": evidence_condition(item),
        "issue_date": (
            item.issue_date.isoformat() if getattr(item, "issue_date", None) else None
        ),
        "expiry_date": (
            item.expiry_date.isoformat() if getattr(item, "expiry_date", None) else None
        ),
        "test_date": (
            item.test_date.isoformat() if getattr(item, "test_date", None) else None
        ),
        "lot_number": getattr(item, "lot_number", "") or "",
        "updated_at": (
            item.updated_at.isoformat() if getattr(item, "updated_at", None) else None
        ),
        "reviewer_confirmed_failure": (
            {"reason": confirmed.reason, "audit_event_id": confirmed.audit_event_id}
            if confirmed is not None
            else None
        ),
    }


def evidence_snapshot_for_product(product, requirement_id=None) -> tuple[dict, ...]:
    """Snapshot all typed evidence items evaluated for one candidate product and its supplier."""
    supplier = product.supplier
    items = (
        item
        for item in (*product.evidence_items.all(), *supplier.evidence_items.all())
        if item.document_type
    )
    return tuple(evidence_item_snapshot(item, requirement_id) for item in items)


def candidate_from_product(
    product, assessment: CandidateAssessment | None = None, requirement_id=None
) -> SupplierCandidatePayload:
    """
    Map a registry Product to the engine candidate payload. Unknown values stay None or empty.
    Confirmed evidence failures are sent only for the requirement they were confirmed for.
    """
    supplier = product.supplier
    evidence = [
        item
        for item in (*product.evidence_items.all(), *supplier.evidence_items.all())
        if item.document_type
    ]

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
        product_type_code=getattr(product, "product_type_code", "") or "",
        description=product.description or "",
        specifications=product.specifications or "",
        origin=product.origin or "",
        moq_value=product.moq_value,
        moq_unit=product.moq_unit or "",
        price_min=product.price_min,
        price_max=product.price_max,
        currency=product.currency or "",
        price_basis=product.price_basis or "",
        price_unit=product.price_unit or "",
        capacity_quantity=product.capacity_quantity,
        capacity_unit=product.capacity_unit or "",
        capacity_period=product.capacity_period or "",
        lead_time_value=product.lead_time_value,
        lead_time_unit=product.lead_time_unit or "",
        declared_attributes=(
            dict(getattr(product, "declared_attributes", None) or {})
            if dictionary_enabled()
            else {}
        ),
        evidence=tuple(_evidence_payload(item, requirement_id) for item in evidence),
    )


def build_candidate_payloads(
    products: Iterable,
    assessments_by_product: Mapping[str, CandidateAssessment] | None = None,
    requirement_id=None,
) -> tuple[SupplierCandidatePayload, ...]:
    """Map every product in order. assessments_by_product maps product ID -> the assessment to cite (v1.3)."""
    assessments = assessments_by_product or {}
    return tuple(
        candidate_from_product(p, assessments.get(str(p.id)), requirement_id)
        for p in products
    )
