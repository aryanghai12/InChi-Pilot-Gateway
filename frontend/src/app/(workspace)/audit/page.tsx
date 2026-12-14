"use client";

import React, { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import styles from "./audit.module.css";
import { apiFetch } from "@/lib/api/client";
import {
  AuditEventItem,
  CurrentUser,
  PaginatedResponse,
  ApiError,
} from "@/lib/api/types";
import { StatusBadge } from "@/components/feedback/StatusBadge";
import { EmptyState } from "@/components/feedback/EmptyState";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";
import { Button } from "@/components/forms/Button";

const BUSINESS_OBJECT_TYPES = [
  { value: "supplier", label: "Supplier" },
  { value: "product", label: "Product" },
  { value: "evidenceitem", label: "Evidence Item" },
  { value: "readinessassessment", label: "Readiness Assessment" },
  { value: "assessmentevidence", label: "Assessment Evidence" },
  { value: "buyerrequirement", label: "Buyer Requirement" },
];

const ADMIN_ONLY_OBJECT_TYPES = [
  { value: "login", label: "Login Attempts" },
  { value: "user", label: "User Accounts" },
  { value: "access_control", label: "Access Control (Denied)" },
];

export default function AuditPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const [objectTypeFilter, setObjectTypeFilter] = useState<string>("All");
  const [outcomeFilter, setOutcomeFilter] = useState<string>("All");
  const [actorFilter, setActorFilter] = useState<string>("");
  const [page, setPage] = useState(1);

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

  const isPlatformAdmin = currentUser?.role === "platform_admin";

  const availableObjectTypes = useMemo(() => {
    return isPlatformAdmin
      ? [...BUSINESS_OBJECT_TYPES, ...ADMIN_ONLY_OBJECT_TYPES]
      : BUSINESS_OBJECT_TYPES;
  }, [isPlatformAdmin]);

  const queryString = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(page));
    if (objectTypeFilter !== "All") params.set("object_type", objectTypeFilter);
    if (outcomeFilter !== "All") params.set("outcome", outcomeFilter);
    if (actorFilter.trim()) params.set("actor", actorFilter.trim());
    if (searchTerm.trim()) params.set("search", searchTerm.trim());
    return params.toString();
  }, [page, objectTypeFilter, outcomeFilter, actorFilter, searchTerm]);

  const {
    data: auditPage,
    isLoading,
    isError,
    error,
  } = useQuery<PaginatedResponse<AuditEventItem>>({
    queryKey: ["auditEvents", queryString],
    queryFn: async () => {
      const res = await apiFetch<PaginatedResponse<AuditEventItem> | AuditEventItem[]>(
        `/api/v1/audit/events/?${queryString}`
      );
      if (Array.isArray(res)) {
        return { count: res.length, next: null, previous: null, results: res };
      }
      return res;
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const events = auditPage?.results || [];
  const totalCount = auditPage?.count ?? 0;

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.headerRow}>
        <div>
          <h1 className={styles.title}>Audit History &amp; Traceability</h1>
          <p className={styles.subtitle}>
            Append-only log of material creations, readiness outcomes, requirement gates, and system actions (M10 / SCR-07).
            {!isPlatformAdmin && " Showing business-record events authorized for your role."}
          </p>
        </div>
        <span className={styles.immutablePill} title="M10-AC2: Append-only ledger enforced by application & database trigger">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
            <path d="M7 11V7a5 5 0 0 1 10 0v4" />
          </svg>
          <span>Read-Only Append-Only Ledger</span>
        </span>
      </div>

      {isError && (
        <AlertBanner
          type="error"
          title="Unable to Load Audit Events"
          message={
            error instanceof ApiError
              ? error.message
              : "Failed to query /api/v1/audit/events/. Please try again."
          }
          correlationId={error instanceof ApiError ? error.correlationId : undefined}
        />
      )}

      {/* Filter Toolbar */}
      <div className={styles.toolbarCard}>
        <input
          type="text"
          className={styles.searchInput}
          placeholder="Search by reason, record ID, object type, action, or actor email..."
          value={searchTerm}
          onChange={(e) => {
            setSearchTerm(e.target.value);
            setPage(1);
          }}
        />
        <div className={styles.filterGroup}>
          <select
            className={styles.filterSelect}
            value={objectTypeFilter}
            onChange={(e) => {
              setObjectTypeFilter(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by object type"
          >
            <option value="All">All Record Types</option>
            {availableObjectTypes.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>

          <select
            className={styles.filterSelect}
            value={outcomeFilter}
            onChange={(e) => {
              setOutcomeFilter(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by outcome"
          >
            <option value="All">All Outcomes</option>
            <option value="success">Success</option>
            <option value="failure">Failure</option>
            {isPlatformAdmin && <option value="denied">Denied</option>}
          </select>

          <input
            type="text"
            className={styles.filterSelect}
            style={{ minWidth: "160px" }}
            placeholder="Filter by actor email..."
            value={actorFilter}
            onChange={(e) => {
              setActorFilter(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by actor email"
          />
        </div>
      </div>

      {/* Audit Table */}
      {!isError && (
      <div className={styles.tableCard}>
        {isLoading ? (
          <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
            <LoadingSpinner label="Loading audit history..." />
          </div>
        ) : events.length === 0 ? (
          <EmptyState
            title="No Matching Events"
            guidance="No audit events match your active filters or role scope."
          />
        ) : (
          <table className={styles.table}>
            <thead>
              <tr>
                <th className={styles.th}>Timestamp (UTC / Local)</th>
                <th className={styles.th}>Actor</th>
                <th className={styles.th}>Action</th>
                <th className={styles.th}>Target Record</th>
                <th className={styles.th}>Outcome &amp; Field Changes</th>
              </tr>
            </thead>
            <tbody>
              {events.map((ev) => {
                const changeEntries = ev.changes ? Object.entries(ev.changes) : [];
                return (
                  <tr key={ev.id}>
                    <td className={styles.td} style={{ whiteSpace: "nowrap" }}>
                      <div>{new Date(ev.timestamp).toLocaleDateString()}</div>
                      <div style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                        {new Date(ev.timestamp).toLocaleTimeString()}
                      </div>
                    </td>
                    <td className={styles.td}>
                      <strong>{ev.actor_email || "System / Anonymous"}</strong>
                      {ev.actor_role && (
                        <div style={{ fontSize: "0.72rem", color: "var(--color-text-muted)" }}>
                          {ev.actor_role}
                        </div>
                      )}
                    </td>
                    <td className={styles.td}>
                      <span className={styles.monoId}>{ev.action}</span>
                    </td>
                    <td className={styles.td}>
                      <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", flexWrap: "wrap" }}>
                        <StatusBadge status={ev.object_type} variant="neutral" />
                        <span className={styles.monoId}>{ev.object_id}</span>
                      </div>
                    </td>
                    <td className={styles.td}>
                      {ev.outcome && (
                        <div style={{ marginBottom: "0.25rem" }}>
                          <StatusBadge status={ev.outcome} />
                        </div>
                      )}
                      {ev.reason && (
                        <div style={{ fontSize: "0.78rem", fontStyle: "italic", color: "var(--color-text-main)" }}>
                          &ldquo;{ev.reason}&rdquo;
                        </div>
                      )}
                      {changeEntries.length > 0 && (
                        <div className={styles.diffList}>
                          {changeEntries.map(([field, diff]) => {
                            const beforeVal = diff?.before_display ?? (diff?.before !== undefined && diff?.before !== null ? String(diff.before) : null);
                            const afterVal = diff?.after_display ?? (diff?.after !== undefined && diff?.after !== null ? String(diff.after) : null);
                            return (
                              <div key={field} className={styles.diffItem}>
                                <strong>{field}:</strong>{" "}
                                {beforeVal !== null && <span className={styles.diffBefore}>{beforeVal}</span>}
                                <span className={styles.diffAfter}>{afterVal ?? "—"}</span>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
      )}

      {/* Pagination Bar */}
      {totalCount > 0 && (
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
          <span>
            Showing page {page} ({events.length} of {totalCount} events)
          </span>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <Button
              variant="secondary"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={!auditPage?.previous || page <= 1}
            >
              Previous
            </Button>
            <Button
              variant="secondary"
              onClick={() => setPage((p) => p + 1)}
              disabled={!auditPage?.next}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
