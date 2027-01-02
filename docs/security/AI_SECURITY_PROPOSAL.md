# AI & Matching Security Framework & Technical Implementation Proposal — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Prepared by** | **Ajendra Nath Tripathi** — Cybersecurity and DevSecOps Engineer (`AGENTS.md §C2`) |
| **Submitted to** | **Aryan Ghai** — Technical Project Coordinator, Product Operations & Integration Governance (`AGENTS.md §C1`) |
| **Technical Owners** | **Alok Tiwari** (AI Matching & Data Intelligence — Component B & `apps/matching`), **Abhishek Kumar** (Application Backend & Access Control — APIs, Auth, Throttling), **Vishal Chauhan** (Data & Audit Storage), **Priyanka Singh** (Frontend UI), **Harish Pal** (QA Automation) |
| **Governing Baseline** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §3, §9, §14; [`../../AGENTS.md`](../../AGENTS.md) §A, §B, §C; [`THREAT_MODEL.md`](THREAT_MODEL.md); [`REMEDIATION_REGISTER.md`](REMEDIATION_REGISTER.md) |
| **Document Status** | Close-out Handover Sync (Updated 2 Jan 2027 against `main` `e9d42ac`: contract `0.8.0`, rules `v2.2-rules-r8`, `X-Engine-Token` `TD-13`, `NEW-29` semantic removal verified, `NEW-50` version snapshots, `NEW-51` reason codes, `NEW-40` 90-day/lot checks, `NEW-52` stale-Accept block, and `NEW-54` dictionary attributes switched off by default) |

---

## Purpose

Define a practical, evidence-backed security architecture, remediation plan, and verification baseline for **InChi Pilot Gateway v0.1** matching and data-intelligence components (`backend/apps/matching/` and `backend/ai_matching/`).

This document explicitly separates **controls live on `upstream/main` (`339a6b4`)**, **remaining open items in PR #124 / #130 / #121**, **open security/integrity findings** (§5), and **pending decisions** (`D-09`, `D-16`, `D-22`). Nothing unmerged or unbuilt is represented as live on `main`.

---

## 1. Executive Summary & Project Scope Alignment

InChi Pilot Gateway v0.1 is a private, internal decision-support pilot for authorised BNCS personnel operating exclusively on synthetic or explicitly approved pilot data. Unlike generic generative AI systems, InChi v0.1 has **no Large Language Model (LLM), no natural-language prompts, no autonomous tool-calling, no external AI provider APIs, and no tenants**:

1. **Zero LLM in v0.1 (`D-20`)**: No generative LLM dependencies, API keys, or prompt workflows exist in the repository (verified by `test_sec_19_zero_external_llm_dependencies_in_matching_engine`). Controls targeting LLM prompts, model tool-calling, provider API keys, or cloud AI cost are explicitly marked **Not Applicable (`D-20: no LLM in v0.1`)**.
2. **Confirmed BNCS Matching Direction (`D-04`, `D-05`, `D-21`, `v2.2 §3, §9, §14.2`)**: BNCS has explicitly superseded earlier hybrid-scoring proposals. Semantic similarity is **not approved** for v0.1. MVP matching must use a strictly deterministic, rules-only engine with **no AI influence**:
   - **D-04 (Mandatory Eligibility Criteria)**: Partial supplier specifications must be treated as **Unknown**; missing, expired, or discrepant evidence remains **Information Required**; a confirmed failure can only be recorded when an authorised Reviewer establishes an objective failure with a mandatory reason and audit event.
   - **D-05 (Preference Treatment)**: Neutral deterministic ordering for eligible results only — **no preference weights, no hybrid scoring, no ranking based on preference count, no semantic similarity or derived scores, and no confidence percentages**.
   - **D-21 (Deterministic Engine)**: MVP matching must use a strictly deterministic, rules-only engine with **zero AI influence** (semantic similarity is **not approved**).
   - **D-26 (Fail-Closed Failure Handling)**: If deterministic evaluation cannot be completed, mark the run `Failed`, retain input and rules versions (`AC-18`), create an audit event and `error_reference`, display a safe failure message, and permit an authorised retry (`match_run.create`). **Never** emit an eligibility result or disposition, and **never** use an alternative engine, AI fallback, or simplified-rules fallback.
   - **Category Config & Open Dependencies**: Category-specific technical attributes and candidate-inclusion rules must come strictly from BNCS-approved configuration (never independently invented). The existing HTTP 503 gate in `ai_matching/core/scoring_config.py::require_usable()` (`StageNotAvailableError` triggered by missing `hybrid_weights` / `semantic_score_mapping`) must be reassessed against this rules-only direction before changing `/match`. **`D-25` and the Product Authority structure** still require formal clarification.
