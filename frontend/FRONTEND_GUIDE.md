# InChi Pilot Gateway — Frontend Handover Guide (Week 8)

## 1. Stack & Architecture Boundary
- **Framework:** Next.js 16.4.6 (App Router), React 19, TypeScript, TanStack Query, plain CSS Modules.
- **Single-Origin Proxy (`TD-09`):** `next.config.ts` rewrites `/api/*`, `/${ADMIN_URL_PATH}/*`, and `/${DJANGO_STATIC_PREFIX}/*` to `BACKEND_ORIGIN` (default `http://localhost:8000`).
- **Rendering Boundary (`TD-10`):** All data pages are Client Components using `apiFetch` (`frontend/src/lib/api/client.ts`) with same-origin session cookies and `X-CSRFToken`. There are no Next.js Route Handlers, Server Actions, `src/app/api/`, or `middleware.ts` authorisation checks.
- **Security Headers (`ISSUE-028`):** `next.config.ts` sets `Content-Security-Policy` (omitting `'unsafe-eval'` in `NODE_ENV === "production"`), `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, and `X-DNS-Prefetch-Control`.

## 2. Environment Variables & Commands
Set in `.env` / environment (never commit real secrets):
- `BACKEND_ORIGIN` (default `http://localhost:8000`)
- `ADMIN_URL_PATH` (default `admin`)
- `DJANGO_STATIC_PREFIX` (default `static`)

Run from `frontend/` (or `npm --prefix frontend run <script>`):
- `npm run dev` — Start development server (`next dev --webpack`)
- `npm run build` — Production standalone build (`next build`)
- `npm run start` — Serve production build
- `npm run typecheck` — TypeScript check (`tsc --noEmit`)
- `npm run lint` — ESLint (`eslint .`)
- `npm test` — Vitest + React Testing Library (`vitest run`)
- `npm run generate-types` — Regenerate `src/lib/api/schema.d.ts` from `../docs/api/openapi.yaml`

## 3. Routes & Module Map

| Route | Module | Status | Notes |
|---|---|---|---|
| `/` | Public Gateway | Live | Executive landing page (`src/app/page.tsx`) aligned with Baseline v2.2 & D-05 |
| `/login` | M1 Auth | Live | CSRF bootstrap + session login; `sanitizeNextUrl` prevents open redirects (`ISSUE-024`) |
| `/dashboard` | M9 Dashboard (`SCR-01`) | Live | Wired to `GET /api/v1/dashboard/summary/`; qualitative outcomes & `work_queue` |
| `/suppliers` | M2 Supplier Registry | Live | `fetchAllPages` pagination (`ISSUE-043`), `Draft` / `Complete` / `Archived`, ISO `country_of_registration` (`IN`, `CN`) |
| `/products` | M3 Product Catalogue | Live | `fetchAllPages` pagination, CR-16 Mandarin states, D-02 category labels (`(Active MVP)` / `(Phase 2 — inactive)`) |
| `/documents` | M2/M3 Evidence | Live | Metadata-only evidence records (`On Record` / `Metadata Only`) |
| `/readiness` | M4 China Readiness | Live | Baseline v2.2 (`CR-01`–`CR-18`), submission gate, Reviewer decision desk |
| `/requirements` | M5 Buyer Demand | Live | `fetchAllPages` pagination, completeness gate (`BUY-032`), `mark-ready/` & `close/` actions, `Met X of Y` copy |
| `/matching` | M6/M7 Match Desk | Backend Pending (`404`) | `Ready for Matching` guard, `M7-AC5` safeguard, opt-in `"Synthetic demo data: not persisted"` preview |
| `/opportunities` | M8 Opportunities | Backend Pending (`404`) | Marked `UNAPPROVED – D-07/D-24`; opt-in synthetic preview; error states suppress empty state (`#128`) |
| `/audit` | M10 Audit (`SCR-07`) | Live | Read-only paginated `/api/v1/audit/events/`, role-scoped filters, error states suppress empty state (`#128`) |
| `/reports` | M10 Reports | Live | Role-scoped audit activity summary |

