/**
 * Sanitizes the post-login `next` redirect parameter to prevent open redirects.
 * Accepts only same-origin relative paths matching `^/(?!/|\\\\)`; otherwise defaults to `/dashboard`.
 */
export function sanitizeNextUrl(rawNext: string | null | undefined): string {
  if (!rawNext) return "/dashboard";
  const trimmed = rawNext.trim();
  if (/^\/(?![/\\])/.test(trimmed)) {
    return trimmed;
  }
  return "/dashboard";
}
