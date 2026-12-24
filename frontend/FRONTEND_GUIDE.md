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
| `/suppliers` | M2 Supplier Registry & `NEW-28` | Live | `fetchAllPages` pagination (`ISSUE-043`), `Draft` / `Complete` / `Archived`, ISO `country_of_registration` (`IN`, `CN`), quick-add Product (`product_type_code`), supplier & product-linked evidence (`?subject_type=supplier|product&subject_id=`, `POST` sends `subject_type` + `subject_id`), and Reviewer-only `NEW-28` `POST /api/v1/evidence/{id}/confirm-failure/` + `GET /api/v1/evidence/{id}/confirmed-failures/` (all 3 roles read) |
| `/products` | M3 Product Catalogue | Live | `fetchAllPages` pagination, CR-16 Mandarin states, D-02 category labels (`(Active MVP)` / `(Phase 2 — inactive)`), required `product_type_code` (`CUMIN_SEEDS` / `BLACK_PEPPER`) |
| `/documents` | M2/M3 Evidence | Live | Metadata-only evidence records (`On Record` / `Metadata Only`) |
| `/readiness` | M4 China Readiness | Live | Baseline v2.2 (`CR-01`–`CR-18`), submission gate, Reviewer decision desk |
| `/requirements` | M5 Buyer Demand | Live | `fetchAllPages` pagination, completeness gate (`BUY-032`), required `product_type_code` (`CUMIN_SEEDS` / `BLACK_PEPPER`), `mark-ready/` & `close/` actions, `Met X of Y` copy, `UNAPPROVED – DEP-13` evidence assurance selector |
| `/matching` | M6/M7 Match Desk | Live | Live M6 `GET/POST /api/v1/matching/runs/`, `/{id}/`, `/{id}/retry/` (Commercial Analyst & Reviewer), `NEW-31` `Not Included (Prefilter)` tab, `D-26` failure/retry, `MET` / `NOT MET` / `UNKNOWN` preference badges, and live M7 `GET/POST /api/v1/matching/dispositions/` (`D-06` codes; Reviewer-only create with confirmation step, all 3 roles read) |
| `/opportunities` | M8 Opportunities | Backend Pending (`404`) | Marked `UNAPPROVED – D-07/D-24`; opt-in synthetic preview; error states suppress empty state (`#128`) |
| `/audit` | M10 Audit (`SCR-07`) | Live | Read-only paginated `/api/v1/audit/events/`, role-scoped filters, error states suppress empty state (`#128`) |
| `/reports` | M10 Reports | Live | Role-scoped audit activity summary |

## 4. Shared Components & Helpers
- **Navigation (`src/components/navigation/`):**
  - `AppSidebar.tsx` — Role-aware navigation, viewport-pinned sticky scroll (`height: 100vh; align-self: flex-start; overflow-y: auto`), hide/collapse toggle rail, responsive stacking below `960px`.
  - `AppHeader.tsx` — User badge, sign-out handler, search input, accessible decorative SVG hiding (`aria-hidden="true"`).
- **Forms & Feedback (`src/components/forms/`, `src/components/feedback/`):**
  - `Button`, `Input`, `Select`, `Textarea`, `FormField` (associates labels and `role="alert"` field errors).
  - `AlertBanner`, `StatusBadge`, `EmptyState`, `LoadingSpinner`, `AccessDenied`.
- **Client & Domain Utilities (`src/lib/`):**
  - `api/client.ts` — `apiFetch` (CSRF retry on `csrf_failed`, `/login?next=` redirect on `401`), `fetchAllPages` (normalizes DRF `next` links to relative `/api/...` paths).
  - `matching/adapter.ts` — `normalizeApiMatchRun` (maps live M6 runs & `NEW-31` `excluded_candidates` in neutral D-21 order) and `toDispositionCode` (`D-06` decided codes).
  - `auth/redirect.ts` — `sanitizeNextUrl` (`^/(?![/\\])` + internal origin check).
  - `a11y/useEscapeKey.ts` — Closes open modals/drawers on `Escape`; paired with `.skipLink` + `#main-content` landmark in `(workspace)/layout.tsx` and `prefers-reduced-motion` in `globals.css`.
  - `readiness/evaluation.ts` — Baseline v2.2 readiness helpers.
  - `requirements/completeness.ts` — `BUY-032` completeness checks, `ACTIVE_PRODUCT_CATEGORY_OPTIONS` (`{ value, label }` keeping backend-accepted wire values while restricting forms to `Agriculture & Food (Active MVP)`), `isRequirementEligibleForMatchRun`, and `buildRequiredEvidenceItem` (`DEP-13`).

## 5. Known Limitations & Pending External Dependencies
- **M8 (`/opportunities`) Persistence:** Backend endpoints are not built (`apps/opportunities/` empty, pending `D-24`/`D-07`). Surfaces `404` as `"Not yet available: backend pending"`.
- **`Run History` Pagination (`/matching`):** The `Run History` selector displays the first page (`PAGE_SIZE` 25) returned newest-first by `/api/v1/matching/runs/?requirement_id=`.
- **Category Wire Values & Units (`NEW-04`, `ISSUE-030`):** Forms use `AGRICULTURE_FOOD`, `product_type_code` (`CUMIN_SEEDS` / `BLACK_PEPPER`), approved unit codes (`METRIC_TONNE`, `KILOGRAM`, `PIECE`, `LITRE`, `CARTON`), and `DAYS` lead time; list filters on `/products` and `/requirements` match both `AGRICULTURE_FOOD` and legacy `"Agriculture and Food"`.
- **Product `origin` (`NEW-04`, `ISSUE-030`):** Product `origin` is no longer pre-filled as `"India"`; blank origins display as `"Not provided"`.
- **`CR-05` & `/opportunities` (`NEW-43`, `D-24`):** `CR-05` stays visible on `/readiness` without blocking Submit; `/opportunities` is labelled `Opportunities (Phase 2)`.
- **Structured Criteria (`ISSUE-046`, `NEW-32`, `DEP-13`):** Evidence assurance levels (`presence`, `source_check`, `declaration_permitted`) are wired and marked `UNAPPROVED – DEP-13` pending Adrika's wording confirmation; `CFG-06`/`CFG-11` product attributes await BNCS approval.
- **Unapproved Labels:** M8 stages/transitions (`D-07`/`D-24`) remain explicitly marked `UNAPPROVED`. (`D-06` disposition codes are now decided.)
- **Pending Reviews / External Checks:** Ajendra's CSP console check (`ISSUE-028`) and Harish's E2E verification (`ISSUE-043`, `#128`).

## 6. Stable Demo Checklist
1. Ensure Django backend is running on `BACKEND_ORIGIN` (default `http://localhost:8000`) and `frontend` runs on `http://localhost:3000` (matching `CSRF_TRUSTED_ORIGINS`).
2. Verify `/login` signs in and redirects safely to `/dashboard`.
3. Walk through `/suppliers` → `/products` → `/readiness` → `/requirements` → `/audit` against live seeded data.
4. On `/matching`, execute and review live match runs against `seed_demo` / live backend data (and use `/opportunities` synthetic preview only if `D-24` remains pending).
5. Demonstrate one denied-access (`403`) case and one backend-error (`5xx`/`404`) state cleanly without silent fallbacks.
