"use client";

import React, { useState, useMemo } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import styles from "./opportunities.module.css";
import { apiFetch } from "@/lib/api/client";
import { useEscapeKey } from "@/lib/a11y/useEscapeKey";
import {
  Opportunity,
  OpportunityStage,
  OpportunityClosureOutcome,
  ReviewerDisposition,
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
import {
  OPPORTUNITY_STAGES,
  CLOSURE_OUTCOMES,
  canCreateOpportunityFromDisposition,
  getAllowedNextStages,
  canCloseOpportunity,
  validateStageTransition,
  validateBlockedState,
} from "./lifecycle";

interface AcceptedMatchOption {
  candidate_id: string;
  match_run_id: string;
  disposition: ReviewerDisposition;
  supplier_name: string;
  product_name: string;
}

const DEMO_ACCEPTED_MATCHES: AcceptedMatchOption[] = [
  {
    candidate_id: "CAND-001",
    match_run_id: "RUN-2026-001",
    disposition: "Accept for Follow-up",
    supplier_name: "Bharat Precision Components Pvt Ltd",
    product_name: "Stainless steel valve body VB-40",
  },
  {
    candidate_id: "CAND-002",
    match_run_id: "RUN-2026-001",
    disposition: "Hold for Information",
    supplier_name: "Deccan Agro & Spices Exports",
    product_name: "Organic Dehydrated White Onion Powder (Mesh 80-100)",
  },
];

const DEMO_INITIAL_OPPORTUNITIES: Opportunity[] = [
  {
    opportunity_id: "DEMO-OPP-001",
    title: "Bharat Precision Components — Valve Body VB-40",
    owner: "demo-analyst",
    stage: "Initial contact",
    is_blocked: false,
    supplier_id: "SUP-001",
    supplier_name: "Bharat Precision Components Pvt Ltd",
    product_id: "PRD-001",
    product_name: "Stainless steel valve body VB-40",
    requirement_id: "BUY-2026-001",
    requirement_title: "Precision Industrial Valve Bodies & Flow Assemblies",
    match_run_id: "RUN-2026-001",
    candidate_id: "CAND-001",
    next_action: "Schedule introductory commercial call and confirm ISO certificate authenticity",
    due_date: "2026-12-08",
    notes: "Synthetic demo fixture — not persisted.",
    history: [
      {
        id: "demo-h-1",
        action: "Synthetic demo fixture loaded (not persisted)",
        to_stage: "Initial contact",
        actor: "demo",
        timestamp: "2026-12-01T10:00:00Z",
      },
    ],
    created_at: "2026-12-01T10:00:00Z",
    updated_at: "2026-12-01T10:00:00Z",
  },
];

export default function OpportunitiesPage() {
  const queryClient = useQueryClient();

  const [searchTerm, setSearchTerm] = useState("");
  const [stageFilter, setStageFilter] = useState<"All" | OpportunityStage>("All");
  const [ownerFilter, setOwnerFilter] = useState<string>("All");
  const [blockedFilter, setBlockedFilter] = useState<"All" | "Blocked" | "Unblocked">("All");

  // Explicit opt-in synthetic demo preview (never used as an error fallback)
  const [isDemoPreview, setIsDemoPreview] = useState(false);

  const [selectedOppId, setSelectedOppId] = useState<string | null>(null);
  const [isCreateOpen, setIsCreateOpen] = useState(false);

  // Create modal state
  const [selectedCandidateId, setSelectedCandidateId] = useState<string>("CAND-001");
  const [newNextAction, setNewNextAction] = useState("Send initial commercial inquiry and spec sheet");
  const [newDueDate, setNewDueDate] = useState("2026-12-10");
  const [createError, setCreateError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Detail drawer transition & edit state
  const [targetStage, setTargetStage] = useState<OpportunityStage | "">("");
  const [closureOutcome, setClosureOutcome] = useState<OpportunityClosureOutcome | "">("");
  const [closureReason, setClosureReason] = useState("");
  const [transitionNotes, setTransitionNotes] = useState("");
  const [blockedReasonInput, setBlockedReasonInput] = useState("");
  const [drawerError, setDrawerError] = useState<string | null>(null);

  useEscapeKey(isCreateOpen, () => setIsCreateOpen(false));
  useEscapeKey(Boolean(selectedOppId), () => setSelectedOppId(null));

  const [notification, setNotification] = useState<{
    type: "success" | "warning" | "error";
    title?: string;
    message: string;
    correlationId?: string;
  } | null>(null);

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

  const [isEndpointPending, setIsEndpointPending] = useState(false);

  const {
    data: remoteOpportunities = [],
    isLoading,
    isError,
    error,
  } = useQuery<Opportunity[]>({
    queryKey: ["opportunities"],
    enabled: !isDemoPreview,
    queryFn: async () => {
      try {
        const res = await apiFetch<Opportunity[] | PaginatedResponse<Opportunity>>(
          "/api/v1/opportunities/"
        );
        setIsEndpointPending(false);
        return unwrapPaginated(res);
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          setIsEndpointPending(true);
          return [];
        }
        setIsEndpointPending(false);
        throw err;
      }
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const opportunities = useMemo(
    () => (isDemoPreview ? DEMO_INITIAL_OPPORTUNITIES : remoteOpportunities),
    [isDemoPreview, remoteOpportunities]
  );

  const owners = useMemo(() => {
    const set = new Set<string>();
    opportunities.forEach((o) => set.add(o.owner));
    return Array.from(set);
  }, [opportunities]);

  const filteredOpportunities = useMemo(() => {
    return opportunities.filter((opp) => {
      const matchesSearch =
        opp.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        opp.supplier_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        opp.opportunity_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
        opp.requirement_title.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesStage = stageFilter === "All" || opp.stage === stageFilter;
      const matchesOwner = ownerFilter === "All" || opp.owner === ownerFilter;
      const matchesBlocked =
        blockedFilter === "All" ||
        (blockedFilter === "Blocked" && opp.is_blocked) ||
        (blockedFilter === "Unblocked" && !opp.is_blocked);

      return matchesSearch && matchesStage && matchesOwner && matchesBlocked;
    });
  }, [opportunities, searchTerm, stageFilter, ownerFilter, blockedFilter]);

  const selectedOpp = useMemo(
    () => opportunities.find((o) => o.opportunity_id === selectedOppId) || null,
    [opportunities, selectedOppId]
  );

  const openCount = opportunities.filter((o) => o.stage !== "Closed").length;
  const blockedCount = opportunities.filter((o) => o.is_blocked && o.stage !== "Closed").length;
  const closedCount = opportunities.filter((o) => o.stage === "Closed").length;

  // ==========================================================================
  // Create Opportunity from Accepted Disposition (M8-AC1 & M8-AC5)
  // Success only after server confirms; server assigns ID, owner, and history.
  // ==========================================================================
  const handleCreateOpportunity = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError(null);

    if (isDemoPreview) {
      setCreateError("Synthetic demo preview is read-only and cannot persist opportunities.");
      return;
    }

    const matchOption = DEMO_ACCEPTED_MATCHES.find((m) => m.candidate_id === selectedCandidateId);
    if (!matchOption) return;

    const existing = opportunities.find(
      (o) => o.match_run_id === matchOption.match_run_id && o.candidate_id === matchOption.candidate_id
    );

    const check = canCreateOpportunityFromDisposition(
      matchOption.disposition,
      existing?.opportunity_id || null
    );
    if (!check.valid) {
      setCreateError(check.reason || "Cannot create opportunity.");
      return;
    }

    if (!newNextAction.trim()) {
      setCreateError("Next action is required.");
      return;
    }

    setIsSubmitting(true);
    try {
      const created = await apiFetch<Opportunity>("/api/v1/opportunities/", {
        method: "POST",
        body: JSON.stringify({
          match_run_id: matchOption.match_run_id,
          candidate_id: matchOption.candidate_id,
          next_action: newNextAction.trim(),
          due_date: newDueDate,
        }),
      });
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
      setIsCreateOpen(false);
      setNotification({
        type: "success",
        title: "Opportunity Created",
        message: `Created ${created.opportunity_id} on the server.`,
      });
    } catch (err) {
      const msg =
        err instanceof ApiError && err.status === 404
          ? "Not yet available: backend M8 opportunities endpoint (/api/v1/opportunities/) is pending."
          : err instanceof ApiError
            ? err.message
            : "Failed to create opportunity on the server.";
      setCreateError(msg);
      setNotification({
        type: "error",
        title: "Create Failed",
        message: msg,
        correlationId: err instanceof ApiError ? err.correlationId : undefined,
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  // ==========================================================================
  // Stage Transition & Closure (M8-AC2 & M8-AC3 — UNAPPROVED D-07/D-24)
  // ==========================================================================
  const handleStageTransition = async () => {
    if (!selectedOpp || !targetStage) return;
    setDrawerError(null);

    if (isDemoPreview) {
      setDrawerError("Synthetic demo preview is read-only and cannot persist stage transitions.");
      return;
    }

    const validation = validateStageTransition(
      selectedOpp.stage,
      targetStage,
      closureOutcome,
      closureReason,
      currentUser?.role
    );
    if (!validation.valid) {
      setDrawerError(validation.reason || "Invalid stage transition.");
      return;
    }

    setIsSubmitting(true);
    try {
      await apiFetch(`/api/v1/opportunities/${encodeURIComponent(selectedOpp.opportunity_id)}/transition/`, {
        method: "POST",
        body: JSON.stringify({
          to_stage: targetStage,
          closure_outcome: targetStage === "Closed" ? closureOutcome : undefined,
          closure_reason: targetStage === "Closed" ? closureReason.trim() : undefined,
          notes: transitionNotes.trim() || undefined,
        }),
      });
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
      setTargetStage("");
      setClosureOutcome("");
      setClosureReason("");
      setTransitionNotes("");
      setNotification({
        type: "success",
        title: "Stage Updated",
        message: `${selectedOpp.opportunity_id} transitioned to ${targetStage}.`,
      });
    } catch (err) {
      const msg =
        err instanceof ApiError && err.status === 404
          ? "Not yet available: backend M8 transition endpoint is pending."
          : err instanceof ApiError
            ? err.message
            : "Failed to transition opportunity stage on the server.";
      setDrawerError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  // ==========================================================================
  // Toggle Blocked Flag (server authority)
  // ==========================================================================
  const handleToggleBlocked = async () => {
    if (!selectedOpp) return;
    setDrawerError(null);

    if (isDemoPreview) {
      setDrawerError("Synthetic demo preview is read-only and cannot persist blocker updates.");
      return;
    }

    const nextBlocked = !selectedOpp.is_blocked;
    const check = validateBlockedState(nextBlocked, blockedReasonInput);
    if (!check.valid) {
      setDrawerError(check.reason || "Blocker reason required.");
      return;
    }

    setIsSubmitting(true);
    try {
      await apiFetch(`/api/v1/opportunities/${encodeURIComponent(selectedOpp.opportunity_id)}/`, {
        method: "PATCH",
        body: JSON.stringify({
          is_blocked: nextBlocked,
          blocked_reason: nextBlocked ? blockedReasonInput.trim() : null,
        }),
      });
      await queryClient.invalidateQueries({ queryKey: ["opportunities"] });
      if (!nextBlocked) setBlockedReasonInput("");
      setNotification({
        type: "success",
        title: nextBlocked ? "Opportunity Flagged Blocked" : "Blocker Cleared",
        message: `Updated blocker state for ${selectedOpp.opportunity_id}.`,
      });
    } catch (err) {
      const msg =
        err instanceof ApiError && err.status === 404
          ? "Not yet available: backend M8 opportunities endpoint is pending."
          : err instanceof ApiError
            ? err.message
            : "Failed to update blocker status on the server.";
      setDrawerError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.headerRow}>
        <div>
          <h1 className={styles.title}>Commercial Opportunities Pipeline</h1>
          <p className={styles.subtitle}>
            Track accepted supplier matches through commercial stages. Opportunities can only be created from an Accepted disposition (M8-AC1).
          </p>
        </div>
        <Button
          variant="primary"
          disabled={isDemoPreview}
          onClick={() => {
            setCreateError(null);
            setIsCreateOpen(true);
          }}
        >
          + Create from Accepted Match
        </Button>
      </div>

      <AlertBanner
        type="warning"
        title="Phase 2 — Inactive in MVP (UNAPPROVED – D-07/D-24)"
        message="M8 Opportunities is deferred to Phase 2 (D-24) and is not active in the MVP backend. Stage and transition labels (D-07) are unapproved placeholders."
      />

      {isDemoPreview && (
        <AlertBanner
          type="warning"
          title="Synthetic Demo Data: Not Persisted"
          message="Displaying synthetic demo fixture for UI walkthrough only. No changes are saved to the server."
        />
      )}

      {isEndpointPending && !isDemoPreview && (
        <AlertBanner
          type="warning"
          title="Backend M8 Endpoint Pending"
          message="Not yet available: /api/v1/opportunities/ returned 404 (backend M8 API is pending D-24/D-07)."
        />
      )}

      {isError && !isDemoPreview && (
        <AlertBanner
          type="error"
          title={error instanceof ApiError && error.status === 403 ? "Access Denied" : "Unable to Load Opportunities"}
          message={
            error instanceof ApiError
              ? error.message
              : "Failed to retrieve opportunities from /api/v1/opportunities/."
          }
          correlationId={error instanceof ApiError ? error.correlationId : undefined}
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

      {/* Summary Metrics */}
      <section className={styles.statsGrid} aria-label="Opportunity Statistics">
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Total Opportunities</span>
          <span className={styles.statValue}>{isLoading || (isError && !isDemoPreview) ? "—" : opportunities.length}</span>
          <span className={styles.statHint}>Linked to accepted dispositions</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Active Open</span>
          <span className={styles.statValue} style={{ color: "var(--color-primary)" }}>
            {isLoading || (isError && !isDemoPreview) ? "—" : openCount}
          </span>
          <span className={styles.statHint}>In commercial progression</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Blocked</span>
          <span className={styles.statValue} style={{ color: "var(--color-warning-text)" }}>
            {isLoading || (isError && !isDemoPreview) ? "—" : blockedCount}
          </span>
          <span className={styles.statHint}>Needs attention / unblocking</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Closed</span>
          <span className={styles.statValue}>{isLoading || (isError && !isDemoPreview) ? "—" : closedCount}</span>
          <span className={styles.statHint}>Won, Lost, or Withdrawn</span>
        </div>
      </section>

      {/* Filter Toolbar (Stage, Owner, Blocked) */}
      <div className={styles.toolbarCard}>
        <input
          type="text"
          className={styles.searchInput}
          placeholder="Search by opportunity ID, supplier, or requirement..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
        />
        <div className={styles.filterGroup}>
          <select
            className={styles.filterSelect}
            value={stageFilter}
            onChange={(e) => setStageFilter(e.target.value as "All" | OpportunityStage)}
            aria-label="Filter by stage"
          >
            <option value="All">All Stages (UNAPPROVED)</option>
            {OPPORTUNITY_STAGES.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </select>

          <select
            className={styles.filterSelect}
            value={ownerFilter}
            onChange={(e) => setOwnerFilter(e.target.value)}
            aria-label="Filter by owner"
          >
            <option value="All">All Owners</option>
            {owners.map((ow) => (
              <option key={ow} value={ow}>
                {ow}
              </option>
            ))}
          </select>

          <select
            className={styles.filterSelect}
            value={blockedFilter}
            onChange={(e) => setBlockedFilter(e.target.value as "All" | "Blocked" | "Unblocked")}
            aria-label="Filter by blocked status"
          >
            <option value="All">All States</option>
            <option value="Blocked">Blocked Only</option>
            <option value="Unblocked">Not Blocked</option>
          </select>
        </div>
      </div>

      {/* Opportunities List */}
      {isLoading && !isDemoPreview ? (
        <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
          <LoadingSpinner label="Loading commercial pipeline..." />
        </div>
      ) : isError && !isDemoPreview ? null : filteredOpportunities.length === 0 ? (
        <EmptyState
          title="No Commercial Opportunities Found"
          guidance="Opportunities are created exclusively from accepted candidate dispositions on the Matching Desk."
          action={
            !isDemoPreview && !isError ? (
              <Button variant="secondary" onClick={() => setIsDemoPreview(true)}>
                Load Synthetic Demo Preview (Not Persisted)
              </Button>
            ) : undefined
          }
        />
      ) : (
        <div className={styles.listGrid}>
          {filteredOpportunities.map((opp) => (
            <article
              key={opp.opportunity_id}
              className={`${styles.oppCard} ${
                opp.stage === "Closed"
                  ? styles.oppCardClosed
                  : opp.is_blocked
                  ? styles.oppCardBlocked
                  : ""
              }`}
            >
              <div className={styles.oppHeader}>
                <div className={styles.oppTitleGroup}>
                  <div className={styles.oppIdRow}>
                    <span className={styles.oppIdTag}>{opp.opportunity_id}</span>
                    <h2 className={styles.oppTitle}>{opp.title}</h2>
                  </div>
                  <span className={styles.oppSubtitle}>
                    Requirement: {opp.requirement_title} ({opp.requirement_id}) · Match Run {opp.match_run_id}
                  </span>
                </div>

                <div className={styles.oppBadges}>
                  <StatusBadge status={opp.stage} />
                  {opp.is_blocked && <StatusBadge status="Blocked" variant="danger" />}
                  {opp.stage === "Closed" && opp.closure_outcome && (
                    <StatusBadge
                      status={opp.closure_outcome}
                      variant={opp.closure_outcome === "Won" ? "success" : "neutral"}
                    />
                  )}
                </div>
              </div>

              {opp.is_blocked && opp.blocked_reason && (
                <div className={styles.blockedBanner}>
                  <strong>Blocked: </strong>
                  {opp.blocked_reason}
                </div>
              )}

              {opp.stage === "Closed" && opp.closure_outcome && (
                <div className={styles.closedBanner}>
                  <strong>Closed ({opp.closure_outcome}): </strong>
                  {opp.closure_reason}
                </div>
              )}

              <div className={styles.oppMetaGrid}>
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Owner</span>
                  <span className={styles.metaValue}>{opp.owner}</span>
                </div>
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Next Action</span>
                  <span className={styles.metaValue}>{opp.next_action}</span>
                </div>
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Due Date</span>
                  <span className={styles.metaValue}>{opp.due_date || "—"}</span>
                </div>
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Last Updated</span>
                  <span className={styles.metaValue}>{new Date(opp.updated_at).toLocaleDateString()}</span>
                </div>
              </div>

              {/* Traceability Links (M8-AC4) & Detail Button */}
              <div className={styles.oppFooter}>
                <div className={styles.traceLinks}>
                  <span style={{ color: "var(--color-text-muted)" }}>Linked records:</span>
                  <Link href="/suppliers" className={styles.traceLink}>
                    Supplier ({opp.supplier_id})
                  </Link>
                  <Link href="/products" className={styles.traceLink}>
                    Product ({opp.product_id || "—"})
                  </Link>
                  <Link href="/requirements" className={styles.traceLink}>
                    Requirement ({opp.requirement_id})
                  </Link>
                  <Link href={`/matching?requirement_id=${opp.requirement_id}`} className={styles.traceLink}>
                    Match Run ({opp.match_run_id})
                  </Link>
                </div>

                <Button
                  variant="secondary"
                  onClick={() => {
                    setSelectedOppId(opp.opportunity_id);
                    setTargetStage("");
                    setClosureOutcome("");
                    setClosureReason("");
                    setTransitionNotes("");
                    setBlockedReasonInput(opp.blocked_reason || "");
                    setDrawerError(null);
                  }}
                >
                  Manage Stage &amp; Details
                </Button>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* ======================================================================
          Create Opportunity Modal (M8-AC1 & M8-AC5)
          ====================================================================== */}
      {isCreateOpen && (
        <div className={styles.modalOverlay} onClick={() => setIsCreateOpen(false)}>
          <div
            className={styles.modal}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="Create Opportunity from Accepted Match"
          >
            <div className={styles.drawerHeader}>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700 }}>Create Opportunity from Accepted Match</h2>
              <button type="button" className={styles.closeBtn} onClick={() => setIsCreateOpen(false)} aria-label="Close modal">
                ×
              </button>
            </div>
            <form onSubmit={handleCreateOpportunity} style={{ padding: "1.25rem 1.5rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className={styles.fieldGroup}>
                <label className={styles.fieldLabel}>Select Candidate Disposition (M8-AC1: Accepted Only)</label>
                <select
                  className={styles.select}
                  value={selectedCandidateId}
                  onChange={(e) => {
                    setSelectedCandidateId(e.target.value);
                    setCreateError(null);
                  }}
                >
                  {DEMO_ACCEPTED_MATCHES.map((m) => (
                    <option key={m.candidate_id} value={m.candidate_id}>
                      {m.supplier_name} — {m.product_name} [{m.disposition}]
                    </option>
                  ))}
                </select>
              </div>

              <div className={styles.fieldGroup}>
                <label className={styles.fieldLabel}>Next Action *</label>
                <input
                  type="text"
                  className={styles.input}
                  value={newNextAction}
                  onChange={(e) => setNewNextAction(e.target.value)}
                  required
                />
              </div>

              <div className={styles.fieldGroup}>
                <label className={styles.fieldLabel}>Target Due Date *</label>
                <input
                  type="date"
                  className={styles.input}
                  value={newDueDate}
                  onChange={(e) => setNewDueDate(e.target.value)}
                  required
                />
              </div>

              {createError && (
                <div style={{ color: "var(--color-danger-text)", fontSize: "0.8125rem", backgroundColor: "var(--color-danger-bg)", padding: "0.6rem", borderRadius: "var(--radius-sm)" }}>
                  {createError}
                </div>
              )}

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem", marginTop: "0.5rem" }}>
                <Button type="button" variant="secondary" onClick={() => setIsCreateOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" variant="primary" disabled={isSubmitting}>
                  {isSubmitting ? "Creating..." : "Create Opportunity"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ======================================================================
          Opportunity Detail & Stage Transition Drawer (M8-AC2, M8-AC3, M8-AC4)
          ====================================================================== */}
      {selectedOpp && (
        <div className={styles.overlay} onClick={() => setSelectedOppId(null)}>
          <div
            className={styles.drawer}
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label={selectedOpp.title}
          >
            <div className={styles.drawerHeader}>
              <div>
                <h2 style={{ fontSize: "1.1rem", fontWeight: 700 }}>{selectedOpp.title}</h2>
                <span style={{ fontSize: "0.78rem", color: "var(--color-text-muted)" }}>
                  {selectedOpp.opportunity_id} · Owner: {selectedOpp.owner}
                </span>
              </div>
              <button type="button" className={styles.closeBtn} onClick={() => setSelectedOppId(null)} aria-label="Close drawer">
                ×
              </button>
            </div>

            <div className={styles.drawerBody}>
              {/* Traceability Links */}
              <div className={styles.sectionBox}>
                <span className={styles.sectionHeading}>Linked Pilot Records (M8-AC4)</span>
                <div className={styles.traceLinks}>
                  <Link href="/suppliers" className={styles.traceLink}>
                    Supplier: {selectedOpp.supplier_name}
                  </Link>
                  <span>·</span>
                  <Link href="/products" className={styles.traceLink}>
                    Product: {selectedOpp.product_name}
                  </Link>
                  <span>·</span>
                  <Link href="/requirements" className={styles.traceLink}>
                    Requirement: {selectedOpp.requirement_id}
                  </Link>
                  <span>·</span>
                  <Link href={`/matching?requirement_id=${selectedOpp.requirement_id}`} className={styles.traceLink}>
                    Match Run: {selectedOpp.match_run_id}
                  </Link>
                </div>
              </div>

              {/* Stage Transition Box (M8-AC2 & M8-AC3 — UNAPPROVED D-07/D-24) */}
              {selectedOpp.stage !== "Closed" ? (
                <div className={styles.sectionBox}>
                  <span className={styles.sectionHeading}>
                    Advance Commercial Stage (UNAPPROVED – D-07/D-24)
                  </span>
                  <div className={styles.fieldGroup}>
                    <label className={styles.fieldLabel}>Current Stage: {selectedOpp.stage}</label>
                    <select
                      className={styles.select}
                      value={targetStage}
                      onChange={(e) => {
                        setTargetStage(e.target.value as OpportunityStage | "");
                        setDrawerError(null);
                      }}
                    >
                      <option value="">Select next stage (UNAPPROVED placeholder)...</option>
                      {getAllowedNextStages(selectedOpp.stage, currentUser?.role).map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                    {!canCloseOpportunity(currentUser?.role) && (
                      <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                        Note: Only the <strong>Reviewer</strong> role can transition an opportunity to <strong>Closed</strong> (ACCESS_CONTROL_MATRIX §3).
                      </span>
                    )}
                  </div>

                  {targetStage === "Closed" && (
                    <>
                      <div className={styles.fieldGroup}>
                        <label className={styles.fieldLabel}>Closure Outcome (UNAPPROVED – D-07) *</label>
                        <select
                          className={styles.select}
                          value={closureOutcome}
                          onChange={(e) => setClosureOutcome(e.target.value as OpportunityClosureOutcome | "")}
                        >
                          <option value="">Select outcome...</option>
                          {CLOSURE_OUTCOMES.map((out) => (
                            <option key={out} value={out}>
                              {out}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className={styles.fieldGroup}>
                        <label className={styles.fieldLabel}>Closure Reason (M8-AC3) *</label>
                        <textarea
                          className={styles.textarea}
                          placeholder="Mandatory commercial reason for closing..."
                          value={closureReason}
                          onChange={(e) => setClosureReason(e.target.value)}
                        />
                      </div>
                    </>
                  )}

                  {targetStage && targetStage !== "Closed" && (
                    <div className={styles.fieldGroup}>
                      <label className={styles.fieldLabel}>Transition Notes</label>
                      <input
                        type="text"
                        className={styles.input}
                        placeholder="Optional summary of commercial progress..."
                        value={transitionNotes}
                        onChange={(e) => setTransitionNotes(e.target.value)}
                      />
                    </div>
                  )}

                  <Button variant="primary" onClick={handleStageTransition} disabled={!targetStage || isSubmitting}>
                    {isSubmitting ? "Updating..." : "Confirm Stage Transition"}
                  </Button>
                </div>
              ) : (
                <div className={styles.closedBanner}>
                  <strong>Opportunity Closed ({selectedOpp.closure_outcome}): </strong>
                  {selectedOpp.closure_reason}
                </div>
              )}

              {/* Blocked Toggle Box */}
              {selectedOpp.stage !== "Closed" && (
                <div className={styles.sectionBox}>
                  <span className={styles.sectionHeading}>Blocker Status</span>
                  {!selectedOpp.is_blocked && (
                    <div className={styles.fieldGroup}>
                      <label className={styles.fieldLabel}>Blocker Reason (Required to flag)</label>
                      <input
                        type="text"
                        className={styles.input}
                        placeholder="e.g. Awaiting buyer sample specification confirmation"
                        value={blockedReasonInput}
                        onChange={(e) => setBlockedReasonInput(e.target.value)}
                      />
                    </div>
                  )}
                  <Button variant="secondary" onClick={handleToggleBlocked} disabled={isSubmitting}>
                    {selectedOpp.is_blocked ? "Clear Blocked Flag" : "Flag as Blocked"}
                  </Button>
                </div>
              )}

              {drawerError && (
                <div style={{ color: "var(--color-danger-text)", fontSize: "0.8125rem", backgroundColor: "var(--color-danger-bg)", padding: "0.6rem", borderRadius: "var(--radius-sm)" }}>
                  {drawerError}
                </div>
              )}

              {/* Activity & Stage History */}
              <div className={styles.sectionBox}>
                <span className={styles.sectionHeading}>Activity &amp; Transition History</span>
                <div className={styles.historyList}>
                  {selectedOpp.history.map((h) => (
                    <div key={h.id} className={styles.historyItem}>
                      <div className={styles.historyMeta}>
                        <strong>{h.actor}</strong>
                        <span>{new Date(h.timestamp).toLocaleString()}</span>
                      </div>
                      <div>{h.action}</div>
                      {h.notes && (
                        <div style={{ color: "var(--color-text-muted)", fontStyle: "italic", marginTop: "0.15rem" }}>
                          &ldquo;{h.notes}&rdquo;
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
