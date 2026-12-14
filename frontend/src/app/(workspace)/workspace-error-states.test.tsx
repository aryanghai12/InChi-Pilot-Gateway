import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import AuditPage from "./audit/page";
import OpportunitiesPage from "./opportunities/page";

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

describe("Audit and Opportunities error vs. empty states", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("Audit shows error banner without empty state on HTTP 500", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "admin@bncs.local", role: "platform_admin" });
      }
      if (url.includes("/api/v1/audit/events/")) {
        return jsonResponse({ code: "server_error", message: "Audit backend failed." }, 500);
      }
      return jsonResponse({});
    });

    renderWithQuery(<AuditPage />);

    await waitFor(() => {
      expect(screen.getByText("Unable to Load Audit Events")).toBeDefined();
    });
    expect(screen.queryByText("No Matching Events")).toBeNull();
  });

  it("Audit shows empty state only after a successful zero-record response", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/audit/events/")) {
        return jsonResponse({ count: 0, next: null, previous: null, results: [] });
      }
      return jsonResponse({});
    });

    renderWithQuery(<AuditPage />);

    await waitFor(() => {
      expect(screen.getByText("No Matching Events")).toBeDefined();
    });
    expect(screen.queryByText("Unable to Load Audit Events")).toBeNull();
  });

  it("Audit renders events from a successful populated response", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "admin@bncs.local", role: "platform_admin" });
      }
      if (url.includes("/api/v1/audit/events/")) {
        return jsonResponse({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: "ev-1",
              timestamp: "2026-12-10T10:00:00Z",
              actor_email: "analyst@bncs.local",
              actor_role: "commercial_analyst",
              action: "create",
              object_type: "supplier",
              object_id: "SUP-001",
              outcome: "success",
              reason: "Initial registration",
              changes: {},
            },
          ],
        });
      }
      return jsonResponse({});
    });

    renderWithQuery(<AuditPage />);

    await waitFor(() => {
      expect(screen.getByText("SUP-001")).toBeDefined();
    });
    expect(screen.getByText("analyst@bncs.local")).toBeDefined();
    expect(screen.queryByText("No Matching Events")).toBeNull();
  });

  it("Opportunities shows error state without empty state on HTTP 500", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/opportunities/")) {
        return jsonResponse({ code: "server_error", message: "Opportunities API failed." }, 500);
      }
      return jsonResponse({});
    });

    renderWithQuery(<OpportunitiesPage />);

    await waitFor(() => {
      expect(screen.getByText("Opportunities API failed.")).toBeDefined();
    });
    expect(screen.queryByText("No Commercial Opportunities Found")).toBeNull();
  });

  it("Opportunities shows empty state only after a successful zero-record response", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me/")) {
        return jsonResponse({ id: "u1", email: "analyst@bncs.local", role: "commercial_analyst" });
      }
      if (url.includes("/api/v1/opportunities/")) {
        return jsonResponse({ count: 0, next: null, previous: null, results: [] });
      }
      return jsonResponse({});
    });

    renderWithQuery(<OpportunitiesPage />);

    await waitFor(() => {
      expect(screen.getByText("No Commercial Opportunities Found")).toBeDefined();
    });
    expect(screen.queryByText("Opportunities API failed.")).toBeNull();
  });
});
