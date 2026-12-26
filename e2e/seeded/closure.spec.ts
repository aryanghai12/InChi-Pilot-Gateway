import { expect, login, test } from "../support/api";

test("ISSUE-043 every stored ID is visible exactly once across the three lists", async ({ page }) => {
  await login(page.request, "analyst");
  for (const [resource, minimum] of [["suppliers", 3], ["products", 6], ["requirements", 3]] as const) {
    const path = `/api/v1/${resource}/`;
    const ids = new Set<string>();
    let next = path;
    let total = -1;
    while (next) {
      const response = await page.request.get(next);
      expect(response.status()).toBe(200);
      const body = await response.json();
      if (total === -1) total = body.count;
      expect(body.count).toBe(total);
      expect(body.results.length).toBeGreaterThan(0);
      for (const row of body.results) {
        expect(row.id).toBeTruthy();
        expect(ids.has(row.id)).toBe(false);
        ids.add(row.id);
      }
      const url = body.next ? new URL(body.next, response.url()) : null;
      if (url) expect(url.pathname).toBe(path);
      next = url ? url.pathname + url.search : "";
    }
    expect(ids.size).toBe(total);
    expect(ids.size).toBeGreaterThanOrEqual(minimum);
    await page.goto(`/${resource}`);
    for (const id of ids) {
      const row = page.getByRole("row").filter({ hasText: id });
      await expect(row, `${resource} record ${id}`).toHaveCount(1);
      await expect(row).toBeVisible();
    }
  }
});

test("M9 dashboard metrics agree with the seeded summary", async ({ page }) => {
  await login(page.request, "reviewer");
  const response = await page.request.get("/api/v1/dashboard/summary/");
  expect(response.status()).toBe(200);
  const body = await response.json();
  await page.goto("/dashboard");
  const metrics = page.getByRole("region", { name: "Key Platform Metrics" });
  for (const [label, key] of [
    ["Active Suppliers", "total_suppliers"],
    ["Active Products", "total_products"],
    ["Assessments Needing Review", "assessments_needing_review"],
    ["Open Buyer Requirements", "open_requirements"],
  ]) {
    expect(Number.isInteger(body[key])).toBe(true);
    const card = metrics.getByText(label, { exact: true }).locator("..");
    await expect(card.getByText(String(body[key]), { exact: true })).toBeVisible();
  }
});

for (const role of ["analyst", "reviewer", "admin"] as const) {
  test(`M10 audit scope for ${role}`, async ({ page }) => {
    await login(page.request, role);
    const response = await page.request.get("/api/v1/audit/events/?action=login");
    expect(response.status()).toBe(200);
    const { count } = await response.json();
    await page.goto("/audit");
    const filter = page.getByLabel("Filter by object type");
    await expect(filter).toBeVisible();
    if (role === "admin") {
      expect(count).toBeGreaterThan(0);
      await filter.selectOption("user");
      await expect(page.getByText("login", { exact: true }).first()).toBeVisible();
    } else {
      expect(count).toBe(0);
      await expect(filter.locator('option[value="user"],option[value="login"]')).toHaveCount(0);
      await expect(page.getByText("match_run", { exact: true }).first()).toBeVisible();
      await expect(page.getByText("login", { exact: true })).toHaveCount(0);
    }
  });
}
