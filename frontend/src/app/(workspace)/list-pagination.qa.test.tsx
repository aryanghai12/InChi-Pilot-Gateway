/**
 * QA (Harish Pal, ISSUE-043 tester): every seeded record must be reachable in a list
 * page. The API paginates at PAGE_SIZE=25 (backend/config/settings.py), so with 30
 * suppliers page 1 holds 25 and `next` points at the rest. The page must either show
 * all 30 or offer a control that reaches the remaining 5.
 *
 * apiFetch is a plain stub at the module boundary; the page itself is unchanged.
 */
import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const SUPPLIERS = Array.from({ length: 30 }, (_, i) => ({
  id: `00000000-0000-4000-8000-${String(i + 1).padStart(12, "0")}`,
  legal_name: `Synthetic Paged Supplier ${String(i + 1).padStart(2, "0")}`,
  country_of_registration: "IN",
  supplier_type: "manufacturer",
  record_status: "draft",
  version: 1,
}));

const stub = vi.hoisted(() => ({ paths: [] as string[] }));

vi.mock("@/lib/api/client", () => ({
  apiFetch: (path: string) => {
    stub.paths.push(path);
    if (path.startsWith("/api/v1/suppliers/")) {
      const page2 = path.includes("page=2");
      return Promise.resolve({
        count: 30,
        next: page2 ? null : "/api/v1/suppliers/?page=2",
        previous: page2 ? "/api/v1/suppliers/" : null,
        results: page2 ? SUPPLIERS.slice(25) : SUPPLIERS.slice(0, 25),
      });
    }
    return Promise.resolve({ count: 0, next: null, previous: null, results: [] });
  },
}));

import SuppliersPage from "./suppliers/page";

describe("ISSUE-043: list pages do not hide records beyond the first page", () => {
  it("suppliers page makes all 30 seeded suppliers reachable", async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <SuppliersPage />
      </QueryClientProvider>,
    );
    await waitFor(() => expect(screen.getByText("Synthetic Paged Supplier 01")).toBeInTheDocument());
    const lastVisible = screen.queryByText("Synthetic Paged Supplier 30") !== null;
    const nextControl =
      screen.queryByRole("button", { name: /next|more|page 2/i }) ?? screen.queryByRole("link", { name: /next|page 2/i });
    expect(lastVisible || nextControl !== null).toBe(true);
  });
});
