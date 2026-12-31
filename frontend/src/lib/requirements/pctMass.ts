/**
 * APR-14 / NEW-32 (v0.9.2, condition A6):
 * Canonical PCT_MASS (% m/m) numeric validation for AGF-A-004 (moisture)
 * and AGF-A-005 (extraneous vegetable matter).
 *
 * Rules:
 * - Numeric value from 0.0 to 100.0 inclusive.
 * - At most one decimal place.
 * - Reject out-of-range or excess precision; never silently round or convert.
 */

export interface PctMassValidationResult {
  valid: boolean;
  value: number | null;
  error?: string;
}

const PCT_MASS_PATTERN = /^(?:100(?:\.0)?|(?:0|[1-9][0-9]?)(?:\.[0-9])?)$/;

export function validatePctMassInput(raw: string): PctMassValidationResult {
  const trimmed = raw.trim();
  if (!trimmed) {
    return { valid: false, value: null, error: "Enter a PCT_MASS value between 0.0 and 100.0." };
  }

  if (trimmed.startsWith("-")) {
    return { valid: false, value: null, error: "PCT_MASS cannot be negative (must be 0.0–100.0)." };
  }

  if (!/^\d+(?:\.\d+)?$/.test(trimmed)) {
    return { valid: false, value: null, error: "PCT_MASS must be a plain decimal number (e.g. 10.0)." };
  }

  const decimalPart = trimmed.split(".")[1];
  if (decimalPart && decimalPart.length > 1) {
    return {
      valid: false,
      value: null,
      error: "PCT_MASS allows at most one decimal place (no silent rounding).",
    };
  }

  const numeric = Number(trimmed);
  if (!Number.isFinite(numeric) || numeric < 0 || numeric > 100) {
    return { valid: false, value: null, error: "PCT_MASS must be between 0.0 and 100.0 inclusive." };
  }

  if (!PCT_MASS_PATTERN.test(trimmed)) {
    // Reject leading-zero oddities like "00.5" while keeping "0", "0.0", "10.0", "100.0"
    return { valid: false, value: null, error: "Enter a valid PCT_MASS number (e.g. 0.0 to 100.0)." };
  }

  return { valid: true, value: numeric };
}

export function formatPctMassDisplay(value: number): string {
  return `${value.toFixed(1)} % (m/m)`;
}
