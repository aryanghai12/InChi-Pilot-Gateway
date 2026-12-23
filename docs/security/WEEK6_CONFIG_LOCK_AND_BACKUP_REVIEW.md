# Week 6 Security Regression, Configuration Lock & Backup Protection Review

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Governing Mandate** | [`../../AGENTS.md`](../../AGENTS.md) §C2 (Week 6); [`../ARCHITECTURE.md`](../ARCHITECTURE.md) §7, §8; Baseline v2.2 §14 |
| **Reviewers** | Priyanka Singh (Frontend), Abhishek Kumar (Backend), Vishal Chauhan (Data), Aryan Ghai (Coordination) |
| **Status** | Formal Week 6 Deliverable (1 Dec 2026) · Updated with Week 7 Retest Note (14 Dec 2026 after PRs #113, #118, #123, #126) |

---

## 1. Executive Summary

Per **AGENTS.md §C2 (Week 6)**, this review evaluates four mandatory Week 6 security controls:
1. **Security Headers in [`frontend/next.config.ts`](../../frontend/next.config.ts)** and Playwright header assertions ([`e2e/tests/routing.spec.ts`](../../e2e/tests/routing.spec.ts)).
2. **Docker Compose Reference Environment & `.env.example` Configuration Lock** ([`docker-compose.yml`](../../docker-compose.yml), [`.env.example`](../../.env.example), service templates).
3. **Database Backup & Recovery Protection** ([`database/docs/backup-recovery.md`](../../database/docs/backup-recovery.md), [`docs/IMPLEMENTATION.md`](../IMPLEMENTATION.md), [`.gitignore`](../../.gitignore)).
4. **Hosted Staging Gate (`D-16`)** ([`STAGING_CHECKLIST.md`](STAGING_CHECKLIST.md)) and Week 6 **Security Regression Suite**.

---

## 2. Review of Security Headers (`frontend/next.config.ts`)

Inspection of `frontend/next.config.ts` (lines 49–74) confirms four baseline headers are served on `/:path*`, while `Content-Security-Policy` remains open under `ISSUE-028`:

| Header | Observed in `next.config.ts` | Status | Week 6 Action / Owner |
|---|---|---|---|
| `X-Content-Type-Options` | `nosniff` | **Compliant** (asserted in `e2e/tests/routing.spec.ts`) | Verified. |
| `X-Frame-Options` | `DENY` | **Compliant** (asserted in `e2e/tests/routing.spec.ts`) | Verified. |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | **Compliant** (asserted in `e2e/tests/routing.spec.ts`) | Verified. |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` | **Compliant (Pilot)** | Expand with `payment=(), usb=()` recommended. |
| **`Content-Security-Policy`** | *Missing* | **Open (`ISSUE-028`)** | **Priyanka** to add CSP below; **Ajendra** reviews; **Harish** asserts header in `routing.spec.ts`. |
| `Cross-Origin-Opener-Policy` | *Missing* | Recommended hardening | Set `same-origin`. |
| `Cross-Origin-Resource-Policy` | *Missing* | Recommended hardening | Set `same-origin`. |
| `Strict-Transport-Security` | *Omitted in HTTP dev* | Staging only (`D-16`) | Enable behind HTTPS termination (`NODE_ENV=production` + TLS). |

### Recommended Next.js App Router CSP Baseline (`ISSUE-028`)
```text
default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none';
```
*(In local Next.js dev mode only, `'unsafe-eval'` may be conditioned on `process.env.NODE_ENV !== "production"` so production/Compose builds exclude `unsafe-eval`.)*

---

## 3. Compose Reference Environment & Configuration Lock

### 3.1 `docker-compose.yml` Hardening Assessment
Verified against CIS Docker v1.6.0 & `TD-09` single-origin design (automated regression test `test_sec_22`):
* **Loopback-Only Host Exposure**: `frontend` binds `${FRONTEND_BIND:-127.0.0.1}:${FRONTEND_HOST_PORT:-3000}:3000`; `db` binds `127.0.0.1:${DB_HOST_PORT:-5432}:5432`.
* **Internal Service Isolation (`CIS 5.13`)**: `backend` (`expose: ["8000"]`) and `matching` (`expose: ["8001"]`) publish zero host ports.
* **Fail-Fast Secrets**: Compose requires explicit `POSTGRES_PASSWORD:?` and `DJANGO_SECRET_KEY:?` in `.env` before boot.
* **Single-Origin CORS Override**: `docker-compose.yml` explicitly injects `CORS_ALLOWED_ORIGINS: ""` into `backend`, disabling cross-origin headers inside the container stack even before `ISSUE-017` removes `django-cors-headers`.
* **No Egress Telemetry**: `NEXT_TELEMETRY_DISABLED: "1"`, `HF_HUB_DISABLE_TELEMETRY: "1"`, `TRANSFORMERS_OFFLINE: "1"`. *(Update 22 Dec 2026: the engine loads no model after `NEW-29`, so the two Hugging Face flags are no longer needed and may be removed; `test_sec_33` only requires that any kept flag stays `1`.)*

**Remaining Compose / Runtime Hardening Backlog:**
1. **`CIS 5.10` Resource Limits** (`ISSUE-048` / infrastructure): Add `mem_limit` / `cpus` caps on `matching` and `backend` in `docker-compose.yml`.
2. **Matching Service Auth (`ISSUE-048`)**: Add shared internal bearer/HMAC verification between `backend` and `matching` on the Docker bridge network.

### 3.2 Environment Template Audit (`.env.example` vs Service Templates)

| File | Owner | Audit Status (1 Dec 2026) | Findings / Actions |
|---|---|---|---|
| Root [`.env.example`](../../.env.example) | Ajendra | **Locked in this PR** | Updated `DJANGO_DEBUG=False` (`ISSUE-041`), cleared `EMBEDDING_MODEL_NAME=` and set `EMBEDDING_PROVIDER=none` per **D-21** / **AUD-07** (`test_sec_21`). |
| [`backend/.env.example`](../../backend/.env.example) | Abhishek | **Open (`ISSUE-041`, `ISSUE-017`)** | Still sets `DEBUG=True`, hardcoded `SECRET_KEY`, and `CORS_ALLOWED_ORIGINS=http://localhost:3000...`. Update with `backend/config/settings.py` hardening. |
| [`database/.env.example`](../../database/.env.example) | Vishal | **Open (`ISSUE-032`, `ISSUE-041`)** | Sets `DEBUG=True`, `SECRET_KEY=insecure-dev-key...`, `DB_PASSWORD=change_me`, port `5434`. Align with Compose `database/` consolidation (`ISSUE-042`). |
| [`frontend/.env.example`](../../frontend/.env.example) | Priyanka | **Compliant** | Contains non-secret routing & port configuration only. |

---

## 4. Database Backup Protection Review

Audited [`database/docs/backup-recovery.md`](../../database/docs/backup-recovery.md), [`docs/IMPLEMENTATION.md`](../IMPLEMENTATION.md) (§ backup), and root [`.gitignore`](../../.gitignore):

### 4.1 Controls Verified & Enforced
* **Git Repository Leak Prevention (Applied 1 Dec 2026)**: Added `*.dump`, `*.sql`, `*.sql.gz`, `*.bak`, and `backups/` to [`.gitignore`](../../.gitignore) (asserted in `test_sec_21`) so running `pg_dump > inchi_backup.dump` locally cannot result in committed database snapshots.
* **Synthetic Data Constraint**: Backup docs strictly specify synthetic pilot data only.
* **Safe Restore Isolation**: Procedure restores into a temporary validation database (`inchi_restore_test_vishal`), verifies row counts, and drops the temporary DB afterward rather than overwriting the active DB.

### 4.2 Backup Security Gaps Tracked for Vishal Chauhan (`ISSUE-032` / Week 7)
1. **Unrestricted Dump File Permissions (`/tmp`)**: Container commands write to `/tmp/inchi_db_backup.dump` without setting `umask 077` or `chmod 600`. Recommend enforcing `umask 077` before `pg_dump` and removing `/tmp/inchi_db_backup.dump` immediately after verification.
2. **Stale Container & Port References (`ISSUE-032`)**: `backup-recovery.md` references standalone `inchi_postgres`, `inchi_db`, and port `5433`, whereas Compose uses service `db`, database `inchi_pilot`, and port `5432` (`IMPLEMENTATION.md` lines 462–463).
3. **Audit Trigger Integrity After Restore (`TD-03`)**: Post-restore SQL verification checks `buyer_requirement` counts only. Must also verify `audit_auditevent` row counts and test that the `TD-03` immutability trigger (`0002_enforce_audit_immutability`) remains active after `pg_restore`.
4. **Encrypted Off-Host Storage (if D-16 Staging Provisioned)**: Any backups retained outside ephemeral Compose volumes must be encrypted at rest (AES-256 / GPG) with least-privilege host permissions (`0600`).

---

## 5. Hosted Staging Status (`D-16`) & Week 6 Security Regression Summary

* **Hosted Staging (`D-16`)**: As of **1 Dec 2026**, BNCS has not provisioned a hosted staging server (`REGISTERS.md` D-16: *Staging confirmation pending; Compose is the demo/UAT environment*). Execution of [`STAGING_CHECKLIST.md`](STAGING_CHECKLIST.md) remains gated prior to any external staging admission.
* **Week 6 Security Regression Suite**: Executed full regression in [`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py) adding `test_sec_21` (env/gitignore lock), `test_sec_22` (Compose exposure/secret guardrails), `test_sec_23` (readiness `start-review` & `request-information` RBAC + two-person rule), and `test_sec_24` (read-only assessment `workflow_state` / `readiness_outcome` tamper resistance).
