import { describe, expect, it } from "vitest";
import { formatPctMassDisplay, validatePctMassInput } from "./pctMass";

describe("PCT_MASS validation (APR-14 / v0.9.2 condition A6)", () => {
  it("accepts 0.0 through 100.0 with at most one decimal place", () => {
    expect(validatePctMassInput("0")).toEqual({ valid: true, value: 0 });
    expect(validatePctMassInput("0.0")).toEqual({ valid: true, value: 0 });
    expect(validatePctMassInput("10.0")).toEqual({ valid: true, value: 10 });
    expect(validatePctMassInput("12.5")).toEqual({ valid: true, value: 12.5 });
    expect(validatePctMassInput("100")).toEqual({ valid: true, value: 100 });
    expect(validatePctMassInput("100.0")).toEqual({ valid: true, value: 100 });
  });

  it("rejects out-of-range values without rounding", () => {
    expect(validatePctMassInput("-0.1").valid).toBe(false);
    expect(validatePctMassInput("100.1").valid).toBe(false);
    expect(validatePctMassInput("120").valid).toBe(false);
  });

  it("rejects excess precision (>1 decimal place) without silent rounding", () => {
    const res = validatePctMassInput("10.25");
    expect(res.valid).toBe(false);
    expect(res.error).toMatch(/one decimal place/i);
  });

  it("rejects empty or non-numeric strings", () => {
    expect(validatePctMassInput("").valid).toBe(false);
    expect(validatePctMassInput("10%").valid).toBe(false);
    expect(validatePctMassInput("abc").valid).toBe(false);
    expect(validatePctMassInput("00.5").valid).toBe(false);
  });

  it("formats display as % (m/m) with one decimal", () => {
    expect(formatPctMassDisplay(10)).toBe("10.0 % (m/m)");
    expect(formatPctMassDisplay(12.5)).toBe("12.5 % (m/m)");
  });
});
