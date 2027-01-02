import {
  ApiMatchRun,
  ApiRecordSnapshot,
  AssessmentOutcome,
  CriterionEvaluation,
  CriterionGateOutcome,
  DispositionCode,
  MatchingEligibility,
  MatchRun,
  PreferenceEvaluation,
  PreferenceOutcomeValue,
  RankedCandidate,
  ReviewerDisposition,
} from "@/lib/api/types";

/**
 * Maps UI disposition labels to decided D-06 canonical API codes (REGISTERS.md).
 */
export function toDispositionCode(disposition: Exclude<ReviewerDisposition, "Pending Review">): DispositionCode {
  if (disposition === "Accept for Follow-up") return "ACCEPT_FOR_FOLLOW_UP";
  if (disposition === "Hold for Information") return "HOLD_FOR_INFORMATION";
  return "REJECT";
}

function mapEligibility(value: ApiMatchRun["results"][number]["eligibility_result"]): MatchingEligibility {
  if (value === "ELIGIBLE") return "eligible";
  if (value === "INFORMATION_REQUIRED") return "insufficient_data";
  return "excluded";
}

function mapReadinessOutcome(value: string | null | undefined): AssessmentOutcome {
  if (value === "ready_for_matching") return "Ready for Matching";
  if (value === "information_required") return "Information Required";
  if (value === "not_currently_eligible") return "Not Currently Eligible";
  return "Pending review";
}

function mapCriterionOutcome(value: string): CriterionGateOutcome {
  const upper = value.toUpperCase();
  if (upper === "PASS") return "pass";
  if (upper === "FAIL") return "fail";
  return "insufficient_data";
}

const REASON_CODE_LABELS: Record<string, string> = {
  PRODUCT_TYPE_MISSING: "Product type missing",
  PRODUCT_TYPE_MISMATCH: "Product type mismatch",
  MISSING_EVIDENCE: "Missing evidence",
  EVIDENCE_EXPIRED: "Evidence expired",
  EVIDENCE_SCOPE_MISMATCH: "Evidence scope mismatch",
  EVIDENCE_INVALID: "Evidence invalid",
  VALUE_MATCH: "Value match",
  VALUE_MISMATCH: "Value mismatch",
  VALUE_MISSING: "Value missing",
  VALUE_INVALID: "Value invalid",
  UNIT_MISMATCH: "Unit mismatch",
};

function formatRuleLabel(
  rule: string | undefined,
  criterionKey: string | undefined,
  reasonCode: string | null | undefined,
  index: number
): string {
  if (reasonCode && REASON_CODE_LABELS[reasonCode]) return REASON_CODE_LABELS[reasonCode];
  if (rule === "PRODUCT_TYPE") return "Product type";
  if (rule && REASON_CODE_LABELS[rule]) return REASON_CODE_LABELS[rule];
  return rule || criterionKey || `Criterion ${index + 1}`;
}

function formatFindingDetail(detail: string | undefined, reasonCode: string | null | undefined): string {
  const base = detail || "";
  if (!reasonCode) return base;
  const label = REASON_CODE_LABELS[reasonCode] || reasonCode;
  if (!base) return label;
  return base.toLowerCase().includes(label.toLowerCase()) ? base : `${label}: ${base}`;
}

function mapPreferenceOutcome(value: string): PreferenceOutcomeValue {
  const upper = value.toUpperCase();
  if (upper === "MET") return "MET";
  if (upper === "NOT_MET") return "NOT_MET";
  return "UNKNOWN";
}

/**
 * Maps decided D-06 canonical API codes to UI disposition labels.
 */
export function fromDispositionCode(code: DispositionCode | string | null | undefined): ReviewerDisposition {
  if (code === "ACCEPT_FOR_FOLLOW_UP") return "Accept for Follow-up";
  if (code === "HOLD_FOR_INFORMATION") return "Hold for Information";
  if (code === "REJECT") return "Reject";
  return "Pending Review";
}

/** The name as it was when the run was made (APR-46). Older runs hold no snapshot. */
function snapshotText(snapshot: ApiRecordSnapshot | null | undefined, field: string): string {
  const value = snapshot?.content?.[field];
  return typeof value === "string" ? value : "";
}

