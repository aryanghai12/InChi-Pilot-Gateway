"use client";

import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import styles from "./documents.module.css";
import { fetchAllPages } from "@/lib/api/client";
import { EvidenceItem, Product, Supplier } from "@/lib/api/types";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { EmptyState } from "@/components/feedback/EmptyState";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";
import { StatusBadge } from "@/components/feedback/StatusBadge";

const conditionLabel = (condition: string) => {
  const text = condition.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
};

/** Lists the evidence records (metadata only, D-10). Records are added on the Suppliers screen. */
export default function DocumentsPage() {
  const [searchTerm, setSearchTerm] = useState("");
  const [typeFilter, setTypeFilter] = useState("All");
  const [conditionFilter, setConditionFilter] = useState("All");

  const { data, isLoading, isError } = useQuery({
    queryKey: ["evidenceRegister"],
    queryFn: async () => {
      const [evidence, suppliers, products] = await Promise.all([
        fetchAllPages<EvidenceItem>("/api/v1/evidence/"),
        fetchAllPages<Supplier>("/api/v1/suppliers/"),
        fetchAllPages<Product>("/api/v1/products/"),
      ]);
      const names = new Map<string, string>([
        ...suppliers.map((s) => [s.id || "", s.legal_name] as [string, string]),
        ...products.map((p) => [p.id, p.product_name] as [string, string]),
      ]);
      return evidence.map((item) => ({
        ...item,
        subjectName: names.get(item.subject_id || "") || item.subject_id || "—",
      }));
    },
    staleTime: 30 * 1000,
    retry: false,
  });

  const records = useMemo(() => data ?? [], [data]);
  const types = [...new Set(records.map((r) => r.document_type))].sort();
  const conditions = [...new Set(records.map((r) => r.review_status))].sort();
  const term = searchTerm.trim().toLowerCase();
  const shown = records.filter(
    (r) =>
      (typeFilter === "All" || r.document_type === typeFilter) &&
      (conditionFilter === "All" || r.review_status === conditionFilter) &&
      [r.document_type, r.document_name, r.subjectName, r.evidence_reference, r.lot_number].some((text) =>
        (text || "").toLowerCase().includes(term)
      )
  );
  const count = (subject: string) => records.filter((r) => r.subject_type === subject).length;
  const stat = (value: number) => (isLoading || isError ? "—" : value);

  return (
    <div className={styles.container}>
      <div className={styles.headerRow}>
        <div>
          <h1 className={styles.title}>Evidence Records</h1>
          <p className={styles.subtitle}>
            Every evidence record for suppliers and products. Only the details are stored, never the document itself. Add
            a record on the Suppliers screen.
          </p>
        </div>
      </div>

      <section className={styles.statsGrid} aria-label="Evidence Statistics">
        <div className={styles.statCard}>
          <span className={styles.statLabel}>Evidence Records</span>
          <span className={styles.statValue}>{stat(records.length)}</span>
          <span className={styles.statSubtext}>Suppliers and products together</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>For Suppliers</span>
          <span className={styles.statValue}>{stat(count("supplier"))}</span>
          <span className={styles.statSubtext}>Linked to a supplier</span>
        </div>
        <div className={styles.statCard}>
          <span className={styles.statLabel}>For Products</span>
          <span className={styles.statValue}>{stat(count("product"))}</span>
          <span className={styles.statSubtext}>Linked to one product</span>
        </div>
      </section>

      <div className={styles.toolbarCard}>
        <div className={styles.searchContainer}>
          <input
            type="text"
            aria-label="Search evidence records"
            className={styles.searchInput}
            placeholder="Search by type, name, supplier, product, reference or lot"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
        <div className={styles.filterGroup}>
          <select
            aria-label="Filter by document type"
            className={styles.filterSelect}
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
          >
            <option value="All">All document types</option>
            {types.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by evidence condition"
            className={styles.filterSelect}
            value={conditionFilter}
            onChange={(e) => setConditionFilter(e.target.value)}
          >
            <option value="All">All conditions</option>
            {conditions.map((condition) => (
              <option key={condition} value={condition}>
                {conditionLabel(condition)}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className={styles.mainCard}>
        {isLoading ? (
          <div style={{ padding: "3rem", display: "flex", justifyContent: "center" }}>
            <LoadingSpinner label="Loading evidence records..." />
          </div>
        ) : isError ? (
          <div style={{ padding: "1.5rem" }}>
            <AlertBanner
              type="error"
              title="Evidence Records Could Not Be Loaded"
              message="The server did not answer. Reload the page to try again."
            />
          </div>
        ) : shown.length === 0 ? (
          <EmptyState
            title={records.length === 0 ? "No Evidence Records Yet" : "No Records Match Your Filters"}
            guidance={
              records.length === 0
                ? "Open a supplier on the Suppliers screen and choose Evidence to add the first record."
                : "Clear the search or choose another type or condition."
            }
          />
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className={styles.table}>
              <thead>
                <tr>
                  {["Document", "Supplier or Product", "Reference", "Valid Until", "Test Date", "Lot", "Condition"].map(
                    (heading) => (
                      <th key={heading} className={styles.th}>
                        {heading}
                      </th>
                    )
                  )}
                </tr>
              </thead>
              <tbody>
                {shown.map((r) => (
                  <tr key={r.id}>
                    <td className={styles.td}>
                      <strong>{r.document_type}</strong>
                      {r.document_name && <div>{r.document_name}</div>}
                    </td>
                    <td className={styles.td}>
                      {r.subjectName}
                      <div style={{ color: "var(--color-text-muted)", fontSize: "0.75rem" }}>
                        {r.subject_type === "product" ? "Product" : "Supplier"}
                      </div>
                    </td>
                    <td className={styles.td}>{r.evidence_reference || "—"}</td>
                    <td className={styles.td}>{r.expiry_date || "—"}</td>
                    <td className={styles.td}>{r.test_date || "—"}</td>
                    <td className={styles.td}>{r.lot_number || "—"}</td>
                    <td className={styles.td}>
                      <StatusBadge status={conditionLabel(r.review_status)} variant="info" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
