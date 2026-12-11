/**
 * Commercial Opportunity Pipeline Lifecycle & Safeguards (Module M8)
 *
 * UNAPPROVED – D-07/D-24:
 * Opportunity scope (D-24) and stage vocabulary/transitions (D-07) are OPEN
 * pending BNCS approval. Client-side checks below are usability hints only;
 * the backend is the authority (§B9, §B10).
 */

import {
  OpportunityStage,
  OpportunityClosureOutcome,
  ReviewerDisposition,
  UserRole,
} from "@/lib/api/types";

/** UNAPPROVED – D-07/D-24 placeholder stage list */
export const OPPORTUNITY_STAGES: OpportunityStage[] = [
  "Initial contact",
  "Clarification",
  "Commercial discussion",
  "Closed",
];

/** UNAPPROVED – D-07/D-24 placeholder closure outcomes */
export const CLOSURE_OUTCOMES: OpportunityClosureOutcome[] = ["Won", "Lost", "Withdrawn"];

/** UNAPPROVED – D-07/D-24 placeholder transition map (usability hint only) */
const ALLOWED_TRANSITIONS: Record<OpportunityStage, OpportunityStage[]> = {
  "Initial contact": ["Clarification", "Commercial discussion", "Closed"],
  Clarification: ["Commercial discussion", "Closed"],
  "Commercial discussion": ["Closed"],
  Closed: [],
};

export interface ValidationResult {
  valid: boolean;
  reason?: string;
}

/**
 * M8-AC1 & M8-AC5:
 * An opportunity may only be created from an accepted disposition, and
 * at most one opportunity may exist per accepted disposition.
 */
export function canCreateOpportunityFromDisposition(
  disposition: ReviewerDisposition,
  existingOpportunityId?: string | null
): ValidationResult {
  if (disposition !== "Accept for Follow-up") {
    return {
      valid: false,
      reason:
        "M8-AC1 Safeguard: An opportunity can only be created from an 'Accept for Follow-up' disposition.",
    };
  }

  if (existingOpportunityId) {
    return {
      valid: false,
      reason: `M8-AC5 Safeguard: An opportunity (${existingOpportunityId}) already exists for this accepted disposition.`,
    };
  }

  return { valid: true };
}

/**
 * M8-AC2: Returns approved next stages from the current stage.
 * ACCESS_CONTROL_MATRIX.md §3: Only Reviewer may close an opportunity.
 */
export function getAllowedNextStages(
  currentStage: OpportunityStage,
  userRole?: UserRole | null
): OpportunityStage[] {
  const transitions = ALLOWED_TRANSITIONS[currentStage] || [];
  if (userRole && userRole !== "reviewer") {
    return transitions.filter((stage) => stage !== "Closed");
  }
  return transitions;
}

/**
 * ACCESS_CONTROL_MATRIX.md §3: Only the Reviewer role can close commercial opportunities.
 */
export function canCloseOpportunity(userRole?: UserRole | null): boolean {
  return userRole === "reviewer";
}

/**
 * M8-AC2 & M8-AC3: Validates stage transition and closure requirements.
 */
export function validateStageTransition(
  currentStage: OpportunityStage,
  targetStage: OpportunityStage,
  closureOutcome?: OpportunityClosureOutcome | "",
  closureReason?: string,
  userRole?: UserRole | null
): ValidationResult {
  if (currentStage === "Closed") {
    return {
      valid: false,
      reason: "M8-AC2: Closed opportunities cannot transition to another stage.",
    };
  }

  if (targetStage === "Closed" && userRole && userRole !== "reviewer") {
    return {
      valid: false,
      reason: "ACCESS_CONTROL_MATRIX §3: Only the Reviewer role is authorized to close commercial opportunities.",
    };
  }

  const allowed = getAllowedNextStages(currentStage, userRole);
  if (!allowed.includes(targetStage)) {
    return {
      valid: false,
      reason: `M8-AC2: Transition from '${currentStage}' to '${targetStage}' is not permitted.`,
    };
  }

  if (targetStage === "Closed") {
    if (!closureOutcome || !CLOSURE_OUTCOMES.includes(closureOutcome)) {
      return {
        valid: false,
        reason: "M8-AC3: Closing an opportunity requires a closure outcome (Won, Lost, or Withdrawn).",
      };
    }
    if (!closureReason || closureReason.trim().length < 5) {
      return {
        valid: false,
        reason: "M8-AC3: Closing an opportunity requires a closure reason (at least 5 characters).",
      };
    }
  }

  return { valid: true };
}

/**
 * Validates that marking an opportunity as Blocked includes a reason.
 */
export function validateBlockedState(isBlocked: boolean, blockedReason?: string): ValidationResult {
  if (isBlocked && (!blockedReason || blockedReason.trim().length < 5)) {
    return {
      valid: false,
      reason: "A blocker reason (at least 5 characters) is required when flagging an opportunity as Blocked.",
    };
  }
  return { valid: true };
}
