"use client";

import React, { useState, useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import styles from "./readiness.module.css";
import { apiFetch, fetchAllPages } from "@/lib/api/client";
import { useRecordNames } from "@/lib/api/recordNames";
import {
  SupplierAssessment,
  AssessmentStatus,
  AssessmentOutcome,
  CompletenessStatus,
  ReadinessQuestion,
  AssessmentAnswer,
  Supplier,
  Product,
  EvidenceMetadata,
  ApiError,
  EvidenceCondition,
} from "@/lib/api/types";
import { Button } from "@/components/forms/Button";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/forms/Input";
import { Select } from "@/components/forms/Select";
import { Textarea } from "@/components/forms/Textarea";
import { StatusBadge } from "@/components/feedback/StatusBadge";
import { EmptyState } from "@/components/feedback/EmptyState";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { PageNotice } from "@/components/feedback/PageNotice";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";

import {
  QUESTION_SET_VERSION,
  READINESS_QUESTIONS,
  EVIDENCE_CONDITIONS,
  calculateReadinessCompleteness,
  canSubmitAssessment,
  validateReviewDecision,
} from "@/lib/readiness/evaluation";

const API_STATUS_TO_UI: Record<string, AssessmentStatus> = {
  draft: "Draft",
  submitted: "Submitted",
  under_review: "Under Review",
  information_required: "Information Required",
  review_complete: "Review Complete",
  archived: "Archived",
};

const API_OUTCOME_TO_UI: Record<string, AssessmentOutcome> = {
  ready_for_matching: "Ready for Matching",
  information_required: "Information Required",
  not_currently_eligible: "Not Currently Eligible",
  pending_review: "Pending review",
};

function toApiReadinessOutcome(outcome: AssessmentOutcome): string {
  if (outcome === "Ready for Matching") return "ready_for_matching";
  if (outcome === "Information Required") return "information_required";
  if (outcome === "Not Currently Eligible") return "not_currently_eligible";
  return "pending_review";
}

function answersArrayToMap(answers: AssessmentAnswer[]): Record<string, Record<string, unknown>> {
  const out: Record<string, Record<string, unknown>> = {};
  for (const ans of answers) {
    if (!ans.question_id) continue;
    const entry: Record<string, unknown> = { response: ans.response || "" };
    if (ans.evidence_id) entry.evidence_id = ans.evidence_id;
    if (ans.evidence_reference) entry.evidence_reference = ans.evidence_reference;
    if (ans.evidence_condition) entry.evidence_condition = ans.evidence_condition;
    if (ans.notes) entry.notes = ans.notes;
    if (ans.is_limitation_declared !== undefined) {
      entry.is_limitation_declared = ans.is_limitation_declared;
    }
    out[ans.question_id] = entry;
  }
  return out;
}

function normalizeApiAssessment(rawInput: SupplierAssessment | Record<string, unknown>): SupplierAssessment {
  const raw = rawInput as Record<string, unknown>;
  const id = String(raw.id || raw.assessment_id || "");
  const supplierId = String(raw.supplier || raw.supplier_id || "");
  const rawProducts = raw.linked_products ?? raw.product_ids;
  const productIds = Array.isArray(rawProducts)
    ? rawProducts.map((p) => String(p)).filter(Boolean)
    : [];

  let answers: AssessmentAnswer[] = [];
  if (Array.isArray(raw.answers)) {
    answers = raw.answers as AssessmentAnswer[];
  } else if (raw.answers && typeof raw.answers === "object") {
    answers = Object.entries(raw.answers as Record<string, Record<string, unknown>>).map(
      ([question_id, val]) => ({
        question_id,
        response: typeof val?.response === "string" ? val.response : "",
        evidence_id: typeof val?.evidence_id === "string" ? val.evidence_id : undefined,
        evidence_reference: typeof val?.evidence_reference === "string" ? val.evidence_reference : undefined,
        evidence_condition: typeof val?.evidence_condition === "string" ? (val.evidence_condition as EvidenceCondition) : undefined,
        notes: typeof val?.notes === "string" ? val.notes : undefined,
        is_limitation_declared:
          typeof val?.is_limitation_declared === "boolean" ? val.is_limitation_declared : undefined,
      })
    );
  }

  const rawStatus = String(raw.workflow_state || raw.status || "Draft");
  const status = (API_STATUS_TO_UI[rawStatus.toLowerCase()] || rawStatus) as AssessmentStatus;
  const rawOutcome = String(raw.readiness_outcome || raw.outcome || "Pending review");
  const outcome = (API_OUTCOME_TO_UI[rawOutcome.toLowerCase()] || rawOutcome) as AssessmentOutcome;
  const comp = calculateReadinessCompleteness(answers);

  return {
    ...(raw as unknown as SupplierAssessment),
    assessment_id: id,
    supplier_id: supplierId,
    supplier_name: String(raw.supplier_name || `Supplier ${supplierId.slice(0, 8)}`),
    product_ids: productIds,
    questionnaire_version: String(raw.questionnaire_version || QUESTION_SET_VERSION),
    status,
    outcome,
    information_request_notes:
      typeof raw.information_request_notes === "string"
        ? raw.information_request_notes
        : undefined,
    evidence_warnings: Array.isArray(raw.evidence_warnings)
      ? (raw.evidence_warnings as SupplierAssessment["evidence_warnings"])
      : undefined,
    completeness: (raw.completeness as CompletenessStatus) || comp.completeness,
    missing_items: Array.isArray(raw.missing_items) ? (raw.missing_items as string[]) : comp.missingItems,
    answers,
  };
}

export default function ReadinessPage() {
  const queryClient = useQueryClient();

  // Search & Filters (Baseline v2.2 Section 10.1)
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<"All" | AssessmentStatus>("All");
  const [outcomeFilter, setOutcomeFilter] = useState<"All" | AssessmentOutcome>("All");
  const [completenessFilter, setCompletenessFilter] = useState<"All" | CompletenessStatus>("All");

  // Active Assessment Drawer State (SCR-03)
  const [activeAssessmentId, setActiveAssessmentId] = useState<string | null>(null);
  const [drawerTab, setDrawerTab] = useState<"questionnaire" | "decision" | "history">("questionnaire");
  const [showMissingDetails, setShowMissingDetails] = useState(false);

  // New Assessment Modal
  const [isNewModalOpen, setIsNewModalOpen] = useState(false);
  const [newSupplierId, setNewSupplierId] = useState("");
  const [newProductId, setNewProductId] = useState("");

  // Local draft answers state (prevents dropped keystrokes & PATCH-per-keystroke)
  const [draftAnswers, setDraftAnswers] = useState<AssessmentAnswer[] | null>(null);
  const [isDirtyAnswers, setIsDirtyAnswers] = useState(false);
  const [isSavingDraft, setIsSavingDraft] = useState(false);

  // Reviewer Decision Form State (M4-AC2 / M4-AC3)
  const [decisionOutcome, setDecisionOutcome] = useState<AssessmentOutcome>("Ready for Matching");
  const [decisionReason, setDecisionReason] = useState("");
  const [decisionActionType, setDecisionActionType] = useState<"record_outcome" | "request_info">("record_outcome");

  // Notifications
  const [notification, setNotification] = useState<{
    type: "success" | "warning" | "error";
    title?: string;
    message: string;
  } | null>(null);

  // ==========================================================================
  // Backend Queries
  // ==========================================================================
  const { data: remoteSuppliers = [] } = useQuery<Supplier[]>({
    queryKey: ["suppliers"],
    queryFn: async () => {
      try {
        return (await fetchAllPages<Supplier>("/api/v1/suppliers/")).map((s) => ({
          ...s,
          supplier_id: s.id || s.supplier_id || "",
        }));
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return [];
        throw err;
      }
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const { data: supplierProductsForCreate = [] } = useQuery<Product[]>({
    queryKey: ["readinessSupplierProducts", newSupplierId],
    enabled: isNewModalOpen && Boolean(newSupplierId),
    queryFn: async () => {
      try {
        return (
          await fetchAllPages<Product>(`/api/v1/products/?supplier_id=${encodeURIComponent(newSupplierId)}`)
        ).map((p) => ({
          ...p,
          product_id: p.id || p.product_id || "",
        }));
      } catch {
        return [];
      }
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const { data: remoteAssessments, isLoading, isError: isAssessmentsError } = useQuery<SupplierAssessment[]>({
    queryKey: ["assessments"],
    queryFn: async () => {
      try {
        return (await fetchAllPages<Record<string, unknown>>("/api/v1/assessments/")).map(normalizeApiAssessment);
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return [];
        throw err;
      }
    },
    retry: false,
  });

  // An assessment carries only product IDs, so the names come from the catalogue.
  const recordNames = useRecordNames();

  const assessments: SupplierAssessment[] = useMemo(
    () =>
      (remoteAssessments ?? []).map((a) => ({
        ...a,
        product_name:
          a.product_name || (a.product_ids || []).map((id) => recordNames[id] || id).join(", ") || undefined,
      })),
    [remoteAssessments, recordNames]
  );

  const activeAssessment = useMemo(() => {
    return assessments.find((a) => a.assessment_id === activeAssessmentId) || null;
  }, [assessments, activeAssessmentId]);

  const currentAnswers: AssessmentAnswer[] = useMemo(
    () => draftAnswers ?? activeAssessment?.answers ?? [],
    [draftAnswers, activeAssessment]
  );

  // Grouped questions by Category per Baseline v2.2 Section 6
  const questionsByCategory = useMemo(() => {
    const groups: Record<string, ReadinessQuestion[]> = {};
    READINESS_QUESTIONS.forEach((q) => {
      if (!groups[q.category]) groups[q.category] = [];
      groups[q.category].push(q);
    });
    return groups;
  }, []);

  // Filtered List
  const filteredAssessments = useMemo(() => {
    return assessments.filter((a) => {
      const matchSearch =
        a.supplier_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        a.assessment_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
        (a.product_name && a.product_name.toLowerCase().includes(searchTerm.toLowerCase()));

      const matchStatus = statusFilter === "All" || a.status === statusFilter;
      const matchOutcome = outcomeFilter === "All" || a.outcome === outcomeFilter;
      const matchCompleteness = completenessFilter === "All" || a.completeness === completenessFilter;

      return matchSearch && matchStatus && matchOutcome && matchCompleteness;
    });
  }, [assessments, searchTerm, statusFilter, outcomeFilter, completenessFilter]);

  // Summary Metrics (Strictly NO numeric score)
  const stats = useMemo(() => {
    const total = assessments.length;
    const submittedOrUnderReview = assessments.filter(
      (a) => a.status === "Submitted" || a.status === "Under Review"
    ).length;
    const readyForMatching = assessments.filter((a) => a.outcome === "Ready for Matching").length;
    const infoRequired = assessments.filter(
      (a) => a.outcome === "Information Required" || a.status === "Information Required"
    ).length;
    const notEligible = assessments.filter((a) => a.outcome === "Not Currently Eligible").length;
    return { total, submittedOrUnderReview, readyForMatching, infoRequired, notEligible };
  }, [assessments]);

  // Status counts for segmented tabs
  const statusCounts = useMemo(() => {
    return {
      All: assessments.length,
      Draft: assessments.filter((a) => a.status === "Draft").length,
      Submitted: assessments.filter((a) => a.status === "Submitted").length,
      "Under Review": assessments.filter((a) => a.status === "Under Review").length,
      "Information Required": assessments.filter(
        (a) => a.status === "Information Required" || a.status === "More information required"
      ).length,
      "Review Complete": assessments.filter(
        (a) => a.status === "Review Complete" || a.status === "Reviewed"
      ).length,
    };
  }, [assessments]);

  const isAnyFilterActive = Boolean(
    searchTerm.trim() ||
    statusFilter !== "All" ||
    outcomeFilter !== "All" ||
    completenessFilter !== "All"
  );

  const handleResetFilters = () => {
    setSearchTerm("");
    setStatusFilter("All");
    setOutcomeFilter("All");
    setCompletenessFilter("All");
  };

  // ==========================================================================
  // Backend Mutations
  // ==========================================================================
  const createAssessmentMutation = useMutation({
    mutationFn: (payload: {
      supplier: string;
      linked_products: string[];
      answers: Record<string, Record<string, unknown>>;
    }) =>
      apiFetch<Record<string, unknown>>("/api/v1/assessments/", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (rawCreated) => {
      const created = normalizeApiAssessment(rawCreated);
      queryClient.invalidateQueries({ queryKey: ["assessments"] });
      setActiveAssessmentId(created.assessment_id || null);
      setIsNewModalOpen(false);
      setNotification({
        type: "success",
        title: "Assessment Created",
        message: `Assessment ${created.assessment_id} created in backend.`,
      });
    },
    onError: (err) => {
      const fieldMsg =
        err instanceof ApiError && err.fieldErrors
          ? Object.entries(err.fieldErrors)
            .map(([k, v]) => `${k}: ${v.join(" ")}`)
            .join("; ")
          : "";
      setNotification({
        type: "error",
        title: "Assessment Creation Failed",
        message: fieldMsg || (err instanceof ApiError ? err.message : "Could not create assessment."),
      });
    },
  });

  const updateAssessmentMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Record<string, unknown> }) =>
      apiFetch<Record<string, unknown>>(`/api/v1/assessments/${encodeURIComponent(id)}/`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["assessments"] });
    },
    onError: (err) => {
      setNotification({
        type: "error",
        title: "Failed to Save Assessment",
        message: err instanceof ApiError ? err.message : "Could not save changes to backend.",
      });
    },
  });

  const assessmentActionMutation = useMutation({
    mutationFn: ({
      id,
      action,
      body,
    }: {
      id: string;
      action: "submit" | "start-review" | "request-information" | "complete-review";
      body?: Record<string, unknown>;
    }) =>
      apiFetch<Record<string, unknown>>(`/api/v1/assessments/${encodeURIComponent(id)}/${action}/`, {
        method: "POST",
        body: body ? JSON.stringify(body) : undefined,
      }),
    onSuccess: (_res, vars) => {
      queryClient.invalidateQueries({ queryKey: ["assessments"] });
      if (vars.action === "start-review") setDrawerTab("decision");
      const titles: Record<typeof vars.action, string> = {
        submit: "Assessment Submitted",
        "start-review": "Assignment Accepted",
        "request-information": "Returned for Information",
        "complete-review": "Review Complete",
      };
      setNotification({
        type: vars.action === "request-information" ? "warning" : "success",
        title: titles[vars.action],
        message: `Assessment ${vars.id} updated via /${vars.action}/.`,
      });
    },
    onError: (err) => {
      const fieldMessages =
        err instanceof ApiError && err.fieldErrors
          ? Object.values(err.fieldErrors)
              .flat()
              .filter(Boolean)
              .join(" ")
          : "";
      const baseMessage =
        err instanceof ApiError ? err.message : "Server rejected this workflow transition.";
      setNotification({
        type: "error",
        title: "Assessment Action Failed",
        message: fieldMessages ? `${baseMessage} ${fieldMessages}` : baseMessage,
      });
    },
  });

  const activeSupplierIdForEvidence = activeAssessment?.supplier_id || "";
  const activeProductIdsForEvidence: string[] = useMemo(
    () => (activeAssessment?.product_ids || []).filter(Boolean),
    [activeAssessment]
  );

  const { data: selectableEvidence = [] } = useQuery<EvidenceMetadata[]>({
    queryKey: ["readinessEvidenceOptions", activeSupplierIdForEvidence, activeProductIdsForEvidence],
    enabled: Boolean(activeSupplierIdForEvidence),
    queryFn: async () => {
      const fetchList = async (url: string): Promise<EvidenceMetadata[]> => {
        try {
          return (await fetchAllPages<EvidenceMetadata>(url)).map((e) => ({
            ...e,
            evidence_id: e.id || e.evidence_id || "",
          }));
        } catch {
          return [];
        }
      };

      const [supplierEvd, ...productEvdLists] = await Promise.all([
        fetchList(
          `/api/v1/evidence/?subject_type=supplier&subject_id=${encodeURIComponent(activeSupplierIdForEvidence)}`
        ),
        ...activeProductIdsForEvidence.map((pid) =>
          fetchList(`/api/v1/evidence/?subject_type=product&subject_id=${encodeURIComponent(pid)}`)
        ),
      ]);

      const merged = new Map<string, EvidenceMetadata>();
      for (const item of [...supplierEvd, ...productEvdLists.flat()]) {
        const key = item.id || item.evidence_id;
        if (key && !merged.has(key)) merged.set(key, item);
      }
      return Array.from(merged.values());
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const handleSelectEvidenceRecord = async (questionId: string, evidenceId: string) => {
    if (!activeAssessment) return;
    if (!evidenceId) {
      handleUpdateAnswer(questionId, "evidence_id", undefined);
      return;
    }
    const chosen = selectableEvidence.find((e) => (e.id || e.evidence_id) === evidenceId);
    const label = chosen ? chosen.document_name || chosen.evidence_reference : evidenceId;

    try {
      await apiFetch("/api/v1/assessment-evidence/", {
        method: "POST",
        body: JSON.stringify({
          assessment: activeAssessment.assessment_id,
          criterion_id: questionId,
          evidence_item: evidenceId,
          document_name: label,
        }),
      });
    } catch (err) {
      const errText =
        err instanceof ApiError
          ? [
            err.message,
            ...(err.fieldErrors ? Object.values(err.fieldErrors).flat() : []),
          ].join(" ")
          : String(err);
      const isAlreadyLinked =
        err instanceof ApiError && err.status === 400 && /already|unique/i.test(errText);
      if (!isAlreadyLinked) {
        setNotification({
          type: "error",
          title: "Evidence Link Failed",
          message:
            err instanceof ApiError
              ? err.fieldErrors?.evidence_item?.join(" ") || err.message
              : "Could not link evidence record to this assessment.",
        });
        return;
      }
    }

    const existingAnswers = [...currentAnswers];
    const idx = existingAnswers.findIndex((ans) => ans.question_id === questionId);
    if (idx >= 0) {
      existingAnswers[idx] = {
        ...existingAnswers[idx],
        evidence_id: evidenceId,
        evidence_reference: label,
      };
    } else {
      existingAnswers.push({
        question_id: questionId,
        response: "",
        evidence_id: evidenceId,
        evidence_reference: label,
      });
    }

    if (draftAnswers !== null) {
      setDraftAnswers(existingAnswers);
    }
    updateAssessmentMutation.mutate({
      id: activeAssessment.assessment_id,
      payload: { answers: answersArrayToMap(existingAnswers) },
    });
  };

  // ==========================================================================
  // Answer Update Handler (Local Draft State — Save on button / before submit)
  // ==========================================================================
  const handleUpdateAnswer = (
    questionId: string,
    fieldOrPatch:
      | "response"
      | "notes"
      | "evidence_id"
      | "evidence_reference"
      | "evidence_condition"
      | "is_limitation_declared"
      | Partial<AssessmentAnswer>,
    value?: unknown
  ) => {
    if (!activeAssessment) return;

    const patch: Partial<AssessmentAnswer> =
      typeof fieldOrPatch === "string"
        ? { [fieldOrPatch]: value }
        : fieldOrPatch;

    const baseAnswers = [...currentAnswers];
    const idx = baseAnswers.findIndex((ans) => ans.question_id === questionId);

    if (idx >= 0) {
      baseAnswers[idx] = { ...baseAnswers[idx], ...patch };
    } else {
      baseAnswers.push({
        question_id: questionId,
        response: "",
        ...patch,
      });
    }

    setDraftAnswers(baseAnswers);
    setIsDirtyAnswers(true);
  };

  const handleSaveDraftAnswers = async (): Promise<boolean> => {
    if (!activeAssessment) return false;
    setIsSavingDraft(true);
    try {
      await updateAssessmentMutation.mutateAsync({
        id: activeAssessment.assessment_id,
        payload: { answers: answersArrayToMap(currentAnswers) },
      });
      setDraftAnswers(null);
      setIsDirtyAnswers(false);
      setNotification({
        type: "success",
        title: "Draft Saved",
        message: "Assessment answers saved to backend.",
      });
      return true;
    } catch {
      return false;
    } finally {
      setIsSavingDraft(false);
    }
  };

  // ==========================================================================
  // Section 6.1 Submission Gate Execution
  // ==========================================================================
  const handleSubmitAssessment = async () => {
    if (!activeAssessment) return;

    const submissionCheck = canSubmitAssessment(currentAnswers);
    if (!submissionCheck.canSubmit) {
      setNotification({
        type: "error",
        title: "Submission Blocked (Section 6.1 Gate)",
        message:
          submissionCheck.message ||
          "Assessment cannot be submitted while mandatory questions remain unanswered or unverified.",
      });
      return;
    }

    if (isDirtyAnswers) {
      const saved = await handleSaveDraftAnswers();
      if (!saved) return;
    }

    assessmentActionMutation.mutate({
      id: activeAssessment.assessment_id,
      action: "submit",
      body: { answers: answersArrayToMap(currentAnswers) },
    });
  };

  // ==========================================================================
  // Reviewer Workflow: Accept Assignment (Section 8.1)
  // ==========================================================================
  const handleAcceptAssignment = () => {
    if (!activeAssessment) return;
    assessmentActionMutation.mutate({
      id: activeAssessment.assessment_id,
      action: "start-review",
    });
  };

  // ==========================================================================
  // Reviewer Workflow: Record Decision or Request Information (Section 4 & 8.1)
  // ==========================================================================
  const handleRecordReview = () => {
    if (!activeAssessment) return;

    const validation = validateReviewDecision(decisionActionType, decisionReason, decisionOutcome);
    if (!validation.isValid) {
      setNotification({
        type: "error",
        title: "Audit Rationale Required (M4-AC3)",
        message: validation.error || "Reviewer must record an explicit reason for the decision.",
      });
      return;
    }

    if (decisionActionType === "request_info") {
      assessmentActionMutation.mutate({
        id: activeAssessment.assessment_id,
        action: "request-information",
        body: {
          request_notes: decisionReason,
        },
      });
    } else {
      const apiOutcome = toApiReadinessOutcome(decisionOutcome);
      assessmentActionMutation.mutate({
        id: activeAssessment.assessment_id,
        action: "complete-review",
        body: {
          readiness_outcome: apiOutcome,
          reviewer_notes: decisionReason,
        },
      });
    }
  };

  // ==========================================================================
  // Initiate New Assessment (SCR-02 -> SCR-03)
  // ==========================================================================
  const handleCreateAssessment = () => {
    const selectedSupplier = remoteSuppliers.find((s) => s.supplier_id === newSupplierId);
    const supplierId = selectedSupplier?.supplier_id || newSupplierId;
    if (!supplierId) {
      setNotification({
        type: "error",
        title: "Supplier Required",
        message: "Please select a supplier before creating a readiness assessment.",
      });
      return;
    }
    if (!newProductId) {
      setNotification({
        type: "error",
        title: "Product Required",
        message: "Please select at least one product to link to this assessment (CR-06).",
      });
      return;
    }
    const selectedProduct = supplierProductsForCreate.find(
      (p) => (p.id || p.product_id) === newProductId
    );
    const supplierName = selectedSupplier?.legal_name || "Registered Supplier Enterprise";

    const initialAnswers: AssessmentAnswer[] = READINESS_QUESTIONS.map((q) => ({
      question_id: q.id,
      response:
        q.id === "CR-01"
          ? supplierName
          : q.id === "CR-06"
            ? selectedProduct?.product_name || newProductId
            : "",
      notes: "",
      evidence_condition: undefined,
    }));

    setDraftAnswers(null);
    setIsDirtyAnswers(false);
    setDrawerTab("questionnaire");
    createAssessmentMutation.mutate({
      supplier: supplierId,
      linked_products: [newProductId],
      answers: answersArrayToMap(initialAnswers),
    });
  };

  const handleOpenNewModal = () => {
    if (!newSupplierId && remoteSuppliers.length > 0) {
      setNewSupplierId(remoteSuppliers[0].supplier_id);
    }
    setNewProductId("");
    setIsNewModalOpen(true);
  };

  // Check submission gate status for active assessment
  const activeSubmissionCheck = useMemo(() => {
    if (!activeAssessment) return { canSubmit: false, missingCount: 0, blockingItems: [] };
    return canSubmitAssessment(currentAnswers);
  }, [activeAssessment, currentAnswers]);

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.titleArea}>
          <h1>China-Readiness Assessments</h1>
          <p className={styles.subtitle}>
            Standardized evaluation and compliance verification of suppliers for cross-border trade qualification.
          </p>
        </div>
        <div>
          <Button variant="primary" onClick={handleOpenNewModal}>
            + Initiate New Assessment
          </Button>
        </div>
      </div>

      {/* Notification Banner */}
      <PageNotice notice={notification} aboveDialog={Boolean(activeAssessmentId) || isNewModalOpen} onDismiss={() => setNotification(null)} />

      {/* Stats Summary (Section 1: Categorical outcomes only, NO numeric score) */}
      <div className={styles.statsRow}>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Total Assessments</span>
          <span className={styles.statValue}>{stats.total}</span>
          <span className={styles.statHint}>Registered supplier evaluations</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Submitted / In Review</span>
          <span className={styles.statValue}>{stats.submittedOrUnderReview}</span>
          <span className={styles.statHint}>Awaiting Reviewer disposition</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Ready for Matching</span>
          <span className={styles.statValue} style={{ color: "var(--color-primary)" }}>
            {stats.readyForMatching}
          </span>
          <span className={styles.statHint}>Qualified for trade matching</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Information Required</span>
          <span className={styles.statValue} style={{ color: "#b45309" }}>
            {stats.infoRequired}
          </span>
          <span className={styles.statHint}>Missing / expired evidence</span>
        </div>
      </div>

      {/* Controls & Filter Section (Section 8.1 Workflow States) */}
      <div className={styles.controlsSection}>
        <div className={styles.statusTabsContainer}>
          <div className={styles.statusTabs} role="tablist">
            {(
              [
                { label: "All", value: "All" },
                { label: "Draft", value: "Draft" },
                { label: "Submitted", value: "Submitted" },
                { label: "Under Review", value: "Under Review" },
                { label: "Info Required", value: "Information Required" },
                { label: "Review Complete", value: "Review Complete" },
              ] as const
            ).map((tab) => {
              const isActive = statusFilter === tab.value;
              const count = statusCounts[tab.value as keyof typeof statusCounts] ?? 0;
              return (
                <button
                  key={tab.value}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  className={`${styles.statusTab} ${isActive ? styles.statusTabActive : ""}`}
                  onClick={() => setStatusFilter(tab.value as "All" | AssessmentStatus)}
                >
                  <span>{tab.label}</span>
                  <span className={styles.tabBadge}>{count}</span>
                </button>
              );
            })}
          </div>

          {isAnyFilterActive && (
            <button
              type="button"
              className={styles.resetFiltersBtn}
              onClick={handleResetFilters}
            >
              ✕ Clear Filters
            </button>
          )}
        </div>

        {/* Toolbar: Search & Outcome Filter Controls */}
        <div className={styles.toolbarCard}>
          <div className={styles.searchContainer}>
            <svg
              className={styles.searchIcon}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
              />
            </svg>
            <input
              type="text"
              className={styles.searchInput}
              placeholder="Search by supplier name, product, or assessment ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
            {searchTerm && (
              <button
                type="button"
                className={styles.searchClearBtn}
                onClick={() => setSearchTerm("")}
                aria-label="Clear search"
              >
                &times;
              </button>
            )}
          </div>

          <div className={styles.filterControlsRow}>
            <div className={styles.filterSelectWrapper}>
              <span className={styles.filterLabel}>Outcome:</span>
              <select
                className={styles.filterSelect}
                value={outcomeFilter}
                onChange={(e) => setOutcomeFilter(e.target.value as "All" | AssessmentOutcome)}
              >
                <option value="All">All Outcomes</option>
                <option value="Ready for Matching">Ready for Matching</option>
                <option value="Information Required">Information Required</option>
                <option value="Not Currently Eligible">Not Currently Eligible</option>
                <option value="Pending review">Pending Review</option>
              </select>
            </div>

            <div className={styles.filterSelectWrapper}>
              <span className={styles.filterLabel}>Completeness:</span>
              <select
                className={styles.filterSelect}
                value={completenessFilter}
                onChange={(e) => setCompletenessFilter(e.target.value as "All" | CompletenessStatus)}
              >
                <option value="All">All Completeness</option>
                <option value="Complete">Complete</option>
                <option value="Incomplete">Incomplete</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* SCR-02 / SCR-03 Assessment Table */}
      <div className={styles.tableCard}>
        {isLoading ? (
          <div style={{ padding: "3rem", textAlign: "center" }}>
            <LoadingSpinner label="Loading assessments..." />
          </div>
        ) : isAssessmentsError ? (
          <div style={{ padding: "1.5rem" }}>
            <AlertBanner
              type="error"
              title="Assessments Could Not Be Loaded"
              message="The server did not answer. Reload the page to try again."
            />
          </div>
        ) : filteredAssessments.length === 0 ? (
          <EmptyState
            title={isAnyFilterActive ? "No Matching Assessments" : "No Assessments Recorded"}
            guidance={
              isAnyFilterActive
                ? "No assessments match the selected search or filter criteria."
                : "No assessments have been recorded yet. Click '+ Initiate New Assessment' to evaluate a supplier."
            }
            action={
              isAnyFilterActive ? (
                <Button variant="secondary" onClick={handleResetFilters}>
                  Reset Filters
                </Button>
              ) : (
                <Button variant="primary" onClick={handleOpenNewModal}>
                  + Initiate New Assessment
                </Button>
              )
            }
          />
        ) : (
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Assessment ID</th>
                <th>Supplier Legal Name</th>
                <th>Assessed Product</th>
                <th>Workflow State</th>
                <th>Readiness Outcome</th>
                <th>Last Updated</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredAssessments.map((a, idx) => {
                const isReady = a.outcome === "Ready for Matching";
                const isInfoReq = a.outcome === "Information Required";
                const isNotEligible = a.outcome === "Not Currently Eligible";

                return (
                  <tr key={a.assessment_id || `assessment-${idx}`}>
                    <td>
                      <span style={{ fontFamily: "monospace", fontWeight: 600 }}>{a.assessment_id}</span>
                    </td>
                    <td>
                      <strong>{a.supplier_name}</strong>
                    </td>
                    <td>
                      <span style={{ fontSize: "0.8125rem", color: "var(--color-text-main)" }}>
                        {a.product_name || "No product linked"}
                      </span>
                    </td>
                    <td>
                      <StatusBadge status={a.status} />
                    </td>
                    <td>
                      <span
                        className={`${styles.pillBadge} ${isReady
                          ? styles.pillReady
                          : isInfoReq
                            ? styles.pillBlocked
                            : isNotEligible
                              ? styles.pillBlocked
                              : styles.pillNeutral
                          }`}
                      >
                        {a.outcome}
                      </span>
                    </td>
                    <td style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                      {a.updated_at ? new Date(a.updated_at).toLocaleDateString() : "—"}
                    </td>
                    <td>
                      <Button
                        variant="secondary"
                        onClick={() => {
                          setActiveAssessmentId(a.assessment_id);
                          setDraftAnswers(null);
                          setIsDirtyAnswers(false);
                          setDrawerTab("questionnaire");
                        }}
                      >
                        Open Assessment
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* ==================================================================== */}
      {/* SCR-03 Readiness Assessment Drawer (Section 6 & 10)                  */}
      {/* ==================================================================== */}
      {activeAssessment && (
        <div
          className={styles.drawerOverlay}
          onClick={() => {
            setActiveAssessmentId(null);
            setDraftAnswers(null);
            setIsDirtyAnswers(false);
          }}
        >
          <div className={styles.drawer} onClick={(e) => e.stopPropagation()}>
            {/* Drawer Header & SCR-03 Context Bar */}
            <div className={styles.drawerHeader}>
              <div>
                <div className={styles.drawerTitle}>
                  {activeAssessment.assessment_id} — {activeAssessment.supplier_name}
                </div>
                <div className={styles.drawerMeta}>
                  <span>Version: <strong>{activeAssessment.questionnaire_version}</strong></span>
                  <span>•</span>
                  <span>State: <strong>{activeAssessment.status}</strong></span>
                  <span>•</span>
                  <span>Outcome: <strong>{activeAssessment.outcome}</strong></span>
                </div>
              </div>
              <button
                className={styles.closeButton}
                onClick={() => {
                  setActiveAssessmentId(null);
                  setDraftAnswers(null);
                  setIsDirtyAnswers(false);
                }}
                aria-label="Close drawer"
              >
                &times;
              </button>
            </div>

            {/* SCR-03 Context Info Bar */}
            <div style={{ padding: "0.75rem 1.5rem", borderBottom: "1px solid var(--color-border)" }}>
              <div className={styles.contextBar}>
                <div className={styles.contextItem}>
                  <span className={styles.contextLabel}>Supplier</span>
                  <span className={styles.contextValue}>{activeAssessment.supplier_name}</span>
                </div>
                <div className={styles.contextItem}>
                  <span className={styles.contextLabel}>Product Record</span>
                  <span className={styles.contextValue}>{activeAssessment.product_name || "No product linked"}</span>
                </div>
                <div className={styles.contextItem}>
                  <span className={styles.contextLabel}>Compliance Standard</span>
                  <span className={styles.contextValue}>China Cross-Border Trade</span>
                </div>
                <div className={styles.contextItem}>
                  <span className={styles.contextLabel}>Human Disposition</span>
                  <span className={styles.contextValue}>{activeAssessment.outcome}</span>
                </div>
              </div>
            </div>

            {/* Drawer Tabs */}
            <div className={styles.drawerTabs}>
              <button
                className={`${styles.tabButton} ${drawerTab === "questionnaire" ? styles.tabButtonActive : ""}`}
                onClick={() => setDrawerTab("questionnaire")}
              >
                1. Questionnaire & Evidence (18 Items)
              </button>
              <button
                className={`${styles.tabButton} ${drawerTab === "decision" ? styles.tabButtonActive : ""}`}
                onClick={() => setDrawerTab("decision")}
              >
                2. Reviewer Decision Desk
              </button>
              <button
                className={`${styles.tabButton} ${drawerTab === "history" ? styles.tabButtonActive : ""}`}
                onClick={() => setDrawerTab("history")}
              >
                3. Audit History ({activeAssessment.history?.length || 0})
              </button>
            </div>

            {/* Drawer Body */}
            <div className={styles.drawerBody}>
              {/* Tab 1: Questionnaire */}
              {drawerTab === "questionnaire" && (
                <>
                  {/* Section 6.1 Submission Gate Progress Banner */}
                  {!activeSubmissionCheck.canSubmit ? (
                    <div className={`${styles.bannerBox} ${styles.bannerWarning}`}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
                        <div className={styles.bannerTitle}>
                          ⚠️ Submission Gate: {activeSubmissionCheck.missingCount} Criteria Unresolved
                        </div>
                        <span style={{ fontSize: "0.75rem", fontWeight: 700, backgroundColor: "#fef3c7", color: "#92400e", padding: "0.2rem 0.5rem", borderRadius: "var(--radius-sm)" }}>
                          Submission Blocked
                        </span>
                      </div>
                      <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                        All mandatory evaluation criteria must be answered, at least one product record linked, and confirmation declaration provided.
                      </p>
                      {activeSubmissionCheck.blockingItems.length > 0 && (
                        <div>
                          <button
                            type="button"
                            onClick={() => setShowMissingDetails(!showMissingDetails)}
                            style={{
                              background: "none",
                              border: "none",
                              fontSize: "0.75rem",
                              fontWeight: 600,
                              color: "var(--color-primary)",
                              cursor: "pointer",
                              textDecoration: "underline",
                              padding: 0,
                              marginTop: "0.25rem",
                            }}
                          >
                            {showMissingDetails ? "Hide Blocking Items ▲" : `View Blocking Items (${activeSubmissionCheck.blockingItems.length}) ▼`}
                          </button>
                          {showMissingDetails && (
                            <ul className={styles.missingList} style={{ marginTop: "0.5rem" }}>
                              {activeSubmissionCheck.blockingItems.map((item, idx) => (
                                <li key={idx}>{item}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className={`${styles.bannerBox} ${styles.bannerSuccess}`}>
                      <div className={styles.bannerTitle}>
                        ✓ Evaluation Criteria Complete
                      </div>
                      <p style={{ margin: 0, fontSize: "0.8125rem" }}>
                        All questions required for submission are answered.
                      </p>
                    </div>
                  )}

                  {/* Non-blocking evidence warnings (APR-47 / NEW-49) */}
                  {Array.isArray(activeAssessment.evidence_warnings) &&
                    activeAssessment.evidence_warnings.length > 0 && (
                      <div className={`${styles.bannerBox} ${styles.bannerWarning}`} role="status">
                        <div className={styles.bannerTitle}>
                          Evidence Warnings
                        </div>
                        <ul style={{ margin: 0, paddingLeft: "1.1rem", fontSize: "0.8125rem" }}>
                          {activeAssessment.evidence_warnings.map((w, idx) => {
                            const text =
                              typeof w === "string"
                                ? w
                                : [w.criterion_id, w.document_name, w.message || w.reason || w.code]
                                    .filter(Boolean)
                                    .join(" — ");
                            return <li key={idx}>{text || "Linked evidence requires attention."}</li>;
                          })}
                        </ul>
                      </div>
                    )}

                  {/* Clarification Note if More Info Required */}
                  {activeAssessment.status === "Information Required" &&
                    (activeAssessment.information_request_notes || activeAssessment.outcome_reason) && (
                    <div className={`${styles.bannerBox} ${styles.bannerWarning}`}>
                      <div className={styles.bannerTitle}>
                        Clarification Requested by Reviewer:
                      </div>
                      <p style={{ margin: 0, fontSize: "0.8125rem" }}>
                        {activeAssessment.information_request_notes || activeAssessment.outcome_reason}
                      </p>
                    </div>
                  )}

                  {/* 18 Baseline Questions Grouped by Category */}
                  {Object.entries(questionsByCategory).map(([category, questions]) => {
                    const answeredCount = questions.filter((q) => {
                      const ans = activeAssessment.answers.find((a) => a.question_id === q.id);
                      return ans && ans.response && ans.response.trim() !== "";
                    }).length;
                    const isCategoryComplete = answeredCount === questions.length;

                    return (
                      <div key={category} className={styles.categorySection}>
                        <div className={styles.categoryHeader}>
                          <span className={styles.categoryTitle}>{category}</span>
                          <span
                            className={styles.categoryProgress}
                            style={{
                              fontWeight: 600,
                              color: isCategoryComplete ? "var(--color-success-text)" : "var(--color-text-muted)",
                            }}
                          >
                            {isCategoryComplete ? "✓ All Answered" : `${answeredCount} of ${questions.length} Answered`}
                          </span>
                        </div>

                        <div className={styles.questionsList}>
                          {questions.map((q) => {
                            const answer = currentAnswers.find((ans) => ans.question_id === q.id) || {
                              question_id: q.id,
                              response: "",
                              notes: "",
                              evidence_reference: "",
                              evidence_condition: undefined,
                            };

                            return (
                              <div key={q.id} className={styles.questionItem}>
                                <div className={styles.questionTop}>
                                  <div style={{ display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                                      <span style={{ fontFamily: "monospace", fontWeight: 700, color: "var(--color-primary)" }}>
                                        {q.id}
                                      </span>
                                      <span className={styles.questionText}>{q.question_text}</span>
                                      {q.is_mandatory ? (
                                        <span className={styles.mandatoryBadge}>Mandatory</span>
                                      ) : (
                                        <span className={styles.optionalBadge}>Conditional</span>
                                      )}
                                    </div>
                                    <span className={styles.questionGuidance}>{q.guidance}</span>
                                  </div>
                                </div>

                                {/* Custom Input Controls based on Question Type */}
                                {q.id === "CR-08" || q.id === "CR-14" ? (
                                  <div className={styles.responseOptions}>
                                    {(q.id === "CR-08" ? ["Yes", "Partial", "No"] : ["No", "Yes", "Unknown"]).map((opt) => {
                                      const isSelected = answer.response === opt;
                                      return (
                                        <button
                                          key={opt}
                                          type="button"
                                          className={`${styles.responseButton} ${isSelected ? styles.responseSelectedYes : ""}`}
                                          onClick={() => handleUpdateAnswer(q.id, "response", opt)}
                                        >
                                          {opt}
                                        </button>
                                      );
                                    })}
                                  </div>
                                ) : q.id === "CR-18" ? (
                                  <div className={styles.declarationBox}>
                                    <label className={styles.declarationLabel}>
                                      <input
                                        type="checkbox"
                                        className={styles.declarationCheckbox}
                                        checked={Boolean(answer.is_limitation_declared || answer.response === "Confirmed")}
                                        onChange={(e) => {
                                          handleUpdateAnswer(q.id, {
                                            is_limitation_declared: e.target.checked,
                                            response: e.target.checked ? "Confirmed" : "Unconfirmed",
                                          });
                                        }}
                                      />
                                      <span>I confirm that all known limitations, discrepancies, and export constraints have been declared.</span>
                                    </label>
                                    <Input
                                      placeholder="Notes on declared limitations (required if any limitation exists)..."
                                      value={answer.notes || ""}
                                      onChange={(e) => handleUpdateAnswer(q.id, "notes", e.target.value)}
                                    />
                                  </div>
                                ) : (
                                  <Input
                                    placeholder={`Enter response for ${q.id}...`}
                                    value={answer.response || ""}
                                    onChange={(e) => handleUpdateAnswer(q.id, "response", e.target.value)}
                                  />
                                )}

                                {/* Evidence Condition & Reference Inputs (Section 7) */}
                                {q.id !== "CR-18" && (
                                  <div className={styles.questionDetails}>
                                    <select
                                      className={styles.evidenceConditionSelect}
                                      value={answer.evidence_condition || ""}
                                      onChange={(e) =>
                                        handleUpdateAnswer(
                                          q.id,
                                          "evidence_condition",
                                          e.target.value ? (e.target.value as EvidenceCondition) : undefined
                                        )
                                      }
                                    >
                                      <option value="">Select Evidence Condition (Section 7)...</option>
                                      {EVIDENCE_CONDITIONS.map((cond) => (
                                        <option key={cond.code} value={cond.code}>
                                          {cond.label} ({cond.code})
                                        </option>
                                      ))}
                                    </select>
                                    <select
                                      className={styles.evidenceConditionSelect}
                                      aria-label={`Select evidence record for ${q.id}`}
                                      value={answer.evidence_id || ""}
                                      onChange={(e) => handleSelectEvidenceRecord(q.id, e.target.value)}
                                    >
                                      <option value="">Select Evidence Record (NEW-36)...</option>
                                      {selectableEvidence.map((evd) => {
                                        const eid = evd.id || evd.evidence_id;
                                        return (
                                          <option key={eid} value={eid}>
                                            {evd.document_type} — {evd.document_name || evd.evidence_reference}
                                          </option>
                                        );
                                      })}
                                    </select>
                                    <Input
                                      placeholder="Supporting evidence reference / file name..."
                                      value={answer.evidence_reference || ""}
                                      onChange={(e) => handleUpdateAnswer(q.id, "evidence_reference", e.target.value)}
                                    />
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    );
                  })}
                </>
              )}

              {/* Tab 2: Reviewer Decision Desk (SCR-03 / M4-AC2 / M4-AC3) */}
              {drawerTab === "decision" && (
                <div className={styles.reviewBox}>
                  <div className={styles.reviewBoxHeader}>
                    Reviewer Assessment Decision Desk
                  </div>
                  <p style={{ fontSize: "0.875rem", color: "var(--color-text-muted)", margin: 0 }}>
                    In accordance with InChi Pilot AI Governance, readiness outcomes cannot be assigned automatically. Only an authorized Reviewer can set the outcome or request clarification.
                  </p>

                  {/* Accept assignment action if status is Submitted */}
                  {activeAssessment.status === "Submitted" && (
                    <div style={{ padding: "1rem", backgroundColor: "var(--color-bg-subtle)", borderRadius: "var(--radius-md)", border: "1px solid var(--color-border)" }}>
                      <div style={{ fontWeight: 600, marginBottom: "0.5rem" }}>Assignment Pending:</div>
                      <p style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)", margin: 0, marginBottom: "0.75rem" }}>
                        Accept this assessment assignment to place it Under Review.
                      </p>
                      <Button variant="primary" onClick={handleAcceptAssignment}>
                        Accept Assignment (Move to Under Review)
                      </Button>
                    </div>
                  )}

                  <FormField label="Review Action Type">
                    <Select
                      value={decisionActionType}
                      onChange={(e) => setDecisionActionType(e.target.value as "record_outcome" | "request_info")}
                    >
                      <option value="record_outcome">Record Official Readiness Outcome</option>
                      <option value="request_info">Return for Clarification (Information Required)</option>
                    </Select>
                  </FormField>

                  {decisionActionType === "record_outcome" && (
                    <FormField label="China-Readiness Outcome">
                      <Select
                        value={decisionOutcome}
                        onChange={(e) => setDecisionOutcome(e.target.value as AssessmentOutcome)}
                      >
                        <option value="Ready for Matching">Ready for Matching (Qualified for trade matching)</option>
                        <option value="Information Required">Information Required (Requires additional documentation)</option>
                        <option value="Not Currently Eligible">Not Currently Eligible (Trade qualification criteria not met)</option>
                      </Select>
                    </FormField>
                  )}

                  <FormField
                    label="Decision Rationale / Audit Notes (Mandatory)"
                    required
                    hint="Explain evidence verified, discrepancies, or reasons for return."
                  >
                    <Textarea
                      rows={4}
                      placeholder="e.g. All mandatory baseline criteria verified against registered product. No discrepancies found. Qualified for deterministic matching desk."
                      value={decisionReason}
                      onChange={(e) => setDecisionReason(e.target.value)}
                    />
                  </FormField>

                  <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem", marginTop: "0.5rem" }}>
                    <Button
                      variant={decisionActionType === "request_info" ? "secondary" : "primary"}
                      onClick={handleRecordReview}
                    >
                      {decisionActionType === "request_info" ? "Request Clarification" : "Record Assessment Outcome"}
                    </Button>
                  </div>
                </div>
              )}

              {/* Tab 3: History Timeline */}
              {drawerTab === "history" && (
                <div className={styles.historyTimeline}>
                  {(!activeAssessment.history || activeAssessment.history.length === 0) ? (
                    <p style={{ color: "var(--color-text-muted)", fontSize: "0.875rem" }}>No audit history recorded yet.</p>
                  ) : (
                    activeAssessment.history.map((h) => (
                      <div key={h.id} className={styles.historyItem}>
                        <div className={styles.historyDot} />
                        <div className={styles.historyHeader}>
                          <span className={styles.historyAction}>
                            {h.action} {h.outcome ? `→ ${h.outcome}` : ""}
                          </span>
                          <span className={styles.historyTime}>
                            {new Date(h.timestamp).toLocaleString()}
                          </span>
                        </div>
                        <div style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                          Actor: <strong>{h.actor}</strong>
                        </div>
                        {h.notes && <div className={styles.historyNotes}>{h.notes}</div>}
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            {/* Drawer Footer Actions */}
            <div className={styles.drawerFooter}>
              <div>
                <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                  Status: <strong>{activeAssessment.status}</strong>
                </span>
              </div>
              <div style={{ display: "flex", gap: "0.75rem" }}>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setActiveAssessmentId(null);
                    setDraftAnswers(null);
                    setIsDirtyAnswers(false);
                  }}
                >
                  Close
                </Button>
                {activeAssessment.status !== "Review Complete" && activeAssessment.status !== "Reviewed" && (
                  <>
                    <Button
                      variant="outline"
                      disabled={!isDirtyAnswers || isSavingDraft}
                      isLoading={isSavingDraft}
                      onClick={() => handleSaveDraftAnswers()}
                    >
                      {isSavingDraft ? "Saving..." : "Save Draft Answers"}
                    </Button>
                    <Button
                      variant="primary"
                      disabled={!activeSubmissionCheck.canSubmit || isSavingDraft}
                      onClick={handleSubmitAssessment}
                    >
                      {activeAssessment.status === "Submitted" ? "Update Submission" : "Submit for Review"}
                    </Button>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* Modal: Initiate New Assessment                                       */}
      {/* ==================================================================== */}
      {isNewModalOpen && (
        <div className={styles.modalOverlay} onClick={() => setIsNewModalOpen(false)}>
          <div className={styles.modalDialog} onClick={(e) => e.stopPropagation()}>
            <h2 style={{ fontSize: "1.25rem", fontWeight: 700, marginBottom: "0.5rem", color: "var(--color-text-main)" }}>
              Initiate China-Readiness Assessment
            </h2>
            <p style={{ fontSize: "0.875rem", color: "var(--color-text-muted)", marginBottom: "1.25rem" }}>
              Select a registered Indian supplier to begin evaluation against the approved {QUESTION_SET_VERSION} criteria set.
            </p>

            <FormField label="Supplier Organisation" required>
              <Select
                value={newSupplierId}
                onChange={(e) => {
                  setNewSupplierId(e.target.value);
                  setNewProductId("");
                }}
              >
                {remoteSuppliers.length === 0 ? (
                  <option value="">No registered suppliers found</option>
                ) : (
                  remoteSuppliers.map((s) => (
                    <option key={s.supplier_id} value={s.supplier_id}>
                      {s.legal_name} ({s.supplier_id})
                    </option>
                  ))
                )}
              </Select>
            </FormField>

            <FormField label="Linked Product (CR-06)" required hint="At least one product must be linked to submit.">
              <Select
                value={newProductId}
                onChange={(e) => setNewProductId(e.target.value)}
                required
              >
                <option value="" disabled>
                  Select a product for this supplier
                </option>
                {supplierProductsForCreate.map((p) => {
                  const pid = p.id || p.product_id;
                  return (
                    <option key={pid} value={pid}>
                      {p.product_name} ({pid})
                    </option>
                  );
                })}
              </Select>
            </FormField>

            <div style={{ marginTop: "1rem", fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
              Standard: <strong>Cross-Border Trade Assessment</strong> (18 compliance criteria with categorical evidence verification).
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem", marginTop: "1.5rem" }}>
              <Button variant="secondary" onClick={() => setIsNewModalOpen(false)}>
                Cancel
              </Button>
              <Button
                variant="primary"
                disabled={!newSupplierId && remoteSuppliers.length === 0}
                onClick={handleCreateAssessment}
              >
                Begin Assessment
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
