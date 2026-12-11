import { describe, expect, it } from "vitest";
import { sanitizeNextUrl } from "./redirect";

describe("sanitizeNextUrl (ISSUE-024)", () => {
  it("accepts valid relative workspace paths", () => {
    expect(sanitizeNextUrl("/dashboard")).toBe("/dashboard");
    expect(sanitizeNextUrl("/suppliers?status=complete")).toBe("/suppliers?status=complete");
    expect(sanitizeNextUrl("/matching/run-1#top")).toBe("/matching/run-1#top");
  });

  it("rejects external URLs, protocol-relative paths, and parser-bypass control characters", () => {
    expect(sanitizeNextUrl("https://example.org")).toBe("/dashboard");
    expect(sanitizeNextUrl("http://evil.local/phish")).toBe("/dashboard");
    expect(sanitizeNextUrl("//example.org")).toBe("/dashboard");
    expect(sanitizeNextUrl("/\\example.org")).toBe("/dashboard");
    expect(sanitizeNextUrl("/\t//example.org")).toBe("/dashboard");
    expect(sanitizeNextUrl("/\n//example.org")).toBe("/dashboard");
    expect(sanitizeNextUrl("javascript:alert(1)")).toBe("/dashboard");
  });

  it("falls back to /dashboard for empty or non-slash values", () => {
    expect(sanitizeNextUrl(null)).toBe("/dashboard");
    expect(sanitizeNextUrl(undefined)).toBe("/dashboard");
    expect(sanitizeNextUrl("")).toBe("/dashboard");
    expect(sanitizeNextUrl("dashboard")).toBe("/dashboard");
  });
});
