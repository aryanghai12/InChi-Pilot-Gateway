import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const workspaceDir = path.resolve(__dirname, "..");

describe("Frontend Governance & Security Safeguards (NEW-02, ISSUE-022/023, NEW-16, NEW-17)", () => {
  it("NEW-16: requirements page has no localRequirements 404 fallback and uses mark-ready/close action endpoints", () => {
    const reqSource = fs.readFileSync(path.join(workspaceDir, "requirements", "page.tsx"), "utf8");
    expect(reqSource).not.toContain("localRequirements");
    expect(reqSource).not.toContain("Session Saved");
    expect(reqSource).toContain("/mark-ready/");
    expect(reqSource).toContain("/close/");
  });

  it("NEW-17: requirements page does not promise weighted similarity or fit scoring", () => {
    const reqSource = fs.readFileSync(path.join(workspaceDir, "requirements", "page.tsx"), "utf8");
    expect(reqSource).not.toMatch(/weighted similarity/i);
    expect(reqSource).not.toMatch(/weighted preferences/i);
    expect(reqSource).not.toMatch(/score ranking|\(Scoring\)/i);
    expect(reqSource).not.toMatch(/Ranking Preferences/i);
  });

  it("ISSUE-022/023: workspace layout has no hard-coded demo user or demo-session cookie bypass", () => {
    const layoutSource = fs.readFileSync(path.join(workspaceDir, "layout.tsx"), "utf8");
    expect(layoutSource).not.toContain("FALLBACK_DEMO_USER");
    expect(layoutSource).not.toContain("demo-session");
    expect(layoutSource).not.toContain("NEXT_PUBLIC_DEMO_MODE");
  });

  it("NEW-02: UI pages avoid forbidden Verified labels and average_readiness percentages", () => {
    const productsSource = fs.readFileSync(path.join(workspaceDir, "products", "page.tsx"), "utf8");
    const dashboardSource = fs.readFileSync(path.join(workspaceDir, "dashboard", "page.tsx"), "utf8");
    const matchingSource = fs.readFileSync(path.join(workspaceDir, "matching", "page.tsx"), "utf8");

    expect(productsSource).not.toContain("Mandarin Translation Verified");
    expect(dashboardSource).not.toContain("average_readiness");
    expect(matchingSource).not.toContain("Verified Manufacturer");
  });

  it("NEW-04 (CFG-03, CFG-09, CFG-12): requirements form offers only approved units, DAYS lead time, and ISO market codes", () => {
    const reqSource = fs.readFileSync(path.join(workspaceDir, "requirements", "page.tsx"), "utf8");
    expect(reqSource).toContain("APPROVED_UNIT_OPTIONS");
    expect(reqSource).not.toContain('value="meters"');
    expect(reqSource).not.toContain('value="tonnes"');
    expect(reqSource).not.toContain('value="weeks"');
    expect(reqSource).not.toContain('value="months"');
    expect(reqSource).toContain('value="DAYS"');
    expect(reqSource).toContain('value="CN"');
    expect(reqSource).toContain('value="IN"');
    expect(reqSource).not.toContain('value="Southeast Asia"');
    expect(reqSource).not.toContain('value="Global"');
  });

  it("NEW-04 (CFG-09): the product form offers only DAYS for lead time (no weeks or months)", () => {
    const suppliersSource = fs.readFileSync(
      path.join(workspaceDir, "..", "..", "components", "records", "ProductTermsFields.tsx"),
      "utf8"
    );
    expect(suppliersSource).toContain('{ value: "DAYS", label: "Calendar days (DAYS)" }');
    expect(suppliersSource).not.toContain('value="weeks"');
    expect(suppliersSource).not.toContain('value="months"');
    expect(suppliersSource).not.toContain('lead_time_unit: "days"');
  });
});
