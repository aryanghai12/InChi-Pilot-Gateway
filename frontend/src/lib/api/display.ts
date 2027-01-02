import { BuyerRequirement, OrderFrequency, RequirementStatus, Supplier, SupplierStatus } from "./types";

/**
 * The API sends codes ("ready_for_matching"). The screens compare and show labels
 * ("Ready for Matching"), so every record is translated once, where it is loaded.
 */
const STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  complete: "Complete",
  archived: "Archived",
  ready_for_matching: "Ready for Matching",
  closed: "Closed",
};

const FREQUENCY_LABELS: Record<string, OrderFrequency> = {
  one_off: "One-off",
  monthly: "Monthly",
  quarterly: "Quarterly",
  annual: "Annual",
};

/** Supplier types that the API accepts (D-27, as built). */
export const SUPPLIER_TYPE_OPTIONS = [
  { value: "manufacturer", label: "Manufacturer" },
  { value: "merchant_exporter", label: "Merchant Exporter" },
  { value: "trader", label: "Trader / Aggregator" },
] as const;

const codeOf = (value: string) => value.trim().toLowerCase().replace(/[\s-]+/g, "_");

export function statusLabel(value: string): string {
  return STATUS_LABELS[codeOf(value)] || value;
}

export function supplierTypeLabel(value: string | null | undefined): string {
  if (!value) return "Not set";
  const code = codeOf(value);
  return SUPPLIER_TYPE_OPTIONS.find((option) => option.value === code)?.label || value;
}

export function supplierFromApi(supplier: Supplier): Supplier {
  return {
    ...supplier,
    supplier_id: supplier.id || supplier.supplier_id || "",
    record_status: statusLabel(supplier.record_status) as SupplierStatus,
    address_registration_reference: supplier.address || supplier.address_registration_reference,
    contact_details: {
      contact_name: supplier.contact_name || supplier.contact_details?.contact_name,
      email: supplier.contact_email || supplier.contact_details?.email,
      phone: supplier.contact_phone || supplier.contact_details?.phone,
    },
  };
}

export function requirementFromApi(requirement: BuyerRequirement): BuyerRequirement {
  const frequency = requirement.order_frequency;
  return {
    ...requirement,
    requirement_status: statusLabel(requirement.requirement_status) as RequirementStatus,
    order_frequency: frequency ? FREQUENCY_LABELS[codeOf(frequency)] || frequency : frequency,
  };
}

/** A PATCH must clear an emptied text field, so an absent value becomes an empty one. */
export function forUpdate<T extends object>(payload: T): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(payload).map(([key, value]) => [key, value === undefined ? "" : value])
  );
}

/** Keeps an older stored value selectable, so that editing a record does not change it silently. */
export function withStoredOption(
  options: ReadonlyArray<{ value: string; label: string }>,
  stored: string | null | undefined
): Array<{ value: string; label: string }> {
  return !stored || options.some((option) => option.value === stored)
    ? [...options]
    : [...options, { value: stored, label: `${stored} (older value)` }];
}
