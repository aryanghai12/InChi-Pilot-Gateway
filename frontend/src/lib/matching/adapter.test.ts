import { describe, expect, it } from "vitest";
import { ApiMatchRun } from "@/lib/api/types";
import { fromDispositionCode, normalizeApiMatchRun, toDispositionCode } from "./adapter";

describe("normalizeApiMatchRun (M6 live contract)", () => {
  it("maps completed M6 run results, neutral order, and NEW-31 excluded_candidates", () => {
    const apiRun: ApiMatchRun = {
      id: "run-uuid-1",
      run_id: "run-uuid-1",
      requirement_id: "req-uuid-1",
      requirement_title: "Synthetic cumin seeds",
      requirement_version: 2,
      status: "completed",
      engine: "deterministic_rules",
      rules_version: "v2.2-rules-r2",
      started_at: "2026-12-18T10:00:00Z",
      finished_at: "2026-12-18T10:00:01Z",
      candidates_submitted: 3,
      candidates_eligible: 1,
      candidates_information_required: 1,
      candidates_not_eligible: 1,
      candidates_not_included: 1,
      excluded_candidates: [
        {
          candidate_id: "prd-excl-1",
          supplier_id: "sup-excl-1",
          reason_code: "no_review_complete_assessment",
          detail: "No Review Complete readiness assessment is linked to this product.",
        },
      ],
      run_warnings: ["Synthetic fixture data; not a live matching evaluation."],
      error_code: "",
      error_message: "",
      error_reference: "",
      results: [
        {
          id: "res-1",
          candidate_id: "prd-1",
          supplier_id: "sup-1",
          readiness_outcome: "ready_for_matching",
          eligibility_result: "ELIGIBLE",
          mandatory_findings: [
            { rule: "CATEGORY_FIT", criterion_key: "category_code", outcome: "PASS", detail: "Matched" },
            { rule: "PRODUCT_TYPE", criterion_key: "product_type_code", outcome: "PASS", detail: "Matched CUMIN_SEEDS" },
          ],
          preference_findings: [
            { preference_key: "lead_time_days", outcome: "MET", detail: "Meets preferred 14-day lead time" },
            { preference_key: "cert_iso", outcome: "NOT_MET", detail: "No ISO certificate" },
            { preference_key: "free_text_1", outcome: "UNKNOWN", detail: "Not evaluated" },
          ],
          preferences_met: 1,
          preferences_total: 3,
          explanation: ["Result ELIGIBLE"],
          warnings: [],
          current_disposition: {
            id: "disp-1",
            outcome: "ACCEPT_FOR_FOLLOW_UP",
            reason: "Meets all buyer specifications.",
            version: 1,
            actor_email: "reviewer@bncs.local",
            created_at: "2026-12-20T10:00:00Z",
          },
          disposition_count: 1,
        },
        {
          id: "res-2",
          candidate_id: "prd-2",
          supplier_id: "sup-2",
          readiness_outcome: "information_required",
          eligibility_result: "INFORMATION_REQUIRED",
          mandatory_findings: [],
          preference_findings: [],
          preferences_met: 0,
          preferences_total: 0,
          explanation: ["Missing document"],
          warnings: [{ flag: "missing_value", field: "lead_time_days", message: "Missing lead time" }],
        },
        {
          id: "res-3",
          candidate_id: "prd-3",
          supplier_id: "sup-3",
          readiness_outcome: "not_currently_eligible",
          eligibility_result: "NOT_ELIGIBLE",
          mandatory_findings: [],
          preference_findings: [],
          preferences_met: 0,
          preferences_total: 0,
          explanation: ["Failed price gate"],
          warnings: [],
        },
      ],
    };

    const normalized = normalizeApiMatchRun(apiRun);
    expect(normalized.run_id).toBe("run-uuid-1");
    expect(normalized.criteria_version).toBe("v2.2-rules-r2");
    expect(normalized.total_candidates).toBe(3);
    expect(normalized.eligible_count).toBe(1);
    expect(normalized.insufficient_data_count).toBe(1);
    expect(normalized.excluded_count).toBe(1);
    expect(normalized.candidates_not_included).toBe(1);
    expect(normalized.excluded_candidates).toHaveLength(1);
    expect(normalized.ranked[0].eligibility).toBe("eligible");
    expect(normalized.ranked[0].criteria[1].criterion_name).toBe("Product type");
    expect(normalized.ranked[0].rank).toBeNull();
    expect(normalized.ranked[0].match_result_id).toBe("res-1");
    expect(normalized.ranked[0].disposition).toBe("Accept for Follow-up");
    expect(normalized.ranked[0].disposition_rationale).toBe("Meets all buyer specifications.");
    expect(normalized.ranked[0].disposition_count).toBe(1);
    expect(normalized.ranked[0].preferences[0].outcome).toBe("MET");
    expect(normalized.ranked[0].preferences[0].is_met).toBe(true);
    expect(normalized.ranked[0].preferences[1].outcome).toBe("NOT_MET");
    expect(normalized.ranked[0].preferences[1].is_met).toBe(false);
    expect(normalized.ranked[0].preferences[2].outcome).toBe("UNKNOWN");
    expect(normalized.ranked[0].preferences[2].is_met).toBe(false);
    expect(normalized.ranked[0].preferences_met_count).toBe(1);
    expect(normalized.run_warnings).toEqual(["Synthetic fixture data; not a live matching evaluation."]);
    expect(normalized.insufficient_data[0].eligibility).toBe("insufficient_data");
    expect(normalized.excluded[0].eligibility).toBe("excluded");
  });

  it("maps failed D-26 M6 runs with error_message and error_reference", () => {
    const failedRun: ApiMatchRun = {
      id: "run-fail-1",
      run_id: "run-fail-1",
      requirement_id: "req-uuid-1",
      requirement_title: "Synthetic cumin seeds",
      requirement_version: 2,
      status: "failed",
      engine: "deterministic_rules",
      rules_version: "v2.2-rules-r2",
      started_at: "2026-12-18T10:00:00Z",
      finished_at: "2026-12-18T10:00:01Z",
      candidates_submitted: 0,
      candidates_eligible: 0,
      candidates_information_required: 0,
      candidates_not_eligible: 0,
      candidates_not_included: 0,
      excluded_candidates: [],
      run_warnings: ["Synthetic fixture data; not a live matching evaluation."],
      error_code: "matching_engine_unavailable",
      error_message: "Matching could not be completed, so no results were produced.",
      error_reference: "MRD-1A2B3C4D5E6F7A8B9C0D",
      results: [],
    };

    const normalized = normalizeApiMatchRun(failedRun);
    expect(normalized.status).toBe("failed");
    expect(normalized.error_message).toContain("no results were produced");
    expect(normalized.error_reference).toBe("MRD-1A2B3C4D5E6F7A8B9C0D");
    expect(normalized.ranked).toEqual([]);
  });

  it("maps UI disposition labels to and from decided D-06 canonical codes", () => {
    expect(toDispositionCode("Accept for Follow-up")).toBe("ACCEPT_FOR_FOLLOW_UP");
    expect(toDispositionCode("Hold for Information")).toBe("HOLD_FOR_INFORMATION");
    expect(toDispositionCode("Reject")).toBe("REJECT");
    expect(fromDispositionCode("ACCEPT_FOR_FOLLOW_UP")).toBe("Accept for Follow-up");
    expect(fromDispositionCode("HOLD_FOR_INFORMATION")).toBe("Hold for Information");
    expect(fromDispositionCode("REJECT")).toBe("Reject");
    expect(fromDispositionCode(null)).toBe("Pending Review");
  });

  it("formats APR-42 and APR-48 rule/reason codes as readable labels", () => {
    const run: ApiMatchRun = {
      id: "run-labels-1",
      run_id: "run-labels-1",
      requirement_id: "req-1",
      requirement_title: "Synthetic cumin seeds",
      requirement_version: 1,
      status: "completed",
      engine: "deterministic_rules",
      rules_version: "v2.2-rules-r5",
      started_at: "2026-12-30T10:00:00Z",
      finished_at: "2026-12-30T10:00:01Z",
      candidates_submitted: 1,
      candidates_eligible: 0,
      candidates_information_required: 0,
      candidates_not_eligible: 1,
      candidates_not_included: 0,
      excluded_candidates: [],
      run_warnings: [],
      error_code: "",
      error_message: "",
      error_reference: "",
      results: [
        {
          id: "res-1",
          candidate_id: "prd-1",
          supplier_id: "sup-1",
          readiness_outcome: "ready_for_matching",
          eligibility_result: "NOT_ELIGIBLE",
          mandatory_findings: [
            { rule: "PRODUCT_TYPE", criterion_key: "product_type_code", outcome: "FAIL", reason_code: "PRODUCT_TYPE_MISSING", detail: "Missing" },
            { rule: "PRODUCT_TYPE", criterion_key: "product_type_code", outcome: "FAIL", reason_code: "PRODUCT_TYPE_MISMATCH", detail: "Mismatch" },
            { rule: "EVIDENCE", criterion_key: "lab_report", outcome: "UNKNOWN", reason_code: "EVIDENCE_EXPIRED", detail: "Older than 90 days" },
            { rule: "EVIDENCE", criterion_key: "lab_report", outcome: "UNKNOWN", reason_code: "EVIDENCE_SCOPE_MISMATCH", detail: "Different lot" },
          ],
          preference_findings: [],
          preferences_met: 0,
          preferences_total: 0,
          explanation: [],
          warnings: [],
        },
      ],
    };

    const normalized = normalizeApiMatchRun(run);
    expect(normalized.excluded[0].criteria.map((c) => c.criterion_name)).toEqual([
      "Product type missing",
      "Product type mismatch",
      "Evidence expired",
      "Evidence scope mismatch",
    ]);
  });

  it("preserves and formats optional reason_code on mandatory_findings (PR #206 / APR-48)", () => {
    const run: ApiMatchRun = {
      id: "run-rc-1",
      run_id: "run-rc-1",
      requirement_id: "req-1",
      requirement_title: "Synthetic black pepper",
      requirement_version: 1,
      status: "completed",
      engine: "deterministic_rules",
      rules_version: "v2.2-rules-r6",
      started_at: "2026-12-31T10:00:00Z",
      finished_at: "2026-12-31T10:00:01Z",
      candidates_submitted: 1,
      candidates_eligible: 0,
      candidates_information_required: 1,
      candidates_not_eligible: 0,
      candidates_not_included: 0,
      excluded_candidates: [],
      run_warnings: [],
      error_code: "",
      error_message: "",
      error_reference: "",
      results: [
        {
          id: "res-1",
          candidate_id: "prd-1",
          supplier_id: "sup-1",
          readiness_outcome: "ready_for_matching",
          eligibility_result: "INFORMATION_REQUIRED",
          mandatory_findings: [
            {
              rule: "EVIDENCE",
              criterion_key: "lab_report",
              outcome: "UNKNOWN",
              reason_code: "MISSING_EVIDENCE",
              detail: "No document linked.",
            },
            {
              rule: "EVIDENCE",
              criterion_key: "lab_report_2",
              outcome: "UNKNOWN",
              reason_code: "EVIDENCE_EXPIRED",
              detail: "Test date is 95 days old.",
            },
            {
              rule: "EVIDENCE",
              criterion_key: "lab_report_3",
              outcome: "UNKNOWN",
              reason_code: "EVIDENCE_SCOPE_MISMATCH",
              detail: "Different lot.",
            },
          ],
          preference_findings: [],
          preferences_met: 0,
          preferences_total: 0,
          explanation: [],
          warnings: [],
        },
      ],
    };

    const normalized = normalizeApiMatchRun(run);
    const findings = normalized.insufficient_data[0].criteria;
    expect(findings.map((f) => f.reason_code)).toEqual([
      "MISSING_EVIDENCE",
      "EVIDENCE_EXPIRED",
      "EVIDENCE_SCOPE_MISMATCH",
    ]);
    expect(findings[0].detail).toBe("Missing evidence: No document linked.");
    expect(findings[1].detail).toBe("Evidence expired: Test date is 95 days old.");
    expect(findings[2].detail).toBe("Evidence scope mismatch: Different lot.");
  });
});
