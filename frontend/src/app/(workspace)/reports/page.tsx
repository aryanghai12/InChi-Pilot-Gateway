"use client";

import React, { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import styles from "./reports.module.css";
import { apiFetch } from "@/lib/api/client";
import { AuditEventItem, CurrentUser, ApiError, PaginatedResponse } from "@/lib/api/types";
import { EmptyState } from "@/components/feedback/EmptyState";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";
import { Button } from "@/components/forms/Button";

function getDateFromForPeriod(period: "7d" | "30d" | "all"): string | null {
  if (period === "all") return null;
  const days = period === "7d" ? 7 : 30;
  const date = new Date();
  date.setUTCDate(date.getUTCDate() - days);
  return date.toISOString().slice(0, 10);
}

export default function ReportsPage() {
  const [period, setPeriod] = useState<"7d" | "30d" | "all">("30d");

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

  const dateFrom = useMemo(() => getDateFromForPeriod(period), [period]);

  const {
    data: auditResponse,
    isLoading,
    isError,
    error,
  } = useQuery<PaginatedResponse<AuditEventItem>>({
    queryKey: ["auditReports", period],
    queryFn: async () => {
      const qs = dateFrom ? `?date_from=${encodeURIComponent(dateFrom)}` : "";
      const res = await apiFetch<PaginatedResponse<AuditEventItem> | AuditEventItem[]>(
        `/api/v1/audit/events/${qs}`
      );
      if (Array.isArray(res)) {
        return { count: res.length, next: null, previous: null, results: res };
      }
      return res;
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const auditEvents = auditResponse?.results || [];
  const totalCount = auditResponse?.count;
  const isAdmin = currentUser?.role === "platform_admin";
  const exportScopeLabel = isAdmin ? "Full System Audit CSV" : "Business Record Activity CSV";

  const handleExportCSV = () => {
    // A leading = + - @, tab or return can run as a formula when a spreadsheet opens the file.
    const cell = (value: string) => `"${value.replace(/^[=+\-@\t\r]/, "'$&").replace(/"/g, '""')}"`;
    const rows = auditEvents.map((e) =>
      [
        e.timestamp || "",
        e.event_type || e.action || "",
        e.user_email || e.actor_email || "",
        e.summary || e.reason || "",
      ]
        .map(cell)
        .join(",")
    );
    const csv = ["Timestamp,Event Type,Actor,Description", ...rows].join("\n");

    // A Blob, because a data: address cuts the file at the first "#".
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", `inchi_activity_report_${period}_page1.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.headerRow}>
        <div>
          <h1 className={styles.title}>Reports &amp; Insights</h1>
          <p className={styles.subtitle}>
            Platform activity reporting and append-only audit trail (enforced by application policy and database trigger).
          </p>
        </div>
        <div className={styles.headerActions}>
          <Button variant="secondary" onClick={handleExportCSV} disabled={auditEvents.length === 0}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="7 10 12 15 17 10" />
              <line x1="12" y1="15" x2="12" y2="3" />
            </svg>
            Export {exportScopeLabel}
          </Button>
        </div>
      </div>

      {isError && (
        <AlertBanner
          type="error"
          title="Unable to Load Report Data"
          message={
            error instanceof ApiError
              ? error.message
              : "Failed to retrieve audit events from /api/v1/audit/events/."
          }
          correlationId={error instanceof ApiError ? error.correlationId : undefined}
        />
      )}

      {/* KPI Stats Grid */}
      <section className={styles.statsGrid} aria-label="Key Performance Indicators">
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Audit Trail Mode</span>
          <span className={styles.statValue}>Append-Only</span>
          <span className={styles.statSubtext}>Read-only API &amp; DB immutability trigger</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Events Recorded</span>
          <span className={styles.statValue}>
            {isLoading || isError || totalCount === undefined ? "—" : totalCount}
          </span>
          <span className={styles.statSubtext}>
            {isAdmin ? "All system & business events" : "Business record activity"}
          </span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Period Scope</span>
          <span className={styles.statValue}>
            {period === "7d" ? "7 Days" : period === "30d" ? "30 Days" : "All Time"}
          </span>
          <span className={styles.statSubtext}>Reporting window</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Governance Mode</span>
          <span className={styles.statValue}>Human-in-Loop</span>
          <span className={styles.statSubtext}>No autonomous AI approvals</span>
        </div>
      </section>

      {/* Main Ledger Card */}
      <div className={styles.mainCard}>
        <div className={styles.cardHeader}>
          <div>
            <h2 className={styles.cardTitle}>Activity &amp; Audit Log</h2>
            {auditResponse?.next && (
              <span style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                Showing first 25 events for this period (CSV export covers current page).
              </span>
            )}
          </div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button
              type="button"
              className={styles.exportBtn}
              onClick={() => setPeriod("7d")}
              style={{ fontWeight: period === "7d" ? 600 : 400 }}
            >
              7D
            </button>
            <button
              type="button"
              className={styles.exportBtn}
              onClick={() => setPeriod("30d")}
              style={{ fontWeight: period === "30d" ? 600 : 400 }}
            >
              30D
            </button>
            <button
              type="button"
              className={styles.exportBtn}
              onClick={() => setPeriod("all")}
              style={{ fontWeight: period === "all" ? 600 : 400 }}
            >
              All
            </button>
          </div>
        </div>

        {isLoading ? (
          <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
            <LoadingSpinner label="Loading audit and report data..." />
          </div>
        ) : auditEvents.length === 0 ? (
          <EmptyState
            title="No Activity Logged"
            guidance="Material supplier onboarding, assessment reviews, and requirement transitions will appear here."
          />
        ) : (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.875rem" }}>
            <thead>
              <tr style={{ background: "var(--color-bg-subtle)", textAlign: "left" }}>
                <th style={{ padding: "0.75rem 1rem", borderBottom: "1px solid var(--color-border)" }}>Timestamp</th>
                <th style={{ padding: "0.75rem 1rem", borderBottom: "1px solid var(--color-border)" }}>Event</th>
                <th style={{ padding: "0.75rem 1rem", borderBottom: "1px solid var(--color-border)" }}>Actor</th>
                <th style={{ padding: "0.75rem 1rem", borderBottom: "1px solid var(--color-border)" }}>Details</th>
              </tr>
            </thead>
            <tbody>
              {auditEvents.map((e, idx) => (
                <tr key={e.id || `event-${idx}`} style={{ borderBottom: "1px solid var(--color-border-subtle)" }}>
                  <td style={{ padding: "0.75rem 1rem", fontFamily: "var(--font-family-mono)", fontSize: "0.75rem" }}>
                    {e.timestamp ? new Date(e.timestamp).toLocaleString() : "—"}
                  </td>
                  <td style={{ padding: "0.75rem 1rem", fontWeight: 600 }}>{e.event_type || e.action || "Log Event"}</td>
                  <td style={{ padding: "0.75rem 1rem" }}>{e.user_email || e.actor_email || "System"}</td>
                  <td style={{ padding: "0.75rem 1rem", color: "var(--color-text-muted)" }}>{e.summary || e.reason || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
