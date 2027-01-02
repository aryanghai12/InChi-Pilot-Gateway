"""
Matching Result Schemas.

Defines MandatoryFinding, PreferenceFinding, MatchWarning, CandidateResult,
RunMetrics and MatchResponse — the body returned by a successful POST /match.

Baseline v2.2 §9.3–§9.4: every candidate gets ELIGIBLE, INFORMATION_REQUIRED or
NOT_ELIGIBLE from its per-criterion Pass / Unknown / Fail findings. Preferences
are evaluated for ELIGIBLE candidates only and reported as Met / Not Met /
Unknown ("Met X of Y"). There are no scores, weights, ranks or percentages.

Failures never use this model: they return the error envelope with an error
reference instead, so no partial result can be stored (D-26).

`not_included` lists candidates the engine did not evaluate because their
category is a Phase 2 category (configuration v1.3). Every submitted candidate
is in exactly one of `results` and `not_included`.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.6.0 (docs/ai/MATCHING_CONTRACT.md).
"""

from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from ai_matching.core.constants import (
    CONTRACT_VERSION,
    RULES_VERSION,
    CriterionOutcome,
    EligibilityResult,
    EngineMode,
    MatchingRule,
    PreferenceOutcome,
    QualityFlag,
    RunStatus,
)
from ai_matching.schemas.common import Code, ContractModel, Identifier, ShortText


class MandatoryFinding(ContractModel):
    """One mandatory criterion's finding for one candidate (v2.2 MCH-005)."""

    rule: MatchingRule
    criterion_key: Identifier
    outcome: CriterionOutcome
    reason_code: Code | None = None
    detail: ShortText = ""


class PreferenceFinding(ContractModel):
    """One preference's finding for one ELIGIBLE candidate (v2.2 MCH-006)."""

    preference_key: Identifier
    outcome: PreferenceOutcome
    detail: ShortText = ""


class MatchWarning(ContractModel):
    """A missing-information or data-quality warning."""

    flag: QualityFlag
    field: Code
    message: ShortText


def result_for(findings: list[MandatoryFinding]) -> EligibilityResult:
    """v2.2 §9.3: any confirmed Fail -> NOT_ELIGIBLE; else any Unknown -> INFORMATION_REQUIRED; else ELIGIBLE."""
    outcomes = {finding.outcome for finding in findings}
    if CriterionOutcome.FAIL in outcomes:
        return EligibilityResult.NOT_ELIGIBLE
    if CriterionOutcome.UNKNOWN in outcomes:
        return EligibilityResult.INFORMATION_REQUIRED
    return EligibilityResult.ELIGIBLE


class CandidateResult(ContractModel):
    """One supplier–product result with the exact input versions it was computed from (AC-18)."""

    candidate_id: Identifier
    supplier_id: Identifier
    supplier_version: int | None = Field(default=None, ge=1)
    product_version: int | None = Field(default=None, ge=1)
    assessment_id: Code | None = None
    assessment_version: int | None = Field(default=None, ge=1)
    readiness_outcome: Code | None = None

    eligibility_result: EligibilityResult
    mandatory_findings: list[MandatoryFinding] = Field(min_length=1)
    preferences_evaluated: bool
    preference_findings: list[PreferenceFinding] = Field(default_factory=list)
    preferences_met: int = Field(ge=0)
    preferences_total: int = Field(ge=0)
    explanation: list[ShortText] = Field(min_length=1)
    warnings: list[MatchWarning] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> "CandidateResult":
        if self.eligibility_result != result_for(self.mandatory_findings):
            raise ValueError(
                "eligibility_result does not follow the v2.2 §9.3 result logic."
            )
        if self.eligibility_result != EligibilityResult.ELIGIBLE and (
            self.preferences_evaluated or self.preference_findings
        ):
            raise ValueError(
                "Preferences are evaluated for ELIGIBLE candidates only (v2.2 §9.2 rule 10)."
            )
        if self.preferences_total != len(self.preference_findings):
            raise ValueError(
                "preferences_total must equal the number of preference findings."
            )
        met = sum(
            1 for p in self.preference_findings if p.outcome == PreferenceOutcome.MET
        )
        if self.preferences_met != met:
            raise ValueError(
                "preferences_met must equal the number of MET preference findings."
            )
        return self


class NotIncludedCandidate(ContractModel):
    """
    A candidate the engine did not evaluate (configuration v1.3: its category is a Phase 2
    category). It has no eligibility result and no Category Fail; only a recorded reason.
    """

    candidate_id: Identifier
    supplier_id: Identifier
    reason_code: Code
    detail: ShortText


class RunMetrics(ContractModel):
    """Counts only — no payload content."""

    candidates_received: int = Field(ge=0)
    eligible: int = Field(ge=0)
    information_required: int = Field(ge=0)
    not_eligible: int = Field(ge=0)
    not_included: int = Field(default=0, ge=0)


class MatchResponse(ContractModel):
    """A completed deterministic run. Results are listed by result group, then supplier and product ID."""

    contract_version: Literal[CONTRACT_VERSION]  # type: ignore[valid-type]
    status: Literal[RunStatus.COMPLETED]
    engine: Literal[EngineMode.DETERMINISTIC_RULES]
    rules_version: Literal[RULES_VERSION]  # type: ignore[valid-type]
    dictionary_version: str = ""
    evaluation_date: date
    requirement_id: Identifier
    requirement_version: int = Field(ge=1)
    results: list[CandidateResult] = Field(default_factory=list)
    not_included: list[NotIncludedCandidate] = Field(default_factory=list)
    run_warnings: list[ShortText] = Field(default_factory=list)
    metrics: RunMetrics

    @model_validator(mode="after")
    def _each_candidate_once(self) -> "MatchResponse":
        ids = [r.candidate_id for r in self.results] + [
            n.candidate_id for n in self.not_included
        ]
        if len(ids) != len(set(ids)):
            raise ValueError(
                "A candidate appears more than once across results and not_included."
            )
        return self