3. **Baseline v2.2 §14.2 AI Boundary (Mandatory Controls)**:
   - **Only Proposed AI Experiment — Draft Mandarin Translation**: No semantic similarity or ranking AI is approved. Any future draft Mandarin translation output must remain strictly separate from canonical source data, display `"AI suggestion; requires human confirmation"`, and require a recorded human confirmation before use.
   - **Prohibited uses**: readiness scoring, supplier approval, compliance conclusions, regulatory interpretation, evidence verification, and commercial acceptance or rejection.

---

## 2. System Architecture, Trust Boundaries & Access Model

### 2.1 Implemented Architecture & Trust Boundaries

```text
[ Browser (Untrusted Internal Client) ]
        │  Single Origin (TD-09: http://localhost:3000)
────────┼──────────────────────────────────────────────────────────────────────
        ▼  TRUST BOUNDARY 1 — Next.js Edge Reverse Proxy (TD-09, TD-10)
[ Next.js Frontend (`frontend/`) — Owner: Priyanka ]
  • Client Components only; proxies /api/v1/ to Django (BACKEND_ORIGIN)
  • Zero business logic, zero Route Handlers, zero Server Actions, zero secrets
  • Merged (#113, #126, #132): CSP + COOP + X-DNS-Prefetch-Control in next.config.ts
    (ISSUE-028 partial), middleware.ts removed (NEW-07), FALLBACK_DEMO_USER & next redirect
    fixed (ISSUE-022/023, ISSUE-024), % Match / average_readiness removed (NEW-02), and
    neutral D-05 order + fail-closed D-26 UI enforced on /matching
────────┼──────────────────────────────────────────────────────────────────────
        ▼  TRUST BOUNDARY 2 — Django / DRF Authority & Postgres DB (`backend/`)
[ Django 5.2 LTS + DRF Application Layer (Abhishek) & PostgreSQL 17 (Vishal) ]
  • SessionAuth + CSRF + csrf_failed (TD-05, TD-06, ISSUE-011 merged #118); Login
    throttle 5/min XFF-safe merged in PR #108 (TD-04, DatabaseCache + sign-off pending)
  • Deny-by-default RBAC + object checks in backend/apps/accounts/policy.py (UNAPPROVED D-09)
  • Vishal owns DB schema/migrations & append-only AuditEvent DB trigger (TD-03 migration 0002)
  • Component A (`apps/matching/`): data selectors, request_builder, AIEngineClient, result_handler
────────┼──────────────────────────────────────────────────────────────────────
        ▼  TRUST BOUNDARY 3 — Internal Service Bridge (http://matching:8001, TD-11)
[ FastAPI Matching Engine (`backend/ai_matching/`, Component B) ]
  • Separate Compose service: `expose: ["8001"]` (NOT published `ports`), no DB access (TD-02)
  • No CORS middleware, interactive Swagger/ReDoc docs disabled (`docs_url=None`, `redoc_url=None`)
  • **OPEN GAP (Finding F3)**: No service-to-service authentication header in `dependencies.py`
  • Deterministic rules-only evaluation (D-04, D-05, D-21; semantic similarity NOT approved)
```

* **Service-to-Service TLS vs Local Compose Network**: Our pilot deploys on a local, isolated Docker Compose bridge network (`backend` $\rightarrow$ `http://matching:8001`). Inter-service TLS is **not required for local Compose** and is marked **Recommended for any hosted staging deployment (`D-16`)**.
* **Boundary 3 Service Authentication Gap (Finding F3)**: `backend/ai_matching/api/dependencies.py` currently accepts any HTTP caller on the internal Docker bridge without a shared secret or service token. **Proposed resolution** (Alok + Ajendra): add a constant-time `X-Internal-Service-Token` header verification dependency in `dependencies.py` populated from environment configuration in `AIEngineClient` (`INTERNAL_MATCHING_TOKEN`), or formally record acceptance of Docker bridge network isolation for v0.1 pilot only.

### 2.2 Access Control & Secrets Model (No Tenants / No Secret Manager)

