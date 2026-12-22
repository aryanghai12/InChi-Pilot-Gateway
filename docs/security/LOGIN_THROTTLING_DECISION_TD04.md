# Technical Decision Record: TD-04 — Login Rate Limiting & Throttling

| Attribute | Specification |
|---|---|
| **Decision ID** | **TD-04** (`ISSUES.md` `NEW-06` — Implemented) |
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Reviewers** | Adrika T Kumar (Product UX), Priyanka Singh (Frontend), Abhishek Kumar (Backend), Aryan Ghai (Coordination), Harish Pal (QA) |
| **Status** | **Decided & Merged in PR #108 (Merged 9 Dec 2026 — Shared `DatabaseCache` Merged in PR #150, Retested 21 Dec — Remaining Follow-Ups: Aryan `ARCHITECTURE.md §9` `TD-04` Limitation Text, Priyanka 429 Countdown UI)** |
| **Target Architecture** | [`../../backend/config/settings.py`](../../backend/config/settings.py), [`../../backend/apps/accounts/throttling.py`](../../backend/apps/accounts/throttling.py), [`../../backend/apps/accounts/views.py`](../../backend/apps/accounts/views.py), [`../../backend/config/exceptions.py`](../../backend/config/exceptions.py) |
| **Threat Mitigated** | **T-DS-02**: Credential Stuffing & Authentication Brute Force |

---

## 1. Problem Statement & Threat Surface

InChi Pilot Gateway is a private internal application intended strictly for authorized BNCS personnel. The login endpoint (`POST /api/v1/auth/login/`) handles password verification and session establishment.

Without login rate limiting (`NEW-06`, re-verified 30 Nov: 15 consecutive failed logins all returned HTTP 400):
1. Automated credential-guessing scripts could issue unlimited brute-force login attempts.
2. High-frequency failed login requests could exhaust CPU via repeated PBKDF2 password hashing.

---

## 2. Technical Evaluation & Architecture Options

| Option | Architecture | Evaluation |
|---|---|---|
| **Option A**: Reverse Proxy / Edge Throttling (Next.js) | Enforce rate limiting inside Next.js Node.js middleware. | **Rejected**: Violates **TD-10** (no auth/security boundary in Next.js) and fails when Django is called directly in API tests. |
| **Option B**: External Redis Cluster Throttling | Dedicated Redis service managing sliding windows. | **Deferred to Phase 2**: InChi v0.1 uses PostgreSQL + Django cache without Redis; adding a new service violates AGENTS.md §B rule 8. |
| **Option C**: `FailedLoginRateThrottle(ScopedRateThrottle)` on `login` scope | Subclasses DRF `ScopedRateThrottle` (`scope = "login"`), reading `DEFAULT_THROTTLE_RATES["login"]` (`5/minute`) and tracking failed attempts per hashed normalised attempted email (`REMOTE_ADDR` fallback when email is omitted; `NUM_PROXIES = 0` ignores `X-Forwarded-For`). | **APPROVED & IMPLEMENTED**: Zero external dependencies; blocks 6th+ failure with HTTP 429 **before** password hashing runs, resists rotating `X-Forwarded-For` headers, avoids locking out other users behind the Next.js proxy/NAT, and avoids false positives against multi-session Playwright E2E test suites (`e2e/tests/`). |

---

## 3. Decision & Backend Technical Specification

### 3.1 Rate Limit Policy

| Scope | Rate Limit | Target Endpoints | Justification |
|---|---|---|---|
| **`login`** | **`5/minute` per worker** (`FailedLoginRateThrottle`) | `POST /api/v1/auth/login/` ONLY | Blocks after 5 **failed** login attempts per minute per worker process per hashed normalised attempted email (`REMOTE_ADDR` fallback when omitted or unparseable, ignoring `X-Forwarded-For`); returns HTTP 429 before PBKDF2 executes. Valid logins do not consume this budget. `DEFAULT_THROTTLE_CLASSES` is intentionally omitted so `/api/v1/auth/csrf/` and other routes do not share one container-IP bucket behind Next.js (`TD-09`). |

### 3.2 Error Response Envelope & HTTP 429 Semantics

