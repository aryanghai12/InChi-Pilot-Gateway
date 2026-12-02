import { describe, it, expect } from "vitest";
import {
  canCreateOpportunityFromDisposition,
  getAllowedNextStages,
  canCloseOpportunity,
  validateStageTransition,
  validateBlockedState,
} from "./lifecycle";

describe("Commercial Opportunity Lifecycle Safeguards (Module M8)", () => {
  describe("M8-AC1 & M8-AC5 Creation Safeguards", () => {
    it("allows creation from 'Accept for Follow-up' with no existing opportunity", () => {
      const res = canCreateOpportunityFromDisposition("Accept for Follow-up", null);
      expect(res.valid).toBe(true);
    });

    it("blocks creation from non-accepted dispositions (M8-AC1)", () => {
      expect(canCreateOpportunityFromDisposition("Pending Review").valid).toBe(false);
      expect(canCreateOpportunityFromDisposition("Hold for Information").valid).toBe(false);
      expect(canCreateOpportunityFromDisposition("Reject").valid).toBe(false);
    });

    it("blocks duplicate creation when an opportunity already exists (M8-AC5)", () => {
      const res = canCreateOpportunityFromDisposition("Accept for Follow-up", "OPP-2026-001");
      expect(res.valid).toBe(false);
      expect(res.reason).toContain("OPP-2026-001");
    });
  });

  describe("M8-AC2 & M8-AC3 Stage Transition & Closure Rules", () => {
    it("exposes approved forward transitions only", () => {
      expect(getAllowedNextStages("Initial contact")).toEqual([
        "Clarification",
        "Commercial discussion",
        "Closed",
      ]);
      expect(getAllowedNextStages("Clarification")).toEqual(["Commercial discussion", "Closed"]);
      expect(getAllowedNextStages("Commercial discussion")).toEqual(["Closed"]);
      expect(getAllowedNextStages("Closed")).toEqual([]);
    });

    it("rejects backward or terminal transitions", () => {
      expect(validateStageTransition("Clarification", "Initial contact").valid).toBe(false);
      expect(validateStageTransition("Closed", "Initial contact").valid).toBe(false);
    });

    it("requires closure outcome and reason when closing (M8-AC3)", () => {
      expect(validateStageTransition("Commercial discussion", "Closed", "", "", "reviewer").valid).toBe(false);
      expect(validateStageTransition("Commercial discussion", "Closed", "Won", "ok", "reviewer").valid).toBe(
        false
      );
      expect(
        validateStageTransition(
          "Commercial discussion",
          "Closed",
          "Won",
          "Signed pilot supply agreement for 10,000 units.",
          "reviewer"
        ).valid
      ).toBe(true);
    });

    it("restricts opportunity closure to the Reviewer role (ACCESS_CONTROL_MATRIX §3)", () => {
      expect(canCloseOpportunity("reviewer")).toBe(true);
      expect(canCloseOpportunity("commercial_analyst")).toBe(false);
      expect(canCloseOpportunity("platform_admin")).toBe(false);

      expect(getAllowedNextStages("Commercial discussion", "commercial_analyst")).toEqual([]);
      expect(getAllowedNextStages("Commercial discussion", "reviewer")).toEqual(["Closed"]);

      const analystClose = validateStageTransition(
        "Commercial discussion",
        "Closed",
        "Won",
        "Attempted close by analyst",
        "commercial_analyst"
      );
      expect(analystClose.valid).toBe(false);
      expect(analystClose.reason).toContain("Reviewer");
    });
  });

  describe("Blocked Flag Validation", () => {
    it("requires a reason when flagged as blocked", () => {
      expect(validateBlockedState(true, "").valid).toBe(false);
      expect(validateBlockedState(true, "Awaiting customs HS confirmation").valid).toBe(true);
      expect(validateBlockedState(false, "").valid).toBe(true);
    });
  });
});
