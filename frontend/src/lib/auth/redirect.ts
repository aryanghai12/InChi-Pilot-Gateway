const INTERNAL_BASE = "http://internal.invalid";

/**
 * Sanitizes the post-login `next` redirect parameter to prevent open redirects.
 * Accepts only same-origin relative paths matching `^/(?![/\\])` whose parsed URL
 * origin remains internal; otherwise defaults to `/dashboard`.
 */
export function sanitizeNextUrl(rawNext: string | null | undefined): string {
  if (!rawNext) return "/dashboard";
  const trimmed = rawNext.trim();
  try {
    if (
      /^\/(?![/\\])/.test(trimmed) &&
      new URL(trimmed, INTERNAL_BASE).origin === INTERNAL_BASE
    ) {
      return trimmed;
    }
  } catch {
    // Malformed URL: fall back to /dashboard
  }
  return "/dashboard";
}
