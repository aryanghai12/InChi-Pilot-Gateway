# Technical Decision Record: TD-04 — Login Rate Limiting & Throttling

| Attribute | Specification |
|---|---|
| **Decision ID** | **TD-04** (`ISSUES.md` `NEW-06` — Closed in this PR) |
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Reviewers** | Abhishek Kumar (Backend), Aryan Ghai (Coordination), Harish Pal (QA) |
| **Status** | **Decided & Implemented (1 Dec 2026)** |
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

## 3. Decision & Technical Specification

### 3.1 Rate Limit Policy

| Scope | Rate Limit | Target Endpoints | Justification |
|---|---|---|---|
| **`login`** | **`5/minute`** (`FailedLoginRateThrottle`) | `POST /api/v1/auth/login/` | Blocks after 5 **failed** login attempts per minute per IP address; returns HTTP 429 before PBKDF2 executes. |
| **`anon`** | `120/minute` (`AnonRateThrottle`) | Unauthenticated endpoints | Mitigates anonymous flooding without interrupting repeated local/CI E2E runs. |
| **`user`** | `300/minute` (`UserRateThrottle`) | Authenticated endpoints | Baseline anomaly cap per internal user session. |

### 3.2 Error Response Envelope & HTTP 429 Semantics

When the failed-login threshold is exceeded, `config/exceptions.py::custom_exception_handler` formats the `Throttled` exception into the uniform API error envelope and preserves DRF's `Retry-After` header:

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
3. **`backend/config/exceptions.py`**: Maps `rest_framework.exceptions.Throttled` to `HTTP 429 Too Many Requests` with `code: "throttled"`.

---

## 4. Verification & Testing Guardrails

1. **Test Isolation**: Unit tests in `backend/apps/accounts/tests/test_security_posture.py` invoke `django.core.cache.cache.clear()` in `setUp()` so consecutive test methods do not bleed throttle state.
2. **Automated Negative Tests**:
   - `test_sec_17_login_throttling_configuration_and_semantics`: Verifies `LoginView` throttle class/scope, `5/minute` rate config, and `custom_exception_handler` 429 envelope.
   - `test_sec_20_login_rate_limit_blocks_repeated_failed_attempts`: Verifies 6 valid logins succeed (`200 OK`), 5 consecutive failed logins return `400`, and the 6th consecutive failed login returns **`429 throttled`** with a `Retry-After` header.