When the failed-login threshold is exceeded, `config/exceptions.py::custom_exception_handler` formats the `Throttled` exception into the uniform API error envelope and preserves DRF's integer `Retry-After` response header:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 58
Content-Type: application/json
```

```json
{
  "code": "throttled",
  "message": "Request was throttled. Expected available in 58 seconds.",
  "field_errors": {},
  "correlation_id": "c1f73809-54bc-4184-b0d7-21752b04f128"
}
```

### 3.3 Implementation Summary

1. **`backend/config/settings.py`**: Configures `NUM_PROXIES = 0` (so `ScopedRateThrottle.get_ident()` ignores client-spoofed `X-Forwarded-For` headers) and `DEFAULT_THROTTLE_RATES = {"login": os.getenv("THROTTLE_LOGIN_RATE", "5/minute")}`. Global `DEFAULT_THROTTLE_CLASSES` is intentionally **not** set so anonymous endpoints like `/api/v1/auth/csrf/` are never rate-limited globally under the shared Next.js container IP.
2. **`backend/apps/accounts/throttling.py` & `views.py`**: `LoginView` uses `throttle_classes = [FailedLoginRateThrottle]` (`throttle_scope = "login"`), keying on hashed `normalise_attempted_email(request.data)` with strict `REMOTE_ADDR` fallback (even on unparseable payloads) and calling `throttle.record_failure(request)` when `LoginSerializer` raises `ValidationError`.
3. **`backend/config/exceptions.py`**: Maps `rest_framework.exceptions.Throttled` to `HTTP 429 Too Many Requests` with `code: "throttled"` while retaining `Retry-After`.

### 3.4 Multi-Worker Runtime Scope (Resolved by the Shared `DatabaseCache`)

**Resolved 21 Dec 2026.** PR #150 (Abhishek) configured the shared `DatabaseCache` (`django_cache` table in the existing database). Security retest on `main` `a794399`: two separate Django processes on one database, wrong passwords sent alternately to each; attempts 1 to 5 returned `400`, and attempts 6 to 8 returned `429` from both processes. The limit is now 5 per minute per attempted email across workers. The retest used SQLite; Gunicorn with PostgreSQL in Compose was not run.

The original limitation, before PR #150, is kept below for history.

Because `backend/config/settings.py` defined no shared `CACHES` backend, Django defaulted to per-process `LocMemCache`:
* **Effective Compose Limit (`5 × workers`)**: `backend/Dockerfile:62` starts `gunicorn ... --workers ${GUNICORN_WORKERS:-3}`. Each worker maintains an independent `LocMemCache` dictionary, so in the 3-worker Compose runtime an attacker gets up to **`5 × 3 = 15` failed login attempts per minute** per target email before every worker independently saturates, and request-level throttling depends on which worker serves the request.
* **Test Scope Caveat**: Automated pytest cases (`test_sec_20`, `test_sec_20b`) execute inside Django's single-process `APIClient` and therefore **only prove single-process behaviour**.
* **Remediation / Upgrade Path (Owner: `@Abhishekkumar071`, `AGENTS.md §C5`)**: To enforce a strict `5/minute` ceiling across all Gunicorn workers without adding a new service (`AGENTS.md §B rule 8`), configure Django `DatabaseCache` (`CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "django_cache"}}`) backed by the existing PostgreSQL instance with `python manage.py createcachetable` in backend start-up. Until `@Abhishekkumar071` approves and owns that `CACHES` change, `5 × GUNICORN_WORKERS` (`15/min` on 3 workers) is recorded here and in [`RESIDUAL_RISK_STATEMENT.md`](RESIDUAL_RISK_STATEMENT.md) as an explicit pilot limitation.

---

## 4. Expected Frontend Behaviour & User-Facing Experience (Product UX Alignment)

To ensure the security control translates into a predictable, accessible experience on `/login` (owned by Priyanka Singh, UX spec aligned with Adrika T Kumar), the frontend login flow (`frontend/src/app/login/page.tsx` and `apiFetch()` client handling) should implement the following four behaviours whenever `POST /api/v1/auth/login/` returns **HTTP 429** (`code === "throttled"`):

1. **Clear & Understandable Rate-Limit Message (Distinct from Invalid Credentials)**:
   - Do **not** display a generic *"Invalid email or password"* or unhandled server error when HTTP 429 is returned.
   - Render an explicit, accessible status banner (`role="alert"` / `aria-live="polite"`) explaining that sign-in has been temporarily paused due to repeated unsuccessful attempts.
2. **Communicate Remaining Retry Time (`Retry-After`)**:
   - Read the HTTP `Retry-After` response header (falling back to parsing the seconds from `message` or a conservative `60` second default if stripped by an intermediate proxy).
   - Display the remaining cooldown clearly to the user, e.g.:
     > *"Too many unsuccessful sign-in attempts from this browser or network. Please wait **{seconds} seconds** before trying again."*
   - Run a 1-second client countdown timer so the remaining wait time updates dynamically and clears cleanly at `0`.
3. **Prevent Confusing Repeated Submissions During Active Cooldown**:
   - While the `Retry-After` countdown is active (`seconds > 0`), **disable the Sign In submit button** (showing a clear label such as *"Try again in {seconds}s"*) and guard form submission so accidental double-clicks or Enter presses cannot fire redundant 429 requests.
   - Re-enable the submit button automatically once the countdown reaches `0` (and clear any stale password-input error styling if the user edits their credentials).
4. **Provide an Appropriate Internal Support Route (`D-12`)**:
   - Because InChi Pilot Gateway v0.1 prohibits public self-registration and automated email password resets (**Decision D-12**), persistent login failures require human administrator assistance.
   - Display calm, actionable support guidance alongside or below the cooldown banner:
     > *"Need help signing in or forgot your password? Contact your **Platform Administrator** or **BNCS internal pilot support** to verify your account status or reset your credentials."*

### 4.1 Shared Office Network / Corporate NAT & Reverse-Proxy Considerations

Behind the Next.js reverse proxy (`TD-09`), client-supplied `X-Forwarded-For` headers are untrusted (`NUM_PROXIES = 0`):

* **Spoof-Resistant Per-Account Isolation**: `FailedLoginRateThrottle.get_cache_key()` keys on SHA-256 of `normalise_attempted_email(request.data)` rather than `X-Forwarded-For`, stopping attackers from bypassing the 5/minute limit by rotating headers while preventing one user's wrong passwords from locking out other legitimate staff behind the same office NAT or Next.js container IP.
* **Accepted Trade-Off — Targeted Short Lockout** (raised in the PR #108 review, 9 Dec 2026): because the bucket is the attempted email, anyone who knows a user's sign-in email can submit 5 wrong passwords and block that account's logins (including with the correct password) for up to one minute per Gunicorn worker. This is preferred over an IP key, which behind the shared Next.js proxy IP would let one person lock out every user. Mitigations: the window is short and self-clearing, each failed attempt that triggers the lockout writes an audit event with the attempted email (requests rejected with 429 are refused before the view runs), and the pilot has no public sign-up. Recorded as a Low residual in `RESIDUAL_RISK_STATEMENT.md` (Risk 1) for mentor/BNCS acceptance; the team does not accept it.
* **Fallback Requests Without Email**: Payloads lacking a valid email string (or malformed JSON bodies) fall back strictly to `REMOTE_ADDR` (proxy container IP), while `/api/v1/auth/csrf/` and other non-login routes remain unthrottled so concurrent office sign-ins are unaffected.
* **MVP UX Guidance**:
  1. **Successful logins never consume the throttle budget** (`FailedLoginRateThrottle` records only failed attempts).
  2. **Network-neutral UI wording** (*"from this browser or account"*) handles both per-email cooldowns and fallback proxy limits cleanly with `Retry-After` + Platform Administrator support guidance.

---

## 5. Verification & Testing Guardrails

1. **Test Isolation & Single-Process Scope**: Unit tests in `backend/apps/accounts/tests/test_security_posture.py` invoke `django.core.cache.cache.clear()` in `setUp()` so consecutive test methods do not bleed throttle state. `APIClient` runs in a single process; cross-worker behaviour is covered by `test_throttle_cache.py` (PR #150) and the two-process retest in §3.4.
2. **Automated Negative Tests**:
   - `test_sec_17_login_throttling_configuration_and_semantics`: Verifies `NUM_PROXIES == 0`, no global `DEFAULT_THROTTLE_CLASSES`, `ScopedRateThrottle().get_ident()` ignoring `X-Forwarded-For`, `LoginView` throttle class/scope, `5/minute` rate config, and `custom_exception_handler` 429 envelope.
   - `test_sec_20_login_rate_limit_blocks_repeated_failed_attempts` & `test_sec_20b_login_throttle_resists_xff_rotation_and_isolates_accounts`: Verify (single-process) 6 valid logins succeed (`200 OK`), 5 consecutive failed logins (including across rotating `HTTP_X_FORWARDED_FOR` headers and missing-email requests) trigger **`429 throttled`** + `Retry-After` on the 6th attempt, `/auth/csrf/` (`200 OK`) and unrelated user accounts remain unblocked, malformed JSON returns `400`, and cooldown recovers after 60s.
