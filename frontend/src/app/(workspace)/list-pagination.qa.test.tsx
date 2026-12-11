/**
 * QA (Harish Pal, ISSUE-043 tester): every seeded record must be reachable in a list
 * page. The API paginates at PAGE_SIZE=25 (backend/config/settings.py), so with 30
 * suppliers page 1 holds 25 and `next` points at the rest. The page must either show
 * all 30 or offer a control that reaches the remaining 5.
 *
 * Stub fetch so the page and API client both use their normal pagination logic.
 */
import React from "react";
import { afterEach, describe, it, expect, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import SuppliersPage from "./suppliers/page";

const FIRST = "/api/v1/suppliers/";
const NEXT = "/api/v1/suppliers/?page=2";
const SUPPLIERS = Array.from({ length: 30 }, (_, i) => ({
  id: `00000000-0000-4000-8000-${String(i + 1).padStart(12, "0")}`,
  legal_name: `Synthetic Paged Supplier ${String(i + 1).padStart(2, "0")}`,
  country_of_registration: "IN",
  supplier_type: "manufacturer",
  record_status: "draft",
  version: 1,
}));

afterEach(() => vi.unstubAllGlobals());

describe("ISSUE-043: list pages do not hide records beyond the first page", () => {
  it("suppliers page makes all 30 seeded suppliers reachable", async () => {
    const fetchStub = vi.fn(async (input: string) => {
      const url = new URL(input, "http://localhost");
      if (url.pathname !== FIRST) {
        return Response.json({ count: 0, next: null, previous: null, results: [] });
      }
      const pageTwo = url.searchParams.get("page") === "2";
      return Response.json({
        count: SUPPLIERS.length,
        next: pageTwo ? null : NEXT,
        previous: pageTwo ? FIRST : null,
        results: pageTwo ? SUPPLIERS.slice(25) : SUPPLIERS.slice(0, 25),
      });
    });
    vi.stubGlobal("fetch", fetchStub);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <SuppliersPage />
      </QueryClientProvider>,
    );
    await screen.findByText("Synthetic Paged Supplier 01");
    const nextControl =
      screen.queryByRole("button", { name: /next|more|page 2/i }) ?? screen.queryByRole("link", { name: /next|page 2/i });
    if (nextControl) fireEvent.click(nextControl);
    expect(await screen.findByText("Synthetic Paged Supplier 30")).toBeInTheDocument();
    expect(fetchStub).toHaveBeenCalledWith(NEXT, expect.anything());
  });
});
