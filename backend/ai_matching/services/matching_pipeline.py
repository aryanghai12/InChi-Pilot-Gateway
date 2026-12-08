"""
Matching Pipeline Orchestrator — Baseline v2.2 deterministic rules engine (D-21).

    1. Requirement gate ............ stop unless the requirement is Ready for Matching (§9.2 rule 1, AC-12)
    2. Preparation and normalisation  services/preprocessing.py
    3. Requirement validation ...... §9.1 minimum and configured criteria (services/eligibility.build_rule_plan)
    4. Mandatory rules 2–9 ......... services/eligibility.evaluate_candidate (Pass / Unknown / Fail)
    5. Result logic ................ §9.3 (schemas/result.result_for)
    6. Preferences ................. §9.2 rule 10, ELIGIBLE only (services/preferences.py)
    7. Explanation ................. §9.4 (services/explainability.py)
    8. Structured response ......... schemas/result.MatchResponse

Guarantees:
* No semantic model, embedding, weight, score or percentage is used (D-05, D-21).
  The semantic provider is off and not required.
* A preference can never override a mandatory failure; preferences are not even
  evaluated unless every mandatory criterion passed (AC-13, AC-15).
* D-26: if deterministic rule evaluation cannot complete, the run raises and
  returns NO results. The engine never produces an eligibility result for a
  failed run, never bypasses a mandatory rule, never invokes an alternative
  engine (semantic or otherwise) and never records a disposition.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Implemented for D-21 / D-26 (30 Nov 2026).
"""

from __future__ import annotations

from ai_matching.core.constants import (
    CONTRACT_VERSION,
    READY_FOR_MATCHING,
    RULES_VERSION,
    EligibilityResult,
    EngineMode,
    PreferenceOutcome,
    RunStatus,
)
from ai_matching.core.exceptions import (
    MatchingEngineException,
    RequirementNotReadyError,
    RuleEvaluationError,
)
from ai_matching.core.logging import get_logger, log_stage
from ai_matching.schemas.matching import MatchRequest
from ai_matching.schemas.result import (
    CandidateResult,
    MandatoryFinding,
    MatchResponse,
    MatchWarning,
    PreferenceFinding,
    RunMetrics,
    result_for,
)
from ai_matching.schemas.supplier import SupplierCandidateInput
from ai_matching.services.eligibility import (
    RulePlan,
    build_rule_plan,
    evaluate_candidate,
)
from ai_matching.services.explainability import explain
from ai_matching.services.preferences import (
    ParsedPreference,
    evaluate_preferences,
    parse_preferences,
)
from ai_matching.services.preprocessing import (
    PreparedCandidate,
    QualityIssue,
    normalise_status,
    prepare_candidate,
    prepare_requirement,
)

logger = get_logger("pipeline")

_RESULT_ORDER = {
    EligibilityResult.ELIGIBLE: 0,
    EligibilityResult.INFORMATION_REQUIRED: 1,
    EligibilityResult.NOT_ELIGIBLE: 2,
}

NO_ELIGIBLE_WARNING = "No ELIGIBLE candidates: nothing has been promoted to fill the list."


def _warnings(issues: tuple[QualityIssue, ...]) -> list[MatchWarning]:
    return [MatchWarning(flag=i.flag, field=i.field[:100], message=i.message[:255]) for i in issues]


