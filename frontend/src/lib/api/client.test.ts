/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { apiFetch, fetchAllPages, getCookie } from "./client";
import { ApiError, unwrapPaginated, PaginatedResponse } from "./types";

describe("unwrapPaginated", () => {
  it("extracts results from a DRF PaginatedResponse envelope", () => {
    const paginated: PaginatedResponse<{ id: string; name: string }> = {
      count: 2,
      next: null,
      previous: null,
      results: [
        { id: "uuid-1", name: "Supplier A" },
        { id: "uuid-2", name: "Supplier B" },
      ],
    };

    const unwrapped = unwrapPaginated(paginated);
    expect(unwrapped).toHaveLength(2);
    expect(unwrapped[0].name).toBe("Supplier A");
    expect(unwrapped.filter((s) => s.name.includes("A"))).toHaveLength(1);
  });

  it("returns the original array when given a direct array response", () => {
    const rawArray = [{ id: "1", name: "Product X" }];
    const unwrapped = unwrapPaginated(rawArray);
    expect(unwrapped).toHaveLength(1);
    expect(unwrapped).toBe(rawArray);
  });

  it("returns an empty array when given null, undefined, or empty envelope", () => {
    expect(unwrapPaginated(null)).toEqual([]);
    expect(unwrapPaginated(undefined)).toEqual([]);
    expect(
      unwrapPaginated({ count: 0, next: null, previous: null, results: [] })
    ).toEqual([]);
  });
});

describe("getCookie", () => {
  beforeEach(() => {
    // Clear cookies in jsdom
    document.cookie.split(";").forEach((c) => {
      const eq = c.indexOf("=");
      const name = eq > -1 ? c.substring(0, eq).trim() : c.trim();
      if (name) {
        document.cookie = `${name}=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/`;
      }
    });
  });

  it("extracts cookie by name", () => {
    document.cookie = "csrftoken=test-token-123; other=value";
    expect(getCookie("csrftoken")).toBe("test-token-123");
  });

  it("returns null if cookie does not exist", () => {
    document.cookie = "other=value";
    expect(getCookie("csrftoken")).toBeNull();
  });
});

