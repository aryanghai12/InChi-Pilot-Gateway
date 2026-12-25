import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import DashboardPage from "./page";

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

describe("Dashboard historical readiness outcomes (NEW-35 / APR-17)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("shows readiness_outcomes_history in a separate labelled section without adding to current counts", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/dashboard/summary/")) {
        return jsonResponse({
          generated_at: "2026-12-25T10:00:00Z",
          total_suppliers: 4,
          suppliers_by_status: { draft: 1, complete: 3, archived: 0 },
          total_products: 3,
          assessments_needing_review: 1,
          assessments_by_state: {
            draft: 0,
            submitted: 1,
            under_review: 0,
            information_required: 0,
            review_complete: 5,
          },
          readiness_outcomes: {
            ready_for_matching: 2,
            information_required: 1,
            not_currently_eligible: 0,
          },
          readiness_outcomes_history: {
            ready_for_matching: 1,
            information_required: 3,
            not_currently_eligible: 2,
          },
          open_requirements: 2,
          requirements_by_status: { draft: 1, ready: 1, closed: 0 },
          work_queue: [],
        });
      }
      return jsonResponse({});
    });

    renderWithQuery(<DashboardPage />);

    // Current counts stay strictly from readiness_outcomes (2 + 1 + 0 = 3, NOT 9)
    expect(await screen.findByText("3 products with a completed review")).toBeDefined();

    const currentReadyLabel = screen.getAllByText("Ready for Matching")[0];
    const currentInfoLabel = screen.getAllByText("Information Required")[0];
    const currentNotEligibleLabel = screen.getAllByText("Not Currently Eligible")[0];
    expect(currentReadyLabel.parentElement?.textContent).toContain("2");
    expect(currentInfoLabel.parentElement?.textContent).toContain("1");
    expect(currentNotEligibleLabel.parentElement?.textContent).toContain("0");

    // Historical counts appear in their own labelled section, each paired with its label
    const historySection = await screen.findByRole("region", {
      name: "Historical Readiness Outcomes",
    });
    expect(within(historySection).getByText("6 earlier product outcomes")).toBeDefined();
    expect(
      within(historySection).getByText(
        (_content, el) => el?.tagName === "DIV" && el.textContent?.replace(/\s+/g, " ").trim() === "1 Ready for Matching"
      )
    ).toBeDefined();
    expect(
      within(historySection).getByText(
        (_content, el) => el?.tagName === "DIV" && el.textContent?.replace(/\s+/g, " ").trim() === "3 Information Required"
      )
    ).toBeDefined();
    expect(
      within(historySection).getByText(
        (_content, el) => el?.tagName === "DIV" && el.textContent?.replace(/\s+/g, " ").trim() === "2 Not Currently Eligible"
      )
    ).toBeDefined();
    expect(
      within(historySection).getByText(/Kept separate from current counts above \(APR-17\)/i)
    ).toBeDefined();
  });
});
