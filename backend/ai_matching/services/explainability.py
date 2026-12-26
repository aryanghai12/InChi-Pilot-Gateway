"""
Deterministic Explanation Generator (Baseline v2.2 §9.4).

Every result's explanation states, from values the rules actually computed:
* why the result occurred (§9.3 logic) and which rules decided it;
* the exact inputs: supplier, product, requirement version, assessment version,
  rules version and evaluation date;
* every criterion-level finding (Pass / Unknown / Fail with its reason);
* what information is missing or unresolved;
* which evidence conditions affected it (receipt is not verification, §7);
* whether preferences were evaluated, and "Met X of Y" when they were.

No confidence percentage, score, rank or unsupported compliance claim is ever
produced (§9.4, §10.1). No LLM is used (D-20).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Implemented for D-21 (30 Nov 2026).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from ai_matching.core.constants import (
    RULE_LABELS,
    RULES_VERSION,
    CriterionOutcome,
    EligibilityResult,
    PreferenceOutcome,
)
from ai_matching.services.eligibility import EvidenceNote, Finding
from ai_matching.services.preferences import PreferenceResult
from ai_matching.services.preprocessing import QualityIssue

DECISION_SUPPORT_NOTE = (
    "Decision support only: a Reviewer records the disposition. This result is not a verification, "
    "certification or compliance conclusion."
)
_MAX_LINE = 255


def _line(text: str) -> str:
    return text if len(text) <= _MAX_LINE else text[: _MAX_LINE - 1] + "…"


def _version(value: int | None) -> str:
    return f"v{value}" if value is not None else "version not supplied"


def _headline(result: EligibilityResult, findings: Sequence[Finding]) -> str:
    failed = [f for f in findings if f.outcome == CriterionOutcome.FAIL]
    unknown = [f for f in findings if f.outcome == CriterionOutcome.UNKNOWN]
    if result == EligibilityResult.NOT_ELIGIBLE:
        rules = ", ".join(dict.fromkeys(RULE_LABELS[f.rule] for f in failed))
        return (
            f"Result NOT_ELIGIBLE for this requirement: {len(failed)} mandatory criterion(s) failed ({rules}). "
            "Preferences cannot override a mandatory failure."
        )
    if result == EligibilityResult.INFORMATION_REQUIRED:
        return (
            f"Result INFORMATION_REQUIRED: no mandatory criterion failed, but {len(unknown)} could not be "
            "confirmed. Unknown is not a pass."
        )
    return f"Result ELIGIBLE: all {len(findings)} mandatory criteria passed."


def explain(
    *,
    result: EligibilityResult,
    findings: Sequence[Finding],
    evidence_notes: Sequence[EvidenceNote],
    preferences: Sequence[PreferenceResult] | None,
    quality_issues: Sequence[QualityIssue],
    supplier_id: str,
    supplier_version: int | None,
    candidate_id: str,
    product_version: int | None,
    requirement_id: str,
    requirement_version: int,
    assessment_id: str | None,
    assessment_version: int | None,
    evaluation_date: date,
) -> list[str]:
    """Build the explanation lines for one candidate. `preferences` is None when not evaluated."""
    assessment = (
        f"assessment {assessment_id} {_version(assessment_version)}"
        if assessment_id
        else "no readiness assessment supplied"
    )
    lines = [
        _headline(result, findings),
        (
            f"Inputs: supplier {supplier_id} {_version(supplier_version)}; product {candidate_id} "
            f"{_version(product_version)}; requirement {requirement_id} v{requirement_version}."
        ),
        f"Versions: {assessment}; rules {RULES_VERSION}; evaluated on {evaluation_date.isoformat()}.",
    ]
    lines += [
        f"{RULE_LABELS[f.rule]} — {f.outcome.value}: {f.detail}" for f in findings
    ]

    unresolved = [
        f.criterion_key for f in findings if f.outcome == CriterionOutcome.UNKNOWN
    ]
    if unresolved:
        lines.append(f"Information missing or unresolved: {', '.join(unresolved)}.")
    if evidence_notes:
        conditions = "; ".join(
            f"{n.evidence_type} = {n.condition}" for n in evidence_notes
        )
        lines.append(
            f"Evidence conditions considered: {conditions}. Receipt of a document is not verification."
        )
    if quality_issues:
        fields = sorted({issue.field for issue in quality_issues})
        lines.append(f"Data-quality warnings on: {', '.join(fields)}.")

    if preferences is None:
        lines.append(
            f"Preferences not evaluated: they are evaluated only for ELIGIBLE results (this is {result.value})."
        )
    elif not preferences:
        lines.append("Preferences: none were specified.")
    else:
        met = sum(1 for p in preferences if p.outcome == PreferenceOutcome.MET)
        lines.append(
            f"Preferences: Met {met} of {len(preferences)}. They are shown separately and do not change "
            "eligibility."
        )
        lines += [
            f"Preference {p.preference_key} — {p.outcome.value}: {p.detail}"
            for p in preferences
        ]

    lines.append(DECISION_SUPPORT_NOTE)
    return [_line(line) for line in lines]