* **Access Model (RBAC + Object-Level Checks — No Multi-Tenancy / No ABAC)**:
  * InChi v0.1 is a single-organisation internal BNCS pilot with zero tenants.
  * Authorisation is enforced server-side in Django using deny-by-default DRF permissions backed by [`backend/apps/accounts/policy.py`](../../backend/apps/accounts/policy.py) (currently marked `UNAPPROVED = True` under **D-09**).
  * **Role Transition (`D-22`)**: Today the code enforces 3 roles (`platform_admin`, `commercial_analyst`, `reviewer`); Baseline v2.2 §4.2 defines 5 roles (`Administrator`, `Data Contributor`, `Analyst`, `Reviewer`, `Viewer`). See [`ACCESS_CONTROL_MATRIX.md`](ACCESS_CONTROL_MATRIX.md) for both the as-built 3-role table and target 5-role mapping.
  * **Matching & Disposition Rule (`D-06`, `v2.2 §4.2`, `SEC-01`, `SEC-02`, `AC-22`)**:
    * **Target Decided Rule (`D-06` / `v2.2 §4.2`)**: Match runs may be started by `Analyst`, `Reviewer`, or `Administrator` (denied to `Data Contributor` and `Viewer`); final dispositions (`ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION`, `REJECT`) may be recorded by **`Reviewer` or `Administrator`** with a mandatory reason (`AC-19`, `M7-AC4`) on eligible candidates only (`M7-AC5`).
    * **Currently Implemented Interim `policy.py` (`UNAPPROVED = True`, `D-09`/`D-22` open)**: Until `D-22` / `NEW-05` moves from 3 roles to 5 roles, `policy.py` restricts `match_run.create` to `[COMMERCIAL_ANALYST, REVIEWER]` and `disposition.create` to `Role.REVIEWER` only (keeping `platform_admin` commercially isolated, tested by `test_sec_18` in PR #108).
* **Secrets & Configuration Approach (Env Vars + Gitleaks — No Secret Manager)**:
  * No cloud secret manager or automated key rotation is approved in v0.1 (adding one requires an `ARCHITECTURE.md §9` decision).
  * Configuration is injected strictly via environment variables; root [`.env.example`](../../.env.example) contains non-secret placeholders only (`DJANGO_DEBUG=False`, `EMBEDDING_PROVIDER=none`, empty `EMBEDDING_MODEL_NAME=`).
  * Secret scanning is enforced continuously via [`.gitleaks.toml`](../../.gitleaks.toml) and `.github/workflows/security.yml` (`gitleaks`, `pip-audit`, `npm audit`, `bandit`, `check --deploy`).
  * **Relevant Secrets (Zero AI API Keys)**: `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` / `DATABASE_URL`, and optional `INITIAL_ADMIN_*` bootstrap credentials (`TD-08`).

---

## 3. Scope-Aligned Threat Assessment

### 3.1 Threats Applicable to InChi v0.1 Matching

| Threat ID | Threat Description | Impact | Active Mitigations & Remaining Gaps |
|---|---|---|---|
| **T-MCH-01** | **Manipulated Matching Inputs**: Oversized candidate lists, deeply nested/oversized JSON criteria, invalid strings, or malformed fields causing DoS or evaluation errors (`T-DS-01`). | High | Mitigated in engine (`MAX_CANDIDATES_PER_REQUEST=1000`, `MAX_CRITERION_VALUE_CHARS=4000`, `MAX_CRITERION_VALUE_DEPTH=4`, `extra="forbid"`, text length bounds). **Gap:** Django-side `demand` serializer accepts unconstrained criteria JSON (`ISSUE-046`). |
| **T-MCH-02** | **Model Supply Chain & Config Governance (`D-11` / `AUD-07` / `D-05`)**: Unvetted model defaults, `trust_remote_code=True`, runtime weight downloads, Hub telemetry leakage, or unreviewed ML deps (`sentence-transformers==6.3.0` + `torch` CPU), plus unapproved category/hybrid config assumptions. | Medium | `trust_remote_code=False` hardcoded (`test_sec_19`), offline env flags set, root `.env.example` cleared (`EMBEDDING_PROVIDER=none`, `test_sec_21`). Semantic similarity is **not approved** (`D-05`/`D-21`). **Gap (`F5`):** Remove residual semantic defaults, source category technical attributes/inclusion rules strictly from BNCS-approved config, and reassess `scoring_config.py::require_usable()` HTTP 503 gate. |
| **T-MCH-03** | **Pilot Data Egress to External AI APIs (`D-20`, `T-ID-03`)**: Sending supplier technical specs, prices, or buyer demand outside the Compose environment. | Critical | Zero generative LLM packages or external AI API clients anywhere in repo (`test_sec_19`); semantic similarity not approved (`D-05`); any proposed draft Mandarin translation experiment (`v2.2 §14.2`) stays separate from source data with human confirmation. |
| **T-MCH-04** | **Evidence Integrity & Criterion Bypass (`F1`, `D-04`)**: Partial specs or expired, unverified, or not-provided evidence passing mandatory criteria or triggering non-Reviewer failures. | **High** | **OPEN DEFECT (`F1`):** `ai_matching/services/preprocessing.py:355` ignores `expiry_date`, `presence_status`, and `review_status` (violates `D-04` & `v2.2 §9.2`). Must treat partial specs as **Unknown**, missing/expired/discrepant evidence as **Information Required**, and confirmed failures as Reviewer-only with reason + audit event. |
| **T-MCH-05** | **Misleading Output ("Verified" / "% Match") (`AUD-03`, `AUD-04`, `NEW-02`)**: Displaying numeric confidence percentages or green `"Verified"` claims contrary to v2.2 §9.4 and `AC-09`. | High | Engine `explainability.py` prohibits certainty claims and enforces `DECISION_SUPPORT_NOTE` (`test_sec_30` in PR #108). **PR #113 (Open, Priyanka):** Removes `"% Match"`, `average_readiness %`, and wired `/dashboard` to `/api/v1/dashboard/summary/`, plus enforces neutral `D-05` order on `/matching`. Residual `"Verified"` strings in `products/page.tsx` (`CR-16`) & mock copy queued for verification before close. |
| **T-MCH-06** | **Unsafe Rendering / Client XSS in Explanations**: Criterion free text rendered into the browser DOM as raw HTML/JSX injection. | Medium | Zero `dangerouslySetInnerHTML` in `frontend/src/` (`test_sec_27` in PR #108). **PR #113 (Open, Priyanka):** Adds `Content-Security-Policy` (`ISSUE-028`) and removes `middleware.ts` (`NEW-07`) in `next.config.ts` (awaiting security review; recommend removing `'unsafe-eval'` in prod; `ISSUE-022` `FALLBACK_DEMO_USER` still open). |
| **T-MCH-07** | **Match-Run Resource / Endpoint Abuse (`F4` / `TD-04`)**: Repeated brute-force login or match-run triggers causing CPU starvation or account compromise. | Medium | **On `main`:** `NEW-06` remains **Open** (no login throttle merged yet). **In Open PR #108:** `FailedLoginRateThrottle` (`LoginView`-only, `5/min` per worker / up to `15/min` on 3 Gunicorn workers under `LocMemCache`, `NUM_PROXIES=0`, hashed email bucket + `REMOTE_ADDR` fallback; no global `/auth/csrf/` throttle) verified in single-process `test_sec_17/20/20b` — awaiting @Abhishekkumar071 sign-off & optional `DatabaseCache`. **Gap (`F4`):** M6 `match_run` API needs `ScopedRateThrottle` (`Abhishek`). |
| **T-MCH-08** | **Non-Atomic Match-Run Audit Persistence (`F2`)**: Saving `MatchRun` records without rolling back if `AuditEvent` fails, violating `AC-23` / `TD-03`. | High | Vishal's `TD-03` migration (`apps/audit/migrations/0002_enforce_audit_immutability.py`) blocks SQL `UPDATE`/`DELETE` in PostgreSQL (`test_sec_09`, `test_m10_ac2`). **Main Gap (`F2`):** `result_handler.py:172` omits `raise_on_error=True`. **Fix Pending Merge:** Abhishek's PR #118 (`ISSUE-006`) makes `record_event()` raise inside `transaction.atomic()` by default, and Alok's PR #116 passes `raise_on_error=True`. |
| **T-MCH-09** | **Unauthenticated Internal Engine Access (`F3`)**: Reaching `http://matching:8001` from another container without service auth. | Medium | Port 8001 is `expose`-only (not host-published, `test_sec_22`). **OPEN GAP (`F3`):** Add internal service token check in `dependencies.py` (`Alok` + `Ajendra`). |

### 3.2 Generic AI Threats Explicitly Not Applicable (`D-20: No LLM in v0.1`)

| Legacy Proposal Threat / Test ID | Applicability in InChi v0.1 | Governing Reason |
|---|---|---|
| Prompt Injection (`AI-SEC-01`, `AI-SEC-02`) | **Not Applicable** | **`D-20: no LLM in v0.1.`** Deterministic rules and fixed templates do not interpret LLM prompts or execute natural-language instructions. |
| AI Provider API Key Exposure & Secret Rotation | **Not Applicable** | **`D-20: no LLM in v0.1.`** Zero cloud AI providers or AI credentials exist; platform secrets use env vars + `.gitleaks.toml`. |
| Excessive AI Permissions / Model Tool Calling (`AI-SEC-08`) | **Not Applicable** | **`D-20: no LLM in v0.1.`** The engine performs no tool calls, DB writes, or autonomous actions (`M7-AC4`). |
| Cloud AI Provider Cost Monitoring | **Not Applicable** | **`D-20: no LLM in v0.1.`** Zero paid/metered external inference APIs exist. |

---

## 4. Controls Already Implemented & Verified (Main vs Open PRs)

Rather than proposing hypothetical controls, this section separates controls **already merged on `main`** from controls **implemented in open PR #108 (`b584533`) awaiting merge**, plus explicit **Database Acceptance Evidence** (Vishal Chauhan):

1. **Engine Payload Bounds (`ai_matching/core/constants.py`, `schemas/common.py`, `schemas/matching.py`)**:
   - `MAX_CANDIDATES_PER_REQUEST = 1000`, `MAX_SHORT_TEXT_LENGTH = 255`, `MAX_LONG_TEXT_LENGTH = 5000`, `MAX_CODE_LENGTH = 100`, `MAX_CRITERIA_PER_REQUIREMENT = 50`, `MAX_EVIDENCE_ITEMS_PER_CANDIDATE = 50`.
   - `BoundedJsonObject` validator enforces `MAX_CRITERION_VALUE_CHARS = 4000` and `MAX_CRITERION_VALUE_DEPTH = 4` (`test_sec_28`).
2. **Strict Request Schemas (`ai_matching/schemas/common.py`)**:
   - `ContractModel` sets `ConfigDict(extra="forbid", frozen=True)` — unexpected fields fail loudly with HTTP 422.
3. **Safe Identifiers, Path Traversal & Error Masking (`dependencies.py`, `scoring_config.py`, `main.py`)**:
   - `X-Correlation-ID` validated against `^[A-Za-z0-9\-_.]{1,100}$`.
   - `scoring_config.py::_config_path` validates `criteria_version` against `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` and resolves parent directory equality to block path traversal (`test_sec_28`).
   - `main.py` `_validation_error` returns field locations and error messages only — **never echoing submitted commercial values**.
4. **Hardened Django Engine Client (`apps/matching/integrations/ai_engine_client.py`)**:
   - Enforces positive `MATCHING_ENGINE_TIMEOUT_SECONDS` (default `30.0s`), caps responses at `MAX_RESPONSE_BYTES = 10 * 1024 * 1024` (10 MB), rejects `http`/`https` URLs embedding usernames or passwords (`test_sec_29`), and never logs request or response bodies.
5. **Fail-Closed Rules, Human Authority & Pending PR Controls (`D-06`, `D-26`)**:
   - Missing/unknown values yield `insufficient_data` (never pass); errors raise explicitly with zero partial output (`test_sec_29` in PR #108; `D-26`).
   - **Dispositions (`D-06`):** Target decided rule (`v2.2 §4.2`) permits `Reviewer` or `Administrator`; current interim 3-role `policy.py` enforces `Role.REVIEWER` (`test_sec_18` in PR #108) + mandatory reason (`M7-AC4`) on eligible candidates (`M7-AC5`).
   - **Audit Immutability (`TD-03`):** Enforced at PostgreSQL DB level via **Vishal Chauhan's** migration `apps/audit/migrations/0002_enforce_audit_immutability.py` (`test_sec_09`, `test_m10_ac2`).
   - **Open PRs pending merge:** PR #108 (`test_sec_17..30`, XFF-safe `TD-04` login throttle, CI scans `ISSUE-019`); PR #113 (CSP `ISSUE-028`, `AUD-04`/`NEW-02` UI cleanup, neutral `D-05` / `D-26` UI); PR #116 (`F1`, `F2`, `scoring_config.py` removal); PR #118 (`ISSUE-006`, `011`, `015`, `017`, `041`, `044`, `NEW-25`, `NEW-27`).

### 4.1 Database Verification & Persistence Acceptance Evidence (Owner: Vishal Chauhan)

To provide clear verification criteria for database ownership (`AGENTS.md §C6`):

1. **Audit Immutability Trigger Verification (`TD-03` — `apps/audit/migrations/0002_enforce_audit_immutability.py`)**:
   - **Test Evidence Required:** Run against PostgreSQL 17 (SQLite does not execute the trigger): confirm ORM/raw SQL `UPDATE` and `DELETE` on `audit_auditevent` fail (`e2e/backend/test_controls.py::test_m10_ac2` + `test_sec_09`), and verify trigger presence in `pg_trigger` before and after restore.
2. **Backup & Restore Integrity Proof (`ISSUE-032` / `WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md §4`)**:
   - Execute `pg_dump` under `umask 077` (`0600` permissions) against Compose `db` (`inchi_pilot`, port `5432`), restore into isolated `inchi_restore_test_vishal`, verify table/row counts (including `audit_auditevent`), confirm `0002_enforce_audit_immutability` still blocks mutations post-restore, and purge temporary dump/DB. Root `.gitignore` already blocks `*.dump`, `*.sql`, `*.sql.gz`, `*.bak`, and `backups/` (`test_sec_21`).
3. **Failed-Run Schema, Versioning & Rollback Verification (`AC-18`, `D-26`, `DEP-04`, `F2`)**:
   - New `MatchRun` / `MatchResult` / `MatchDisposition` Django migrations (`backend/apps/matching/`) must persist `status="failed"`, immutable input/rules version snapshots (`AC-18`), and `error_reference` / `error_code` (`D-26`), verified with `manage.py makemigrations --check --dry-run` and a PostgreSQL rollback test proving a failed `AuditEvent` insert rolls back `MatchRun` creation with zero orphan rows (`F2` + `ISSUE-006`).

---

## 5. Active Matching Security Findings (Tracked in `REMEDIATION_REGISTER.md`)

| **Finding** | **Severity** | **Component & Evidence** | **Owner(s)** | **Status & Required Action** |
|---|---|---|---|---|
| **F1** | **High** | `ai_matching/services/preprocessing.py` & `eligibility.py` (`NEW-30`/`NEW-31`, `NEW-40`) | **Alok** (fix), **Ajendra** (retest), **Harish** (QA) | **Resolved & Retested (PRs #116, #130, #210)** — `v1.3` rules, 90-day lab report test-date validity (day 0–90, future refused), lot-number scoping, and dictionary toggle (`NEW-54` OFF by default in PR #212) verified (`REMEDIATION_REGISTER.md` §8). |
| **F2** | **High** | `apps/matching/services/result_handler.py` — PR #116/#118 merged (`transaction.atomic()` + `raise_on_error=True`); `test_audit_failure_is_not_silent` passes on SQLite. | **Abhishek / Alok** (backend), **Vishal** (DB rollback), **Ajendra** (retest) | **Resolved (retested 26 Dec 2026)** — `apps/matching/tests/test_requirement_snapshot.py::test_audit_failure_stores_neither_the_run_nor_its_link` proves zero orphan `MatchRun` rows and no audit event after a failed audit write, in the PostgreSQL CI `backend` job (`REMEDIATION_REGISTER.md` §7). |
| **F3** | **Medium** | `ai_matching/api/dependencies.py` & `ai_engine_client.py` — no service-to-service authentication header (`ISSUE-048`, `MATCHING_CONTRACT.md` O-3). | **Alok** + **Ajendra** + **Abhishek** | **Resolved (25 Dec 2026)** — `X-Engine-Token` via `MATCHING_INTERNAL_TOKEN` (`hmac.compare_digest`, fail-closed 401, no default) built in PRs #180 and #181 (TD-13) and reviewed by Ajendra (`REMEDIATION_REGISTER.md` §7). |
| **F4** | **Low (`NEW-06` + `M6`)** | `LoginView` (`TD-04`, PRs #108/#150) & M6 `match_run` `POST` endpoints | **Abhishek**, **Ajendra** | **Login Resolved (`R5` closed 21 Dec) · M6 Throttle Residual Accepted (`R11`, 23 Dec)** — Login throttle shared via `DatabaseCache` (`test_sec_17/20/20b`); absent M6 run throttle accepted as `R11` for supervised pilot. |
| **F5** | **Medium** | Semantic removal (`NEW-29`), config lock (`ISSUE-041`), dictionary gate (`NEW-54`) | **Alok** + **Abhishek** (fix), **Ajendra** (review) | **Resolved & Retested (`R7` closed; `NEW-54` gated OFF)** — `providers/` and semantic deps removed (`PRs #157/#164`, `test_sec_19`); conditionally approved v0.9.2 attributes (`PR #212`) stay disabled via `MATCHING_DICTIONARY_ENABLED=False` until BNCS Conditions 1–3 (`test_sec_41`). |

---

## 6. Unified Security Testing Plan (Mapped to Existing ID Schemes)

To avoid introducing a third disconnected ID scheme (`AUD-12`), legacy `AI-SEC-xx` items map strictly to [`SECURITY_TEST_SPECIFICATIONS.md`](SECURITY_TEST_SPECIFICATIONS.md), Baseline v2.2 `SEC-01`–`SEC-06` / `AC-xx`, and `MVP_FEATURES` `M#-AC#`:

| Legacy ID | Target Mapping (`SECURITY_TEST_SPECIFICATIONS`, v2.2, `M#-AC#`) | Concrete Scenario & Verification Status |
|---|---|---|
| `AI-SEC-01/02` | **Not Applicable (`D-20`)** | No LLM prompts or indirect prompt execution in v0.1. |
| `AI-SEC-03` | `SEC-TEST-13`, v2.2 `SEC-05`, `M10-AC3` | No credentials, raw input values, or stack traces in validation/engine error envelopes or logs (`main.py`, `ai_engine_client.py`, `test_sec_14`). |
| `AI-SEC-04` | `SEC-TEST-18`, `SEC-TEST-24`, `D-06`, v2.2 `SEC-01/02`, `AC-22` | Interim `policy.py` (`test_sec_18`, `test_sec_25` in PR #108) grants `match_run.create` to Analyst/Reviewer & `disposition.create` to `Reviewer`; target decided `D-06` / `v2.2 §4.2` grants dispositions to `Reviewer` or `Administrator` (matching run also allows Admin; `Viewer` denial pending `D-22`). |
| `AI-SEC-05` | `SEC-TEST-27` / `M6-AC3` | Zero `dangerouslySetInnerHTML` (`test_sec_27` in PR #108); zero `%` certainty in engine explanations (`test_sec_30` in PR #108); **PR #113** removes `% Match` / `average_readiness %` on dashboard/matching and enforces neutral `D-05` order (verify residual `"Verified"` strings in `products/`). |
| `AI-SEC-06` | `SEC-TEST-16`, `SEC-TEST-20`, v2.2 `SEC-05`, `M1-AC6` | `.gitleaks.toml` CI check + root `.env.example` & `.gitignore` configuration lock (`test_sec_21` in PR #108); `backend/README.md` password cleanup in **PR #118** (`ISSUE-044`). |
| `AI-SEC-07` | `SEC-TEST-17`, `SEC-TEST-28`, `T-DS-01` | Oversized/nested criteria (`>4000` chars / depth `>4`) & `>1000` candidates rejected (`test_sec_28` in PR #108); XFF-safe `TD-04` login throttle (`test_sec_17/20/20b` in PR #108, pending merge); M6 throttle (`F4`). |
| `AI-SEC-08` | **Not Applicable (`D-20`)** | No model tool-calling in v0.1 (`M7-AC4` human-only decisions verified). |
| `AI-SEC-09` | `ISSUE-019` (`.github/workflows/security.yml`) | `pip-audit` across all 6 Python manifests, `npm audit` on `frontend/` + `e2e/`, `bandit`, `manage.py check --deploy` (`SEC-15`). |
| `AI-SEC-10` | `SEC-TEST-10`, `SEC-TEST-29`, `M6-AC5`, `D-04`, `D-05`, `D-21`, `D-26` | Engine-down/error fails explicitly (`test_sec_29`) as `Failed` with retained versions, audit + `error_ref`, safe message + retry, zero eligibility/disposition, and **no fallback** (`D-21`); partial spec -> `Unknown`, expired/missing/discrepant evidence -> `Information Required`, confirmed failure Reviewer-only (`D-04`/`F1`), neutral deterministic order (`D-05`), and draft Mandarin separation + human confirmation (`v2.2 §14.2`). |

---

## 7. Ownership, Week 6–8 Roadmap & Monitoring

### 7.1 Ownership Alignment (`AGENTS.md §C`)
* **Aryan Ghai** (`Technical Project Coordinator`): Coordinates delivery, records technical/business decisions and risk register statuses, and escalates residual risk to BNCS / Senior Technical Mentor (Aryan does not accept material residual risk himself).
* **Ajendra Nath Tripathi** (`Cybersecurity and DevSecOps Engineer`): Threat modeling, security/CI gates, negative test specifications, remediation validation & formal retests.
* **Technical Fix Owners**: **Alok Tiwari** implements FastAPI engine & `apps/matching/` fixes (`F1`, `F2`, `F3`, `F5`/`NEW-01` in PR #116); **Abhishek Kumar** implements Django APIs, `policy.py`, auth/throttling sign-off (`PR #108` `TD-04` + `PR #118` `ISSUE-006/011/015/017/041/044`, `NEW-25/27`); **Vishal Chauhan** owns `MatchRun`/`MatchResult`/`MatchDisposition` schema/migrations, backup & restore proof (`ISSUE-032`), PostgreSQL rollback testing (`F2`), and `TD-03` audit DB immutability trigger (`apps/audit/migrations/0002_enforce_audit_immutability.py`); **Priyanka Singh** owns Next.js CSP (`ISSUE-028`), `AUD-03/04`/`NEW-02` & `/matching` UI (`PR #113`); **Harish Pal** automates E2E/CI regression suites.

### 7.2 Week 6–8 & Close-Out Schedule (Current: Close-Out Submission — 2 Jan 2027)

| Phase | Target Date / Gate | Activity | Owners |
|---|---|---|---|
| **1–3** | **Completed & Merged (PRs #108–#193)** | Component boundaries (`TD-02`/`TD-11`), CI scans (`ISSUE-019`), `TD-04` login throttle + `DatabaseCache` (`PRs #108/#150`), `ISSUE-006/011/015/017/041/044`, `NEW-25/27`, `F1`/`F2`/`D-05` rules-only (`PR #116`), `ISSUE-022/023/024/028`/`NEW-02/07` (`PRs #113/#126/#132/#155`), and `NEW-29` semantic deletion (`PRs #157/#164`). | **Abhishek**, **Alok**, **Priyanka**, **Vishal**, **Ajendra** |
| **4** | **Retests & Closure Evidence (`PRs #170–#195`, 25–26 Dec)** | Zero Critical access-control findings; verified `X-Engine-Token` (`TD-13`, PRs #180/#181), `NEW-39` confirmed-failure scope (PRs #182/#185), `NEW-05` `policy.py`, `R10` PostgreSQL restore & `F2` rollback, and `NEW-41` `main` ruleset. | **Ajendra** (retest) · **Harish** (PR #190) · **Technical Owners** |
| **5** | **Close-Out (`PRs #202–#216` · Submission by 3 Jan 2027)** | Verified `NEW-44`/`49` (`APR-47`), `NEW-46` Ready→Draft demotion, `NEW-50` immutable version tables & triggers, `NEW-51`/`40` lab reason codes & 90-day/lot guards, `NEW-52` stale-Accept block, `NEW-54` dictionary OFF by default, and **R8 conditional acceptance** (`REMEDIATION_REGISTER.md` §8 & [`RESIDUAL_RISK_STATEMENT.md`](RESIDUAL_RISK_STATEMENT.md)). Final commit scans & tag attestation apply after merge. | **Ajendra** (pack) · **Aryan** (handover) · **Albert / Mohan Das** (validation & approval) |

### 7.3 Pilot Monitoring, Immutability & References
* **Operational Security Monitoring (Replacing AI Cost Metrics)**: Log and track `match_run` failures by `error_code` (`D-26`), `embedding_provider` / model-load errors, repeated HTTP `422` validation failures, `403` access denials (already auto-logged in `exceptions.py`), and `429` login throttle bursts, joined via `X-Correlation-ID` across Django and FastAPI without recording passwords or commercial payloads.
* **Synthetic Data & Immutability (`AC-18`, `D-17`, `TD-03`)**: Because InChi v0.1 is a non-production pilot on synthetic data only, historical `MatchRun` and `AuditEvent` records are **immutable by design** (`AC-18`, `D-17`, PostgreSQL trigger `TD-03`) rather than implementing automated deletion/purging workflows.
* **Authoritative Reference Frameworks**:
  1. **OWASP API Security Top 10 (2023)** — Direct baseline for Django REST Framework and FastAPI APIs (Broken Object/Property Level Auth, Unrestricted Resource Consumption, SSRF/URL validation).
  2. **OWASP ASVS (Application Security Verification Standard)** — Session management, CSRF, input validation, error handling, and logging verification.
  3. **NIST AI Risk Management Framework (AI RMF)** & **MITRE ATLAS** — Risk & boundary framing for the proposed draft Mandarin translation experiment (`v2.2 §14.2`) and `F1`–`F5` engine integrity controls.
  4. **NIST Cybersecurity Framework (CSF)** — Governance, DevSecOps identification, protection, detection, and response alignment.
  5. **OWASP Top 10 for LLM Applications** — *Retained strictly for future reference if Decision `D-20` ever permits an LLM after v0.1 Must scope.*
