import { randomUUID } from "node:crypto";
import { Page } from "@playwright/test";
import { errorBody, expect, login, mutate, test } from "../support/api";

const button = (page: Page, name: string | RegExp) => page.getByRole("button", { name }).first();
const openTab = (page: Page, name: RegExp) => page.getByRole("dialog").getByRole("button", { name }).click();

test("M2-AC2 M3-AC1 M5-AC2 M6-AC1 M7-AC1 the whole journey through the screens", async ({ page, browser }) => {
  test.setTimeout(90_000);
  const mark = randomUUID().slice(0, 8);
  const supplier = `QA Spice ${mark}`;
  const product = `QA cumin ${mark}`;
  const requirement = `QA requirement ${mark}`;
  const row = (text: string) => page.getByRole("row").filter({ hasText: text });
  await login(page.request, "analyst");

  await test.step("create, edit and complete a supplier", async () => {
    await page.goto("/suppliers");
    await button(page, /New Supplier Draft/).click();
    await page.locator("#legal_name").fill(supplier);
    await button(page, "Save as Draft").click();
    await row(supplier).getByRole("button", { name: "Edit" }).click();
    await page.locator("#supplier_type").selectOption("merchant_exporter");
    await button(page, "Save Changes").click();
    await expect(row(supplier)).toContainText("Merchant Exporter");
    await row(supplier).getByRole("button", { name: "Manage" }).click();
    await button(page, "Mark as Complete").click();
    await expect(button(page, "Archive Supplier")).toBeVisible();
  });

  await test.step("add a product and evidence for that product", async () => {
    await openTab(page, /^Product Catalogue/);
    await button(page, /Add (First )?Product/).click();
    await page.locator("#p_name").fill(product);
    await page.locator("#p_moq").fill("1");
    await page.locator("#p_pmin").fill("1500");
    await page.locator("#p_pmax").fill("1600");
    await page.locator("#p_price_unit").selectOption("METRIC_TONNE");
    await page.locator("#p_capacity").fill("50");
    await page.locator("#p_lead_time").fill("10");
    await button(page, "Save Product to Catalogue").click();
    await expect(page.locator("#p_name")).toHaveCount(0);
    await openTab(page, /^Evidence & Documents/);
    await button(page, /Add Evidence/).click();
    await page.locator("#evd_subject").selectOption({ label: `Product: ${product}` });
    await page.locator("#evd_type").selectOption("Test Report");
    await page.locator("#evd_ref").fill("QA-LAB-1");
    await page.locator("#evd_test_date").fill(new Date().toISOString().slice(0, 10));
    await page.locator("#evd_lot").fill("QA-LOT-1");
    await button(page, "Record Evidence Reference").click();
    await expect(page.getByText(/Lot: QA-LOT-1/)).toBeVisible();
    await page.goto("/documents");
    await expect(row(product)).toContainText("QA-LOT-1");
  });

  await test.step("edit the product", async () => {
    await page.goto("/products");
    await row(product).getByRole("button", { name: "View Specs" }).click();
    await button(page, "Edit Product").click();
    await expect(page.locator("#product_price_unit")).toHaveValue("METRIC_TONNE");
    await page.locator("#product_lead_time").fill("12");
    await button(page, "Save Changes").click();
    await expect(row(product)).toContainText("12 DAYS");
  });

  await test.step("a requirement without specifications is refused, then edited and made ready", async () => {
    await page.goto("/requirements");
    await button(page, /Capture (First )?Requirement/).click();
    await page.locator("#buyer_name").fill("QA Synthetic Buyer");
    await page.locator("#req_title").fill(requirement);
    await page.locator("#q_val").fill("10");
    await page.locator("#delivery_loc").fill("Shanghai");
    await button(page, "Save as Draft").click();
    await row(requirement).getByRole("button", { name: "Manage" }).click();
    await button(page, "Promote to Ready for Matching").click();
    await expect(page.getByRole("alert").filter({ hasText: "Transition Blocked" })).toBeVisible();
    await expect(page.getByText(/Product specifications are required/).first()).toBeVisible();
    await button(page, "Edit Requirement").click();
    await page.locator("#specs").fill("Whole seed");
    await page.getByLabel("Evidence type", { exact: true }).fill("Test Report");
    const level = page.locator("select").filter({ hasText: "Select level" });
    await level.selectOption("presence");
    await page.locator("select").filter({ hasText: "Self-declaration?" }).selectOption("false");
    await level.locator("xpath=following::button[1]").click();
    await button(page, "Save Changes").click();
    await row(requirement).getByRole("button", { name: "Manage" }).click();
    await button(page, "Promote to Ready for Matching").click();
    await expect(button(page, "Close Requirement")).toBeVisible();
  });

  await test.step("run matching, and let a Reviewer record a decision", async () => {
    await page.goto("/matching");
    const pick = async (target: Page) => {
      const list = target.locator("select").first();
      const option = list.locator("option").filter({ hasText: requirement });
      await list.selectOption((await option.getAttribute("value"))!);
    };
    await pick(page);
    await button(page, "Execute Candidate Match Run").click();
    await expect(page.getByText("Match Run Completed")).toBeVisible();

    const context = await browser.newContext({ baseURL: test.info().project.use.baseURL });
    const reviewer = await context.newPage();
    await login(reviewer.request, "reviewer");
    await reviewer.goto("/matching");
    await pick(reviewer);
    await reviewer.getByRole("tab", { name: /Information Required/ }).click();
    await expect(reviewer.getByRole("article").first()).toContainText(/Demo .*(Cumin|Spice)/i);
    // APR-20 A7: preferences are shown for Eligible candidates only.
    await expect(reviewer.getByText(/Met \d+ of \d+/)).toHaveCount(0);

    // M7-AC1: an Analyst can read the result but not decide, on the screen or through the API.
    const reason = `QA hold ${mark}: specification evidence is missing`;
    const open = async (target: Page) => {
      await target.getByRole("tab", { name: /Information Required/ }).click();
      await target.getByRole("article").first().getByRole("button", { name: /Inspect Breakdown/ }).click();
      return target.getByRole("region", { name: "Reviewer Disposition Actions" });
    };
    const readOnly = await open(page);
    await expect(readOnly.getByRole("button", { name: /Hold for Information/ })).toBeDisabled();

    const desk = await open(reviewer);
    await desk.getByRole("button", { name: /Hold for Information/ }).click();
    await desk.locator("#disposition-rationale").fill(reason);
    await desk.getByRole("button", { name: "Save Reviewer Disposition" }).click();
    const saved = reviewer.waitForResponse((r) =>
      r.url().endsWith("/api/v1/matching/dispositions/") && r.request().method() === "POST");
    await desk.getByRole("button", { name: /Confirm & Save/ }).click();
    const response = await saved;
    expect(response.status()).toBe(201);
    await expect(reviewer.getByText("Reviewer Disposition Recorded")).toBeVisible();

    const { match_result } = response.request().postDataJSON();
    const denied = await mutate(page.request, "POST", "/api/v1/matching/dispositions/", {
      match_result, outcome: "REJECT", reason: "An Analyst must not decide",
    });
    await errorBody(denied, 403, "permission_denied");

    await reviewer.reload();
    await pick(reviewer);
    await reviewer.getByRole("tab", { name: /Information Required/ }).click();
    await expect(reviewer.getByRole("article").first()).toContainText("Hold for Information");
    await expect((await open(reviewer)).locator("#disposition-rationale")).toHaveValue(reason);
    await context.close();
  });
});
