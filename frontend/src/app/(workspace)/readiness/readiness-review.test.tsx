import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ReadinessPage from "./page";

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

const UNDER_REVIEW_ASSESSMENT = {
  id: "asm-1",
  supplier: "sup-1",
  supplier_name: "Unjha Spice Co.",
  linked_products: ["prod-1"],
  status: "under_review",
  answers: {
    "CR-01": { response: "Unjha Spice Co." },
    "CR-02": { response: "Manufacturer" },
  },
  updated_at: "2026-12-24T10:00:00Z",
};

function mockReadinessFetch() {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url = String(input);
    if (url.includes("/api/v1/auth/me/")) {
      return jsonResponse({ id: "rev-1", email: "reviewer@bncs.local", role: "reviewer" });
    }
    if (url.includes("/api/v1/assessments/asm-1/request-information/")) {
      return jsonResponse({ ...UNDER_REVIEW_ASSESSMENT, status: "information_required" });
    }
    if (url.includes("/api/v1/assessments/asm-1/complete-review/")) {
      return jsonResponse({
        ...UNDER_REVIEW_ASSESSMENT,
        status: "review_complete",
        readiness_outcome: "ready_for_matching",
      });
    }
    if (url.includes("/api/v1/assessments/")) {
      return jsonResponse({
        count: 1,
        next: null,
        previous: null,
        results: [UNDER_REVIEW_ASSESSMENT],
      });
    }
    if (url.includes("/api/v1/suppliers/")) {
      return jsonResponse({ count: 0, next: null, previous: null, results: [] });
    }
    if (url.includes("/api/v1/evidence/")) {
      return jsonResponse({ count: 0, next: null, previous: null, results: [] });
    }
    return jsonResponse({});
  });
}

