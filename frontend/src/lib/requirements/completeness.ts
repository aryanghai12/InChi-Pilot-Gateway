import {
  CompletenessStatus,
  ProductCategory,
  RequiredEvidenceItem,
} from "@/lib/api/types";

// BNCS-approved D-02 / CFG-04 category codes (PR #173)
export const ACTIVE_MVP_CATEGORY: ProductCategory = "AGRICULTURE_FOOD";
export const MVP_CATEGORY_CODE = "AGRICULTURE_FOOD" as const;

export const MVP_PRODUCT_TYPES = [
  { code: "CUMIN_SEEDS", label: "Cumin seeds" },
  { code: "BLACK_PEPPER", label: "Black pepper" },
] as const;

export const APPROVED_UNIT_OPTIONS = [
  { value: "METRIC_TONNE", label: "Metric tonnes (METRIC_TONNE)" },
  { value: "KILOGRAM", label: "Kilograms (KILOGRAM)" },
  { value: "PIECE", label: "Pieces (PIECE)" },
  { value: "LITRE", label: "Litres (LITRE)" },
  { value: "CARTON", label: "Cartons (CARTON)" },
] as const;

export function formatProductTypeLabel(code: string | null | undefined): string {
  const match = MVP_PRODUCT_TYPES.find((item) => item.code === code);
  return match ? match.label : code ? code : "Not set";
}

export interface ProductCategoryOption {
  value: ProductCategory;
  label: string;
  isActiveMvp: boolean;
}

export const PRODUCT_CATEGORIES: ProductCategory[] = [
  "AGRICULTURE_FOOD",
  "MINERALS_METALS",
  "MARINE_PRODUCTS",
  "CHEMICALS",
  "PETROLEUM_PRODUCTS",
];

const CATEGORY_LABELS: Record<string, string> = {
  AGRICULTURE_FOOD: "Agriculture & Food",
  "Agriculture and Food": "Agriculture & Food",
  MINERALS_METALS: "Minerals & Metals",
  MARINE_PRODUCTS: "Marine Products",
  CHEMICALS: "Chemicals",
  PETROLEUM_PRODUCTS: "Petroleum Products",
};

export function formatCategoryLabel(category: string | null | undefined): string {
  if (!category) return "Not set";
  return CATEGORY_LABELS[category] || category;
}

export function isActiveMvpCategory(category: string | null | undefined): boolean {
  return category === "AGRICULTURE_FOOD" || category === "Agriculture and Food";
}

export const PRODUCT_CATEGORY_OPTIONS: ProductCategoryOption[] = PRODUCT_CATEGORIES.map((cat) =>
  cat === ACTIVE_MVP_CATEGORY
    ? { value: cat, label: "Agriculture & Food (Active MVP)", isActiveMvp: true }
    : { value: cat, label: `${formatCategoryLabel(cat)} (Phase 2 — inactive)`, isActiveMvp: false }
);

/**
 * Only the active MVP category (`Agriculture & Food` / `AGRICULTURE_FOOD`)
 * may be offered in create/edit forms per CR v1.3.
 */
export const ACTIVE_PRODUCT_CATEGORY_OPTIONS: ProductCategoryOption[] =
  PRODUCT_CATEGORY_OPTIONS.filter((opt) => opt.isActiveMvp);

/**
 * APR-15 / NEW-34 (v1.3-C3, CFG-01):
 * Separate explicit choices for a requirement's `required_evidence` entry:
 * - `verification`: `"presence"` or `"source_check"` (no default; never includes declaration)
 * - `declaration_permitted`: explicit `"true"` or `"false"` (no default)
 */
export type EvidenceVerificationChoice = "" | "presence" | "source_check";
export type EvidenceDeclarationChoice = "" | "true" | "false";

export function buildRequiredEvidenceItem(
  id: string,
  document_name: string,
  is_mandatory: boolean,
  verification: EvidenceVerificationChoice,
  declarationPermitted: EvidenceDeclarationChoice,
  lotNumber = ""
): RequiredEvidenceItem {
  const item: RequiredEvidenceItem = { id, document_name, is_mandatory };
  if (verification === "presence" || verification === "source_check") {
    item.verification = verification;
  }
  if (declarationPermitted === "true" || declarationPermitted === "false") {
    item.declaration_permitted = declarationPermitted === "true";
  }
  if (lotNumber.trim()) item.lot_number = lotNumber.trim();
  return item;
}

