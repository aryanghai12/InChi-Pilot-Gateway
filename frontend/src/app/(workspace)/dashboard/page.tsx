"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import styles from "./dashboard.module.css";
import { apiFetch } from "@/lib/api/client";
import { DashboardSummaryResponse, ApiError } from "@/lib/api/types";
import { EmptyState } from "@/components/feedback/EmptyState";
import { StatusBadge } from "@/components/feedback/StatusBadge";
import { AlertBanner } from "@/components/feedback/AlertBanner";

const ACTION_LABELS: Record<string, string> = {
  start_review: "Start Review",
  complete_review: "Complete Review",
  submit_assessment: "Update & Submit",
  mark_ready: "Mark Ready",
  ready_for_matching: "Awaiting Match Run",
};

export default function DashboardPage() {
  const {
    data: summaryData,
    isLoading,
    isError,
    error,
  } = useQuery<DashboardSummaryResponse>({
    queryKey: ["dashboardSummary"],
    queryFn: async () => apiFetch<DashboardSummaryResponse>("/api/v1/dashboard/summary/"),
    staleTime: 30 * 1000,
    retry: false,
  });

  const formatMetric = (value: number | undefined): string => {
    if (isLoading || isError || value === undefined) return "—";
    return String(value);
  };

  const readyAssessments = summaryData?.readiness_outcomes?.ready_for_matching;
  const infoRequiredAssessments = summaryData?.readiness_outcomes?.information_required;
  const notEligibleAssessments = summaryData?.readiness_outcomes?.not_currently_eligible;
  const totalOutcomes =
    readyAssessments !== undefined &&
    infoRequiredAssessments !== undefined &&
    notEligibleAssessments !== undefined
      ? readyAssessments + infoRequiredAssessments + notEligibleAssessments
      : undefined;

  const historyReady = summaryData?.readiness_outcomes_history?.ready_for_matching;
  const historyInfoRequired = summaryData?.readiness_outcomes_history?.information_required;
  const historyNotEligible = summaryData?.readiness_outcomes_history?.not_currently_eligible;
  const totalHistoryOutcomes =
    historyReady !== undefined &&
    historyInfoRequired !== undefined &&
    historyNotEligible !== undefined
      ? historyReady + historyInfoRequired + historyNotEligible
      : undefined;

  const workQueue = summaryData?.work_queue || [];

  return (
    <div className={styles.dashboardContainer}>
      {/* ====================================================================
          1. HERO BANNER: From India to China, More Than Trade
          ==================================================================== */}
      <section className={styles.heroCard} aria-labelledby="hero-title">
        <div className={styles.heroContent}>
          <span className={styles.heroTag}>InChi Pilot Gateway</span>
          <h1 id="hero-title" className={styles.heroTitle}>
            From India to China,
            <span className={styles.heroTitleItalic}>More Than Trade</span>
          </h1>
          <p className={styles.heroSubtitle}>
            A supervised B2B gateway connecting Indian suppliers with approved Chinese buyer requirements.
          </p>
          <Link href="/suppliers" className={styles.heroCta}>
            <span>View Suppliers</span>
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
              <line x1="5" y1="12" x2="19" y2="12" />
              <polyline points="12 5 19 12 12 19" />
            </svg>
          </Link>
        </div>
      </section>

      {isError && (
        <AlertBanner
          type="error"
          title="Unable to Load Dashboard Summary"
          message={
            error instanceof ApiError
              ? error.message
              : "Failed to retrieve live counts from /api/v1/dashboard/summary/. Please check backend connectivity."
          }
          correlationId={error instanceof ApiError ? error.correlationId : undefined}
        />
      )}

      {/* ====================================================================
          2. METRICS ROW: Live database counts (SCR-01 / M9-AC2)
          ==================================================================== */}
      <section className={styles.statsRow} aria-label="Key Platform Metrics">
        {/* Suppliers Stat */}
        <div className={styles.statCard}>
          <div className={styles.statIconWrapper}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
              <path d="M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
          </div>
          <div className={styles.statBody}>
            <span className={styles.statLabel}>Active Suppliers</span>
            <div className={styles.statValues}>
              <span className={styles.statNumber}>{formatMetric(summaryData?.total_suppliers)}</span>
            </div>
          </div>
        </div>

        {/* Products Stat */}
        <div className={styles.statCard}>
          <div className={styles.statIconWrapper}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
              <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
              <line x1="12" y1="22.08" x2="12" y2="12" />
            </svg>
          </div>
          <div className={styles.statBody}>
            <span className={styles.statLabel}>Active Products</span>
            <div className={styles.statValues}>
              <span className={styles.statNumber}>{formatMetric(summaryData?.total_products)}</span>
            </div>
          </div>
        </div>

        {/* Assessments Needing Review Stat */}
        <div className={styles.statCard}>
          <div className={styles.statIconWrapper}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              <polyline points="9 12 11 14 15 10" />
            </svg>
          </div>
          <div className={styles.statBody}>
            <span className={styles.statLabel}>Assessments Needing Review</span>
            <div className={styles.statValues}>
              <span className={styles.statNumber}>
                {formatMetric(summaryData?.assessments_needing_review)}
              </span>
            </div>
          </div>
        </div>

        {/* Open Requirements Stat */}
        <div className={styles.statCard}>
          <div className={styles.statIconWrapper}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <rect x="2" y="7" width="20" height="14" rx="2" ry="2" />
              <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
            </svg>
          </div>
          <div className={styles.statBody}>
            <span className={styles.statLabel}>Open Buyer Requirements</span>
            <div className={styles.statValues}>
              <span className={styles.statNumber}>{formatMetric(summaryData?.open_requirements)}</span>
            </div>
          </div>
        </div>
      </section>

      {/* ====================================================================
          3. MIDDLE GRID: China Readiness Outcomes & SCR-01 Work Queue
          ==================================================================== */}
      <section className={styles.middleGrid}>
        {/* Left Card: China Readiness Categorical Breakdown */}
        <div className={styles.cardWidget}>
          <div className={styles.cardHeader}>
            <div>
              <h2 className={styles.cardTitle}>China Readiness Outcomes</h2>
              <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                Latest Review Complete outcome per product (SCR-01)
              </span>
            </div>
            <Link href="/readiness" className={styles.cardHeaderLink} aria-label="View China Readiness assessments">
              <span>View All</span>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="9 18 15 12 9 6" />
              </svg>
            </Link>
          </div>

          <div className={styles.readinessStatusGrid}>
            <div className={`${styles.statusCard} ${styles.statusCardReady}`}>
              <span className={styles.statusCardNumber} style={{ color: "var(--color-success-text)" }}>
                {formatMetric(readyAssessments)}
              </span>
              <span className={styles.statusCardLabel}>Ready for Matching</span>
              <span className={styles.statusCardDesc}>Mandatory criteria met</span>
            </div>

            <div className={`${styles.statusCard} ${styles.statusCardInfo}`}>
              <span className={styles.statusCardNumber} style={{ color: "var(--color-warning-text)" }}>
                {formatMetric(infoRequiredAssessments)}
              </span>
              <span className={styles.statusCardLabel}>Information Required</span>
              <span className={styles.statusCardDesc}>Missing evidence on record</span>
            </div>

            <div className={`${styles.statusCard} ${styles.statusCardExcluded}`}>
              <span className={styles.statusCardNumber} style={{ color: "var(--color-danger-text)" }}>
                {formatMetric(notEligibleAssessments)}
              </span>
              <span className={styles.statusCardLabel}>Not Currently Eligible</span>
              <span className={styles.statusCardDesc}>Mandatory gate not met</span>
            </div>
          </div>

          <div className={styles.readinessNote}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <span>
              {totalOutcomes === undefined
                ? "Readiness outcome counts unavailable."
                : totalOutcomes > 0
                  ? `${totalOutcomes} product${totalOutcomes === 1 ? "" : "s"} with a completed review`
                  : "No products with a completed review yet."}
            </span>
          </div>

          {/* Separate Historical Completed Reviews (NEW-35 / APR-17) */}
          <section
            aria-label="Historical Readiness Outcomes"
            style={{
              marginTop: "0.75rem",
              paddingTop: "0.75rem",
              borderTop: "1px solid var(--color-border)",
              display: "flex",
              flexDirection: "column",
              gap: "0.45rem",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "0.5rem" }}>
              <span style={{ fontSize: "0.78rem", fontWeight: 600, color: "var(--color-text-secondary)" }}>
                Historical Readiness Outcomes (Earlier Reviews)
              </span>
              <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                {totalHistoryOutcomes === undefined
                  ? "Unavailable"
                  : `${totalHistoryOutcomes} earlier product outcome${totalHistoryOutcomes === 1 ? "" : "s"}`}
              </span>
            </div>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
                gap: "0.5rem",
                fontSize: "0.74rem",
                color: "var(--color-text-muted)",
              }}
            >
              <div>
                <strong style={{ color: "var(--color-text-main)" }}>{formatMetric(historyReady)}</strong>{" "}
                Ready for Matching
              </div>
              <div>
                <strong style={{ color: "var(--color-text-main)" }}>{formatMetric(historyInfoRequired)}</strong>{" "}
                Information Required
              </div>
              <div>
                <strong style={{ color: "var(--color-text-main)" }}>{formatMetric(historyNotEligible)}</strong>{" "}
                Not Currently Eligible
              </div>
            </div>
            <span style={{ fontSize: "0.7rem", color: "var(--color-text-muted)" }}>
              Earlier Review Complete assessments excluding each product&apos;s latest outcome. Kept separate from current counts above (APR-17).
            </span>
          </section>
        </div>

        {/* Right Card: SCR-01 Work Queue */}
        <div className={styles.cardWidget}>
          <div className={styles.cardHeader}>
            <div>
              <h2 className={styles.cardTitle}>Work Queue</h2>
              <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                Open assessments and buyer requirements needing attention
              </span>
            </div>
            <Link href="/readiness" className={styles.cardHeaderLink}>
              <span>Assessments</span>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <line x1="5" y1="12" x2="19" y2="12" />
                <polyline points="12 5 19 12 12 19" />
              </svg>
            </Link>
          </div>

          {workQueue.length > 0 ? (
            <div className={styles.matchList}>
              {workQueue.map((item) => (
                <Link
                  key={`${item.type}-${item.record_id}`}
                  href={`${item.route}?id=${encodeURIComponent(item.record_id)}`}
                  className={styles.matchItem}
                >
                  <div className={styles.matchLeft}>
                    <div className={styles.matchThumb}>
                      {item.type === "readiness_assessment" ? "📋" : "📑"}
                    </div>
                    <div className={styles.matchInfo}>
                      <span className={styles.matchName}>{item.title}</span>
                      <span className={styles.matchMeta}>
                        {item.type === "readiness_assessment" ? "Readiness Assessment" : "Buyer Requirement"}
                        {item.owner ? ` · ${item.owner}` : " · Unassigned"} · {item.age_days}d ago
                      </span>
                    </div>
                  </div>
                  <div className={styles.matchRight}>
                    <div className={styles.matchScoreContainer}>
                      <StatusBadge status={item.state_display || item.state} />
                      <span className={styles.matchPreferenceMeta}>
                        {ACTION_LABELS[item.action] || item.action}
                      </span>
                    </div>
                    <svg className={styles.matchArrow} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="9 18 15 12 9 6" />
                    </svg>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <EmptyState
              title="Work Queue Empty"
              guidance="Open readiness assessments and draft or ready buyer requirements will appear here once created."
              action={
                <Link href="/requirements" className={styles.heroCta} style={{ padding: "0.5rem 1rem", fontSize: "0.78rem" }}>
                  <span>Capture First Requirement</span>
                </Link>
              }
            />
          )}
        </div>
      </section>

      {/* ====================================================================
          4. BOTTOM STEPPER: Your Trade Journey
          ==================================================================== */}
      <section className={styles.stepperCard} aria-labelledby="journey-title">
        <div className={styles.stepperHeader}>
          <h2 id="journey-title" className={styles.stepperTitle}>Your Trade Journey</h2>
          <p className={styles.stepperDesc}>From supplier registration to a recorded match decision</p>
        </div>

        <div className={styles.stepperTrack}>
          <div className={styles.stepperLine} />

          {/* Step 1 */}
          <div className={styles.stepNode}>
            <div className={styles.stepCircleActive} aria-current="step">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#D9824B" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                <path d="M7 11V7a5 5 0 0 1 10 0v4" />
              </svg>
            </div>
            <span className={styles.stepLabel} style={{ color: "var(--color-primary)", fontWeight: 700 }}>
              Register Supplier
            </span>
          </div>

          {/* Step 2 */}
          <div className={styles.stepNode}>
            <div className={styles.stepCirclePending}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <rect x="4" y="2" width="16" height="20" rx="2" />
                <line x1="9" y1="6" x2="9" y2="6.01" />
                <line x1="15" y1="6" x2="15" y2="6.01" />
              </svg>
            </div>
            <span className={`${styles.stepLabel} ${styles.stepLabelPending}`}>Build Profile</span>
          </div>

          {/* Step 3 */}
          <div className={styles.stepNode}>
            <div className={styles.stepCirclePending}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                <polyline points="9 12 11 14 15 10" />
              </svg>
            </div>
            <span className={`${styles.stepLabel} ${styles.stepLabelPending}`}>Check Readiness</span>
          </div>

          {/* Step 4 */}
          <div className={styles.stepNode}>
            <div className={styles.stepCirclePending}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
              </svg>
            </div>
            <span className={`${styles.stepLabel} ${styles.stepLabelPending}`}>Evaluate Matches</span>
          </div>

          {/* Step 5 */}
          <div className={styles.stepNode}>
            <div className={styles.stepCirclePending}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                <circle cx="9" cy="7" r="4" />
                <path d="M19 11l2 2 4-4" />
              </svg>
            </div>
            <span className={`${styles.stepLabel} ${styles.stepLabelPending}`}>Review Dispositions</span>
          </div>

          {/* Step 6 */}
          <div className={styles.stepNode}>
            <div className={styles.stepCirclePending}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <rect x="2" y="7" width="20" height="14" rx="2" ry="2" />
                <path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16" />
              </svg>
            </div>
            <span className={`${styles.stepLabel} ${styles.stepLabelPending}`}>Track Opportunities (Phase 2)</span>
          </div>
        </div>
      </section>
    </div>
  );
}
