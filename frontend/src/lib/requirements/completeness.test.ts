import { describe, it, expect } from "vitest";
import {
  ACTIVE_MVP_CATEGORY,
  ACTIVE_PRODUCT_CATEGORY_OPTIONS,
  MVP_CATEGORY_CODE,
  MVP_PRODUCT_TYPES,
  PRODUCT_CATEGORIES,
  PRODUCT_CATEGORY_OPTIONS,
  buildRequiredEvidenceItem,
  evaluateRequirementCompleteness,
  formatCategoryLabel,
  formatProductTypeLabel,
  hasMissingMandatoryEvidenceAssurance,
  isActiveMvpCategory,
  isRequirementEligibleForMatchRun,
  validatePriceBounds,
  RequirementFormData,
} from "./completeness";

describe("M5 Buyer Requirement Completeness Gate (BUY-032 / M5-AC2)", () => {
  const validData: RequirementFormData = {
    buyer_organisation_name: "Shanghai Food Trading Co.",
    requirement_title: "Cumin Seeds Export Lot (200 MT)",
    product_category_id: "AGRICULTURE_FOOD",
    quantity_value: 200,
    quantity_unit: "METRIC_TONNE",
    delivery_location: "Shanghai Port, China",
    target_price_min: 1500,
    target_price_max: 1800,
    target_market: "CN",
    product_specifications: "Whole seed, 99% purity",
  };

  it("uses BNCS-approved D-02 category codes and matches both new and legacy active category spellings", () => {
    const approvedCodes = [
      "AGRICULTURE_FOOD",
      "MINERALS_METALS",
      "MARINE_PRODUCTS",
      "CHEMICALS",
      "PETROLEUM_PRODUCTS",
    ];
    expect(PRODUCT_CATEGORIES).toEqual(approvedCodes);
    expect(ACTIVE_MVP_CATEGORY).toBe("AGRICULTURE_FOOD");
    expect(MVP_CATEGORY_CODE).toBe("AGRICULTURE_FOOD");
    expect(MVP_PRODUCT_TYPES).toEqual([
      { code: "CUMIN_SEEDS", label: "Cumin seeds" },
      { code: "BLACK_PEPPER", label: "Black pepper" },
    ]);
    expect(isActiveMvpCategory("AGRICULTURE_FOOD")).toBe(true);
    expect(isActiveMvpCategory("Agriculture and Food")).toBe(true);
    expect(isActiveMvpCategory("CHEMICALS")).toBe(false);
    expect(formatCategoryLabel("AGRICULTURE_FOOD")).toBe("Agriculture & Food");

    const activeOpt = PRODUCT_CATEGORY_OPTIONS.find((opt) => opt.value === ACTIVE_MVP_CATEGORY);
    expect(activeOpt?.label).toBe("Agriculture & Food (Active MVP)");
    expect(activeOpt?.isActiveMvp).toBe(true);
    expect(ACTIVE_PRODUCT_CATEGORY_OPTIONS).toEqual([
      {
        value: "AGRICULTURE_FOOD",
        label: "Agriculture & Food (Active MVP)",
        isActiveMvp: true,
      },
    ]);
  });

  it("enables match-run guard for API-shaped ready_for_matching records and blocks non-ready ones", () => {
    expect(
      isRequirementEligibleForMatchRun({
        requirement_status: "ready_for_matching",
        matching_ready: true,
      })
    ).toBe(true);
    expect(
      isRequirementEligibleForMatchRun({
        requirement_status: "ready_for_matching",
        matching_ready: false,
      })
    ).toBe(false);
    expect(
      isRequirementEligibleForMatchRun({
        requirement_status: "draft",
        matching_ready: true,
      })
    ).toBe(false);
    expect(
      isRequirementEligibleForMatchRun({
        requirement_status: "closed",
        matching_ready: false,
      })
    ).toBe(false);
    expect(isRequirementEligibleForMatchRun(null)).toBe(false);
  });

  it("NEW-34 (APR-15): requires both verification level and explicit declaration_permitted boolean", () => {
    const presenceNoDecl = buildRequiredEvidenceItem("ev-1", "Phytosanitary Cert", true, "presence", "false");
    const presenceYesDecl = buildRequiredEvidenceItem("ev-2", "Export Packing Spec", true, "presence", "true");
    const sourceNoDecl = buildRequiredEvidenceItem("ev-3", "FSSAI License", true, "source_check", "false");
    const sourceYesDecl = buildRequiredEvidenceItem("ev-4", "Contradictory", true, "source_check", "true");
    const missingLevel = buildRequiredEvidenceItem("ev-5", "Lab Report", true, "", "true");
    const missingDecl = buildRequiredEvidenceItem("ev-6", "Origin Cert", true, "presence", "");
    const unsetOptional = buildRequiredEvidenceItem("ev-7", "Optional Brochure", false, "", "");

    expect(presenceNoDecl).toEqual({
      id: "ev-1",
      document_name: "Phytosanitary Cert",
      is_mandatory: true,
      verification: "presence",
      declaration_permitted: false,
    });
    expect(presenceYesDecl).toEqual({
      id: "ev-2",
      document_name: "Export Packing Spec",
      is_mandatory: true,
      verification: "presence",
      declaration_permitted: true,
    });
    expect(sourceNoDecl).toEqual({
      id: "ev-3",
      document_name: "FSSAI License",
      is_mandatory: true,
      verification: "source_check",
      declaration_permitted: false,
    });
    expect(hasMissingMandatoryEvidenceAssurance([presenceNoDecl, presenceYesDecl, sourceNoDecl, unsetOptional])).toBe(false);
    expect(hasMissingMandatoryEvidenceAssurance([sourceYesDecl])).toBe(true);
    expect(hasMissingMandatoryEvidenceAssurance([missingLevel])).toBe(true);
    expect(hasMissingMandatoryEvidenceAssurance([missingDecl])).toBe(true);
  });

  it("marks requirement as Matching Ready and Complete when all mandatory gates are met", () => {
    const result = evaluateRequirementCompleteness(validData);
    expect(result.isReady).toBe(true);
    expect(result.completenessStatus).toBe("Complete");
    expect(result.blockingReasons).toHaveLength(0);
    expect(result.completionScore).toBe(100);
    expect(result.passedChecksCount).toBe(7);
  });

  it("blocks matching readiness if buyer organisation name is missing", () => {
    const incompleteData = { ...validData, buyer_organisation_name: "" };
    const result = evaluateRequirementCompleteness(incompleteData);
    expect(result.isReady).toBe(false);
    expect(result.completenessStatus).toBe("Incomplete");
    expect(result.blockingReasons).toContain("Buyer organisation name is required (BUY-002).");
  });

  it("blocks matching readiness if quantity is 0 or negative", () => {
    const invalidQty = { ...validData, quantity_value: 0 };
    const result = evaluateRequirementCompleteness(invalidQty);
    expect(result.isReady).toBe(false);
    expect(result.blockingReasons.some((r) => r.includes("quantity value greater than 0"))).toBe(true);
  });

  it("blocks matching readiness if delivery destination is missing", () => {
    const missingDelivery = { ...validData, delivery_location: "" };
    const result = evaluateRequirementCompleteness(missingDelivery);
    expect(result.isReady).toBe(false);
    expect(result.blockingReasons).toContain("Delivery destination / discharge port must be specified (BUY-017).");
  });

  it.each([
    ["product_specifications", "BUY-008"],
    ["target_market", "BUY-005"],
  ])("blocks matching readiness without %s, as the server does (D-27)", (field, code) => {
    const result = evaluateRequirementCompleteness({ ...validData, [field]: " " });
    expect(result.isReady).toBe(false);
    expect(result.blockingReasons.some((r) => r.includes(code))).toBe(true);
  });

  describe("validatePriceBounds", () => {
    it("validates when min price is less than max price", () => {
      const check = validatePriceBounds(100, 200);
      expect(check.isValid).toBe(true);
    });

    it("validates when min price equals max price", () => {
      const check = validatePriceBounds(150, 150);
      expect(check.isValid).toBe(true);
    });

    it("fails when min price exceeds max price", () => {
      const check = validatePriceBounds(300, 200);
      expect(check.isValid).toBe(false);
      expect(check.errorMessage).toContain("Maximum price must be greater than or equal to minimum price");
    });

    it("passes when either bound is omitted", () => {
      expect(validatePriceBounds(100, "").isValid).toBe(true);
      expect(validatePriceBounds("", 200).isValid).toBe(true);
      expect(validatePriceBounds(undefined, undefined).isValid).toBe(true);
    });
  });

  describe("formatProductTypeLabel (PR #160 CFG-04)", () => {
    it("formats CUMIN_SEEDS and BLACK_PEPPER and handles blank/legacy codes", () => {
      expect(formatProductTypeLabel("CUMIN_SEEDS")).toBe("Cumin seeds");
      expect(formatProductTypeLabel("BLACK_PEPPER")).toBe("Black pepper");
      expect(formatProductTypeLabel("")).toBe("Not set");
      expect(formatProductTypeLabel(undefined)).toBe("Not set");
    });
  });
});
