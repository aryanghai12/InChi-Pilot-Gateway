# Technical Decision Record: TD-04 — Login Rate Limiting & Throttling

| Attribute | Specification |
|---|---|
| **Decision ID** | **TD-04** (`ISSUES.md` `NEW-06` — Implemented) |
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Reviewers** | Adrika T Kumar (Product UX), Priyanka Singh (Frontend), Abhishek Kumar (Backend), Aryan Ghai (Coordination), Harish Pal (QA) |
| **Status** | **Decided & Implemented (Updated 3 Dec 2026 with Frontend UX Specification)** |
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
| **Option C**: `FailedLoginRateThrottle(ScopedRateThrottle)` on `login` scope | Subclasses DRF `ScopedRateThrottle` (`scope = "login"`), reading `DEFAULT_THROTTLE_RATES["login"]` (`5/minute`) and tracking failed attempts per IP in Django cache. | **APPROVED & IMPLEMENTED**: Zero external dependencies; stops 6th+ brute-force failure with HTTP 429 **before** password hashing runs, while avoiding false positives against multi-session Playwright E2E test suites (`e2e/tests/`). |

---

## 3. Decision & Backend Technical Specification

### 3.1 Rate Limit Policy

| Scope | Rate Limit | Target Endpoints | Justification |
|---|---|---|---|
| **`login`** | **`5/minute`** (`FailedLoginRateThrottle`) | `POST /api/v1/auth/login/` | Blocks after 5 **failed** login attempts per minute per client IP (`get_ident()`); returns HTTP 429 before PBKDF2 executes. Valid logins do not consume this budget. |
| **`anon`** | `120/minute` (`AnonRateThrottle`) | Unauthenticated endpoints | Mitigates anonymous flooding without interrupting repeated local/CI E2E runs. |
| **`user`** | `300/minute` (`UserRateThrottle`) | Authenticated endpoints | Baseline anomaly cap per internal user session. |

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

1. **`backend/config/settings.py`**: Configures `DEFAULT_THROTTLE_CLASSES` (`AnonRateThrottle`, `UserRateThrottle`, `ScopedRateThrottle`) and `DEFAULT_THROTTLE_RATES` (`anon`, `user`, `login`, overridable via `THROTTLE_*_RATE` environment variables).
2. **`backend/apps/accounts/throttling.py` & `views.py`**: `LoginView` uses `throttle_classes = [FailedLoginRateThrottle]` (`throttle_scope = "login"`) and invokes `throttle.record_failure(request)` when `LoginSerializer` raises `ValidationError`.
3. **`backend/config/exceptions.py`**: Maps `rest_framework.exceptions.Throttled` to `HTTP 429 Too Many Requests` with `code: "throttled"` while retaining `Retry-After`.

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

IP-based throttling (`DRF BaseThrottle.get_ident()`) inspects `X-Forwarded-For` / `REMOTE_ADDR` per HTTP request. In an office environment or behind Next.js proxying (`TD-09`):

* **Shared Office / VPN IP Impact**: If multiple BNCS staff sign in through a single corporate office IP or VPN gateway and one user enters an incorrect password 5 times within 60 seconds, other legitimate users sharing that same external IP will also experience the brief cooldown (up to 60 seconds).
* **Reverse-Proxy Forwarding (`TD-09`)**: In Docker Compose, browser traffic passes through the Next.js server (`frontend`) before reaching Django (`backend`). If `X-Forwarded-For` is absent or collapsed to the internal container IP in staging/LAN demos, all users behind that proxy share one rate-limit bucket.
* **MVP Pilot Mitigations & UX Guidance**:
  1. **Successful logins never consume the throttle budget** (`FailedLoginRateThrottle` records only failed attempts), so normal concurrent office logins never trigger rate limiting.
  2. **Network-neutral UI wording** (*"from this browser or network"*) ensures an affected colleague understands why a temporary pause appeared even if they themselves only made one attempt, and gives them the exact `Retry-After` timer + Platform Administrator support route.
  3. **Phase 2 / Multi-Office Enhancement**: If BNCS scales past a single-team pilot behind a shared office NAT, evolve `get_cache_key()` to a dual bucket (higher per-IP cap combined with a strict `5/minute` `(IP + normalized_email)` key) alongside explicit trusted-proxy `NUM_PROXIES` / `X-Forwarded-For` configuration.

---

## 5. Verification & Testing Guardrails

1. **Test Isolation**: Unit tests in `backend/apps/accounts/tests/test_security_posture.py` invoke `django.core.cache.cache.clear()` in `setUp()` so consecutive test methods do not bleed throttle state.
2. **Automated Negative Tests**:
   - `test_sec_17_login_throttling_configuration_and_semantics`: Verifies `LoginView` throttle class/scope, `5/minute` rate config, and `custom_exception_handler` 429 envelope.
   - `test_sec_20_login_rate_limit_blocks_repeated_failed_attempts`: Verifies 6 valid logins succeed (`200 OK`), 5 consecutive failed logins return `400`, the 6th consecutive failed login returns **`429 throttled`** with a `Retry-After` header (without triggering extra validation/PBKDF2 audits), and normal attempts recover after the 60s window expires.