describe("apiFetch", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
    document.cookie = "csrftoken=valid-csrf-token";
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("sends credentials same-origin and attaches X-CSRFToken on POST requests", async () => {
    const mockFetch = vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify({ success: true }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );

    const res = await apiFetch<{ success: boolean }>("/api/v1/test/", {
      method: "POST",
      body: JSON.stringify({ name: "test" }),
    });

    expect(res).toEqual({ success: true });
    expect(mockFetch).toHaveBeenCalledTimes(1);

    const callArgs = mockFetch.mock.calls[0];
    const options = callArgs[1] as RequestInit;
    expect(options.credentials).toBe("same-origin");

    const headers = options.headers as Headers;
    expect(headers.get("X-CSRFToken")).toBe("valid-csrf-token");
    expect(headers.get("Content-Type")).toBe("application/json");
  });

  it("parses structured error response and throws ApiError", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          code: "permission_denied",
          message: "You do not have permission to view this resource.",
          field_errors: { email: ["Invalid domain"] },
          correlation_id: "corr-123",
        }),
        {
          status: 403,
          headers: { "Content-Type": "application/json" },
        }
      )
    );

    await expect(apiFetch("/api/v1/forbidden/")).rejects.toThrow(ApiError);

    try {
      await apiFetch("/api/v1/forbidden/");
    } catch (err) {
      if (err instanceof ApiError) {
        expect(err.status).toBe(403);
        expect(err.code).toBe("permission_denied");
        expect(err.correlationId).toBe("corr-123");
        expect(err.fieldErrors).toEqual({ email: ["Invalid domain"] });
      }
    }
  });

  it("retries once when receiving 403 csrf_failed", async () => {
    const mockFetch = vi
      .mocked(fetch)
      // First call fails with csrf_failed
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            code: "csrf_failed",
            message: "CSRF token missing or incorrect.",
          }),
          { status: 403, headers: { "Content-Type": "application/json" } }
        )
      )
      // Second call is ensureCsrfToken: GET /api/v1/auth/csrf/
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "CSRF cookie set" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      )
      // Third call is the retried request which succeeds
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ retried: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );

    const result = await apiFetch<{ retried: boolean }>("/api/v1/action/", {
      method: "POST",
    });

    expect(result).toEqual({ retried: true });
    expect(mockFetch).toHaveBeenCalledTimes(3);
  });

  describe("401 unauthenticated redirect handling", () => {
    const originalLocation = window.location;

    beforeEach(() => {
      delete (window as any).location;
      window.location = {
        ...originalLocation,
        pathname: "/requirements",
        search: "?tab=criteria",
        href: "http://localhost:3000/requirements?tab=criteria",
      } as any;
    });

    afterEach(() => {
      (window as any).location = originalLocation;
    });

    it("redirects unauthenticated 401 requests to /login?next=<path>", async () => {
      vi.mocked(fetch).mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            code: "not_authenticated",
            message: "Authentication credentials were not provided.",
          }),
          { status: 401, headers: { "Content-Type": "application/json" } }
        )
      );

      await expect(apiFetch("/api/v1/auth/me/")).rejects.toThrow(ApiError);
      expect(window.location.href).toBe("/login?next=%2Frequirements%3Ftab%3Dcriteria");
    });

    it("redirects 401 with standard DRF detail without code", async () => {
      vi.mocked(fetch).mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            detail: "Authentication credentials were not provided.",
          }),
          { status: 401, headers: { "Content-Type": "application/json" } }
        )
      );

      await expect(apiFetch("/api/v1/requirements/")).rejects.toThrow(ApiError);
      expect(window.location.href).toBe("/login?next=%2Frequirements%3Ftab%3Dcriteria");
    });

    it("does not redirect when skipAuthRedirect is true", async () => {
      window.location.href = "http://localhost:3000/requirements";

      vi.mocked(fetch).mockResolvedValueOnce(
        new Response(
          JSON.stringify({ detail: "Not logged in" }),
          { status: 401, headers: { "Content-Type": "application/json" } }
        )
      );

      await expect(
        apiFetch("/api/v1/auth/me/", { skipAuthRedirect: true })
      ).rejects.toThrow(ApiError);

      expect(window.location.href).toBe("http://localhost:3000/requirements");
    });

    it("does not redirect when already on /login", async () => {
      window.location.pathname = "/login";
      window.location.href = "http://localhost:3000/login";

      vi.mocked(fetch).mockResolvedValueOnce(
        new Response(
          JSON.stringify({ detail: "Invalid credentials" }),
          { status: 401, headers: { "Content-Type": "application/json" } }
        )
      );

      await expect(apiFetch("/api/v1/auth/login/")).rejects.toThrow(ApiError);
      expect(window.location.href).toBe("http://localhost:3000/login");
    });
  });

  describe("fetchAllPages (ISSUE-043)", () => {
    it("follows DRF next links and normalizes absolute URLs to relative paths", async () => {
      const mockFetch = vi.mocked(fetch);
      mockFetch
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({
              count: 3,
              next: "http://backend:8000/api/v1/suppliers/?page=2",
              previous: null,
              results: [{ id: "1" }, { id: "2" }],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        )
        .mockResolvedValueOnce(
          new Response(
            JSON.stringify({
              count: 3,
              next: null,
              previous: "http://backend:8000/api/v1/suppliers/?page=1",
              results: [{ id: "3" }],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );

      const results = await fetchAllPages<{ id: string }>("/api/v1/suppliers/");
      expect(results).toEqual([{ id: "1" }, { id: "2" }, { id: "3" }]);
      expect(mockFetch).toHaveBeenNthCalledWith(
        2,
        "/api/v1/suppliers/?page=2",
        expect.any(Object)
      );
    });

    it("returns raw array responses without extra requests", async () => {
      const mockFetch = vi.mocked(fetch);
      mockFetch.mockResolvedValueOnce(
        new Response(JSON.stringify([{ id: "a" }]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );

      const results = await fetchAllPages<{ id: string }>("/api/v1/products/");
      expect(results).toEqual([{ id: "a" }]);
      expect(mockFetch).toHaveBeenCalledTimes(1);
    });
  });
});