export function hasMissingMandatoryEvidenceAssurance(
  items: RequiredEvidenceItem[]
): boolean {
  return items.some((item) => {
    if (!item.is_mandatory) return false;
    const hasVerification =
      item.verification === "presence" || item.verification === "source_check";
    const hasExplicitDeclaration = typeof item.declaration_permitted === "boolean";
    // NEW-34 (APR-15): both verification and explicit declaration_permitted boolean are required
    if (!hasVerification || !hasExplicitDeclaration) return true;
    // CFG-01: source_check + declaration_permitted=true is contradictory and rejected
    if (item.verification === "source_check" && item.declaration_permitted === true) return true;
    return false;
  });
}

/**
 * Checks whether a buyer requirement may start a match run (CR v1.3).
 * Accepts the OpenAPI wire value `"ready_for_matching"` and requires `matching_ready === true`.
 */
export function isRequirementEligibleForMatchRun(
  req: { requirement_status?: string; matching_ready?: boolean } | null | undefined
): boolean {
  if (!req) return false;
  const normalizedStatus = (req.requirement_status || "").toLowerCase().replace(/\s+/g, "_");
  return normalizedStatus === "ready_for_matching" && req.matching_ready === true;
}

export interface RequirementFormData {
  target_market?: string;
  product_specifications?: string;
  buyer_organisation_name: string;
  requirement_title: string;
  product_category_id: ProductCategory | string;
  quantity_value?: number | string;
  quantity_unit?: string;
  delivery_location?: string;
  target_price_min?: number | string;
  target_price_max?: number | string;
}

export interface CompletenessEvaluation {
  isReady: boolean;
  completenessStatus: CompletenessStatus;
  blockingReasons: string[];
  passedChecksCount: number;
  totalChecksCount: number;
  completionScore: number;
}

/**
 * M5-AC2 / BUY-032: checks the form before saving. The approved gate is the one the server
 * applies (D-27, APR-13): it does not ask for a mandatory criterion.
 */
export function evaluateRequirementCompleteness(
  data: RequirementFormData
): CompletenessEvaluation {
  const blockingReasons: string[] = [];
  let passed = 0;
  const total = 7;

  // 1. Buyer Organisation Identity (BUY-002)
  if (data.buyer_organisation_name && data.buyer_organisation_name.trim()) {
    passed++;
  } else {
    blockingReasons.push("Buyer organisation name is required (BUY-002).");
  }

  // 2. Requirement Title (BUY-004)
  if (data.requirement_title && data.requirement_title.trim()) {
    passed++;
  } else {
    blockingReasons.push("Requirement title is required for commercial identification (BUY-004).");
  }

  // 3. Category (BUY-006)
  if (data.product_category_id && data.product_category_id.trim()) {
    passed++;
  } else {
    blockingReasons.push("A valid product category must be selected (BUY-006).");
  }

  // 4. Quantity & Unit (BUY-009, BUY-010)
  const qty = Number(data.quantity_value);
  if (qty > 0 && data.quantity_unit && data.quantity_unit.trim()) {
    passed++;
  } else {
    blockingReasons.push("Valid quantity value greater than 0 and commercial unit are required (BUY-009/010).");
  }

  // 5. Delivery Location (BUY-017)
  if (data.delivery_location && data.delivery_location.trim()) {
    passed++;
  } else {
    blockingReasons.push("Delivery destination / discharge port must be specified (BUY-017).");
  }

  // 6. Product specifications (BUY-008)
  if (data.product_specifications && data.product_specifications.trim()) {
    passed++;
  } else {
    blockingReasons.push("Product specifications are required (BUY-008).");
  }

  // 7. Target market (BUY-005)
  if (data.target_market && data.target_market.trim()) {
    passed++;
  } else {
    blockingReasons.push("Target market is required (BUY-005).");
  }

  const isReady = blockingReasons.length === 0;
  const completenessStatus: CompletenessStatus = isReady ? "Complete" : "Incomplete";
  const completionScore = Math.round((passed / total) * 100);

  return {
    isReady,
    completenessStatus,
    blockingReasons,
    passedChecksCount: passed,
    totalChecksCount: total,
    completionScore,
  };
}

/**
 * Validates budget pricing bounds (min <= max).
 */
export function validatePriceBounds(minPrice?: number | string, maxPrice?: number | string): {
  isValid: boolean;
  errorMessage?: string;
} {
  if (minPrice != null && minPrice !== "" && maxPrice != null && maxPrice !== "") {
    const min = Number(minPrice);
    const max = Number(maxPrice);
    if (!isNaN(min) && !isNaN(max) && min > max) {
      return {
        isValid: false,
        errorMessage: "Maximum price must be greater than or equal to minimum price.",
      };
    }
  }
  return { isValid: true };
}