## 4. Shared Components & Helpers
- **Navigation (`src/components/navigation/`):**
  - `AppSidebar.tsx` — Role-aware navigation, viewport-pinned sticky scroll (`height: 100vh; align-self: flex-start; overflow-y: auto`), hide/collapse toggle rail, responsive stacking below `960px`.
  - `AppHeader.tsx` — User badge, sign-out handler, accessible decorative SVG hiding (`aria-hidden="true"`).
- **Forms & Feedback (`src/components/forms/`, `src/components/feedback/`):**
  - `Button`, `Input`, `Select`, `Textarea`, `FormField` (associates labels and `role="alert"` field errors).
  - `AlertBanner`, `StatusBadge`, `EmptyState`, `LoadingSpinner`, `AccessDenied`.
- **Client & Domain Utilities (`src/lib/`):**
  - `api/client.ts` — `apiFetch` (CSRF retry on `csrf_failed`, `/login?next=` redirect on `401`), `fetchAllPages` (normalizes DRF `next` links to relative `/api/...` paths).
  - `auth/redirect.ts` — `sanitizeNextUrl` (`^/(?![/\\])` + internal origin check).
  - `a11y/useEscapeKey.ts` — Closes open modals/drawers on `Escape`; paired with `.skipLink` + `#main-content` landmark in `(workspace)/layout.tsx` and `prefers-reduced-motion` in `globals.css`.
  - `readiness/evaluation.ts` — Baseline v2.2 readiness helpers.
  - `requirements/completeness.ts` — `BUY-032` completeness checks, `PRODUCT_CATEGORY_OPTIONS` (`{ value, label }` keeping backend-accepted wire values while displaying `Agriculture & Food (Active MVP)`), and `isRequirementEligibleForMatchRun`.

## 5. Known Limitations & Pending External Dependencies
- **M6/M7 (`/matching`) & M8 (`/opportunities`) Persistence:** Backend endpoints are not yet published in `docs/api/openapi.yaml` (blocked on `DEP-04` matching models and `D-24`/`D-07`). Both pages surface `404` as `"Not yet available: backend pending"`.
- **Category Wire Values (`NEW-04`):** `BuyerRequirementSerializer` on `main` currently accepts `"Agriculture and Food"` (and the 7 existing choices) and rejects `"Agriculture & Food"` or `"Petroleum Products"`. The UI displays `"Agriculture & Food (Active MVP)"` while sending `"Agriculture and Food"` until Vishal's migration updates the backend to `"AGRICULTURE_FOOD"`.
- **Product `origin` & `CUMIN_SEEDS`/`BLACK_PEPPER` (`NEW-04`):** Product `origin` currently defaults to `"India"` (free text) and no product-type field exists in `openapi.yaml` yet.
- **Structured Criteria & Assurance Levels (`ISSUE-046`, `NEW-32`, `NEW-33`):** Waiting on BNCS approval of the `CFG-06`/`CFG-11` attribute dictionary and backend schema updates.
- **Unapproved Labels:** `ReviewerDisposition` (`D-06`) and M8 stages/transitions (`D-07`/`D-24`) are explicitly marked `UNAPPROVED`.
- **Pending Reviews / External Checks:** Ajendra's CSP console check (`ISSUE-028`) and Harish's E2E verification (`ISSUE-043`, `#128`).

## 6. Stable Demo Checklist
1. Ensure Django backend is running on `BACKEND_ORIGIN` (default `http://localhost:8000`) and `frontend` runs on `http://localhost:3000` (matching `CSRF_TRUSTED_ORIGINS`).
2. Verify `/login` signs in and redirects safely to `/dashboard`.
3. Walk through `/suppliers` → `/products` → `/readiness` → `/requirements` → `/audit` against live seeded data.
4. On `/matching` and `/opportunities`, use the explicit **"Load Synthetic Demo Preview (Not Persisted)"** toggle if backend `IF-08` endpoints are still pending.
5. Demonstrate one denied-access (`403`) case and one backend-error (`5xx`/`404`) state cleanly without silent fallbacks.
