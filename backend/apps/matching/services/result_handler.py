"""
Matching Result Handler and Persistence Coordinator.

Handles and coordinates persistence of match runs returned from the v2.2
deterministic rules engine:

* build_run_record() turns a MatchRunOutcome into persistence-ready records: one
  MatchRunRecord (rules version, evaluation date, requirement and candidate input
  versions — v2.2 AC-18) and one MatchResultRecord per candidate. A failed run
  carries NO result records, but keeps its input and rules versions and its
  error reference (D-26).
* persist_outcome() saves those records through a MatchRunPersister and writes
  the audit event in the SAME transaction.atomic() block, with
  raise_on_error=True: if the audit event cannot be written, the run is not
  stored either (v2.2 AC-23, D-26 "an audit event with an error reference").

* Candidates the CFG-05 prefilter did not admit, and candidates the engine did not
  evaluate because their category is Phase 2 (configuration v1.3), are carried on
  the run record as `excluded_candidates` (candidate, supplier, reason) and counted
  in the audit event: the prefilter / batch report. They have no result record and
  no eligibility result.
* The run record and audit event carry the supplier status mapping version (v1.3:
  Complete is treated as Active for the MVP only).

Nothing here records a disposition. Dispositions are human decisions (M7).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.5.0. Django storage is implemented in
apps.matching.models and apps.matching.services.persister.

STRICT OWNERSHIP BOUNDARY:
- Vishal Chauhan (C6 — Data and Platform Services Engineer) owns all Django database
  models, migrations, tables, and persistence schemas.
- This module defines the persistence hand-off and coordinates the atomic audit write;
  the concrete database adapter lives in apps.matching.services.persister.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any, Protocol

from django.db import transaction

from apps.audit.services import record_event
from apps.matching.schemas.matching_request import CONTRACT_VERSION

AUDIT_ACTION = "match_run"
ENGINE = "deterministic_rules"


@dataclass(frozen=True)
class MatchResultRecord:
    """One supplier–product result (v2.2 MCH-001 to MCH-007)."""

    candidate_id: str
    supplier_id: str
    supplier_version: int | None
    product_version: int | None
    assessment_id: str | None
    assessment_version: int | None
    readiness_outcome: str | None
    eligibility_result: str
    mandatory_findings: tuple[dict[str, str], ...]
    preferences_evaluated: bool
    preference_findings: tuple[dict[str, str], ...]
    preferences_met: int
    preferences_total: int
    explanation: tuple[str, ...]
    warnings: tuple[dict[str, str], ...]
    evidence_snapshot: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class MatchRunRecord:
    """One stored run. Immutable once saved; a changed input needs a new run (v2.2 AC-21)."""

    status: str
    engine: str
    rules_version: str
    evaluation_date: date
    requirement_id: str
    requirement_version: int
    actor_id: str | None
    correlation_id: str
    started_at: datetime
    finished_at: datetime
    candidates_submitted: int
    candidates_eligible: int
    candidates_information_required: int
    candidates_not_eligible: int
    input_versions: tuple[dict[str, Any], ...]
    error_code: str = ""
    error_message: str = ""
    error_reference: str = ""
    run_warnings: tuple[str, ...] = ()
    results: tuple[MatchResultRecord, ...] = field(default_factory=tuple)
    excluded_candidates: tuple[
        dict[str, str], ...
    ] = ()  # not-included report; never evaluated
    supplier_status_mapping_version: str = ""
    contract_version: str = CONTRACT_VERSION
    dictionary_version: str = ""


class MatchRunPersister(Protocol):
    """Implemented by the data layer (Vishal, C6). Must write the run and its results."""

    def save_run(self, record: MatchRunRecord) -> Any:
        """Persist the run and results; return the saved run object (must have an `id`)."""


def _result(
    item, evidence_snapshots: dict[str, tuple[dict[str, Any], ...]] | None = None
) -> MatchResultRecord:
    return MatchResultRecord(
        candidate_id=item.candidate_id,
        supplier_id=item.supplier_id,
        supplier_version=item.supplier_version,
        product_version=item.product_version,
        assessment_id=item.assessment_id,
        assessment_version=item.assessment_version,
        readiness_outcome=item.readiness_outcome,
        eligibility_result=item.eligibility_result,
        mandatory_findings=tuple(
            {
                "rule": f.rule,
                "criterion_key": f.criterion_key,
                "outcome": f.outcome,
                "detail": f.detail,
            }
            for f in item.mandatory_findings
        ),
        preferences_evaluated=item.preferences_evaluated,
        preference_findings=tuple(
            {
                "preference_key": p.preference_key,
                "outcome": p.outcome,
                "detail": p.detail,
            }
            for p in item.preference_findings
        ),
        preferences_met=item.preferences_met,
        preferences_total=item.preferences_total,
        explanation=item.explanation,
        warnings=tuple(
            {"flag": w.flag, "field": w.field, "message": w.message}
            for w in item.warnings
        ),
        evidence_snapshot=tuple((evidence_snapshots or {}).get(item.candidate_id, ())),
    )


def _not_included(outcome) -> tuple[dict[str, str], ...]:
    """Django's CFG-05 prefilter exclusions, then the engine's Phase 2 category exclusions (v1.3)."""
    prefiltered = tuple(asdict(e) for e in getattr(outcome, "excluded_candidates", ()))
    response = outcome.response
    by_engine = (
        tuple(asdict(n) for n in getattr(response, "not_included", ()))
        if response is not None
        else ()
    )
    return prefiltered + by_engine


def build_run_record(outcome) -> MatchRunRecord:
    """Persistence-ready record for a MatchRunOutcome. Failed runs have no results (D-26)."""
    response = outcome.response
    common = {
        "engine": ENGINE,
        "rules_version": outcome.rules_version,
        "contract_version": getattr(outcome, "contract_version", "") or CONTRACT_VERSION,
        "dictionary_version": getattr(outcome, "dictionary_version", ""),
        "evaluation_date": outcome.evaluation_date,
        "actor_id": outcome.actor_id,
        "correlation_id": outcome.correlation_id,
        "started_at": outcome.started_at,
        "finished_at": outcome.finished_at,
        "candidates_submitted": outcome.candidates_submitted,
        "input_versions": tuple(asdict(v) for v in outcome.input_versions),
        "excluded_candidates": _not_included(outcome),
        "supplier_status_mapping_version": getattr(
            outcome, "supplier_status_mapping_version", ""
        ),
    }
    if response is None:
        return MatchRunRecord(
            status="failed",
            requirement_id=outcome.requirement_id,
            requirement_version=outcome.requirement_version,
            candidates_eligible=0,
            candidates_information_required=0,
            candidates_not_eligible=0,
            error_code=outcome.error_code,
            error_message=outcome.error_message,
            error_reference=outcome.error_reference,
            **common,
        )
    evidence_snapshots = getattr(outcome, "evidence_snapshots", None) or {}
    return MatchRunRecord(
        status="completed",
        # The submitted requirement, not the engine's echo of it (#119).
        requirement_id=outcome.requirement_id,
        requirement_version=outcome.requirement_version,
        candidates_eligible=response.count("ELIGIBLE"),
        candidates_information_required=response.count("INFORMATION_REQUIRED"),
        candidates_not_eligible=response.count("NOT_ELIGIBLE"),
        run_warnings=response.run_warnings,
        results=tuple(_result(item, evidence_snapshots) for item in response.results),
        **common,
    )


def _reason_counts(excluded: tuple[dict[str, str], ...]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in excluded:
        counts[item["reason_code"]] = counts.get(item["reason_code"], 0) + 1
    return dict(sorted(counts.items()))


def persist_outcome(outcome, persister: MatchRunPersister, actor=None) -> Any:
    """Save the run record and its audit event atomically; neither is stored without the other."""
    record = build_run_record(outcome)
    with transaction.atomic():
        saved = persister.save_run(record)
        record_event(
            actor=actor,
            action=AUDIT_ACTION,
            obj=saved,
            outcome="success" if record.status == "completed" else "failure",
            reason=""
            if record.status == "completed"
            else f"{record.error_code} ({record.error_reference})",
            changes={
                "engine": record.engine,
                "rules_version": record.rules_version,
                "evaluation_date": record.evaluation_date.isoformat(),
                "requirement_id": record.requirement_id,
                "requirement_version": record.requirement_version,
                "candidates_submitted": record.candidates_submitted,
                "candidates_eligible": record.candidates_eligible,
                "candidates_information_required": record.candidates_information_required,
                "candidates_not_eligible": record.candidates_not_eligible,
                "candidates_not_included": len(record.excluded_candidates),
                "not_included_reasons": _reason_counts(record.excluded_candidates),
                "supplier_status_mapping_version": record.supplier_status_mapping_version,
                "error_reference": record.error_reference,
            },
            correlation_id=record.correlation_id,
            raise_on_error=True,
        )
    return saved
