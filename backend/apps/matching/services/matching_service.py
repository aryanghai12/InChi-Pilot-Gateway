"""
Matching Service Orchestrator.

Coordinates one match run between candidate preparation, the Baseline v2.2
deterministic rules engine (D-21) and result handling:

    requirement (Ready for Matching) + candidate products
      -> request_builder (requirement adapter + versioned request)
      -> supplier_selector.prefilter_candidates (CFG-05: Active supplier, product not
         archived, latest Review Complete assessment READY_FOR_MATCHING; the rest are
         reported as not included and never evaluated)
      -> supplier_selector (candidate payloads with input versions)
      -> AIEngineClient.match()  (FastAPI rules engine)
      -> MatchRunOutcome (completed with a validated response, or failed with no results)
      -> result_handler.persist_outcome() when a persister is supplied

D-26 failure behaviour. run_matching() never raises for engine-side failures:
an unreachable engine, a timeout, an engine error envelope or a
contract-violating response all become a FAILED outcome that
* carries NO results and NO eligibility result;
* preserves the requirement version, the rules version and every candidate's
  input versions;
* carries an error reference (the engine's, or one generated here when the
  engine never answered) for the audit event and the user's safe failure message;
* is never followed by an alternative engine or any fallback.
An authorised retry is simply a new call to run_matching(); nothing here blocks it.

It DOES raise InvalidMatchingPayloadError for caller errors, which are not runs:
a requirement that is not Ready for Matching (v2.2 AC-12: "no match run is
created") or that has readiness blockers. BNCS confirmed this: Requirement Not
Ready is a blocked precondition with no match run, never a failed eligibility result.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.6.0.

NOTE ON ARCHITECTURE & DECISIONS:
# Candidates come from the caller (Vishal's candidate query, C6). The DRF view that
# calls this service, its permissions (policy "match_run") and serializers belong
# to Abhishek (C5). The engine never records a disposition; humans do (M7).
"""

from __future__ import annotations

import logging
import re
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime

from django.utils import timezone

from apps.matching.exceptions.matching_exceptions import (
    InvalidMatchingPayloadError,
    MatchingEngineError,
    MatchingEngineResponseError,
)
from apps.matching.integrations.ai_engine_client import AIEngineClient
from apps.matching.schemas.matching_request import (
    ACTIVE_CATEGORY_TOKENS,
    CONTRACT_VERSION,
    RULES_VERSION,
    SupplierCandidatePayload,
)
from apps.matching.schemas.matching_response import MatchingResponsePayload
from apps.matching.services import result_handler
from apps.matching.services.request_builder import (
    build_matching_request,
    requirement_payload_from_model,
)
from apps.matching.services.supplier_selector import (
    SUPPLIER_STATUS_MAPPING_VERSION,
    CandidateAssessment,
    ExcludedCandidate,
    build_candidate_payloads,
    evidence_snapshot_for_product,
    prefilter_candidates,
)

logger = logging.getLogger(__name__)

READY_FOR_MATCHING = "ready_for_matching"
_CATEGORY_SEPARATORS = re.compile(r"[\s\-/&]+")

SAFE_FAILURE_MESSAGE = (
    "Matching could not be completed, so no results were produced. Nothing has been decided. "
    "An authorised user can retry; quote the error reference if the problem persists."
)


@dataclass(frozen=True)
class CandidateInputVersions:
    """The exact inputs one candidate was evaluated from (v2.2 MCH-003, AC-18)."""

    candidate_id: str
    supplier_id: str
    supplier_version: int | None
    product_version: int | None
    assessment_id: str | None
    assessment_version: int | None


@dataclass(frozen=True)
class MatchRunOutcome:
    """Result of one matching attempt. `response` is None exactly when status is 'failed'."""

    status: str
    requirement_id: str
    requirement_version: int
    rules_version: str
    evaluation_date: date
    correlation_id: str
    actor_id: str | None
    started_at: datetime
    finished_at: datetime
    candidates_submitted: int
    input_versions: tuple[CandidateInputVersions, ...]
    response: MatchingResponsePayload | None = None
    error_code: str = ""
    error_message: str = ""
    engine_error_code: str = ""
    error_reference: str = ""
    excluded_candidates: tuple[ExcludedCandidate, ...] = ()  # CFG-05 prefilter report
    supplier_status_mapping_version: str = (
        SUPPLIER_STATUS_MAPPING_VERSION  # v1.3: Complete = Active
    )
    contract_version: str = CONTRACT_VERSION
    dictionary_version: str = ""
    evidence_snapshots: Mapping[str, tuple[dict, ...]] = field(default_factory=dict)

    @property
    def succeeded(self) -> bool:
        return self.status == "completed"


def new_error_reference() -> str:
    """Reference for a failure the engine never answered (timeout, unreachable, bad response)."""
    return f"MRD-{uuid.uuid4().hex[:20].upper()}"


