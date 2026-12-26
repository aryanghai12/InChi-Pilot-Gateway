/**
 * Matching Safeguards and Eligibility Rules (M6 & M7)
 * Implements strict compliance rules from Baseline v2.2 and MVP_FEATURES:
 * - M6-AC1: Only eligible candidates may carry a rank.
 * - M6-AC2: Unknown is not a pass.
 * - M6-AC4: Ineligible and insufficient-data candidates must not be ranked.
 * - M7-AC5: 'Accept for Follow-up' can ONLY be recorded for candidates marked eligible.
 */

import { MatchingEligibility, ReviewerDisposition, CriterionGateOutcome } from "@/lib/api/types";

export interface DispositionValidationResult {
  allowed: boolean;
  reason?: string;
}

/**
 * M7-AC5 Safeguard:
 * An 'Accept for Follow-up' disposition can ONLY be recorded for candidates
 * marked 'eligible' where all mandatory hard gates have passed.
 * 'Hold for Information' and 'Reject' remain available for any candidate.
 */
export function validateDispositionAllowed(
  candidateEligibility: MatchingEligibility,
  outcome: ReviewerDisposition
): DispositionValidationResult {
  if (outcome === "Accept for Follow-up" && candidateEligibility !== "eligible") {
    return {
      allowed: false,
      reason:
        "M7-AC5 Safeguard: 'Accept for Follow-up' can only be recorded for candidates marked 'Eligible' where all mandatory hard gates have passed. Ineligible or missing-data candidates cannot be accepted.",
    };
  }

  return { allowed: true };
}

/**
 * M6-AC1 & M6-AC4 Ranking Safeguards:
 * Checks whether rank allocation complies with the eligibility boundary:
 * - Only eligible candidates may carry a rank (M6-AC1).
 * - Excluded or insufficient-data candidates must NEVER carry a rank (M6-AC4).
 */
export function validateCandidateRankingCompliance(candidate: {
  eligibility: MatchingEligibility;
  rank: number | null;
}): boolean {
  if (candidate.eligibility === "eligible") {
    return candidate.rank !== null && candidate.rank > 0;
  }
  // If ineligible or insufficient_data, rank MUST be null
  return candidate.rank === null;
}

/**
 * M6-AC2 Safeguard:
 * Evaluates a criterion value: if undeclared, missing, or unknown, it MUST resolve to
 * 'insufficient_data' and cannot be treated as a pass.
 */
export function evaluateMandatoryCriterionGate(
  requiredValue: string,
  declaredValue: string | null | undefined
): CriterionGateOutcome {
  if (!declaredValue || declaredValue.trim() === "" || declaredValue.toLowerCase() === "unknown") {
    return "insufficient_data";
  }

  return "pass";
}
