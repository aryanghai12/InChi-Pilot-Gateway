"use client";

import React, { useState, useMemo, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import styles from "./matching.module.css";
import { apiFetch } from "@/lib/api/client";
import { useEscapeKey } from "@/lib/a11y/useEscapeKey";
import { isRequirementEligibleForMatchRun } from "@/lib/requirements/completeness";
import { fromDispositionCode, normalizeApiMatchRun, toDispositionCode } from "@/lib/matching/adapter";
import {
  ApiDispositionRecord,
  ApiMatchRun,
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
  buyer_organisation_name: "Shanghai Spice & Agro Trading Co.",
  buyer_reference: "SSA-2026-CUMIN-09",
  owner_user_id: "priyanka.singh",
  target_market: "China",
  product_category_id: "Agriculture and Food",
  requirement_title: "Cumin Seeds (Export Bulk Lot)",
  product_specifications: "Whole dried cumin seeds packaged for bulk export shipment.",
  quantity_value: 200,
  quantity_unit: "tonnes",
  order_frequency: "Monthly",
  target_price_min: 2800,
  target_price_max: 3200,
  currency_code: "USD",
  price_basis: "FOB Mundra",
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
  requirement_title: "Cumin Seeds (Export Bulk Lot)",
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
      supplier_name: "Unjha Agro Exports Pvt Ltd",
      product_id: "PRD-001",
      product_name: "Cumin Seeds (Whole Bulk Lot)",
      eligibility: "eligible",
      rank: 1, // Only eligible candidates carry rank (M6-AC1)
      readiness_status: "Ready for Matching",
      preferences_met_count: 4,
      preferences_total_count: 4,
      declared_price: "$3,050.00 USD / MT",
      moq: "20 MT",
      fob_port: "Mundra Port, India",
      lead_time: "28 days",
      criteria: [
        {
          criterion_key: "HS_CODE_MATCH",
          criterion_name: "Harmonized System (HS) Code Match",
          outcome: "pass",
          required_value: "0909.31.29 (Cumin Seeds)",
          declared_value: "0909.31.29 declared on product registration",
          detail: "Exact HS code alignment confirmed against export declarations.",
        },
        {
          criterion_key: "MAX_UNIT_PRICE",
          criterion_name: "Maximum Unit Price Ceiling",
          outcome: "pass",
          required_value: "Max $3,200.00 USD / MT FOB",
          declared_value: "$3,050.00 USD / MT FOB Mundra",
          detail: "Supplier price is within the buyer's maximum allowable budget.",
        },
        {
          criterion_key: "MIN_ORDER_QTY",
          criterion_name: "Minimum Order Quantity (MOQ)",
          outcome: "pass",
          required_value: "Min 20 MT per order",
          declared_value: "MOQ: 20 MT (Monthly capacity: 250 MT)",
          detail: "Supplier batch capacity matches buyer minimum order constraint.",
        },
        {
          criterion_key: "EXPORT_PORT_COMPAT",
          criterion_name: "Designated Export Port & Incoterm",
          outcome: "pass",
          required_value: "FOB Indian West Coast Port (Nhava Sheva/Mundra)",
          declared_value: "FOB Mundra Port declared",
          detail: "Direct shipping lane available to Shanghai Port.",
        },
        {
          criterion_key: "MANUFACTURER_STATUS",
          criterion_name: "Direct Manufacturer Legal Entity",
          outcome: "pass",
          required_value: "Direct Manufacturer (Not Trader)",
          declared_value: "Registered Manufacturer (GSTIN: 24AAACB1234D1Z5)",
          detail: "Supplier operates dedicated production facility in Vadodara, Gujarat.",
        },
      ],
      preferences: [
        {
          preference_key: "PREF-01",
          preference_name: "Mandarin Technical Datasheet",
          outcome: "MET",
          is_met: true,
          preferred_condition: "Mandarin documentation available",
          supplier_capability: "Draft Mandarin technical datasheet on record",
        },
        {
          preference_key: "PREF-02",
          preference_name: "ISO 9001:2015 Quality Certificate",
          outcome: "MET",
          is_met: true,
          preferred_condition: "ISO 9001 certified manufacturer",
          supplier_capability: "ISO 9001:2015 Certificate uploaded (ISO-9001-2015-BPC.pdf)",
        },
        {
          preference_key: "PREF-03",
          preference_name: "Technical Drawings & Tolerances",
          outcome: "MET",
          is_met: true,
          preferred_condition: "Dimensional CAD drawings provided",
          supplier_capability: "Dimensional test reports & CNC drawings on record",
        },
        {
          preference_key: "PREF-04",
          preference_name: "Delivery Lead Time <= 30 Days",
          outcome: "MET",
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
          detail: "HS code alignment confirmed.",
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
          outcome: "NOT_MET",
          is_met: false,
          preferred_condition: "Mandarin labeling samples available",
          supplier_capability: "English only; no Mandarin draft available",
        },
        {
          preference_key: "PREF-02",
          preference_name: "FSSAI / APEDA Export Registration",
          outcome: "MET",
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
      supplier_name: "Deccan Spice Traders Pvt Ltd",
      product_id: "PRD-003",
      product_name: "Black Pepper (Bulk Export Lot)",
      eligibility: "excluded",
      rank: null, // Ineligible candidates must not be ranked (M6-AC4)
      readiness_status: "Not Currently Eligible",
      preferences_met_count: 1,
      preferences_total_count: 4,
      declared_price: "$6,400.00 USD / MT",
      moq: "50 MT",
      fob_port: "Cochin Port, India",
      lead_time: "45 days",
      criteria: [
        {
          criterion_key: "MAX_UNIT_PRICE",
          criterion_name: "Maximum Unit Price Ceiling",
          outcome: "fail",
          required_value: "Max $5,200.00 USD / MT",
          declared_value: "$6,400.00 USD / MT declared",
          detail: "Declared price exceeds buyer's maximum acceptable commercial limit by $1,200.00 USD.",
        },
        {
          criterion_key: "MIN_ORDER_QTY",
          criterion_name: "Minimum Order Quantity (MOQ)",
          outcome: "fail",
          required_value: "Max MOQ 25 MT",
          declared_value: "Declared MOQ: 50 MT",
          detail: "Supplier's minimum order volume exceeds the buyer's required delivery scale.",
        },
        {
          criterion_key: "HS_CODE_MATCH",
          criterion_name: "Harmonized System (HS) Code Match",
          outcome: "pass",
          required_value: "0904.11.40",
          declared_value: "0904.11.40",
          detail: "HS code match confirmed.",
        },
      ],
      preferences: [
        {
          preference_key: "PREF-01",
          preference_name: "Phytosanitary Export Packaging",
          outcome: "MET",
          is_met: true,
          preferred_condition: "Standard export packaging on record",
          supplier_capability: "Standard export packaging on record",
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
        "Failed mandatory hard gate: Declared unit price ($6,400.00 USD) exceeds maximum budget constraint ($5,200.00 USD).",
        "Failed mandatory hard gate: MOQ (50 MT) exceeds required order quantity (25 MT).",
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
  const queryClient = useQueryClient();

  // Active Target Requirement
  const [selectedReqId, setSelectedReqId] = useState<string>(queryParamReqId || "");

  // Active Tab: "eligible" | "insufficient_data" | "excluded" | "not_included"
  const [activeTab, setActiveTab] = useState<"eligible" | "insufficient_data" | "excluded" | "not_included">("eligible");

  // Selected Candidate for Breakdown Drawer
  const [activeCandidate, setActiveCandidate] = useState<RankedCandidate | null>(null);
  useEscapeKey(Boolean(activeCandidate), () => setActiveCandidate(null));

  // Disposition Review Form State
  const [selectedDisposition, setSelectedDisposition] = useState<Exclude<ReviewerDisposition, "Pending Review">>("Accept for Follow-up");
  const [rationale, setRationale] = useState("");
  const [dispositionError, setDispositionError] = useState<string | null>(null);
  const [isSubmittingDisposition, setIsSubmittingDisposition] = useState(false);
  const [pendingDispositionConfirm, setPendingDispositionConfirm] = useState(false);

  // Notifications
  const [notification, setNotification] = useState<{
    type: "success" | "warning" | "error";
    title?: string;
    message: string;
    correlationId?: string;
  } | null>(null);

  // Explicit opt-in synthetic demo preview (never used as an error fallback)
  const [isDemoPreview, setIsDemoPreview] = useState(false);
  const [lastExecutedRun, setLastExecutedRun] = useState<MatchRun | null>(null);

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
  const canRunMatching =
    currentUser?.role === "commercial_analyst" || currentUser?.role === "reviewer";

  // ==========================================================================
  // Fetch Requirements List (real empty, error, and 403 states)
  // ==========================================================================
  const {
    data: requirementsList = [],
    isLoading: isReqLoading,
    isError: isReqError,
    error: reqError,
  } = useQuery<BuyerRequirement[]>({
    queryKey: ["requirements"],
    queryFn: async (): Promise<BuyerRequirement[]> => {
      const collected: BuyerRequirement[] = [];
      const visited = new Set<string>();
      let nextPath: string | null = "/api/v1/requirements/";
      let pageCount = 0;

      while (nextPath && !visited.has(nextPath) && pageCount < 50) {
        visited.add(nextPath);
        pageCount += 1;
        const res: BuyerRequirement[] | PaginatedResponse<BuyerRequirement> =
          await apiFetch<BuyerRequirement[] | PaginatedResponse<BuyerRequirement>>(nextPath);
        if (Array.isArray(res)) {
          collected.push(...res);
          break;
        }
        collected.push(...unwrapPaginated(res));
        const nextRaw: string | null = res?.next || null;
        if (!nextRaw) {
          nextPath = null;
        } else if (nextRaw.startsWith("/")) {
          nextPath = nextRaw;
        } else {
          try {
            const parsed: URL = new URL(nextRaw);
            nextPath = `${parsed.pathname}${parsed.search}`;
          } catch {
            nextPath = null;
          }
        }
      }
      return collected;
    },
    staleTime: 60 * 1000,
    retry: false,
  });

  const activeRequirement = useMemo(() => {
    if (isDemoPreview) return CANONICAL_BASELINE_REQUIREMENT;
    if (requirementsList.length === 0) return null;
    return (
      requirementsList.find((r) => r.requirement_id === selectedReqId) ||
      requirementsList[0]
    );
  }, [requirementsList, selectedReqId, isDemoPreview]);

  const effectiveReqId = activeRequirement?.requirement_id || "";

  // ==========================================================================
  // Fetch Matching Run (real empty, 404 pending, error, and 403 states)
  // ==========================================================================
  const {
    data: remoteMatchRun,
    isLoading: isRunLoading,
    isError: isRunError,
    error: runError,
  } = useQuery<MatchRun | null>({
    queryKey: ["matchRun", effectiveReqId],
    enabled: Boolean(effectiveReqId) && !isDemoPreview,
    queryFn: async () => {
      try {
        const res = await apiFetch<ApiMatchRun[] | PaginatedResponse<ApiMatchRun>>(
          `/api/v1/matching/runs/?requirement_id=${encodeURIComponent(effectiveReqId)}`
        );
        const runs = unwrapPaginated(res);
        if (runs.length > 0) {
          return normalizeApiMatchRun(runs[0]);
        }
        return null;
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          return null;
        }
        throw err;
      }
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const currentMatchRun: MatchRun | null = useMemo(
    () =>
      isDemoPreview
        ? { ...CANONICAL_BASELINE_RUN, criteria_version: "UNAPPROVED-SYNTHETIC-DEMO" }
        : lastExecutedRun || remoteMatchRun || null,
    [isDemoPreview, lastExecutedRun, remoteMatchRun]
  );

  // Filter candidates by active tab (preserving neutral backend order, D-21)
  const candidatesForTab = useMemo(() => {
    if (!currentMatchRun) return [];
    if (activeTab === "eligible") return currentMatchRun.ranked;
    if (activeTab === "insufficient_data") return currentMatchRun.insufficient_data;
    if (activeTab === "excluded") return currentMatchRun.excluded;
    return [];
  }, [currentMatchRun, activeTab]);

  // Synchronize active candidate details if updated
  const currentActiveCandidate = useMemo(() => {
    if (!activeCandidate || !currentMatchRun) return null;
    const all = [
      ...currentMatchRun.ranked,
      ...currentMatchRun.insufficient_data,
      ...currentMatchRun.excluded,
    ];
    return all.find((c) => c.candidate_id === activeCandidate.candidate_id) || activeCandidate;
  }, [currentMatchRun, activeCandidate]);

  const activeResultId = currentActiveCandidate?.match_result_id || "";
  const {
    data: remoteDispositionHistory = [],
    isError: isDispositionHistoryError,
    error: dispositionHistoryQueryError,
  } = useQuery<ApiDispositionRecord[]>({
    queryKey: ["dispositionHistory", activeResultId],
    enabled: Boolean(activeResultId) && !isDemoPreview,
    queryFn: async () => {
      try {
        const res = await apiFetch<ApiDispositionRecord[] | PaginatedResponse<ApiDispositionRecord>>(
          `/api/v1/matching/dispositions/?match_result_id=${encodeURIComponent(activeResultId)}`
        );
        return unwrapPaginated(res);
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return [];
        throw err;
      }
    },
    staleTime: 15 * 1000,
    retry: false,
  });

  // ==========================================================================
  // Trigger Match Run (no client-invented IDs or fake fallback results)
  // ==========================================================================
  const [isRunningEvaluation, setIsRunningEvaluation] = useState(false);

  const isRequirementReadyForMatching = isRequirementEligibleForMatchRun(activeRequirement);

  const handleExecuteMatchRun = async () => {
    if (!activeRequirement || isDemoPreview) return;
    if (!isRequirementReadyForMatching) {
      setNotification({
        type: "error",
        title: "Requirement Not Ready for Matching",
        message: "Only requirements with status Ready for Matching can start a match run (Configuration Request v1.3).",
      });
      return;
    }
    setIsRunningEvaluation(true);
    setNotification(null);

    try {
      const apiRes = await apiFetch<ApiMatchRun>("/api/v1/matching/runs/", {
        method: "POST",
        body: JSON.stringify({
          requirement_id: activeRequirement.requirement_id,
          version: activeRequirement.version,
        }),
      });
      const res = normalizeApiMatchRun(apiRes);
      setLastExecutedRun(res);
      queryClient.invalidateQueries({ queryKey: ["matchRun", activeRequirement.requirement_id] });
      if (res.status === "failed") {
        setNotification({
          type: "error",
          title: "Matching Run Failed (D-26)",
          message: `${res.error_message || "Evaluation could not be completed."} (Ref: ${res.error_reference || "N/A"})`,
          correlationId: apiRes.correlation_id,
        });
      } else {
        setNotification({
          type: "success",
          title: "Match Run Completed",
          message: `Evaluation completed against rules ${res.criteria_version}. Found ${res.eligible_count} eligible candidate(s).`,
        });
      }
    } catch (err) {
      setActiveCandidate(null);
      const isNotAvailable = err instanceof ApiError && err.status === 404;
      const isConflict = err instanceof ApiError && err.status === 409;
      const fieldMsg =
        err instanceof ApiError && err.fieldErrors?.requirement_id
          ? err.fieldErrors.requirement_id.join(" ")
          : "";
      setNotification({
        type: "error",
        title: isConflict
          ? "Requirement Version Changed (409)"
          : isNotAvailable
            ? "Matching API Not Yet Available"
            : "Matching Run Failed (D-21)",
        message: isConflict
          ? "Requirement was modified since you loaded it. Refresh requirements and try again."
          : isNotAvailable
            ? "Not yet available: backend M6 matching endpoint (/api/v1/matching/runs/) is pending."
            : fieldMsg ||
              (err instanceof ApiError
                ? err.message
                : "Deterministic matching evaluation could not be completed. No fallback results were generated."),
        correlationId: err instanceof ApiError ? err.correlationId : undefined,
      });
    } finally {
      setIsRunningEvaluation(false);
    }
  };

  const handleRetryMatchRun = async () => {
    if (!currentMatchRun || !activeRequirement || isDemoPreview) return;
    setIsRunningEvaluation(true);
    setNotification(null);
    try {
      const apiRes = await apiFetch<ApiMatchRun>(
        `/api/v1/matching/runs/${encodeURIComponent(currentMatchRun.run_id)}/retry/`,
        {
          method: "POST",
          body: JSON.stringify({ version: activeRequirement.version }),
        }
      );
      const res = normalizeApiMatchRun(apiRes);
      setLastExecutedRun(res);
      queryClient.invalidateQueries({ queryKey: ["matchRun", activeRequirement.requirement_id] });
      if (res.status === "failed") {
        setNotification({
          type: "error",
          title: "Retry Failed (D-26)",
          message: `${res.error_message || "Retry did not complete."} (Ref: ${res.error_reference || "N/A"})`,
          correlationId: apiRes.correlation_id,
        });
      } else {
        setNotification({
          type: "success",
          title: "Match Run Retry Completed",
          message: `New run ${res.run_id} completed against rules ${res.criteria_version}.`,
        });
      }
    } catch (err) {
      const isConflict = err instanceof ApiError && err.status === 409;
      setNotification({
        type: "error",
        title: isConflict ? "Requirement Version Changed (409)" : "Retry Failed",
        message: isConflict
          ? "Requirement was modified since you loaded it. Refresh requirements and try again."
          : err instanceof ApiError
            ? err.message
            : "Failed to retry matching run.",
        correlationId: err instanceof ApiError ? err.correlationId : undefined,
      });
    } finally {
      setIsRunningEvaluation(false);
    }
  };

  // ==========================================================================
  // Reviewer Disposition Submission (Module M7 — success only after server confirms)
  // ==========================================================================
  const handleRecordDisposition = async () => {
    if (!currentActiveCandidate || !currentMatchRun) return;

    if (isDemoPreview) {
      setDispositionError("Synthetic demo preview is read-only and cannot be persisted.");
      return;
    }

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

    const matchResultId = currentActiveCandidate.match_result_id;
    if (!matchResultId) {
      setDispositionError("Missing server match_result ID. Refresh the match run and try again.");
      return;
    }

    if (!pendingDispositionConfirm) {
      setDispositionError(null);
      setPendingDispositionConfirm(true);
      return;
    }

    setIsSubmittingDisposition(true);
    setDispositionError(null);

    const payload: DispositionRequest = {
      match_result: matchResultId,
      outcome: toDispositionCode(selectedDisposition),
      reason: rationale.trim(),
    };

    try {
      await apiFetch("/api/v1/matching/dispositions/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["matchRun", effectiveReqId] }),
        queryClient.invalidateQueries({ queryKey: ["dispositionHistory", matchResultId] }),
      ]);
      setLastExecutedRun(null);
      setPendingDispositionConfirm(false);
      setRationale("");
      setNotification({
        type: "success",
        title: "Reviewer Disposition Recorded",
        message: `Successfully recorded disposition "${selectedDisposition}" for ${currentActiveCandidate.supplier_name}.`,
      });
    } catch (err) {
      const isConflict = err instanceof ApiError && err.status === 409;
      if (isConflict) {
        await queryClient.invalidateQueries({ queryKey: ["matchRun", effectiveReqId] });
        setLastExecutedRun(null);
      }
      setPendingDispositionConfirm(false);
      const fieldMsg =
        err instanceof ApiError && err.fieldErrors
          ? [
              ...(err.fieldErrors.outcome || []),
              ...(err.fieldErrors.reason || []),
              ...(err.fieldErrors.match_result || []),
            ].join(" ")
          : "";
      const msg = isConflict
        ? "A disposition was recorded concurrently. Refreshing latest match run."
        : err instanceof ApiError && err.status === 404
          ? "Not yet available: backend M7 disposition endpoint (/api/v1/matching/dispositions/) is pending."
          : fieldMsg ||
            (err instanceof ApiError ? err.message : "Failed to record disposition on the server.");
      setDispositionError(msg);
      setNotification({
        type: "error",
        title: "Disposition Not Saved",
        message: msg,
        correlationId: err instanceof ApiError ? err.correlationId : undefined,
      });
    } finally {
      setIsSubmittingDisposition(false);
    }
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
          disabled={isRunningEvaluation || isDemoPreview || !isRequirementReadyForMatching || !canRunMatching}
          title={
            !canRunMatching
              ? "Only Commercial Analysts or Reviewers may execute matching runs."
              : !isRequirementReadyForMatching
                ? "Requirement must be Ready for Matching before running evaluation."
                : undefined
          }
        >
          {isRunningEvaluation ? "Evaluating Hard Gates..." : "Execute Candidate Match Run"}
        </Button>
      </div>

      {isDemoPreview && (
        <AlertBanner
          type="warning"
          title="Synthetic Demo Data: Not Persisted"
          message="Displaying Baseline v2.2 Section 11 worked example fixtures for UI walkthrough only. No actions are persisted to the backend."
        />
      )}

      {notification && (
        <AlertBanner
          type={notification.type}
          title={notification.title}
          message={notification.message}
          correlationId={notification.correlationId}
        />
      )}

      {isReqError && !isDemoPreview && (
        <AlertBanner
          type="error"
          title={reqError instanceof ApiError && reqError.status === 403 ? "Access Denied" : "Unable to Load Requirements"}
          message={
            reqError instanceof ApiError
              ? reqError.message
              : "Failed to load buyer requirements from /api/v1/requirements/."
          }
          correlationId={reqError instanceof ApiError ? reqError.correlationId : undefined}
        />
      )}

      {isRunError && !isDemoPreview && (
        <AlertBanner
          type="error"
          title={runError instanceof ApiError && runError.status === 403 ? "Access Denied" : "Unable to Load Matching Run"}
          message={
            runError instanceof ApiError
              ? runError.message
              : "Failed to retrieve matching run from /api/v1/matching/runs/."
          }
          correlationId={runError instanceof ApiError ? runError.correlationId : undefined}
        />
      )}

      {/* Target Buyer Requirement Selector */}
      {isReqLoading && !isDemoPreview ? (
        <div style={{ padding: "2rem", display: "flex", justifyContent: "center" }}>
          <LoadingSpinner label="Loading buyer requirements..." />
        </div>
      ) : activeRequirement ? (
        <section className={styles.requirementCard} aria-label="Target Requirement Selection">
          <div className={styles.requirementSelectorRow}>
            <div className={styles.selectorLabelGroup}>
              <span className={styles.selectorLabel}>Active Target Buyer Requirement</span>
              <select
                className={styles.requirementSelect}
                value={effectiveReqId}
                onChange={(e) => {
                  setSelectedReqId(e.target.value);
                  setLastExecutedRun(null);
                  setActiveCandidate(null);
                }}
                disabled={isDemoPreview}
                aria-label="Select buyer requirement"
              >
                {(isDemoPreview ? [CANONICAL_BASELINE_REQUIREMENT] : requirementsList).map((req) => (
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
      ) : !isReqError ? (
        <EmptyState
          title="No Buyer Requirements Available"
          guidance="Create and mark a buyer requirement Ready for Matching before running candidate discovery."
          action={
            <Button variant="secondary" onClick={() => setIsDemoPreview(true)}>
              Load Synthetic Worked Example (Not Persisted)
            </Button>
          }
        />
      ) : null}

      {/* Matching Run Summary & Candidates */}
      {isRunLoading && !isDemoPreview ? (
        <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
          <LoadingSpinner label="Loading matching run..." />
        </div>
      ) : !currentMatchRun ? (
        activeRequirement && !isRunError ? (
          <EmptyState
            title="No Matching Run Recorded"
            guidance="No persisted matching run exists for this requirement yet (or the backend M6 matching API is pending)."
            action={
              !isDemoPreview ? (
                <Button variant="secondary" onClick={() => setIsDemoPreview(true)}>
                  Load Synthetic Worked Example (Not Persisted)
                </Button>
              ) : undefined
            }
          />
        ) : null
      ) : (
        <>
          {!isDemoPreview && currentMatchRun.engine === "issue_029_synthetic_fixture" && (
            <AlertBanner
              type="warning"
              title="Synthetic Demo Fixture (ISSUE-029)"
              message="This stored run was generated from seeded synthetic fixture data for walkthrough purposes."
            />
          )}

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
          <div className={styles.metricPill}>
            <span className={styles.metricPillNumber}>
              {currentMatchRun.candidates_not_included ?? currentMatchRun.excluded_candidates?.length ?? 0}
            </span>
            <span className={styles.metricPillLabel}>Not Included</span>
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
                  onClick={handleRetryMatchRun}
                  disabled={isRunningEvaluation || !isRequirementReadyForMatching || !canRunMatching}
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

              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "not_included"}
                className={`${styles.tabButton} ${activeTab === "not_included" ? styles.tabActive : ""}`}
                onClick={() => setActiveTab("not_included")}
              >
                <span>Not Included (Prefilter)</span>
                <span className={styles.tabBadge}>
                  {currentMatchRun.candidates_not_included ?? currentMatchRun.excluded_candidates?.length ?? 0}
                </span>
              </button>
            </div>

            {/* Candidates Roster Grid */}
            {isRunLoading ? (
              <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
                <LoadingSpinner label="Loading match evaluation results..." />
              </div>
            ) : activeTab === "not_included" ? (
              (currentMatchRun.excluded_candidates?.length || 0) === 0 ? (
                <EmptyState
                  title="No Prefilter Exclusions"
                  guidance="All active candidates were submitted to deterministic rule evaluation."
                />
              ) : (
                <div className={styles.candidatesGrid}>
                  {currentMatchRun.excluded_candidates!.map((excl) => (
                    <article key={excl.candidate_id} className={styles.candidateCard}>
                      <div className={styles.cardHeader}>
                        <div>
                          <h3 className={styles.supplierName}>Supplier {excl.supplier_id}</h3>
                          <span className={styles.productName}>Candidate {excl.candidate_id}</span>
                        </div>
                        <StatusBadge status="Not Included (Not Evaluated)" variant="neutral" />
                      </div>
                      <div className={styles.cardMetaRow}>
                        <span className={styles.metaChip}>Reason: {excl.reason_code}</span>
                      </div>
                      <p style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)", margin: 0 }}>
                        {excl.detail}
                      </p>
                    </article>
                  ))}
                </div>
              )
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
                              setPendingDispositionConfirm(false);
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
        </>
      )}

      {/* ======================================================================
          Candidate Criterion Breakdown & Reviewer Disposition Drawer (SCR-05/06)
          ====================================================================== */}
                {currentActiveCandidate && (
                  <div className={styles.drawerOverlay} onClick={() => setActiveCandidate(null)}>
                    <div
                      className={styles.drawer}
                      onClick={(e) => e.stopPropagation()}
                      role="dialog"
                      aria-modal="true"
                      aria-label={`Candidate details for ${currentActiveCandidate.supplier_name}`}
                    >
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
                                  className={`${styles.gateOutcomeBadge} ${
                                    pref.outcome === "MET"
                                      ? styles.gatePass
                                      : pref.outcome === "NOT_MET"
                                        ? styles.gateFail
                                        : styles.gateUnknown
                                  }`}
                                >
                                  {pref.outcome === "MET" ? "MET" : pref.outcome === "NOT_MET" ? "NOT MET" : "UNKNOWN"}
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
                                setPendingDispositionConfirm(false);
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
                                setPendingDispositionConfirm(false);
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
                                setPendingDispositionConfirm(false);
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
                                if (pendingDispositionConfirm) setPendingDispositionConfirm(false);
                              }}
                            />
                          </div>

                          {dispositionError && (
                            <div style={{ color: "var(--color-danger-text)", fontSize: "0.78rem" }}>
                              {dispositionError}
                            </div>
                          )}

                          {pendingDispositionConfirm ? (
                            <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
                              <AlertBanner
                                type="warning"
                                title="Confirm Reviewer Disposition"
                                message={`Save "${selectedDisposition}" for ${currentActiveCandidate.supplier_name} with reason: "${rationale.trim()}"?`}
                              />
                              <div style={{ display: "flex", gap: "0.5rem", justifyContent: "flex-end" }}>
                                <Button
                                  variant="outline"
                                  onClick={() => setPendingDispositionConfirm(false)}
                                  disabled={isSubmittingDisposition}
                                >
                                  Cancel
                                </Button>
                                <Button
                                  variant="primary"
                                  onClick={handleRecordDisposition}
                                  disabled={!canRecordDisposition || isSubmittingDisposition}
                                >
                                  {isSubmittingDisposition ? "Recording Disposition..." : "Confirm & Save Disposition"}
                                </Button>
                              </div>
                            </div>
                          ) : (
                            <Button
                              variant="primary"
                              onClick={handleRecordDisposition}
                              disabled={!canRecordDisposition || isSubmittingDisposition || !rationale.trim()}
                            >
                              {isSubmittingDisposition ? "Recording Disposition..." : "Save Reviewer Disposition"}
                            </Button>
                          )}

                          {/* Audit Trail Log of Previous Dispositions */}
                          {!isDemoPreview && isDispositionHistoryError ? (
                            <div style={{ marginTop: "0.5rem" }}>
                              <AlertBanner
                                type="error"
                                title="Failed to Load Disposition History"
                                message={
                                  dispositionHistoryQueryError instanceof ApiError
                                    ? dispositionHistoryQueryError.message
                                    : "Could not load disposition audit trail."
                                }
                              />
                            </div>
                          ) : (() => {
                            const historyEntries = isDemoPreview
                              ? currentActiveCandidate.history || []
                              : remoteDispositionHistory.map((d) => ({
                                  id: d.id,
                                  outcome: fromDispositionCode(d.outcome),
                                  rationale: d.reason,
                                  actor: d.actor_email || "Reviewer",
                                  timestamp: d.created_at || "",
                                }));
                            if (historyEntries.length === 0) return null;
                            return (
                              <div style={{ marginTop: "0.5rem" }}>
                                <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--color-text-muted)", textTransform: "uppercase" }}>
                                  Disposition Audit Trail
                                </span>
                                <div className={styles.historyTimeline} style={{ marginTop: "0.4rem" }}>
                                  {historyEntries.map((h) => (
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
                            );
                          })()}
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