def category_is_active(category: str | None) -> bool:
    """Configuration v1.3: is this requirement category the active MVP category (any spelling)?"""
    token = _CATEGORY_SEPARATORS.sub("_", (category or "").strip().upper()).strip("_")
    return token in ACTIVE_CATEGORY_TOKENS


def _check_ready(requirement) -> None:
    """
    Blocked preconditions: no match run is created, and nothing is recorded as an eligibility result.
    * v2.2 AC-12 and configuration v1.3: any status other than READY_FOR_MATCHING is blocked
      (there is no separate "Not Ready" status);
    * the demand app's own readiness blockers;
    * configuration v1.3: a requirement in a Phase 2 (inactive) category is blocked with its reason.
    """
    if requirement.requirement_status != READY_FOR_MATCHING:
        raise InvalidMatchingPayloadError(
            "The requirement is not Ready for Matching; no match run is created."
        )
    is_ready, reasons = requirement.evaluate_readiness()
    if not is_ready:
        raise InvalidMatchingPayloadError(
            "The requirement has unresolved matching blockers: " + " ".join(reasons)
        )
    if not category_is_active(requirement.product_category):
        raise InvalidMatchingPayloadError(
            # APR-16: the approved inactive-category text.
            "Category is not active for the MVP demonstration (Phase 2). "
            "No match run is created."
        )


def _input_versions(
    candidates: Iterable[SupplierCandidatePayload],
) -> tuple[CandidateInputVersions, ...]:
    return tuple(
        CandidateInputVersions(
            c.candidate_id,
            c.supplier_id,
            c.supplier_version,
            c.product_version,
            c.assessment_id,
            c.assessment_version,
        )
        for c in candidates
    )


def run_matching(
    requirement,
    products: Iterable,
    *,
    actor=None,
    correlation_id: str = "",
    client: AIEngineClient | None = None,
    assessments_by_product: Mapping[str, CandidateAssessment] | None = None,
    persister: result_handler.MatchRunPersister | None = None,
    evaluation_date: date | None = None,
    rules_version: str = RULES_VERSION,
) -> MatchRunOutcome:
    """
    Run the v2.2 rules engine for one Ready-for-Matching requirement against the supplied products.

    assessments_by_product maps product ID -> the latest Review Complete assessment linked to that
    exact product (configuration v1.3; see supplier_selector.latest_review_complete_assessment).
    Products that may not enter the run under CFG-05 are reported in `excluded_candidates` and are
    never sent to the engine; products in a Phase 2 category come back in the engine's
    `not_included` list. Neither receives an eligibility result.
    """
    _check_ready(requirement)

    requirement_payload = requirement_payload_from_model(requirement)
    included, excluded = prefilter_candidates(products, assessments_by_product)
    candidates = build_candidate_payloads(
        included, assessments_by_product, requirement_payload.requirement_id
    )
    on_date = evaluation_date or timezone.localdate()
    request = build_matching_request(
        requirement_payload, candidates, on_date, correlation_id, rules_version
    )

    started = timezone.now()
    evidence_snapshots = {
        str(product.id): evidence_snapshot_for_product(
            product, requirement_payload.requirement_id
        )
        for product in included
    }
    base = {
        "requirement_id": requirement_payload.requirement_id,
        "requirement_version": requirement_payload.requirement_version,
        "rules_version": request.rules_version,
        "contract_version": request.contract_version,
        "dictionary_version": "",
        "evaluation_date": on_date,
        "correlation_id": correlation_id,
        "actor_id": str(actor.id) if getattr(actor, "id", None) else None,
        "started_at": started,
        "candidates_submitted": len(candidates),
        "input_versions": _input_versions(candidates),
        "excluded_candidates": excluded,
        "evidence_snapshots": evidence_snapshots,
    }
    try:
        engine = client or AIEngineClient.from_environment()
        response = engine.match(request)
        response.check_matches_request(
            request
        )  # ISSUE #119: never trust the engine's copy of the IDs
        outcome = MatchRunOutcome(
            status="completed",
            finished_at=timezone.now(),
            response=response,
            **{**base, "dictionary_version": response.dictionary_version},
        )
    except MatchingEngineError as exc:
        engine_reference = (
            getattr(exc, "error_reference", "")
            if isinstance(exc, MatchingEngineResponseError)
            else ""
        )
        reference = engine_reference or new_error_reference()
        logger.warning(
            "match_run_failed code=%s reference=%s correlation_id=%s",
            exc.code,
            reference,
            correlation_id or "-",
        )
        outcome = MatchRunOutcome(
            status="failed",
            finished_at=timezone.now(),
            error_code=exc.code,
            error_message=SAFE_FAILURE_MESSAGE,
            engine_error_code=exc.engine_code
            if isinstance(exc, MatchingEngineResponseError)
            else "",
            error_reference=reference,
            **base,
        )

    if persister is not None:
        result_handler.persist_outcome(outcome, persister, actor=actor)
    return outcome