def _evaluate(
    request: MatchRequest,
    source: SupplierCandidateInput,
    candidate: PreparedCandidate,
    plan: RulePlan,
    preferences: tuple[ParsedPreference, ...],
) -> CandidateResult:
    evaluation = evaluate_candidate(plan, candidate.values, request.evaluation_date)
    findings = [
        MandatoryFinding(rule=f.rule, criterion_key=f.criterion_key, outcome=f.outcome, detail=f.detail)
        for f in evaluation.findings
    ]
    result = result_for(findings)
    preference_results = (
        evaluate_preferences(preferences, candidate.values, request.evaluation_date)
        if result == EligibilityResult.ELIGIBLE
        else None
    )
    preference_findings = [
        PreferenceFinding(preference_key=p.preference_key, outcome=p.outcome, detail=p.detail)
        for p in preference_results or ()
    ]
    return CandidateResult(
        candidate_id=source.candidate_id,
        supplier_id=source.supplier_id,
        supplier_version=source.supplier_version,
        product_version=source.product_version,
        assessment_id=source.assessment_id,
        assessment_version=source.assessment_version,
        readiness_outcome=source.readiness_outcome,
        eligibility_result=result,
        mandatory_findings=findings,
        preferences_evaluated=preference_results is not None,
        preference_findings=preference_findings,
        preferences_met=sum(1 for p in preference_findings if p.outcome == PreferenceOutcome.MET),
        preferences_total=len(preference_findings),
        explanation=explain(
            result=result,
            findings=evaluation.findings,
            evidence_notes=evaluation.evidence_notes,
            preferences=preference_results,
            quality_issues=candidate.quality_issues,
            supplier_id=source.supplier_id,
            supplier_version=source.supplier_version,
            candidate_id=source.candidate_id,
            product_version=source.product_version,
            requirement_id=request.requirement.requirement_id,
            requirement_version=request.requirement.requirement_version,
            assessment_id=source.assessment_id,
            assessment_version=source.assessment_version,
            evaluation_date=request.evaluation_date,
        ),
        warnings=_warnings(candidate.quality_issues),
    )


def run_pipeline(request: MatchRequest) -> MatchResponse:
    """Run the deterministic rules engine. Returns a complete response or raises (no partial results)."""
    cid = request.correlation_id

    # 1 — requirement gate (v2.2 §9.2 rule 1, AC-12). Nothing is evaluated for a non-ready requirement.
    if normalise_status(request.requirement.requirement_status) != READY_FOR_MATCHING:
        raise RequirementNotReadyError()

    # 2–3 — preparation and requirement validation (invalid configuration fails the run explicitly).
    requirement = prepare_requirement(request.requirement)
    plan = build_rule_plan(requirement, request.requirement.mandatory_criteria)
    preferences = parse_preferences(request.requirement.preference_criteria, requirement.values["preferred_evidence"])

    # 4–7 — every candidate, or none (D-26). Any unexpected error is a rule-evaluation failure.
    try:
        results = [
            _evaluate(request, source, prepare_candidate(source), plan, preferences)
            for source in request.candidates
        ]
    except MatchingEngineException:
        raise
    except Exception as exc:
        logger.warning("rule_evaluation_failed error=%s correlation_id=%s", type(exc).__name__, cid or "-")
        raise RuleEvaluationError() from exc

    results.sort(key=lambda r: (_RESULT_ORDER[r.eligibility_result], r.supplier_id, r.candidate_id))
    counts = {state: sum(1 for r in results if r.eligibility_result == state) for state in EligibilityResult}
    log_stage(logger, "completed", cid, candidates=len(results), eligible=counts[EligibilityResult.ELIGIBLE])

    return MatchResponse(
        contract_version=CONTRACT_VERSION,
        status=RunStatus.COMPLETED,
        engine=EngineMode.DETERMINISTIC_RULES,
        rules_version=RULES_VERSION,
        evaluation_date=request.evaluation_date,
        requirement_id=request.requirement.requirement_id,
        requirement_version=request.requirement.requirement_version,
        results=results,
        run_warnings=[] if counts[EligibilityResult.ELIGIBLE] else [NO_ELIGIBLE_WARNING],
        metrics=RunMetrics(
            candidates_received=len(request.candidates),
            eligible=counts[EligibilityResult.ELIGIBLE],
            information_required=counts[EligibilityResult.INFORMATION_REQUIRED],
            not_eligible=counts[EligibilityResult.NOT_ELIGIBLE],
        ),
    )
