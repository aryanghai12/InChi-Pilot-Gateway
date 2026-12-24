# Security Headers & Container Hardening Review — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Reviewers** | Priyanka Singh (Frontend), Abhishek Kumar (Backend), Aryan Ghai (Coordination) |
| **Authority** | [`../../AGENTS.md`](../../AGENTS.md) §C2; [`../ARCHITECTURE.md`](../ARCHITECTURE.md) §7, §8; [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §14.1 |
| **Status** | Week 7 Updated Review (Synced 14 Dec 2026 with PR #113, #118, #126, `test_sec_22`, `test_sec_35`) |

---

## 1. Executive Summary

This security review provides a comprehensive defense-in-depth assessment of:
1. **HTTP Security Headers** enforced at the client-facing Next.js edge (`frontend/next.config.ts`) and Django application tier (`backend/config/settings.py`).
2. **Edge Proxy Architecture & Trust Boundaries** governing the single-origin reverse proxy (`TD-09`, `TD-10`).
3. **Container Hardening Posture** evaluated against the **CIS Docker Community Edition Benchmark v1.6.0** across all four Docker Compose services (`frontend`, `backend`, `matching`, `db`).

The evaluation confirms that the single-origin architecture effectively protects session tokens from cross-origin exposure (`django-cors-headers` removed in PR #118). Furthermore, PR #113 added `Content-Security-Policy`, `Cross-Origin-Opener-Policy`, and `X-DNS-Prefetch-Control`, while PR #126 removed `FALLBACK_DEMO_USER` and added `sanitizeNextUrl`. Remaining gaps for final Gate 4/5 sign-off are documented below (omitted `object-src 'none'` + console check on `ISSUE-028`, HSTS/TLS behind hosted `D-16` proxy, and Docker CIS 5.10/5.12 resource caps).

---

## 2. HTTP Security Headers Audit

### 2.1 Current Implementation Status (`frontend/next.config.ts`)

Inspection of [`frontend/next.config.ts`](../../frontend/next.config.ts) (verified 14 Dec 2026 via `test_sec_35`) confirms PR #113 added `X-DNS-Prefetch-Control`, `Cross-Origin-Opener-Policy`, and `Content-Security-Policy` alongside the four original headers on `/:path*`:

```typescript
// Client-side security headers (ARCHITECTURE.md §7, PR #113)
async headers() {
  return [
    {
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        { key: "X-DNS-Prefetch-Control", value: "off" },
        { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
        {
          key: "Content-Security-Policy",
          value: [
            "default-src 'self'",
            `script-src 'self' 'unsafe-inline'${process.env.NODE_ENV === "production" ? "" : " 'unsafe-eval'"}`,
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: blob:",
            "font-src 'self' data:",
            "connect-src 'self'",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
          ].join("; "),
        },
      ],
    },
  ];
}
```

### 2.2 Header-by-Header Evaluation & Gap Analysis

| Header | Current Value (`main`) | Target / Staging Recommendation | Assessment & Risk Analysis |
|---|---|---|---|
| **`X-Content-Type-Options`** | `nosniff` | `nosniff` | **Compliant.** Prevents MIME-confusion attacks (`e2e/tests/routing.spec.ts` + `test_sec_35`). |
| **`X-Frame-Options`** | `DENY` | `DENY` | **Compliant.** Prevents clickjacking by prohibiting rendering inside `<iframe>`, `<frame>`, `<embed>`, or `<object>`. |
| **`Referrer-Policy`** | `strict-origin-when-cross-origin` | `strict-origin-when-cross-origin` | **Compliant.** Sends full path only to same-origin requests; truncates to origin for cross-origin HTTPS requests. |
| **`Permissions-Policy`** | `camera=(), microphone=(), geolocation=()` | `camera=(), microphone=(), geolocation=(), payment=(), usb=()` | **Adequate (Pilot).** Restricts browser hardware APIs; expanding `payment`/`usb` is optional hardening. |
| **`X-DNS-Prefetch-Control`** | `off` | `off` | **Compliant (PR #113).** Disables unsolicited DNS prefetching (`test_sec_35`). |
| **`Cross-Origin-Opener-Policy`** | `same-origin` | `same-origin` | **Compliant (PR #113).** Isolates browsing contexts (`test_sec_35`). |
| **`Content-Security-Policy` (CSP)** | `default-src 'self'`; `script-src 'self' 'unsafe-inline'` (dev `'unsafe-eval'`); `style-src 'self' 'unsafe-inline'`; `img-src 'self' data: blob:`; `font-src 'self' data:`; `connect-src 'self'`; `frame-ancestors 'none'`; `base-uri 'self'`; `form-action 'self'` | Add explicit `object-src 'none'`; nonce-based `script-src` in Phase 2 | **Security Review Complete (`ISSUE-028`, 21 Dec).** PR #113 implemented baseline CSP excluding `'unsafe-eval'` in production (`test_sec_35`). The live browser check on 21 Dec found no CSP violations (`REMEDIATION_REGISTER.md` §5). `object-src 'none'` was added on `main` (re-verified 24 Dec 2026). `script-src 'unsafe-inline'` (Next.js App Router without nonces) stays as R3, Phase 2 hardening. |
| **`Strict-Transport-Security` (HSTS)** | *Omitted in local HTTP dev* | `max-age=31536000; includeSubDomains; preload` | **Omitted by Design in Local Dev; Mandatory for Hosted Staging (`D-16`).** Local dev runs on plain HTTP (`http://localhost:3000`). Enforced at TLS proxy in `STAGING_CHECKLIST.md`. |
| **`Cross-Origin-Resource-Policy` (CORP)** | *Not set* | `same-origin` | **Recommended.** Optional defense-in-depth hardening (`test_sec_35`). |

---

## 3. Edge Proxy & Single-Origin Architecture Review (`TD-09`, `TD-10`)

### 3.1 Trust Boundary Analysis

```
  [ Browser Client ]
          │
          │ HTTP Request (Single Origin: http://localhost:3000)
          ▼
┌─────────────────────────────────────────────────────────────┐
│ Next.js Standalone Edge Server (Port 3000)                  │
│   • Serves static assets & React Server/Client Components    │
│   • Injects Security Headers (Section 2)                    │
│   • Rewrites /api/:path* -> http://backend:8000/api/:path*  │
│   • Rewrites /{ADMIN_URL_PATH}/* -> http://backend:8000/... │
│   • NO Node.js Server Actions, NO Auth logic, NO Secrets    │
└─────────────────────────────────────────────────────────────┘
          │ Internal Docker Network (172.x.x.x)
          ▼
┌─────────────────────────────────────────────────────────────┐
│ Django 5.2 Application Layer (Port 8000)                    │
│   • Validates Session Cookie (`sessionid`)                  │
│   • Validates CSRF Token (`csrftoken` & `X-CSRFToken`)      │
│   • Enforces RBAC Policy (`policy.py`)                      │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Security Invariants & Verification Checklist

1. **Cookie Boundary Preservation**: Because browser requests originate from `http://localhost:3000` and are reverse-proxied internally, session cookies (`sessionid`) and CSRF tokens (`csrftoken`) are stored as **first-party cookies** on port 3000. PR #118 removed `django-cors-headers` completely (`ISSUE-017` — only unused `CORS_ALLOWED_ORIGINS: ""` remains in `docker-compose.yml:78`).
2. **Zero-Trust Rendering Boundary (`TD-10`)**:
   - Next.js acts strictly as a reverse proxy for data operations.
   - All authorization checks are executed exclusively in Django (`apps.accounts.permissions.RolePermission`).
   - Frontend route middleware (`frontend/src/middleware.ts`) was **removed in PR #113** (`NEW-07` closed, `test_sec_35`).
   - `ISSUE-022/023` & `ISSUE-024` are **resolved in PR #126 (11 Dec)**: `FALLBACK_DEMO_USER` / `demo-session` were removed from `(workspace)/layout.tsx` and `sanitizeNextUrl()` validates post-login redirects (`test_sec_35`, `safeguards.test.ts`, `redirect.test.ts`).
3. **Host & Origin Validation**:
   - `ALLOWED_HOSTS` in Django strictly includes `localhost,127.0.0.1,backend`.
   - `CSRF_TRUSTED_ORIGINS` in Django is configured to `http://localhost:3000,http://127.0.0.1:3000`.
   - Header spoofing via `X-Forwarded-Host` is rejected because `USE_X_FORWARDED_HOST = False` by default.

---

## 4. Container Hardening & CIS Docker Benchmarks Audit

Evaluation of container images and orchestrations against **CIS Docker Community Edition Benchmark v1.6.0**:

### 4.1 Image & Runtime Configuration Matrix

| CIS Benchmark Control | Evaluation Target | Implementation Status | Findings & Remediation |
|---|---|---|---|
| **CIS 4.1**: Create a user for the container | `backend/Dockerfile` | **PASS** | `RUN groupadd --system --gid 1001 inchi && useradd --system --uid 1001 --gid inchi inchi`<br>Switches to `USER inchi` before entrypoint. |
| **CIS 4.1**: Create a user for the container | `backend/Dockerfile` (matching) | **PASS** | `USER inchi` specified on line 34. |
| **CIS 4.1**: Create a user for the container | `frontend/Dockerfile` | **PASS** | `RUN addgroup --system --gid 1001 nodejs && adduser --system --uid 1001 nextjs`<br>`USER nextjs` specified on line 47. |
| **CIS 4.2**: Use trusted base images | All Dockerfiles | **PASS** | Uses official minimal upstream images: `python:3.12.16-slim-bookworm`, `node:20-alpine`, `pgvector/pgvector:0.8.6-pg17-bookworm`. |
| **CIS 4.3**: Do not install unnecessary packages | All Dockerfiles | **PASS** | Minimal slim/alpine bases; multi-stage builds prune devDependencies in `frontend/Dockerfile` (`standalone` output). |
| **CIS 4.6**: Add HEALTHCHECK instruction | All Dockerfiles | **PASS** | `backend`: Native Python HTTP check on `/api/v1/health/`<br>`matching`: Native Python HTTP check on `/health`<br>`db`: `pg_isready` check via Compose. |
| **CIS 5.1**: Do not disable AppArmor / Seccomp | `docker-compose.yml` | **PASS** | Default seccomp profiles retained; no `--privileged` flags used. |
| **CIS 5.4**: Do not expose host namespaces | `docker-compose.yml` | **PASS** | Containers use isolated bridge network namespaces; no `network_mode: host`. |
| **CIS 5.7**: Do not map privileged ports (<1024) | `docker-compose.yml` | **PASS** | Only non-privileged host ports mapped: 3000 (frontend) and 5432 bound strictly to `127.0.0.1`. |
| **CIS 5.10**: Limit memory & CPU usage | `docker-compose.yml` | **GAP (Medium)** | Resource limits (`deploy.resources.limits`) not set in `docker-compose.yml`. AI vector processing could cause host resource contention. |
| **CIS 5.12**: Mount container's root filesystem as read-only | All services | **GAP (Low - Pilot)** | Writable root filesystems in use. `backend` requires writable `/app/staticfiles` and `/app` for gunicorn socket. Recommend ephemeral `tmpfs` mounts for `/tmp` in production. |
| **CIS 5.13**: Restrict incoming traffic (Least Privilege) | `docker-compose.yml` | **PASS** | `backend` and `matching` ports (8000, 8001) use Compose `expose` (internal network only), preventing direct host or external network bypass. |

---

## 5. Security Action Plan & Remediation Tasks

1. **Task SEC-ACT-01 (Priyanka - Frontend)**:
   - Add Content Security Policy (CSP) header to `frontend/next.config.ts`.
   - Add `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Resource-Policy: same-origin`.
2. **Task SEC-ACT-02 (Abhishek - Backend)**:
   - Verify `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = 'Lax'`, and `CSRF_COOKIE_HTTPONLY = False` (required for JS reader).
   - In production/staging environment, enforce `SESSION_COOKIE_SECURE = True` and `CSRF_COOKIE_SECURE = True`.
3. **Task SEC-ACT-03 (Vishal / DevSecOps - Infrastructure)**:
   - Add explicit resource constraints (CPU / Memory limits) in `docker-compose.yml` for the `matching` service to prevent DoS via unconstrained vector calculations.

