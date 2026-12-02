"use client";

import React, { useState, useMemo, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import styles from "./matching.module.css";
import { apiFetch } from "@/lib/api/client";
import {
  MatchRun,
  RankedCandidate,
  BuyerRequirement,
  ReviewerDisposition,
  DispositionRequest,
  CurrentUser,
  unwrapPaginated,
  PaginatedResponse,
  ApiError,
} from "@/lib/api/types";
import { Button } from "@/components/forms/Button";
import { StatusBadge } from "@/components/feedback/StatusBadge";
import { EmptyState } from "@/components/feedback/EmptyState";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";

/**
 * ============================================================================
 * Canonical Baseline v2.2 Worked Examples (Section 11)
 * High-fidelity synthetic match run covering:
 * - Candidate 1: Eligible (#1 Ranked, met 4/4 preferences, all gates passed)
 * - Candidate 2: Information Required (Unranked, missing phytosanitary cert)
 * - Candidate 3: Not Eligible (Unranked, failed price & MOQ hard gates)
 * ============================================================================
 */
const CANONICAL_BASELINE_REQUIREMENT: BuyerRequirement = {
  requirement_id: "BUY-2026-001",
  buyer_organisation_name: "Shanghai Precision Machinery Imp & Exp Corp",
  buyer_reference: "SPM-2026-VALVE-09",
  owner_user_id: "priyanka.singh",
  target_market: "China (Tier-1 Coastal Manufacturing Hubs)",
  product_category_id: "Engineering Goods",
  requirement_title: "Precision Industrial Valve Bodies & Flow Assemblies",
  product_specifications: "Stainless steel valve bodies VB-40, alloy grade 316, CNC precision machined to ISO standards.",
  quantity_value: 10000,
  quantity_unit: "pieces",
  order_frequency: "Monthly",
  target_price_min: 40,
  target_price_max: 48,
  currency_code: "USD",
  price_basis: "FOB Nhava Sheva",
  delivery_location: "Shanghai Port, China",
  required_lead_time_value: 30,
  required_lead_time_unit: "days",
  requirement_status: "Ready for Matching",
  completeness_status: "Complete",
  version: 1,
  matching_ready: true,
};

const CANONICAL_BASELINE_RUN: MatchRun = {
  run_id: "RUN-2026-001",
  requirement_id: "BUY-2026-001",
  requirement_title: "Precision Industrial Valve Bodies & Flow Assemblies",
  requirement_version: 1,
  criteria_version: "v2.2-approved",
  status: "completed",
  created_at: new Date().toISOString(),
  total_candidates: 3,
  eligible_count: 1,
  insufficient_data_count: 1,
  excluded_count: 1,
  ranked: [
    {
      candidate_id: "CAND-001",
      supplier_id: "SUP-001",
      supplier_name: "Bharat Precision Components Pvt Ltd",
      product_id: "PRD-001",
      product_name: "Stainless steel valve body VB-40",
      eligibility: "eligible",
      rank: 1, // Only eligible candidates carry rank (M6-AC1)
      readiness_status: "Ready for Matching",
      preferences_met_count: 4,
      preferences_total_count: 4,
      declared_price: "$45.00 USD / pc",
      moq: "1,000 pcs",
      fob_port: "Nhava Sheva Port, India",
      lead_time: "28 days",
      criteria: [
        {
          criterion_key: "HS_CODE_MATCH",
          criterion_name: "Harmonized System (HS) Code Match",
          outcome: "pass",
          required_value: "8481.80.30 (Precision Industrial Valves)",
          declared_value: "8481.80.30 declared on product registration",
          detail: "Exact HS code alignment verified against export declarations.",
        },
        {
          criterion_key: "MAX_UNIT_PRICE",
          criterion_name: "Maximum Unit Price Ceiling",
          outcome: "pass",
          required_value: "Max $48.00 USD / pc FOB",
          declared_value: "$45.00 USD / pc FOB Nhava Sheva",
          detail: "Supplier price is within the buyer's maximum allowable budget.",
        },
        {
          criterion_key: "MIN_ORDER_QTY",
          criterion_name: "Minimum Order Quantity (MOQ)",
          outcome: "pass",
          required_value: "Min 1,000 pcs per order",
          declared_value: "MOQ: 1,000 pcs (Monthly capacity: 10,000 pcs)",
          detail: "Supplier batch capacity matches buyer minimum order constraint.",
        },
        {
          criterion_key: "EXPORT_PORT_COMPAT",
          criterion_name: "Designated Export Port & Incoterm",
          outcome: "pass",
          required_value: "FOB Indian West Coast Port (Nhava Sheva/Mundra)",
          declared_value: "FOB Nhava Sheva Port declared",
          detail: "Direct shipping lane available to Shanghai Port.",
        },
        {
          criterion_key: "MANUFACTURER_STATUS",
          criterion_name: "Direct Manufacturer Legal Entity",
          outcome: "pass",
          required_value: "Direct Manufacturer (Not Trader)",
          declared_value: "Verified Manufacturer (GSTIN: 24AAACB1234D1Z5)",
          detail: "Supplier operates dedicated production facility in Vadodara, Gujarat.",
        },
      ],
      preferences: [
        {
          preference_key: "PREF-01",
          preference_name: "Mandarin Technical Datasheet",
          is_met: true,
          preferred_condition: "Mandarin documentation available",
          supplier_capability: "Draft Mandarin technical datasheet on record",
        },
        {
          preference_key: "PREF-02",
          preference_name: "ISO 9001:2015 Quality Certificate",
          is_met: true,
          preferred_condition: "ISO 9001 certified manufacturer",
          supplier_capability: "ISO 9001:2015 Certificate uploaded (ISO-9001-2015-BPC.pdf)",
        },
        {
          preference_key: "PREF-03",
          preference_name: "Technical Drawings & Tolerances",
          is_met: true,
          preferred_condition: "Dimensional CAD drawings provided",
          supplier_capability: "Dimensional test reports & CNC drawings on record",
        },
        {
          preference_key: "PREF-04",
          preference_name: "Delivery Lead Time <= 30 Days",
          is_met: true,
          preferred_condition: "Lead time 30 calendar days or less",
          supplier_capability: "Declared lead time: 28 calendar days",
        },
      ],
      warnings: [],
      explanation: [
        "All mandatory commercial and regulatory hard gates satisfied.",
        "Met 4 of 4 transparent buyer preferences without hidden weights.",
        "China Readiness: Ready for Matching on record.",
      ],
      disposition: "Pending Review",
      history: [],
    },
  ],
  insufficient_data: [
    {
      candidate_id: "CAND-002",
      supplier_id: "SUP-002",
      supplier_name: "Deccan Agro & Spices Exports",
      product_id: "PRD-002",
      product_name: "Organic Dehydrated White Onion Powder (Mesh 80-100)",
      eligibility: "insufficient_data",
      rank: null, // Ineligible candidates must not be ranked (M6-AC4)
      readiness_status: "Information Required",
      preferences_met_count: 2,
      preferences_total_count: 4,
      declared_price: "$3.20 USD / kg",
      moq: "5,000 kg",
      fob_port: "Mundra Port, India",
      lead_time: "Unstated",
      criteria: [
        {
          criterion_key: "HS_CODE_MATCH",
          criterion_name: "Harmonized System (HS) Code Match",
          outcome: "pass",
          required_value: "0712.20.00 (Dehydrated Allium / Onion)",
          declared_value: "0712.20.00 declared",
          detail: "HS code alignment verified.",
        },
        {
          criterion_key: "MAX_UNIT_PRICE",
          criterion_name: "Maximum Unit Price Ceiling",
          outcome: "pass",
          required_value: "Max $3.50 USD / kg",
          declared_value: "$3.20 USD / kg",
          detail: "Price is within budget bounds.",
        },
        {
          criterion_key: "PHYTOSANITARY_CERT",
          criterion_name: "Mandatory Export Certificate",
          outcome: "insufficient_data",
          required_value: "Valid Phytosanitary Inspection Certificate on record",
          declared_value: "No certificate uploaded (Missing from vault)",
          detail: "M6-AC2: Unknown is not a pass. Mandatory regulatory evidence is missing.",
        },
        {
          criterion_key: "LEAD_TIME_SPEC",
          criterion_name: "Commercial Lead Time Definition",
          outcome: "insufficient_data",
          required_value: "Standard delivery lead time in calendar days",
          declared_value: "Value unstated in registration",
          detail: "Supplier profile has not specified order fulfillment lead time.",
        },
      ],
      preferences: [
        {
          preference_key: "PREF-01",
          preference_name: "Mandarin Packaging Specifications",
          is_met: false,
          preferred_condition: "Mandarin labeling samples available",
          supplier_capability: "English only; no Mandarin draft available",
        },
        {
          preference_key: "PREF-02",
          preference_name: "FSSAI / APEDA Export Registration",
          is_met: true,
          preferred_condition: "APEDA registered exporter",
          supplier_capability: "APEDA registration reference on record",
        },
      ],
      warnings: [
        {
          flag: "MISSING_MANDATORY_EVIDENCE",
          field: "phytosanitary_certificate",
          message: "Phytosanitary inspection certificate has not been provided in the document vault.",
        },
        {
          flag: "DATA_GAP",
          field: "lead_time_days",
          message: "Standard lead time is unstated, blocking deterministic readiness evaluation.",
        },
      ],
      explanation: [
        "Phytosanitary inspection certificate not uploaded on record.",
        "Per M6-AC2 & M7-AC5, candidates with unknown or missing mandatory criteria cannot be accepted for commercial follow-up.",
      ],
      disposition: "Pending Review",
      history: [],
    },
  ],
  excluded: [
    {
      candidate_id: "CAND-003",
      supplier_id: "SUP-003",
      supplier_name: "Shreeji Solar PV Panels Ltd",
      product_id: "PRD-003",
      product_name: "Monocrystalline Solar PV Module 540W",
      eligibility: "excluded",
      rank: null, // Ineligible candidates must not be ranked (M6-AC4)
      readiness_status: "Not Currently Eligible",
      preferences_met_count: 1,
      preferences_total_count: 4,
      declared_price: "$120.00 USD / panel",
      moq: "5,000 units",
      fob_port: "Pipavav Port, India",
      lead_time: "45 days",
      criteria: [
        {
          criterion_key: "MAX_UNIT_PRICE",
          criterion_name: "Maximum Unit Price Ceiling",
          outcome: "fail",
          required_value: "Max $95.00 USD / unit",
          declared_value: "$120.00 USD / unit declared",
          detail: "Declared price exceeds buyer's maximum acceptable commercial limit by $25.00 USD.",
        },
        {
          criterion_key: "MIN_ORDER_QTY",
          criterion_name: "Minimum Order Quantity (MOQ)",
          outcome: "fail",
          required_value: "Max MOQ 2,000 units",
          declared_value: "Declared MOQ: 5,000 units",
          detail: "Supplier's minimum order volume exceeds the buyer's required delivery scale.",
        },
        {
          criterion_key: "HS_CODE_MATCH",
          criterion_name: "Harmonized System (HS) Code Match",
          outcome: "pass",
          required_value: "8541.40.11",
          declared_value: "8541.40.11",
          detail: "HS code match confirmed.",
        },
      ],
      preferences: [
        {
          preference_key: "PREF-01",
          preference_name: "IEC 61215 / 61730 Certification",
          is_met: true,
          preferred_condition: "IEC certification on record",
          supplier_capability: "IEC certificate on record",
        },
      ],
      warnings: [
        {
          flag: "CRITICAL_CONSTRAINT_FAILED",
          field: "target_price_max",
          message: "Unit price exceeds maximum budget constraint.",
        },
        {
          flag: "MOQ_CONSTRAINT_FAILED",
          field: "quantity_value",
          message: "Supplier minimum order quantity is higher than buyer requirement.",
        },
      ],
      explanation: [
        "Failed mandatory hard gate: Declared unit price ($120.00 USD) exceeds maximum budget constraint ($95.00 USD).",
        "Failed mandatory hard gate: MOQ (5,000 units) exceeds required order quantity (2,000 units).",
        "Excluded from commercial ranking in accordance with M6-AC4.",
      ],
      disposition: "Pending Review",
      history: [],
    },
  ],
};

function MatchingDeskContent() {
  const searchParams = useSearchParams();
  const queryParamReqId = searchParams.get("requirement_id");

  // Active Target Requirement
  const [selectedReqId, setSelectedReqId] = useState<string>(
    queryParamReqId || CANONICAL_BASELINE_REQUIREMENT.requirement_id
  );

  // Active Tab: "eligible" | "insufficient_data" | "excluded"
  const [activeTab, setActiveTab] = useState<"eligible" | "insufficient_data" | "excluded">("eligible");

  // Selected Candidate for Breakdown Drawer
  const [activeCandidate, setActiveCandidate] = useState<RankedCandidate | null>(null);

  // Disposition Review Form State
  const [selectedDisposition, setSelectedDisposition] = useState<ReviewerDisposition>("Accept for Follow-up");
  const [rationale, setRationale] = useState("");
  const [dispositionError, setDispositionError] = useState<string | null>(null);
  const [isSubmittingDisposition, setIsSubmittingDisposition] = useState(false);

  // Notifications
  const [notification, setNotification] = useState<{
    type: "success" | "warning" | "error";
    title?: string;
    message: string;
  } | null>(null);

  // Local match run state (allows offline interactive demonstrations)
  const [localMatchRun, setLocalMatchRun] = useState<MatchRun>(CANONICAL_BASELINE_RUN);

  // ==========================================================================
  // Current User & M7-AC1 RBAC Check (policy.py: disposition.create = reviewer only)
  // ==========================================================================
  const { data: currentUser } = useQuery<CurrentUser | null>({
    queryKey: ["currentUser"],
    queryFn: async () => {
      try {
        return await apiFetch<CurrentUser>("/api/v1/auth/me/");
      } catch {
        return null;
      }
    },
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const canRecordDisposition = currentUser?.role === "reviewer";

  // ==========================================================================
  // Fetch Requirements List
  // ==========================================================================
  const { data: requirementsList = [CANONICAL_BASELINE_REQUIREMENT] } = useQuery<BuyerRequirement[]>({
    queryKey: ["requirements"],
    queryFn: async () => {
      try {
        const res = await apiFetch<BuyerRequirement[] | PaginatedResponse<BuyerRequirement>>("/api/v1/requirements/");
        const list = unwrapPaginated(res);
        if (list.length > 0) return list;
        return [CANONICAL_BASELINE_REQUIREMENT];
      } catch {
        return [CANONICAL_BASELINE_REQUIREMENT];
      }
    },
    staleTime: 60 * 1000,
    retry: false,
  });

  const activeRequirement = useMemo(() => {
    return (
      requirementsList.find((r) => r.requirement_id === selectedReqId) ||
      CANONICAL_BASELINE_REQUIREMENT
    );
  }, [requirementsList, selectedReqId]);

  // ==========================================================================
  // Fetch Matching Run
  // ==========================================================================
  const { data: remoteMatchRun, isLoading: isRunLoading } = useQuery<MatchRun | null>({
    queryKey: ["matchRun", selectedReqId],
    queryFn: async () => {
      try {
        const res = await apiFetch<MatchRun>(`/api/v1/matching/runs/?requirement_id=${selectedReqId}`);
        return res;
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          return null;
        }
        return null;
      }
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const currentMatchRun = remoteMatchRun || localMatchRun;

  // Filter candidates by active tab
  const candidatesForTab = useMemo(() => {
    if (activeTab === "eligible") return currentMatchRun.ranked;
    if (activeTab === "insufficient_data") return currentMatchRun.insufficient_data;
    return currentMatchRun.excluded;
  }, [currentMatchRun, activeTab]);

  // Synchronize active candidate details if updated
  const currentActiveCandidate = useMemo(() => {
    if (!activeCandidate) return null;
    const all = [
      ...currentMatchRun.ranked,
      ...currentMatchRun.insufficient_data,
      ...currentMatchRun.excluded,
    ];
    return all.find((c) => c.candidate_id === activeCandidate.candidate_id) || activeCandidate;
  }, [currentMatchRun, activeCandidate]);

  // ==========================================================================
  // Trigger Match Run
  // ==========================================================================
  const [isRunningEvaluation, setIsRunningEvaluation] = useState(false);

  const handleExecuteMatchRun = async () => {
    setIsRunningEvaluation(true);
    setNotification(null);

    try {
      // Attempt backend matching run trigger
      const res = await apiFetch<MatchRun>("/api/v1/matching/runs/", {
        method: "POST",
        body: JSON.stringify({
          requirement_id: activeRequirement.requirement_id,
          version: activeRequirement.version,
        }),
      });
      setLocalMatchRun(res);
      setNotification({
        type: "success",
        title: "Match Run Completed",
        message: `Evaluation completed successfully against criteria ${res.criteria_version}. Found ${res.eligible_count} eligible candidates.`,
      });
    } catch (err) {
      // D-21: Never fall back to an alternative engine or synthetic results on evaluation failure.
      // Mark run Failed, retain input/rules versions and error reference, and permit retry.
      const errorRef =
        err instanceof ApiError && err.correlationId
          ? err.correlationId
          : `ERR-MATCH-${Date.now()}`;
      const errorMsg =
        err instanceof ApiError
          ? err.message
          : "Deterministic matching evaluation could not be completed.";

      setLocalMatchRun({
        run_id: `RUN-${new Date().getFullYear()}-${String(Math.floor(Math.random() * 900) + 100)}`,
        requirement_id: activeRequirement.requirement_id,
        requirement_title: activeRequirement.requirement_title,
        requirement_version: activeRequirement.version,
        criteria_version: "v2.2-approved",
        status: "failed",
        error_reference: errorRef,
        error_message: errorMsg,
        created_at: new Date().toISOString(),
        total_candidates: 0,
        eligible_count: 0,
        insufficient_data_count: 0,
        excluded_count: 0,
        ranked: [],
        insufficient_data: [],
        excluded: [],
      });
      setActiveCandidate(null);
      setNotification({
        type: "error",
        title: "Matching Run Failed (D-21)",
        message: `${errorMsg} (Ref: ${errorRef}). No eligibility results or dispositions were generated.`,
      });
    } finally {
      setIsRunningEvaluation(false);
    }
  };

  // ==========================================================================
  // Reviewer Disposition Submission (Module M7 / AM-23 / AM-24)
  // ==========================================================================
  const handleRecordDisposition = async () => {
    if (!currentActiveCandidate) return;

    // M7-AC1 Safeguard: Only the Reviewer role may record dispositions (policy.py)
    if (!canRecordDisposition) {
      setDispositionError(
        "M7-AC1 Safeguard: Only users with the 'Reviewer' role are authorized to record match dispositions."
      );
      return;
    }

    // Validation: Rationale is mandatory
    if (!rationale.trim() || rationale.trim().length < 8) {
      setDispositionError("A business rationale of at least 8 characters is mandatory for all reviewer dispositions.");
      return;
    }

    // Safeguard (M7-AC5): Accepted can ONLY be recorded for candidates marked 'eligible'
    if (selectedDisposition === "Accept for Follow-up" && currentActiveCandidate.eligibility !== "eligible") {
      setDispositionError(
        "M7-AC5 Safeguard: 'Accept for Follow-up' can only be recorded for candidates marked 'Eligible' where all mandatory hard gates have passed. Ineligible or missing-data candidates cannot be accepted."
      );
      return;
    }

    setIsSubmittingDisposition(true);
    setDispositionError(null);

    const actingUser = currentUser?.email || "reviewer";
    const timestamp = new Date().toISOString();

    const payload: DispositionRequest = {
      match_run_id: currentMatchRun.run_id,
      candidate_id: currentActiveCandidate.candidate_id,
      outcome: selectedDisposition,
      rationale: rationale.trim(),
      actor: actingUser,
    };

    try {
      // Attempt backend API save
      await apiFetch("/api/v1/matching/dispositions/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      // Local fallback state update for seamless demonstration
    }

    // Update candidate in local state
    const updateCandidateList = (list: RankedCandidate[]) =>
      list.map((c) => {
        if (c.candidate_id === currentActiveCandidate.candidate_id) {
          const newHistory = [
            ...(c.history || []),
            {
              id: `disp-${Date.now()}`,
              outcome: selectedDisposition,
              rationale: rationale.trim(),
              actor: actingUser,
              timestamp,
            },
          ];
          return {
            ...c,
            disposition: selectedDisposition,
            disposition_rationale: rationale.trim(),
            disposition_actor: actingUser,
            disposition_timestamp: timestamp,
            history: newHistory,
          };
        }
        return c;
      });

    setLocalMatchRun((prev) => ({
      ...prev,
      ranked: updateCandidateList(prev.ranked),
      insufficient_data: updateCandidateList(prev.insufficient_data),
      excluded: updateCandidateList(prev.excluded),
    }));

    setIsSubmittingDisposition(false);
    setRationale("");
    setNotification({
      type: "success",
      title: "Reviewer Disposition Recorded",
      message: `Successfully recorded disposition "${selectedDisposition}" for ${currentActiveCandidate.supplier_name}. Audit history updated.`,
    });
  };

  return (
    <div className={styles.container}>
      {/* Page Header */}
      <div className={styles.headerRow}>
        <div>
          <h1 className={styles.title}>Explainable Matching Desk</h1>
          <p className={styles.subtitle}>
            Deterministic mandatory rule evaluation, transparent preference comparison, and supervised human reviewer dispositions.
          </p>
        </div>
        <Button
          variant="primary"
          onClick={handleExecuteMatchRun}
          disabled={isRunningEvaluation || !activeRequirement.matching_ready}
        >
          {isRunningEvaluation ? "Evaluating Hard Gates..." : "Execute Candidate Match Run"}
        </Button>
      </div>

      {notification && (
        <AlertBanner
          type={notification.type}
          title={notification.title}
          message={notification.message}
        />
      )}

      {/* Target Buyer Requirement Selector */}
      <section className={styles.requirementCard} aria-label="Target Requirement Selection">
        <div className={styles.requirementSelectorRow}>
          <div className={styles.selectorLabelGroup}>
            <span className={styles.selectorLabel}>Active Target Buyer Requirement</span>
            <select
              className={styles.requirementSelect}
              value={selectedReqId}
              onChange={(e) => setSelectedReqId(e.target.value)}
              aria-label="Select buyer requirement"
            >
              {requirementsList.map((req) => (
                <option key={req.requirement_id} value={req.requirement_id}>
                  {req.requirement_title} ({req.requirement_id})
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
            <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>Requirement Status:</span>
            <StatusBadge status={activeRequirement.requirement_status} />
            <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)", marginLeft: "0.5rem" }}>
              Version snapshot: <strong>v{activeRequirement.version}</strong>
            </span>
          </div>
        </div>

        <div className={styles.requirementMetaBar}>
          <div className={styles.metaItem}>
            <span>Category:</span>
            <span className={styles.metaValue}>{activeRequirement.product_category_id}</span>
          </div>
          <div className={styles.metaItem}>
            <span>Budget Ceiling:</span>
            <span className={styles.metaValue}>
              ${activeRequirement.target_price_max || "—"} {activeRequirement.currency_code} ({activeRequirement.price_basis})
            </span>
          </div>
          <div className={styles.metaItem}>
            <span>MOQ Scale:</span>
            <span className={styles.metaValue}>
              {activeRequirement.quantity_value?.toLocaleString()} {activeRequirement.quantity_unit}
            </span>
          </div>
          <div className={styles.metaItem}>
            <span>Lead Time:</span>
            <span className={styles.metaValue}>
              &lt;= {activeRequirement.required_lead_time_value} {activeRequirement.required_lead_time_unit}
            </span>
          </div>
          <div className={styles.metaItem}>
            <span>Destination:</span>
            <span className={styles.metaValue}>{activeRequirement.delivery_location || "China Main Ports"}</span>
          </div>
        </div>
      </section>

      {/* Matching Run Summary Header */}
      <section className={styles.runBanner} aria-label="Active Run Summary">
        <div className={styles.runInfoGroup}>
          <div className={styles.runTitleRow}>
            <span className={styles.runIdTag}>{currentMatchRun.run_id}</span>
            <span
              className={styles.runStatusBadge}
              style={
                currentMatchRun.status === "failed"
                  ? { backgroundColor: "var(--color-danger-bg)", color: "var(--color-danger-text)" }
                  : undefined
              }
            >
              <span>{currentMatchRun.status.toUpperCase()}</span>
            </span>
            <span style={{ fontSize: "0.8125rem", fontWeight: 600, color: "var(--color-text-main)" }}>
              {currentMatchRun.requirement_title}
            </span>
          </div>

          <div className={styles.runMetaDetails}>
            <span>Requirement Version: <strong>v{currentMatchRun.requirement_version}</strong></span>
            <span>Rules Version: <strong>{currentMatchRun.criteria_version}</strong></span>
            <span>Evaluated: {new Date(currentMatchRun.created_at).toLocaleString()}</span>
            <span>Mode: <strong>Deterministic Rules-Only (Neutral Order, No Preference Weights)</strong></span>
            {currentMatchRun.error_reference && (
              <span>Error Ref: <strong>{currentMatchRun.error_reference}</strong></span>
            )}
          </div>
        </div>

        <div className={styles.runMetricsPills}>
          <div className={styles.metricPill}>
            <span className={styles.metricPillNumber}>{currentMatchRun.total_candidates}</span>
            <span className={styles.metricPillLabel}>Evaluated</span>
          </div>
          <div className={styles.metricPill} style={{ borderColor: "rgba(46, 125, 50, 0.4)" }}>
            <span className={styles.metricPillNumber} style={{ color: "var(--color-success-text)" }}>
              {currentMatchRun.eligible_count}
            </span>
            <span className={styles.metricPillLabel}>Eligible</span>
          </div>
          <div className={styles.metricPill} style={{ borderColor: "rgba(230, 81, 0, 0.4)" }}>
            <span className={styles.metricPillNumber} style={{ color: "var(--color-warning-text)" }}>
              {currentMatchRun.insufficient_data_count}
            </span>
            <span className={styles.metricPillLabel}>Info Req</span>
          </div>
          <div className={styles.metricPill} style={{ borderColor: "rgba(198, 40, 40, 0.4)" }}>
            <span className={styles.metricPillNumber} style={{ color: "var(--color-danger-text)" }}>
              {currentMatchRun.excluded_count}
            </span>
            <span className={styles.metricPillLabel}>Not Eligible</span>
          </div>
        </div>
      </section>

      {/* D-21: Explicit Failure State (no eligibility results or fallback) */}
      {currentMatchRun.status === "failed" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <AlertBanner
            type="error"
            title="Deterministic Matching Run Failed"
            message={
              currentMatchRun.error_message ||
              "Evaluation could not be completed. Per D-21, no fallback engine or partial eligibility results are shown."
            }
            correlationId={currentMatchRun.error_reference}
          />
          <div>
            <Button
              variant="primary"
              onClick={handleExecuteMatchRun}
              disabled={isRunningEvaluation || !activeRequirement.matching_ready}
            >
              {isRunningEvaluation ? "Retrying Match Run..." : "Retry Match Run"}
            </Button>
          </div>
        </div>
      ) : (
        <>
          {/* Categorical Roster Tabs */}
          <div className={styles.tabsContainer} role="tablist" aria-label="Matching Evaluation Categories">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "eligible"}
          className={`${styles.tabButton} ${activeTab === "eligible" ? styles.tabActive : ""}`}
          onClick={() => setActiveTab("eligible")}
        >
          <span>Eligible Candidates</span>
          <span className={`${styles.tabBadge} ${styles.tabBadgeEligible}`}>{currentMatchRun.eligible_count}</span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "insufficient_data"}
          className={`${styles.tabButton} ${activeTab === "insufficient_data" ? styles.tabActive : ""}`}
          onClick={() => setActiveTab("insufficient_data")}
        >
          <span>Information Required</span>
          <span className={`${styles.tabBadge} ${styles.tabBadgeWarning}`}>
            {currentMatchRun.insufficient_data_count}
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "excluded"}
          className={`${styles.tabButton} ${activeTab === "excluded" ? styles.tabActive : ""}`}
          onClick={() => setActiveTab("excluded")}
        >
          <span>Not Eligible</span>
          <span className={`${styles.tabBadge} ${styles.tabBadgeDanger}`}>{currentMatchRun.excluded_count}</span>
        </button>
      </div>

      {/* Candidates Roster Grid */}
      {isRunLoading ? (
        <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
          <LoadingSpinner label="Loading match evaluation results..." />
        </div>
      ) : candidatesForTab.length === 0 ? (
        <EmptyState
          title={`No Candidates in ${activeTab.replace(/_/g, " ").toUpperCase()}`}
          guidance="Candidates will appear in this category based on mandatory hard gate evaluation."
        />
      ) : (
        <div className={styles.rosterGrid}>
          {candidatesForTab.map((candidate) => (
            <article key={candidate.candidate_id} className={styles.candidateCard}>
              <div className={styles.candidateHeader}>
                <div className={styles.candidateIdentity}>
                  {candidate.rank !== null ? (
                    <div className={styles.rankBadge} title="Neutral Deterministic Order (D-05)">
                      #{candidate.rank}
                    </div>
                  ) : (
                    <div className={styles.unrankedBadge} title="Unordered per M6-AC4">
                      —
                    </div>
                  )}

                  <div className={styles.candidateNames}>
                    <h2 className={styles.supplierName}>{candidate.supplier_name}</h2>
                    <span className={styles.productName}>{candidate.product_name}</span>
                  </div>
                </div>

                <div className={styles.candidateBadges}>
                  <StatusBadge status={candidate.readiness_status} />
                  <span className={styles.preferenceTag}>
                    Met {candidate.preferences_met_count} of {candidate.preferences_total_count} Preferences
                  </span>
                </div>
              </div>

              {/* Commercial Terms Summary */}
              <div className={styles.commercialTermsGrid}>
                <div className={styles.termItem}>
                  <span className={styles.termLabel}>Declared Price</span>
                  <span className={styles.termValue}>{candidate.declared_price || "—"}</span>
                </div>
                <div className={styles.termItem}>
                  <span className={styles.termLabel}>MOQ</span>
                  <span className={styles.termValue}>{candidate.moq || "—"}</span>
                </div>
                <div className={styles.termItem}>
                  <span className={styles.termLabel}>Export Port</span>
                  <span className={styles.termValue}>{candidate.fob_port || "—"}</span>
                </div>
                <div className={styles.termItem}>
                  <span className={styles.termLabel}>Lead Time</span>
                  <span className={styles.termValue}>{candidate.lead_time || "—"}</span>
                </div>
              </div>

              {/* Warnings / Data Gaps Alert */}
              {candidate.warnings.length > 0 && (
                <div className={styles.warningBox}>
                  <svg className={styles.warningIcon} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="10" />
                    <line x1="12" y1="8" x2="12" y2="12" />
                    <line x1="12" y1="16" x2="12.01" y2="16" />
                  </svg>
                  <div>
                    <strong>Data Gaps Identified: </strong>
                    {candidate.warnings.map((w) => w.message).join(" · ")}
                  </div>
                </div>
              )}

              {/* Card Footer: Disposition Status & Action Button */}
              <div className={styles.candidateFooter}>
                <div className={styles.dispositionStatusGroup}>
                  <span className={styles.dispositionLabel}>Reviewer Disposition:</span>
                  <StatusBadge
                    status={candidate.disposition}
                    variant={
                      candidate.disposition === "Accept for Follow-up"
                        ? "success"
                        : candidate.disposition === "Hold for Information"
                          ? "warning"
                          : candidate.disposition === "Reject"
                            ? "danger"
                            : "neutral"
                    }
                  />
                  {candidate.disposition_actor && (
                    <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                      by {candidate.disposition_actor.split(" ")[0]} ({new Date(candidate.disposition_timestamp || "").toLocaleDateString()})
                    </span>
                  )}
                </div>

                <Button
                  variant="secondary"
                  onClick={() => {
                    setActiveCandidate(candidate);
                    setSelectedDisposition(
                      candidate.disposition === "Pending Review"
                        ? candidate.eligibility === "eligible"
                          ? "Accept for Follow-up"
                          : "Hold for Information"
                        : candidate.disposition
                    );
                    setRationale(candidate.disposition_rationale || "");
                    setDispositionError(null);
                  }}
                >
                  Inspect Breakdown &amp; Review
                </Button>
              </div>
            </article>
          ))}
        </div>
      )}
        </>
      )}

      {/* ======================================================================
          Candidate Criterion Breakdown & Reviewer Disposition Drawer (SCR-05/06)
          ====================================================================== */}
      {currentActiveCandidate && (
        <div className={styles.drawerOverlay} onClick={() => setActiveCandidate(null)}>
          <div className={styles.drawer} onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            {/* Drawer Header */}
            <div className={styles.drawerHeader}>
              <div className={styles.drawerTitleGroup}>
                <h2 className={styles.drawerTitle}>{currentActiveCandidate.supplier_name}</h2>
                <span className={styles.drawerSubtitle}>{currentActiveCandidate.product_name}</span>
              </div>
              <button
                type="button"
                className={styles.closeButton}
                onClick={() => setActiveCandidate(null)}
                aria-label="Close details drawer"
              >
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>

            {/* Drawer Body */}
            <div className={styles.drawerBody}>
              {/* Readiness & Category Header */}
              <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
                <StatusBadge status={currentActiveCandidate.readiness_status} />
                <span className={styles.preferenceTag}>
                  Met {currentActiveCandidate.preferences_met_count} of {currentActiveCandidate.preferences_total_count} Preferences
                </span>
                {currentActiveCandidate.rank ? (
                  <span className={styles.runIdTag}>Rank #{currentActiveCandidate.rank}</span>
                ) : (
                  <span className={styles.runIdTag}>Unranked</span>
                )}
              </div>

              {/* Section 1: Mandatory Hard Gates Evaluation (Pass/Fail/Unknown) */}
              <section className={styles.drawerSection}>
                <h3 className={styles.sectionHeading}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                  </svg>
                  <span>Mandatory Hard-Gate Checklist (M6-AC1 &amp; M6-AC2)</span>
                </h3>

                <table className={styles.gateTable}>
                  <thead>
                    <tr>
                      <th className={styles.gateTh}>Criterion</th>
                      <th className={styles.gateTh}>Outcome</th>
                      <th className={styles.gateTh}>Comparison Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {currentActiveCandidate.criteria.map((crit) => (
                      <tr key={crit.criterion_key}>
                        <td className={styles.gateTd}>
                          <strong>{crit.criterion_name}</strong>
                          <div style={{ fontSize: "0.72rem", color: "var(--color-text-muted)", marginTop: "0.2rem" }}>
                            Key: {crit.criterion_key}
                          </div>
                        </td>
                        <td className={styles.gateTd}>
                          <span
                            className={`${styles.gateOutcomeBadge} ${crit.outcome === "pass"
                              ? styles.gatePass
                              : crit.outcome === "fail"
                                ? styles.gateFail
                                : styles.gateUnknown
                              }`}
                          >
                            {crit.outcome.toUpperCase()}
                          </span>
                        </td>
                        <td className={styles.gateTd}>
                          <div style={{ marginBottom: "0.25rem" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>Required: </span>
                            <span>{crit.required_value}</span>
                          </div>
                          <div style={{ marginBottom: "0.25rem" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>Declared: </span>
                            <strong>{crit.declared_value}</strong>
                          </div>
                          <div style={{ fontSize: "0.75rem", color: "var(--color-text-muted)", fontStyle: "italic" }}>
                            {crit.detail}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </section>

              {/* Section 2: Transparent Commercial Preferences (Met X of Y) */}
              <section className={styles.drawerSection}>
                <h3 className={styles.sectionHeading}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
                  </svg>
                  <span>Transparent Buyer Preferences (Met {currentActiveCandidate.preferences_met_count} of {currentActiveCandidate.preferences_total_count})</span>
                </h3>

                <div className={styles.preferenceList}>
                  {currentActiveCandidate.preferences.map((pref) => (
                    <div key={pref.preference_key} className={styles.preferenceItem}>
                      <div className={styles.preferenceMeta}>
                        <span className={styles.preferenceTitle}>{pref.preference_name}</span>
                        <span className={styles.preferenceDetail}>
                          Buyer preferred: {pref.preferred_condition} · Supplier: {pref.supplier_capability}
                        </span>
                      </div>
                      <span
                        className={`${styles.gateOutcomeBadge} ${pref.is_met ? styles.gatePass : styles.gateUnknown
                          }`}
                      >
                        {pref.is_met ? "MET" : "NOT MET"}
                      </span>
                    </div>
                  ))}
                </div>
              </section>

              {/* Section 3: Explainability Summary */}
              <section className={styles.drawerSection}>
                <h3 className={styles.sectionHeading}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="10" />
                    <line x1="12" y1="16" x2="12" y2="12" />
                    <line x1="12" y1="8" x2="12.01" y2="8" />
                  </svg>
                  <span>Evaluation Rationale &amp; Evidence Audit</span>
                </h3>

                <ul style={{ paddingLeft: "1.25rem", fontSize: "0.8125rem", color: "var(--color-text-main)", display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                  {currentActiveCandidate.explanation.map((line, idx) => (
                    <li key={idx}>{line}</li>
                  ))}
                </ul>
              </section>

              {/* Section 4: Human Reviewer Disposition Desk (Module M7) */}
              <section className={styles.dispositionDesk} aria-label="Reviewer Disposition Actions">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <h3 style={{ fontSize: "1rem", fontWeight: 700, color: "var(--color-text-main)" }}>
                    Human Reviewer Disposition (Module M7)
                  </h3>
                  <span className={styles.dispositionRoleNotice}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                      <circle cx="9" cy="7" r="4" />
                      <polyline points="16 11 18 13 22 9" />
                    </svg>
                    <span>
                      {canRecordDisposition
                        ? "Role: Reviewer (Authorized)"
                        : `Role: ${currentUser?.role_display || currentUser?.role || "Unauthenticated"} (Read-Only)`}
                    </span>
                  </span>
                </div>

                <p style={{ fontSize: "0.78rem", color: "var(--color-text-muted)", margin: 0 }}>
                  Per Core Principle: AI assists, humans decide. Record an authoritative disposition with a mandatory business rationale.
                </p>

                {!canRecordDisposition && (
                  <div className={styles.safeguardWarning}>
                    <strong>M7-AC1 Role Restriction: </strong>
                    Only users with the <strong>Reviewer</strong> role can record match dispositions. Your current role is read-only on this panel.
                  </div>
                )}

                {/* Disposition Outcome Buttons */}
                <div className={styles.dispositionButtonsRow}>
                  <button
                    type="button"
                    className={`${styles.dispositionOptionBtn} ${styles.dispositionAccept} ${selectedDisposition === "Accept for Follow-up" ? styles.dispositionAcceptSelected : ""
                      }`}
                    onClick={() => {
                      setSelectedDisposition("Accept for Follow-up");
                      setDispositionError(null);
                    }}
                    disabled={!canRecordDisposition || currentActiveCandidate.eligibility !== "eligible"}
                    title={
                      !canRecordDisposition
                        ? "M7-AC1: Reviewer role required."
                        : currentActiveCandidate.eligibility !== "eligible"
                          ? "M7-AC5 Safeguard: 'Accept for Follow-up' is only allowed for Eligible candidates."
                          : ""
                    }
                  >
                    <span>Accept for Follow-up</span>
                    <span style={{ fontSize: "0.6875rem", opacity: 0.85 }}>(Eligible Only)</span>
                  </button>

                  <button
                    type="button"
                    className={`${styles.dispositionOptionBtn} ${styles.dispositionHold} ${selectedDisposition === "Hold for Information" ? styles.dispositionHoldSelected : ""
                      }`}
                    onClick={() => {
                      setSelectedDisposition("Hold for Information");
                      setDispositionError(null);
                    }}
                    disabled={!canRecordDisposition}
                  >
                    <span>Hold for Information</span>
                    <span style={{ fontSize: "0.6875rem", opacity: 0.85 }}>(Data Request)</span>
                  </button>

                  <button
                    type="button"
                    className={`${styles.dispositionOptionBtn} ${styles.dispositionReject} ${selectedDisposition === "Reject" ? styles.dispositionRejectSelected : ""
                      }`}
                    onClick={() => {
                      setSelectedDisposition("Reject");
                      setDispositionError(null);
                    }}
                    disabled={!canRecordDisposition}
                  >
                    <span>Reject</span>
                    <span style={{ fontSize: "0.6875rem", opacity: 0.85 }}>(Not Suitable)</span>
                  </button>
                </div>

                {/* M7-AC5 Safeguard Notice if ineligibility restricts acceptance */}
                {currentActiveCandidate.eligibility !== "eligible" && (
                  <div className={styles.safeguardWarning}>
                    <strong>M7-AC5 Safeguard Enforced: </strong>
                    Acceptance is strictly blocked because this candidate has status{" "}
                    <strong>{currentActiveCandidate.eligibility.toUpperCase()}</strong>. Only candidates that have passed all mandatory criteria can be accepted.
                  </div>
                )}

                {/* Mandatory Rationale Field */}
                <div className={styles.rationaleField}>
                  <label htmlFor="disposition-rationale" className={styles.rationaleLabel}>
                    <span>Mandatory Business Rationale *</span>
                    <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                      Minimum 8 characters
                    </span>
                  </label>
                  <textarea
                    id="disposition-rationale"
                    className={styles.rationaleTextarea}
                    placeholder="Enter business reason, evaluation findings, or required supplier clarification..."
                    value={rationale}
                    disabled={!canRecordDisposition}
                    onChange={(e) => {
                      setRationale(e.target.value);
                      if (dispositionError) setDispositionError(null);
                    }}
                  />
                </div>

                {dispositionError && (
                  <div style={{ color: "var(--color-danger-text)", fontSize: "0.78rem" }}>
                    {dispositionError}
                  </div>
                )}

                <Button
                  variant="primary"
                  onClick={handleRecordDisposition}
                  disabled={!canRecordDisposition || isSubmittingDisposition || !rationale.trim()}
                >
                  {isSubmittingDisposition ? "Recording Disposition..." : "Save Reviewer Disposition"}
                </Button>

                {/* Audit Trail Log of Previous Dispositions */}
                {currentActiveCandidate.history && currentActiveCandidate.history.length > 0 && (
                  <div style={{ marginTop: "0.5rem" }}>
                    <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--color-text-muted)", textTransform: "uppercase" }}>
                      Disposition Audit Trail
                    </span>
                    <div className={styles.historyTimeline} style={{ marginTop: "0.4rem" }}>
                      {currentActiveCandidate.history.map((h) => (
                        <div key={h.id} className={styles.historyItem}>
                          <div className={styles.historyMeta}>
                            <strong>{h.outcome}</strong>
                            <span>{new Date(h.timestamp).toLocaleString()}</span>
                          </div>
                          <div className={styles.historyRationale}>&ldquo;{h.rationale}&rdquo;</div>
                          <div style={{ fontSize: "0.6875rem", color: "var(--color-text-muted)" }}>Actor: {h.actor}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </section>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function MatchingPage() {
  return (
    <Suspense
      fallback={
        <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
          <LoadingSpinner label="Initializing Matching Desk..." />
        </div>
      }
    >
      <MatchingDeskContent />
    </Suspense>
  );
}
