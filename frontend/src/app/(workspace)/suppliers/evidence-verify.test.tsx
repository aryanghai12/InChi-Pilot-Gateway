import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SuppliersPage from "./page";

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Evidence condition recording (APR-19)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("shows current condition, starts unselected, and sends no request when submitting without a choice", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/suppliers/")) {
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: "sup-1",
              supplier_id: "sup-1",
              legal_name: "Unjha Spice Co.",
              supplier_type: "Manufacturer",
              country_of_registration: "IN",
              record_status: "Complete",
              version: 1,
            },
          ],
        });
      }
      if (url.includes("/api/v1/products/")) {
        return jsonResponse({ count: 0, next: null, previous: null, results: [] });
      }
      if (url.includes("/api/v1/evidence/?")) {
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: "evd-1",
              evidence_id: "evd-1",
              subject_type: "supplier",
              subject_id: "sup-1",
              document_type: "PHYTOSANITARY_CERTIFICATE",
              document_name: "Phyto Cert 2026",
              evidence_reference: "PHY-001",
              presence_status: "Provided",
              review_status: "official_source_checked",
            },
          ],
        });
      }
      return jsonResponse({});
    });

    renderWithQuery(<SuppliersPage />);

    // Open supplier drawer via Manage button
    const manageBtn = await screen.findByRole("button", { name: "Manage" });
    fireEvent.click(manageBtn);

    // Switch to Evidence tab
    const evidenceTab = await screen.findByRole("button", { name: /Evidence/i });
    fireEvent.click(evidenceTab);

    // Open Record Condition modal
    const recordBtn = await screen.findByRole("button", { name: "Record Condition" });
    fireEvent.click(recordBtn);

    const conditionSelect = (await screen.findByLabelText(/^Evidence Condition/i)) as HTMLSelectElement;
    expect(conditionSelect.value).toBe("");
    expect(screen.getAllByText(/official_source_checked/i).length).toBeGreaterThanOrEqual(1);

    // Fill reason without selecting a condition and submit the form
    const reasonBox = screen.getByLabelText(/Reason/i);
    fireEvent.change(reasonBox, { target: { value: "Checked on portal" } });
    const form = conditionSelect.closest("form");
    expect(form).not.toBeNull();
    fireEvent.submit(form!);

    await waitFor(() => {
      expect(screen.getByText("Please select an evidence condition.")).toBeDefined();
    });

    const verifyCalls = fetchSpy.mock.calls.filter(([input]) => String(input).includes("/verify/"));
    expect(verifyCalls).toHaveLength(0);
  });
});