/**
 * Normalizes a live backend M6 MatchRun response (`FRONTEND_INTEGRATION_M6_MATCHING.md`)
 * into the UI `MatchRun` shape while preserving neutral backend order (D-21).
 */
export function normalizeApiMatchRun(apiRun: ApiMatchRun): MatchRun {
  const ranked: RankedCandidate[] = [];
  const insufficientData: RankedCandidate[] = [];
  const excluded: RankedCandidate[] = [];

  for (const r of apiRun.results || []) {
    const eligibility = mapEligibility(r.eligibility_result);
    const criteria: CriterionEvaluation[] = (r.mandatory_findings || []).map((f, idx) => ({
      criterion_key: f.criterion_key || f.rule || `CRIT-${idx + 1}`,
      criterion_name: formatRuleLabel(f.rule, f.criterion_key, f.reason_code, idx),
      outcome: mapCriterionOutcome(f.outcome),
      required_value: f.rule || "Mandatory rule",
      declared_value: f.outcome,
      reason_code: f.reason_code ?? null,
      detail: formatFindingDetail(f.detail, f.reason_code),
    }));

    const preferences: PreferenceEvaluation[] = (r.preference_findings || []).map((p, idx) => {
      const outcome = mapPreferenceOutcome(p.outcome);
      return {
        preference_key: p.preference_key || `PREF-${idx + 1}`,
        preference_name: p.preference_key || `Preference ${idx + 1}`,
        outcome,
        is_met: outcome === "MET",
        preferred_condition: p.preference_key || "Commercial preference",
        supplier_capability: p.detail || p.outcome,
      };
    });

    const currentDisp = r.current_disposition || null;
    const candidate: RankedCandidate = {
      candidate_id: r.candidate_id,
      match_result_id: r.id,
      supplier_id: r.supplier_id,
      supplier_name: snapshotText(r.supplier_snapshot, "legal_name") || r.supplier_name || `Supplier ${r.supplier_id.slice(0, 8)}`,
      product_id: r.candidate_id,
      product_name: snapshotText(r.product_snapshot, "product_name") || r.product_name || `Product ${r.candidate_id.slice(0, 8)}`,
      eligibility,
      rank: null, // D-21: neutral deterministic order, no numeric ranking
      readiness_status: mapReadinessOutcome(r.readiness_outcome),
      preferences_met_count: r.preferences_met ?? 0,
      preferences_total_count: r.preferences_total ?? preferences.length,
      criteria,
      preferences,
      warnings: (r.warnings || []).map((w) => ({
        flag: w.flag,
        field: w.field,
        message: w.message,
      })),
      explanation: r.explanation || [],
      disposition: fromDispositionCode(currentDisp?.outcome),
      disposition_rationale: currentDisp?.reason,
      disposition_actor: currentDisp?.actor_email,
      disposition_timestamp: currentDisp?.created_at,
      disposition_version: currentDisp?.version,
      disposition_count: r.disposition_count ?? 0,
      history: [],
    };

    if (eligibility === "eligible") {
      ranked.push(candidate);
    } else if (eligibility === "insufficient_data") {
      insufficientData.push(candidate);
    } else {
      excluded.push(candidate);
    }
  }

  return {
    run_id: apiRun.run_id || apiRun.id,
    requirement_id: apiRun.requirement_id,
    requirement_title: apiRun.requirement_title,
    requirement_version: apiRun.requirement_version,
    criteria_version: apiRun.rules_version,
    status: apiRun.status,
    engine: apiRun.engine,
    created_at: apiRun.finished_at || apiRun.started_at || new Date().toISOString(),
    total_candidates: apiRun.candidates_submitted,
    eligible_count: apiRun.candidates_eligible,
    insufficient_data_count: apiRun.candidates_information_required,
    excluded_count: apiRun.candidates_not_eligible,
    candidates_not_included: apiRun.candidates_not_included,
    excluded_candidates: apiRun.excluded_candidates || [],
    run_warnings: apiRun.run_warnings || [],
    ranked,
    insufficient_data: insufficientData,
    excluded,
    error_message: apiRun.error_message || undefined,
    error_reference: apiRun.error_reference || undefined,
  };
}
