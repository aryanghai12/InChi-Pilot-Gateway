/**
 * QA (Harish Pal, Week 5-6): workspace pages must not present a failed or
 * unread API call as a definitive empty result (M6-AC5 "failures are explicit",
 * M10 audit history visibility, ARCHITECTURE.md §7 error/empty states).
 *
 * apiFetch is replaced by a plain stub at the module boundary; the pages are
 * unchanged. Failing cases are product finding W6-F01 in docs/qa/defects.md.
 */
import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/types";

const stub = vi.hoisted(() => ({
  paths: [] as string[],
  respond: (() => Promise.resolve([])) as () => Promise<unknown>,
}));

vi.mock("@/lib/api/client", () => ({
  apiFetch: (path: string) => {
    stub.paths.push(path);
    return stub.respond();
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

async function settled() {
  await waitFor(() => expect(stub.paths.length).toBeGreaterThan(0));
  await waitFor(() => expect(screen.queryByText(/loading/i)).not.toBeInTheDocument());
}

const PAGES = [
  // Matching: main calls /matching/runs/ directly; the M6/M7 desk in PR #113 first loads
  // /requirements/ and requests runs per selected requirement. Either is a documented entry point.
  ["matching", MatchingPage, ["/api/v1/matching/runs/", "/api/v1/requirements/"], "No Matching Runs Initiated"],
  ["audit", AuditPage, ["/api/v1/audit/events/"], "No Audit Records"],
  ["opportunities", OpportunitiesPage, ["/api/v1/opportunities/"], "No Commercial Opportunities"],
] as const;

describe("workspace pages: a failed request is not shown as an empty result", () => {
  beforeEach(() => {
    stub.paths = [];
  });

  it.each(PAGES)("%s page requests its documented resource endpoint", async (_name, Page, path) => {
    stub.respond = () => Promise.resolve([]);
    renderPage(Page);
    await settled();
    // Other calls (e.g. /auth/me/) and query strings such as ?page=1 are allowed.
    expect(stub.paths.some((called) => path.some((endpoint) => called.startsWith(endpoint)))).toBe(true);
  });

  it.each(PAGES)(
    "%s page does not show its empty state when the API returns 500",
    async (_name, Page, _path, emptyTitle) => {
      stub.respond = () =>
        Promise.reject(
          new ApiError(500, { code: "internal_error", message: "Synthetic failure", correlation_id: "qa-w6" }),
        );
      renderPage(Page);
      await settled();
      expect(screen.queryByText(emptyTitle)).not.toBeInTheDocument();
    },
  );

  it("audit page does not claim 'No Audit Records' when the API returns events", async () => {
    stub.respond = () =>
      Promise.resolve({
        count: 1,
        next: null,
        previous: null,
        results: [
          {
            id: 1,
            action: "create",
            object_type: "supplier",
            object_id: "00000000-0000-4000-8000-000000000001",
            outcome: "success",
            timestamp: "2026-12-03T00:00:00Z",
          },
        ],
      });
    renderPage(AuditPage);
    await settled();
    expect(screen.queryByText("No Audit Records")).not.toBeInTheDocument();
  });
});
