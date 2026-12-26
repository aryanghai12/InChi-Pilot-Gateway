# Secure Staging Checklist — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Week 8 handover version (updated 16 Dec 2026 for `main` `379b814`) — **Execution Pending BNCS Host Provision (D-16)** |
| **Authority** | [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §4 (M11-AC9); [`../ARCHITECTURE.md`](../ARCHITECTURE.md) §8, §9 (D-16) |

---

## 1. Scope & Preconditions

Per **Decision D-16**, the containerized Docker Compose stack is the authoritative reference environment for demonstrations, UAT, and evaluation. **Hosted staging is optional.** 

If BNCS provides a hosted non-production server, this checklist **must be executed and signed off by the DevSecOps Engineer (Ajendra)** prior to loading any data or admitting users.

---

## 2. Pre-Staging Security Verification Checklist

### 2.1 Transport Layer & TLS Security
- [ ] **HTTPS Enforcement**: HTTP requests strictly redirect to HTTPS (301 Permanent Redirect).
- [ ] **TLS Version**: TLS 1.3 enforced (minimum TLS 1.2 permitted; TLS 1.0/1.1 disabled).
- [ ] **Valid Certificate**: Valid TLS certificate issued by an approved CA (no self-signed certificates in staging).
- [ ] **Security Headers**: Verified in `next.config.ts`:
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - Content Security Policy (CSP) present on every route; `'unsafe-eval'` absent from the production build. `script-src 'unsafe-inline'` (Next.js without nonces) is either replaced by nonces or its acceptance by the mentor/BNCS is recorded (`RESIDUAL_RISK_STATEMENT.md` Risk 1).

### 2.2 Django Application & Environment Hardening
- [ ] **`DEBUG = False`**: Formally verified that Django `DEBUG` is set to `False`.
- [ ] **Deploy Check**: `python manage.py check --deploy` on the staging settings shows no `security.*` warning. Locally only `W004` (HSTS) and `W008` (SSL redirect) remain, because Compose serves HTTP; staging must clear both through `SECURE_HSTS_SECONDS` / `SECURE_SSL_REDIRECT` or the HTTPS proxy.
- [ ] **Unique Secret Key**: `SECRET_KEY` is generated for staging only and never reused from local or CI; the app refuses to start without it.
- [ ] **PostgreSQL Only**: `DATABASE_URL` points at PostgreSQL 17 and `USE_SQLITE` is unset (SQLite has no audit trigger).
- [ ] **Host Restriction**: `ALLOWED_HOSTS` configured with exact staging domain; no wildcard `*`.
- [ ] **CSRF Protection**: `CSRF_TRUSTED_ORIGINS` explicitly matches the staging HTTPS origin.
- [ ] **Proxy SSL Header**: `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` active *only* behind the verified staging reverse proxy.
- [ ] **Admin URL Obfuscation**: `ADMIN_URL_PATH` set to a non-standard secret path from environment variables; standard `/admin/` path returns 404.

### 2.3 Session & Cookie Attributes
- [ ] **Secure Session Cookie**: `SESSION_COOKIE_SECURE = True`.
- [ ] **Secure CSRF Cookie**: `CSRF_COOKIE_SECURE = True`.
- [ ] **HttpOnly Protection**: `SESSION_COOKIE_HTTPONLY = True`.
- [ ] **SameSite Policy**: `SESSION_COOKIE_SAMESITE = 'Lax'`.
- [ ] **Session Expiry**: Maximum timeout set to 28,800 seconds (8 hours).

### 2.4 Database & Storage Isolation
- [ ] **Dedicated DB User**: PostgreSQL connection uses a non-superuser application role with restricted privileges.
- [ ] **Database Network Isolation**: PostgreSQL port `5432` is bound only to the internal Docker network or `localhost`, not publicly exposed to the internet.
- [ ] **Encrypted Communication**: Inter-service traffic between Django and PostgreSQL enforces SSL where supported.
- [ ] **Audit Trigger Active**: PostgreSQL trigger on `AuditEvent` actively verified to block `UPDATE` and `DELETE`.

### 2.5 Synthetic Data & Secrets Hygiene
- [ ] **Zero Real Data**: Verified that database contains *only* synthetic data generated via `manage.py seed_demo`.
- [ ] **Secrets from Environment**: All secrets (database password, Django `SECRET_KEY`, initial admin password) injected exclusively via secure environment variables.
- [ ] **Log Redaction**: Verified that application stdout logs contain no plaintext passwords, session IDs, or CSRF tokens.

### 2.6 Service Authentication, Throttling & Supply Chain
- [ ] **Engine Service Auth (`O-3`, `ISSUE-048`)**: Django sends `X-Engine-Token` and the engine refuses any call without the right token (no default value, constant-time compare, never logged). The `matching` service has no published port.
- [ ] **No CORS**: No `Access-Control-Allow-*` headers are returned; no `CORS_*` settings remain (`TD-09`, `ISSUE-017`).
- [ ] **Shared Throttle Cache (`TD-04`)**: A shared cache (`DatabaseCache`, `createcachetable` at start-up) is configured, so the 5 failed logins/minute limit holds across all Gunicorn workers. If a reverse proxy is added, `NUM_PROXIES` is reviewed with Security before it changes.
- [ ] **Clean Scans on the Deployed Commit**: `pip-audit` (all six Python manifests), `npm audit --omit=dev --audit-level=high` (frontend) and `gitleaks` report nothing; any remaining dev-only advisory is listed in `REMEDIATION_REGISTER.md` (`SEC-09`).
- [ ] **Unapproved Code Fenced (`NEW-29`)**: The semantic-similarity module is removed or proven unreachable, and `EMBEDDING_PROVIDER=none`.

---

## 3. Sign-Off Record

| Role | Name | Decision | Date |
|---|---|---|---|
| **DevSecOps Engineer** | Ajendra Nath Tripathi | *Pending Staging Provision* | — |
| **Technical Mentor / BNCS** | — | *Pending Staging Provision* | — |

