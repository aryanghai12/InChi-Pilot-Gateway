import { describe, it, expect } from "vitest";
import {
  validateDispositionAllowed,
  evaluateMandatoryCriterionGate,
} from "./safeguards";

describe("Matching & Disposition Safeguards (Module M6 & M7)", () => {
  describe("M7-AC5 Disposition Safeguard", () => {
    it("allows 'Accept for Follow-up' for eligible candidates", () => {
      const result = validateDispositionAllowed("eligible", "Accept for Follow-up");
      expect(result.allowed).toBe(true);
      expect(result.reason).toBeUndefined();
    });

    it("blocks 'Accept for Follow-up' for candidates with insufficient_data", () => {
      const result = validateDispositionAllowed("insufficient_data", "Accept for Follow-up");
      expect(result.allowed).toBe(false);
      expect(result.reason).toContain("M7-AC5 Safeguard");
    });

    it("blocks 'Accept for Follow-up' for excluded candidates", () => {
      const result = validateDispositionAllowed("excluded", "Accept for Follow-up");
      expect(result.allowed).toBe(false);
      expect(result.reason).toContain("M7-AC5 Safeguard");
    });

    it("allows 'Hold for Information' for any candidate status", () => {
      expect(validateDispositionAllowed("eligible", "Hold for Information").allowed).toBe(true);
      expect(validateDispositionAllowed("insufficient_data", "Hold for Information").allowed).toBe(true);
      expect(validateDispositionAllowed("excluded", "Hold for Information").allowed).toBe(true);
    });

    it("allows 'Reject' for any candidate status", () => {
      expect(validateDispositionAllowed("eligible", "Reject").allowed).toBe(true);
      expect(validateDispositionAllowed("insufficient_data", "Reject").allowed).toBe(true);
      expect(validateDispositionAllowed("excluded", "Reject").allowed).toBe(true);
    });
  });

  describe("M6-AC2 Unknown is not a pass", () => {
    it("returns 'insufficient_data' when declared value is unknown", () => {
      expect(evaluateMandatoryCriterionGate("HS_CODE", "unknown")).toBe("insufficient_data");
    });

    it("returns 'insufficient_data' when declared value is missing or empty", () => {
      expect(evaluateMandatoryCriterionGate("PRICE_MAX", "")).toBe("insufficient_data");
      expect(evaluateMandatoryCriterionGate("PRICE_MAX", null)).toBe("insufficient_data");
      expect(evaluateMandatoryCriterionGate("PRICE_MAX", undefined)).toBe("insufficient_data");
    });

    it("returns 'pass' when valid declared value is present", () => {
      expect(evaluateMandatoryCriterionGate("HS_CODE", "8481.80.30")).toBe("pass");
    });
  });
});
