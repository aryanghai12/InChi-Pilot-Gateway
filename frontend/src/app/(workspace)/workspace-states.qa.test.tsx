/**
 * QA (Harish Pal, Week 5-6): workspace pages must not present a failed or
 * unread API call as a definitive empty result (M6-AC5 "failures are explicit",
 * M10 audit history visibility, ARCHITECTURE.md §7 error/empty states).
 *
 * Keep authentication successful and exercise the workspace data response.
 */
import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/types";

const stub = vi.hoisted(() => ({
  paths: [] as string[],
  respond: (() => Promise.resolve([])) as (path: string) => Promise<unknown>,
}));

vi.mock("@/lib/api/client", () => ({
  apiFetch: (path: string) => {
    stub.paths.push(path);
    return stub.respond(path);
  },
}));

// Pages may read the URL or router; outside the Next.js runtime these hooks return null.
vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), refresh: vi.fn(), back: vi.fn() }),
  usePathname: () => "/",
}));

import MatchingPage from "./matching/page";
import AuditPage from "./audit/page";
import OpportunitiesPage from "./opportunities/page";

function renderPage(Page: React.ComponentType) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Page />
    </QueryClientProvider>,
  );
}

const PAGES = [
  ["matching", MatchingPage, "/api/v1/requirements/", "No Buyer Requirements Available"],
  ["audit", AuditPage, "/api/v1/audit/events/", "No Matching Events"],
  ["opportunities", OpportunitiesPage, "/api/v1/opportunities/", "No Commercial Opportunities Found"],
] as const;

const user = { email: "qa-reviewer@example.test", role: "reviewer" };

describe("workspace pages: a failed request is not shown as an empty result", () => {
  beforeEach(() => {
    stub.paths = [];
  });

  it.each(PAGES)("%s page renders a successful empty response", async (_name, Page, path, emptyTitle) => {
    stub.respond = (called) => Promise.resolve(called === "/api/v1/auth/me/" ? user : []);
    renderPage(Page);
    expect(await screen.findByText(emptyTitle)).toBeInTheDocument();
    expect(stub.paths.some((called) => called.startsWith(path))).toBe(true);
  });

  it.each(PAGES)(
    "%s page does not show its empty state when the API returns 500",
    async (_name, Page, path, emptyTitle) => {
      stub.respond = (called) => {
        if (called === "/api/v1/auth/me/") return Promise.resolve(user);
        if (!called.startsWith(path)) return Promise.resolve([]);
        return Promise.reject(
          new ApiError(500, { code: "internal_error", message: "Synthetic failure", correlation_id: "qa-w6" }),
        );
      };
      renderPage(Page);
      expect(await screen.findByText("Synthetic failure")).toBeInTheDocument();
      expect(screen.queryByText(emptyTitle)).not.toBeInTheDocument();
    },
  );

  it("audit page renders an event from a paginated response", async () => {
    const objectId = "00000000-0000-4000-8000-000000000001";
    stub.respond = (path) =>
      Promise.resolve(path === "/api/v1/auth/me/" ? user : {
        count: 1,
        next: null,
        previous: null,
        results: [
          {
            id: 1,
            action: "create",
            object_type: "supplier",
            object_id: objectId,
            outcome: "success",
            timestamp: "2026-12-03T00:00:00Z",
          },
        ],
      });
    renderPage(AuditPage);
    expect(await screen.findByText(objectId)).toBeInTheDocument();
    expect(screen.queryByText("No Matching Events")).not.toBeInTheDocument();
  });
});
