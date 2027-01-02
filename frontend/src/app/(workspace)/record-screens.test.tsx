import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import DocumentsPage from "./documents/page";
import MatchingPage from "./matching/page";
import ProductsPage from "./products/page";
import ReadinessPage from "./readiness/page";
import RequirementsPage from "./requirements/page";
import SuppliersPage from "./suppliers/page";

vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams() }));

// Records are written as the API returns them: lower-case codes and decimal strings.
const SUPPLIER = {
  id: "sup-1",
  legal_name: "Unjha Spice Co.",
  supplier_type: "merchant_exporter",
  country_of_registration: "IN",
  record_status: "draft",
  address: "Plot 4, Unjha",
  contact_name: "A. Patel",
  contact_email: "patel@example.test",
  contact_phone: "",
  version: 3,
};
const PRODUCT = {
  id: "prd-1",
  supplier: "sup-1",
  supplier_name: "Unjha Spice Co.",
  product_name: "Cumin Seeds 99%",
  product_category: "AGRICULTURE_FOOD",
  product_type_code: "CUMIN_SEEDS",
  moq_value: "5.00",
  moq_unit: "METRIC_TONNE",
  price_min: "1500.00",
  price_max: "1800.00",
  currency: "USD",
  price_basis: "FOB",
  price_unit: "METRIC_TONNE",
  capacity_quantity: "40.00",
  capacity_unit: "METRIC_TONNE",
  capacity_period: "MONTH",
  lead_time_value: 15,
  lead_time_unit: "DAYS",
  product_name_zh: "孜然",
  translation_status: "reviewed",
  declared_attributes: {},
  version: 2,
};
const REQUIREMENT = {
  requirement_id: "req-1",
  buyer_organisation_name: "Shanghai Food Trading",
  requirement_title: "Cumin lot",
  product_category_id: "AGRICULTURE_FOOD",
  product_type_code: "CUMIN_SEEDS",
  quantity_value: "20.00",
  quantity_unit: "METRIC_TONNE",
  order_frequency: "one_off",
  currency_code: "USD",
  price_basis: "FOB",
  price_unit: "METRIC_TONNE",
  delivery_location: "Shanghai",
  required_lead_time_value: 30,
  required_lead_time_unit: "DAYS",
  mandatory_criteria: [{ id: "m-1", name: "Whole seed" }],
  preferred_criteria: [],
  required_evidence: [{ id: "ev-1", evidence_type: "TEST_REPORT", classification: "mandatory", note: "kept" }],
  requirement_status: "draft",
  completeness_status: "Complete",
  matching_ready: true,
  blocking_reasons: [],
  version: 4,
};
const EVIDENCE = {
  id: "evd-1",
  subject_type: "product",
  subject_id: "prd-1",
  document_type: "Test Report",
  document_name: "Lab report",
  evidence_reference: "LAB-1",
  test_date: "2026-12-20",
  lot_number: "LOT-7",
  review_status: "self_declared",
  presence_status: "provided",
};
const ATTRIBUTES = [
  { key: "spec.packaging_type", label: "Packaging type", codes: ["BAG"], unit: "", operators: ["equals", "in"] },
];

interface Sent {
  method: string;
  url: string;
  body: Record<string, unknown>;
}