describe("Readiness Reviewer decision request bodies", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("sends request_notes to request-information/", async () => {
    const fetchSpy = mockReadinessFetch();

    renderWithQuery(<ReadinessPage />);

    const openBtn = await screen.findByRole("button", { name: "Open Assessment" });
    fireEvent.click(openBtn);

    const decisionTab = await screen.findByRole("button", { name: /Reviewer Decision/i });
    fireEvent.click(decisionTab);

    const selects = await screen.findAllByRole("combobox");
    const actionSelect = selects.find((el) =>
      Array.from((el as HTMLSelectElement).options).some((opt) => opt.value === "request_info")
    ) as HTMLSelectElement;
    expect(actionSelect).toBeDefined();
    fireEvent.change(actionSelect, { target: { value: "request_info" } });

    const notesBox = screen.getByPlaceholderText(/All mandatory baseline criteria verified/i);
    fireEvent.change(notesBox, { target: { value: "Please attach updated certificate." } });

    const submitBtn = screen.getByRole("button", { name: "Request Clarification" });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      const call = fetchSpy.mock.calls.find(([input]) =>
        String(input).includes("/api/v1/assessments/asm-1/request-information/")
      );
      expect(call).toBeDefined();
      const body = JSON.parse(String(call?.[1]?.body ?? "{}"));
      expect(body).toEqual({
        request_notes: "Please attach updated certificate.",
      });
    });
  });

  it("sends readiness_outcome and reviewer_notes to complete-review/", async () => {
    const fetchSpy = mockReadinessFetch();

    renderWithQuery(<ReadinessPage />);

    const openBtn = await screen.findByRole("button", { name: "Open Assessment" });
    fireEvent.click(openBtn);

    const decisionTab = await screen.findByRole("button", { name: /Reviewer Decision/i });
    fireEvent.click(decisionTab);

    const notesBox = await screen.findByPlaceholderText(/All mandatory baseline criteria verified/i);
    fireEvent.change(notesBox, { target: { value: "All mandatory criteria verified." } });

    const submitBtn = screen.getByRole("button", { name: "Record Assessment Outcome" });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      const call = fetchSpy.mock.calls.find(([input]) =>
        String(input).includes("/api/v1/assessments/asm-1/complete-review/")
      );
      expect(call).toBeDefined();
      const body = JSON.parse(String(call?.[1]?.body ?? "{}"));
      expect(body).toEqual({
        readiness_outcome: "ready_for_matching",
        reviewer_notes: "All mandatory criteria verified.",
      });
    });
  });

  it("displays information_request_notes in the clarification banner", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/assessments/")) {
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              ...UNDER_REVIEW_ASSESSMENT,
              status: "information_required",
              information_request_notes: "Upload signed phytosanitary certificate.",
            },
          ],
        });
      }
      return jsonResponse({ count: 0, next: null, previous: null, results: [] });
    });

    renderWithQuery(<ReadinessPage />);

    const openBtn = await screen.findByRole("button", { name: "Open Assessment" });
    fireEvent.click(openBtn);

    expect(await screen.findByText("Upload signed phytosanitary certificate.")).toBeDefined();
  });

  it("shows submission fieldError reasons when submit/ is refused", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/assessments/asm-1/submit/")) {
        return jsonResponse(
          {
            code: "submission_gate_failed",
            message: "Assessment failed Section 6.1 submission gate criteria.",
            field_errors: {
              submission: ["CR-08 requires a linked evidence record ID."],
            },
          },
          400
        );
      }
      if (url.includes("/api/v1/assessments/")) {
        const answers: Record<string, { response: string; is_limitation_declared?: boolean }> = {};
        for (let i = 1; i <= 18; i++) {
          const id = `CR-${String(i).padStart(2, "0")}`;
          answers[id] =
            id === "CR-18"
              ? { response: "Confirmed", is_limitation_declared: true }
              : { response: "Yes" };
        }
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [{ ...UNDER_REVIEW_ASSESSMENT, status: "draft", answers }],
        });
      }
      return jsonResponse({ count: 0, next: null, previous: null, results: [] });
    });

    renderWithQuery(<ReadinessPage />);

    const openBtn = await screen.findByRole("button", { name: "Open Assessment" });
    fireEvent.click(openBtn);

    const submitBtn = await screen.findByRole("button", { name: /Submit for Review/i });
    fireEvent.click(submitBtn);

    expect(
      await screen.findByText(/CR-08 requires a linked evidence record ID\./i)
    ).toBeDefined();
  });

  it("displays non-blocking evidence_warnings banner when returned by API (APR-47 / NEW-49)", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/assessments/")) {
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              ...UNDER_REVIEW_ASSESSMENT,
              status: "draft",
              evidence_warnings: [
                {
                  criterion_id: "CR-13",
                  document_name: "Optional Lab Report",
                  message: "Document is expired (non-blocking warning).",
                },
              ],
            },
          ],
        });
      }
      return jsonResponse({ count: 0, next: null, previous: null, results: [] });
    });

    renderWithQuery(<ReadinessPage />);

    const openBtn = await screen.findByRole("button", { name: "Open Assessment" });
    fireEvent.click(openBtn);

    expect(await screen.findByText("Evidence Warnings (Non-blocking)")).toBeDefined();
    expect(
      await screen.findByText(/CR-13 — Optional Lab Report — Document is expired/i)
    ).toBeDefined();
  });

  it("shows complete-review field_errors verbatim for APR-47 checks (NEW-44 / NEW-49)", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "rev-1", email: "reviewer@bncs.local", role: "reviewer" });
      }
      if (url.includes("/api/v1/assessments/asm-1/complete-review/")) {
        return jsonResponse(
          {
            code: "validation_error",
            message: "Readiness checks failed.",
            field_errors: {
              readiness_outcome: ["CR-05 must be answered before Ready for Matching."],
            },
          },
          400
        );
      }
      if (url.includes("/api/v1/assessments/")) {
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [UNDER_REVIEW_ASSESSMENT],
        });
      }
      return jsonResponse({ count: 0, next: null, previous: null, results: [] });
    });

    renderWithQuery(<ReadinessPage />);

    const openBtn = await screen.findByRole("button", { name: "Open Assessment" });
    fireEvent.click(openBtn);

    const decisionTab = await screen.findByRole("button", { name: /Reviewer Decision/i });
    fireEvent.click(decisionTab);

    const notesBox = await screen.findByPlaceholderText(/All mandatory baseline criteria verified/i);
    fireEvent.change(notesBox, { target: { value: "Attempting Ready for Matching" } });

    const submitBtn = screen.getByRole("button", { name: "Record Assessment Outcome" });
    fireEvent.click(submitBtn);

    expect(
      await screen.findByText(/CR-05 must be answered before Ready for Matching\./i)
    ).toBeDefined();
  });
});
