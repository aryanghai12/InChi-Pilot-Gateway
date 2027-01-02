"""
Preference Findings (Baseline v2.2 §9.2 rule 10).

For ELIGIBLE candidates only, each buyer preference is reported as MET, NOT_MET
or UNKNOWN, and the candidate shows "Met X of Y". There are no weights, no
scores and no ranking by preferences (D-05: "No hidden weights"). Preferences
never change the eligibility result (AC-15) and are not evaluated at all when a
mandatory criterion failed or is unresolved (v2.2 §11.2 Example B).

Preferences come from two places in the requirement:
* preference_criteria: structured ({"operator": ..., "value": ...}, the same
  vocabulary as mandatory criteria) or free text (always UNKNOWN);
* evidence_criteria classified as preferred, judged exactly like required
  evidence under CFG-01 (PASS -> MET with its limitation shown, a
  Reviewer-confirmed failure on every document of that type -> NOT_MET, otherwise
  UNKNOWN; APR-43 clarification 1, rules v2.2-rules-r4).

Export-market and language criteria (CFG-10) may only appear here, never as
mandatory criteria. product_type_code may never appear here (BNCS Q5: it is an
exact-match eligibility gate, never Preferred).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Implemented for D-21 (30 Nov 2026); evidence per BNCS CFG-01.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from ai_matching.core.constants import CriterionOutcome, PreferenceOutcome
from ai_matching.core.exceptions import InvalidRequestError
from ai_matching.services.eligibility import (
    ParsedCriterion,
    assess_evidence,
    evaluate_criterion,
    parse_criterion,
    refuse_product_type_key,
)
from ai_matching.services.preprocessing import EvidenceRequirement, normalise_text

_OUTCOME_MAP = {
    CriterionOutcome.PASS: PreferenceOutcome.MET,
    CriterionOutcome.FAIL: PreferenceOutcome.NOT_MET,
    CriterionOutcome.UNKNOWN: PreferenceOutcome.UNKNOWN,
}


@dataclass(frozen=True)
class ParsedPreference:
    preference_key: str
    criterion: ParsedCriterion | None = None  # structured preference
    evidence: EvidenceRequirement | None = None  # preferred evidence
    free_text: str = ""  # unstructured preference


@dataclass(frozen=True)
class PreferenceResult:
    preference_key: str
    outcome: PreferenceOutcome
    detail: str


def parse_preferences(
    preferences: Sequence,
    preferred_evidence: Sequence[EvidenceRequirement],
    *,
    dictionary_enabled: bool = False,
) -> tuple[ParsedPreference, ...]:
    """Validate every preference once per run. A structured preference with a bad operator or value fails the run."""
    parsed: list[ParsedPreference] = []
    for i, pref in enumerate(preferences):
        # BNCS Q5: product type is an exact-match gate and can never be Preferred.
        refuse_product_type_key(
            pref.preference_key, f"requirement.preference_criteria.{i}"
        )
        value: dict[str, Any] = pref.value or {}
        operator = value.get("operator")
        if isinstance(operator, str) and operator:
            criterion = parse_criterion(
                pref.preference_key,
                operator,
                {k: v for k, v in value.items() if k != "operator"},
                f"requirement.preference_criteria.{i}",
                dictionary_enabled=dictionary_enabled,
            )
            parsed.append(ParsedPreference(pref.preference_key, criterion=criterion))
        else:
            text = normalise_text(str(value.get("text", "")))[:200]
            parsed.append(
                ParsedPreference(
                    pref.preference_key, free_text=text or pref.preference_key
                )
            )
    parsed.extend(
        ParsedPreference(f"evidence.{item.evidence_type}", evidence=item)
        for item in preferred_evidence
    )

    keys = [p.preference_key for p in parsed]
    if len(keys) != len(set(keys)):
        raise InvalidRequestError(
            "A matching preference is invalid.",
            field_errors={
                "requirement.preference_criteria": [
                    "preference_key values must be unique."
                ]
            },
        )
    return tuple(parsed)


def evaluate_preferences(
    preferences: Sequence[ParsedPreference],
    values: dict[str, Any],
    evaluation_date: date,
    *,
    dictionary_enabled: bool = False,
) -> tuple[PreferenceResult, ...]:
    """Evaluate preferences for one ELIGIBLE candidate. Callers must not call this for other results."""
    results: list[PreferenceResult] = []
    for pref in preferences:
        if pref.criterion is not None:
            finding = evaluate_criterion(
                pref.criterion, values, dictionary_enabled=dictionary_enabled
            )
            results.append(
                PreferenceResult(
                    pref.preference_key, _OUTCOME_MAP[finding.outcome], finding.detail
                )
            )
        elif pref.evidence is not None:
            assessment = assess_evidence(
                pref.evidence, values["evidence"], evaluation_date
            )
            results.append(
                PreferenceResult(
                    pref.preference_key,
                    _OUTCOME_MAP[assessment.outcome],
                    assessment.detail[:255],
                )
            )
        else:
            detail = (
                f"Free-text preference ('{pref.free_text}') cannot be evaluated automatically; "
                "a reviewer must judge it."
            )
            results.append(
                PreferenceResult(
                    pref.preference_key, PreferenceOutcome.UNKNOWN, detail[:255]
                )
            )
    return tuple(results)