function mockApi(options: { role?: string; dictionary?: boolean; runs?: unknown[]; empty?: boolean } = {}) {
  const sent: Sent[] = [];
  const list = (items: unknown[]) => ({
    count: options.empty ? 0 : items.length,
    next: null,
    previous: null,
    results: options.empty ? [] : items,
  });
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = String(input);
    const method = init?.method || "GET";
    const reply = (body: unknown) =>
      new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
    if (method !== "GET") {
      const body = JSON.parse(String(init?.body || "{}"));
      sent.push({ method, url, body });
      return reply({ ...SUPPLIER, ...PRODUCT, ...REQUIREMENT, ...body });
    }
    if (url.includes("/auth/me/")) return reply({ id: "u1", email: "u@example.test", role: options.role || "commercial_analyst" });
    if (url.includes("/dictionary-attributes/"))
      return reply({ enabled: Boolean(options.dictionary), dictionary_version: "", attributes: options.dictionary ? ATTRIBUTES : [] });
    if (url.includes("/suppliers/")) return reply(list([SUPPLIER]));
    if (url.includes("/products/")) return reply(list([PRODUCT]));
    if (url.includes("/requirements/")) return reply(list([REQUIREMENT]));
    if (url.includes("subject_type=supplier")) return reply(list([]));
    if (url.includes("/evidence/")) return reply(list([EVIDENCE]));
    if (url.includes("/matching/runs/")) return reply(list(options.runs || []));
    return reply(list([]));
  });
  return sent;
}

function show(page: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{page}</QueryClientProvider>);
}

const press = async (name: string | RegExp) => fireEvent.click(await screen.findByRole("button", { name }));
const type = (label: string | RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });

describe("Record screens against API-shaped data", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    document.cookie = "csrftoken=test-token";
  });

  it("M2-AC2: an Analyst can edit a draft supplier; the PATCH carries the version and no status", async () => {
    const sent = mockApi();
    show(<SuppliersPage />);
    expect(await screen.findByText("Unjha Spice Co.")).toBeDefined();
    expect(screen.getAllByText("Draft").length).toBeGreaterThan(0);
    await press("Edit");
    fireEvent.change(screen.getByDisplayValue("Unjha Spice Co."), { target: { value: "Unjha Spice Exports" } });
    fireEvent.change(screen.getByDisplayValue("A. Patel"), { target: { value: "" } });
    await press("Save Changes");
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0].method).toBe("PATCH");
    expect(sent[0].url).toContain("/api/v1/suppliers/sup-1/");
    expect(sent[0].body).toMatchObject({
      legal_name: "Unjha Spice Exports",
      supplier_type: "merchant_exporter",
      contact_name: "",
      version: 3,
    });
    expect(sent[0].body).not.toHaveProperty("record_status");
  });

  it("offers a Reviewer no supplier edit", async () => {
    mockApi({ role: "reviewer" });
    show(<SuppliersPage />);
    await screen.findByText("Unjha Spice Co.");
    await waitFor(() => expect(screen.queryByRole("button", { name: "Edit" })).toBeNull());
  });

  it("NEW-40: evidence can be recorded for a product with a test date and lot", async () => {
    const sent = mockApi();
    show(<SuppliersPage />);
    await press("Manage");
    await press(/^Evidence/);
    expect(await screen.findByText(/Lot: LOT-7/)).toBeDefined();
    await press(/Evidence Reference|Add Evidence|Record Evidence/);
    type(/^Evidence For/, "prd-1");
    type(/^Document Reference|^Evidence Reference|^Reference/, "LAB-2");
    type(/^Test Date/, "2026-12-21");
    type(/^Tested Lot/, "LOT-8");
    fireEvent.submit(screen.getByLabelText(/^Evidence For/).closest("form")!);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0].body).toMatchObject({
      subject_type: "product",
      subject_id: "prd-1",
      test_date: "2026-12-21",
      lot_number: "LOT-8",
    });
  });

  it("M3-AC1: editing a product keeps its price unit, capacity and reviewed translation", async () => {
    const sent = mockApi();
    show(<ProductsPage />);
    await screen.findByText("Cumin Seeds 99%");
    await press(/Specs|Details|View/);
    await press("Edit Product");
    expect(screen.queryByLabelText("Packaging type")).toBeNull();
    type(/^Lead Time/, "20");
    fireEvent.submit(screen.getByLabelText(/^Lead Time/).closest("form")!);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]).toMatchObject({
      method: "PATCH",
      body: {
        price_unit: "METRIC_TONNE",
        capacity_quantity: "40.00",
        capacity_period: "MONTH",
        lead_time_value: 20,
        translation_status: "reviewed",
        version: 2,
      },
    });
    expect(sent[0].body).not.toHaveProperty("declared_attributes");
  });

  it("NEW-54: dictionary inputs appear only when the server says they are active", async () => {
    const sent = mockApi({ dictionary: true });
    show(<ProductsPage />);
    await screen.findByText("Cumin Seeds 99%");
    await press(/Specs|Details|View/);
    await press("Edit Product");
    fireEvent.change(await screen.findByLabelText("Packaging type"), { target: { value: "BAG" } });
    fireEvent.submit(screen.getByLabelText("Packaging type").closest("form")!);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0].body.declared_attributes).toEqual({ "spec.packaging_type": { value: "BAG" } });
  });

  it("M5-AC2: a draft requirement can be promoted and edited, and stored criteria are sent back unchanged", async () => {
    const sent = mockApi();
    show(<RequirementsPage />);
    fireEvent.click(await screen.findByText("Cumin lot"));
    if (!screen.queryByRole("button", { name: "Edit Requirement" })) await press(/View|Details|Manage|Inspect/);
    expect(screen.getByRole("button", { name: /Promote|Mark.*Ready|Ready for Matching/ })).toBeDefined();
    await press("Edit Requirement");
    expect((screen.getByLabelText(/^Price Unit/) as HTMLSelectElement).value).toBe("METRIC_TONNE");
    await press("Save Changes");
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]).toMatchObject({
      method: "PATCH",
      body: {
        mandatory_criteria: REQUIREMENT.mandatory_criteria,
        required_evidence: REQUIREMENT.required_evidence,
        price_unit: "METRIC_TONNE",
        version: 4,
      },
    });
    expect(sent[0].body).not.toHaveProperty("requirement_status");
    expect(sent[0].body).not.toHaveProperty("owner_user_id");
  });

  it("M4: shows no sample assessments when the server has none", async () => {
    mockApi({ empty: true });
    show(<ReadinessPage />);
    expect(await screen.findByText("No Assessments Recorded")).toBeDefined();
    expect(screen.queryByText(/Bharat Precision/)).toBeNull();
  });

  it("lists the stored evidence records with the product name", async () => {
    mockApi();
    show(<DocumentsPage />);
    const table = await screen.findByRole("table");
    expect(within(table).getByText("Cumin Seeds 99%")).toBeDefined();
    expect(within(table).getByText("LOT-7")).toBeDefined();
  });

  it.each([
    ["ELIGIBLE", true],
    ["INFORMATION_REQUIRED", false],
    ["NOT_ELIGIBLE", false],
  ])("APR-20: a candidate that is %s shows preferences: %s", async (eligibility, shown) => {
    mockApi({
      runs: [
        {
          id: "run-1",
          run_id: "run-1",
          requirement_id: "req-1",
          requirement_title: "Cumin lot",
          requirement_version: 4,
          status: "completed",
          engine: "test",
          rules_version: "test",
          started_at: "2027-01-02T00:00:00Z",
          excluded_candidates: [],
          run_warnings: [],
          results: [
            {
              id: "res-1",
              candidate_id: "cand-1",
              supplier_id: "sup-1",
              supplier_snapshot: { version: 3, content: { legal_name: "Unjha Spice Co." } },
              product_snapshot: { version: 2, content: { product_name: "Cumin Seeds 99%" } },
              readiness_outcome: null,
              eligibility_result: eligibility,
              mandatory_findings: [],
              preference_findings: [],
              preferences_met: 1,
              preferences_total: 2,
              explanation: [],
              warnings: [],
            },
          ],
        },
      ],
    });
    show(<MatchingPage />);
    for (const tab of await screen.findAllByRole("tab")) {
      fireEvent.click(tab);
      if (screen.queryByText("Unjha Spice Co.")) break;
    }
    expect(screen.getAllByText(/Unjha Spice Co\./).length).toBeGreaterThan(0);
    expect(screen.queryAllByText(/1 of 2/).length > 0).toBe(shown);
  });
});
