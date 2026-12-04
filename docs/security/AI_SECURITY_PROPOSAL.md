# AI & Matching Security Framework & Technical Implementation Proposal — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Prepared by** | **Ajendra Nath Tripathi** — Cybersecurity and DevSecOps Engineer (`AGENTS.md §C2`) |
| **Submitted to** | **Aryan Ghai** — Technical Project Coordinator, Product Operations & Integration Governance (`AGENTS.md §C1`) |
| **Technical Owners** | **Alok Tiwari** (AI Matching & Data Intelligence — Component B & `apps/matching`), **Abhishek Kumar** (Application Backend & Access Control — APIs, Auth, Throttling), **Vishal Chauhan** (Data & Audit Storage), **Priyanka Singh** (Frontend UI), **Harish Pal** (QA Automation) |
| **Governing Baseline** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §3, §9, §14; [`../../AGENTS.md`](../../AGENTS.md) §A, §B, §C; [`THREAT_MODEL.md`](THREAT_MODEL.md); [`REMEDIATION_REGISTER.md`](REMEDIATION_REGISTER.md) |
| **Document Status** | Updated Proposal v2.1 — Reconciled against `upstream/main`, Review Feedback, and Confirmed BNCS D-04/D-05/D-21 Direction (3 December 2026) |

---

## Purpose

Define a practical, evidence-backed security architecture, remediation plan, and test verification baseline for **InChi Pilot Gateway v0.1** matching and data-intelligence components (`backend/apps/matching/` and `backend/ai_matching/`).

This document explicitly distinguishes **implemented, verified codebase controls** (§4) from **open security/integrity findings** (§5) and **pending product/architecture decisions** (`D-09`, `D-16`, `D-25`, `D-22`). Nothing unimplemented is represented as active.

---

## 1. Executive Summary & Project Scope Alignment

InChi Pilot Gateway v0.1 is a private, internal decision-support pilot for authorised BNCS personnel operating exclusively on synthetic or explicitly approved pilot data. Unlike generic generative AI systems, InChi v0.1 has **no Large Language Model (LLM), no natural-language prompts, no autonomous tool-calling, no external AI provider APIs, and no tenants**:

1. **Zero LLM in v0.1 (`D-20`)**: No generative LLM dependencies, API keys, or prompt workflows exist in the repository (verified by `test_sec_19_zero_external_llm_dependencies_in_matching_engine`). Controls targeting LLM prompts, model tool-calling, provider API keys, or cloud AI cost are explicitly marked **Not Applicable (`D-20: no LLM in v0.1`)**.
2. **Confirmed BNCS Matching Direction (`D-04`, `D-05`, `D-21`, `v2.2 §3, §9, §14.2`)**: BNCS has explicitly superseded earlier hybrid-scoring proposals. Semantic similarity is **not approved** for v0.1. MVP matching must use a strictly deterministic, rules-only engine with **no AI influence**:
   - **D-04 (Mandatory Eligibility Criteria)**: Partial supplier specifications must be treated as **Unknown**; missing, expired, or discrepant evidence remains **Information Required**; a confirmed failure can only be recorded when an authorised Reviewer establishes an objective failure with a mandatory reason and audit event.
   - **D-05 (Preference Treatment)**: Neutral deterministic ordering for eligible results only — **no preference weights, no hybrid scoring, no ranking based on preference count, no semantic similarity or derived scores, and no confidence percentages**.
   - **D-21 (Deterministic Engine & Failure Handling)**: If deterministic evaluation cannot be completed, mark the run `Failed`, retain input and rules versions, create an audit event and error reference, display a safe failure message, and permit an authorised retry. **Never** emit an eligibility result or disposition, and **never** use an alternative engine, AI fallback, or simplified-rules fallback.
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
[ Next.js Frontend (`frontend/`) ]
  • Client Components only; proxies /api/v1/ to Django (BACKEND_ORIGIN)
  • Zero business logic, zero Route Handlers, zero Server Actions, zero secrets
  • Security headers in next.config.ts (CSP pending ISSUE-028; no dangerouslySetInnerHTML)
────────┼──────────────────────────────────────────────────────────────────────
        ▼  TRUST BOUNDARY 2 — Django / DRF Authority (`backend/`)
[ Django 5.2 LTS + DRF Application Layer ]
  • SessionAuth + CSRF (TD-05, TD-06); failed-login throttle 5/min (TD-04)
  • Deny-by-default RBAC + object checks in backend/apps/accounts/policy.py (D-09)
  • Owns database persistence & append-only AuditEvent trigger (TD-03)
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
  * **Matching & Disposition Rule (`SEC-TEST-04` / v2.2 `SEC-01`, `SEC-02`, `AC-22`)**: Any role without `match_run.create` (e.g., `platform_admin` today, or `Viewer` / `Data Contributor` under v2.2) is denied with `403 permission_denied`; only `Reviewer` may record `MatchDisposition` (`test_sec_18`), with mandatory non-empty `reason` (`AC-19`, `M7-AC4`) and only on eligible candidates (`M7-AC5`).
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
| **T-MCH-05** | **Misleading Output ("Verified" / "% Match") (`AUD-03`, `AUD-04`)**: Displaying numeric confidence percentages or green `"Verified"` claims contrary to v2.2 §9.4 and `AC-09`. | High | Engine `explainability.py` prohibits certainty claims and enforces `DECISION_SUPPORT_NOTE` (`test_sec_30`). **OPEN UI GAPS:** `frontend/` still contains `"% Match"` (`AUD-04`) and `"Verified"` (`AUD-03` / `NEW-02`, Priyanka). |
| **T-MCH-06** | **Unsafe Rendering / Client XSS in Explanations**: Criterion free text rendered into the browser DOM as raw HTML/JSX injection. | Medium | Verified zero `dangerouslySetInnerHTML` in `frontend/src/` (`test_sec_27`). CSP header gap tracked under `ISSUE-028` (Priyanka). |
| **T-MCH-07** | **Match-Run Resource / Endpoint Abuse (`F4` / `TD-04`)**: Repeated match-run triggers causing CPU starvation (especially if semantic embeddings are active). | Medium | Login throttling (`TD-04`, `5/minute`) implemented and verified (`test_sec_17`, `test_sec_20`). **Gap (`F4`):** Match-run endpoint (`M6` API) is not yet built and must enforce `UserRateThrottle` / scoped `match_run` throttling when implemented (`Abhishek`). |
| **T-MCH-08** | **Non-Atomic Match-Run Audit Persistence (`F2`)**: Saving `MatchRun` records without rolling back if `AuditEvent` fails, violating `AC-23` / `TD-03`. | High | `AuditEvent` DB trigger blocks SQL `UPDATE`/`DELETE` (`test_sec_09`). **OPEN DEFECT (`F2`):** `apps/matching/services/result_handler.py:172` does not pass `raise_on_error=True` inside `transaction.atomic()`. |
| **T-MCH-09** | **Unauthenticated Internal Engine Access (`F3`)**: Reaching `http://matching:8001` from another container without service auth. | Medium | Port 8001 is `expose`-only (not host-published, `test_sec_22`). **OPEN GAP (`F3`):** Add internal service token check in `dependencies.py` (`Alok` + `Ajendra`). |

### 3.2 Generic AI Threats Explicitly Not Applicable (`D-20: No LLM in v0.1`)

| Legacy Proposal Threat / Test ID | Applicability in InChi v0.1 | Governing Reason |
|---|---|---|
| Prompt Injection (`AI-SEC-01`, `AI-SEC-02`) | **Not Applicable** | **`D-20: no LLM in v0.1.`** Deterministic rules and fixed templates do not interpret LLM prompts or execute natural-language instructions. |
| AI Provider API Key Exposure & Secret Rotation | **Not Applicable** | **`D-20: no LLM in v0.1.`** Zero cloud AI providers or AI credentials exist; platform secrets use env vars + `.gitleaks.toml`. |
| Excessive AI Permissions / Model Tool Calling (`AI-SEC-08`) | **Not Applicable** | **`D-20: no LLM in v0.1.`** The engine performs no tool calls, DB writes, or autonomous actions (`M7-AC4`). |
| Cloud AI Provider Cost Monitoring | **Not Applicable** | **`D-20: no LLM in v0.1.`** Zero paid/metered external inference APIs exist. |

---

## 4. Controls Already Verified in Codebase

Rather than proposing hypothetical controls, security tests verify these existing protections across Component A (`backend/apps/matching/`) and Component B (`backend/ai_matching/`):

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
5. **Fail-Closed Behaviour, Human Authority & Audit Immutability**:
   - Missing/unknown values yield `insufficient_data` (never pass); mandatory failures cannot be overridden by similarity; errors raise explicitly with zero partial output (`test_sec_29`).
   - Dispositions require `Role.REVIEWER` (`test_sec_18`) + mandatory reason (`M7-AC4`) on eligible candidates (`M7-AC5`).
   - `AuditEvent` enforces database-level `UPDATE`/`DELETE` blocking via PostgreSQL trigger (`TD-03`, `test_sec_09`).

---

## 5. Active Matching Security Findings (Tracked in `REMEDIATION_REGISTER.md`)

| Finding | Severity | Component & Evidence | Owner(s) | Status & Required Action |
|---|---|---|---|---|
| **F1** | **High** | `ai_matching/services/preprocessing.py:355` — builds `evidence_types` without checking `expiry_date`, `presence_status`, or `review_status`, letting expired/not-provided evidence pass mandatory criteria (violates v2.2 §9.2 rule 7 & §7). | **Alok** (fix), **Ajendra** (retest), **Harish** (regression) | **Open** — Filter/flag evidence states in `prepare_candidate()` and add regression test. |
| **F2** | **High** | `apps/matching/services/result_handler.py:172` — `persist_outcome()` calls `record_event()` inside `transaction.atomic()` without `raise_on_error=True`, so a run can commit if auditing fails (violates v2.2 `AC-23` & `TD-03`). | **Alok / Abhishek** (fix), **Ajendra** (retest) | **Open** — Pass `raise_on_error=True` to `record_event()` in `persist_outcome()`. |
| **F3** | **Medium** | `ai_matching/api/dependencies.py` & `ai_engine_client.py` — no service-to-service authentication header between Django and FastAPI (`THREAT_MODEL` Boundary 3). | **Alok** + **Ajendra** | **Open** — Implement shared `X-Internal-Service-Token` dependency or formally document pilot network-isolation acceptance. |
| **F4** | **Low / Open (M6)** | `TD-04` login throttling implemented (`FailedLoginRateThrottle`, `5/minute`, `test_sec_17`/`20`). Dedicated **match-run** endpoint (`M6` API) not yet built and will need rate limiting on creation. | **Abhishek** (implements), **Ajendra** (policy/review) | **Login: Resolved** (`PR #108`) · **Match-run: Pending M6 API**. |
| **F5** | **Medium** | `AUD-07`, `ISSUE-048`, `D-05` HTTP 503 — `scoring_config.py::require_usable()` enforces HTTP 503 for superseded `hybrid_weights` / `semantic_score_mapping` instead of BNCS-approved rules-only category criteria; semantic defaults must be retired. | **Alok** + **Abhishek** (fix/reassess), **Ajendra** (review) | **Partly Resolved** (Root `.env.example` cleared; reassess HTTP `503` `/match` gate, remove semantic defaults in `NEW-01`, and coordinate `D-25` / Product Authority with Aryan). |

---

## 6. Unified Security Testing Plan (Mapped to Existing ID Schemes)

To avoid introducing a third disconnected ID scheme (`AUD-12`), legacy `AI-SEC-xx` items map strictly to [`SECURITY_TEST_SPECIFICATIONS.md`](SECURITY_TEST_SPECIFICATIONS.md), Baseline v2.2 `SEC-01`–`SEC-06` / `AC-xx`, and `MVP_FEATURES` `M#-AC#`:

| Legacy ID | Target Mapping (`SECURITY_TEST_SPECIFICATIONS`, v2.2, `M#-AC#`) | Concrete Scenario & Verification Status |
|---|---|---|
| `AI-SEC-01/02` | **Not Applicable (`D-20`)** | No LLM prompts or indirect prompt execution in v0.1. |
| `AI-SEC-03` | `SEC-TEST-13`, v2.2 `SEC-05`, `M10-AC3` | No credentials, raw input values, or stack traces in validation/engine error envelopes or logs (`main.py`, `ai_engine_client.py`, `test_sec_14`). |
| `AI-SEC-04` | `SEC-TEST-18`, `SEC-TEST-24`, v2.2 `SEC-01`, `SEC-02`, `AC-22`, `M7-AC1` | Role without `match_run.create` denied starting a match; only `Reviewer` may record `MatchDisposition` (`test_sec_18`, `test_sec_25`). *(Target `Viewer` denial pending `D-22`.)* |
| `AI-SEC-05` | `SEC-TEST-27` / `M6-AC3` | Safe plain-text rendering: zero `dangerouslySetInnerHTML` in `frontend/src/` (`test_sec_27`); explanations contain no `%` certainty (`test_sec_30`). Plus UI cleanup of `AUD-03`/`AUD-04`. |
| `AI-SEC-06` | `SEC-TEST-16`, `SEC-TEST-20`, v2.2 `SEC-05`, `M1-AC6` | `.gitleaks.toml` CI check + root `.env.example` & `.gitignore` configuration lock (`test_sec_21`). |
| `AI-SEC-07` | `SEC-TEST-17`, `SEC-TEST-28`, `T-DS-01` | Oversized/deeply nested criteria (`>4000` chars or `depth > 4`) and `>1000` candidates rejected with 422 / `ValidationError` (`test_sec_28`); match-run rate limiting once M6 endpoint lands (`F4`). |
| `AI-SEC-08` | **Not Applicable (`D-20`)** | No model tool-calling in v0.1 (`M7-AC4` human-only decisions verified). |
| `AI-SEC-09` | `ISSUE-019` (`.github/workflows/security.yml`) | `pip-audit` across all 6 Python manifests, `npm audit` on `frontend/` + `e2e/`, `bandit`, `manage.py check --deploy` (`SEC-15`). |
| `AI-SEC-10` | `SEC-TEST-10`, `SEC-TEST-29`, `M6-AC5`, `D-04`, `D-05`, `D-21`, `D-26` | Engine-down/error fails explicitly (`test_sec_29`) as `Failed` with retained versions, audit + `error_ref`, safe message + retry, zero eligibility/disposition, and **no fallback** (`D-21`); partial spec -> `Unknown`, expired/missing/discrepant evidence -> `Information Required`, confirmed failure Reviewer-only (`D-04`/`F1`), neutral deterministic order (`D-05`), and draft Mandarin separation + human confirmation (`v2.2 §14.2`). |

---

## 7. Ownership, Week 6–8 Roadmap & Monitoring

### 7.1 Ownership Alignment (`AGENTS.md §C`)
* **Aryan Ghai** (`Technical Project Coordinator`): Coordinates delivery, records technical/business decisions and risk register statuses, and escalates residual risk to BNCS / Senior Technical Mentor (Aryan does not accept material residual risk himself).
* **Ajendra Nath Tripathi** (`Cybersecurity and DevSecOps Engineer`): Threat modeling, security/CI gates, negative test specifications, remediation validation & formal retests.
* **Technical Fix Owners**: **Alok Tiwari** implements FastAPI engine & `apps/matching/` fixes (`F1`, `F2`, `F3`, `F5`/`NEW-01`); **Abhishek Kumar** implements Django APIs, `policy.py`, auth/throttling, and atomic audit persistence (`F2`, `F4`, `ISSUE-011/041/044`); **Vishal Chauhan** owns schema, migrations, backup hardening (`ISSUE-032`), and `TD-03` audit DB storage; **Priyanka Singh** implements Next.js CSP (`ISSUE-028`) and `AUD-03/04` UI fixes; **Harish Pal** automates E2E/CI regression suites.

### 7.2 Week 6–8 Schedule & Gates (Current: Week 6 — 3 Dec 2026)

| Phase | Target Date / Gate | Activity | Owners |
|---|---|---|---|
| **1–2** | **Completed (Weeks 1–6)** | Component boundaries (`TD-02`/`TD-11`), CI multi-manifest scans (`ISSUE-019`), `TD-04` login throttle, `AUD-01`/`15` retests, config/backup lock, joint walkthrough (`F1` demo). *(Note: Week 5 matching threat review in `AGENTS.md §C2` completed late in Week 6.)* | **Ajendra** + **Alok** |
| **3** | **By Gate 3 (Fri 4 Dec 2026)** | Remediate high-severity integrity gaps (**F1** expired evidence, **F2** `raise_on_error=True`), wire M6–M7 APIs with `D-21`/`D-26`, apply `D-22` role policy once decided, review `ISSUE-028` CSP & `AUD-03/04` UI cleanup. | **Alok**, **Abhishek**, **Priyanka**, **Vishal** (build) · **Ajendra** (review) |
| **4** | **Week 7 (7–11 Dec · Gate 4: 11 Dec)** | Verify **zero open Critical access-control defects**; validate & retest `F1`–`F5` and `ISSUE-011/015/017/041/044`; add engine-down `Failed` & `EMBEDDING_PROVIDER=none` CI tests; execute `STAGING_CHECKLIST.md` only if BNCS provisions `D-16` host. | **Ajendra** (retest) · **Harish** (automate) · **Technical Owners** (remediate) |
| **5** | **Week 8 (14–18 Dec · Gate 5: 18 Dec)** | Deliver final Security Handover Pack, final scan evidence (`gitleaks`, `pip-audit`, `npm audit`, `bandit`, `check --deploy`), and submit [`RESIDUAL_RISK_STATEMENT.md`](RESIDUAL_RISK_STATEMENT.md) to **BNCS / Senior Technical Mentor** via Aryan for sign-off. | **Ajendra** (pack) · **Aryan** (coordination) · **BNCS / Mentor** (approval) |

### 7.3 Pilot Monitoring, Immutability & References
* **Operational Security Monitoring (Replacing AI Cost Metrics)**: Log and track `match_run` failures by `error_code` (`D-26`), `embedding_provider` / model-load errors, repeated HTTP `422` validation failures, `403` access denials (already auto-logged in `exceptions.py`), and `429` login throttle bursts, joined via `X-Correlation-ID` across Django and FastAPI without recording passwords or commercial payloads.
* **Synthetic Data & Immutability (`AC-18`, `D-17`, `TD-03`)**: Because InChi v0.1 is a non-production pilot on synthetic data only, historical `MatchRun` and `AuditEvent` records are **immutable by design** (`AC-18`, `D-17`, PostgreSQL trigger `TD-03`) rather than implementing automated deletion/purging workflows.
* **Authoritative Reference Frameworks**:
  1. **OWASP API Security Top 10 (2023)** — Direct baseline for Django REST Framework and FastAPI APIs (Broken Object/Property Level Auth, Unrestricted Resource Consumption, SSRF/URL validation).
  2. **OWASP ASVS (Application Security Verification Standard)** — Session management, CSRF, input validation, error handling, and logging verification.
  3. **NIST AI Risk Management Framework (AI RMF)** & **MITRE ATLAS** — Risk & boundary framing for the proposed draft Mandarin translation experiment (`v2.2 §14.2`) and `F1`–`F5` engine integrity controls.
  4. **NIST Cybersecurity Framework (CSF)** — Governance, DevSecOps identification, protection, detection, and response alignment.
  5. **OWASP Top 10 for LLM Applications** — *Retained strictly for future reference if Decision `D-20` ever permits an LLM after v0.1 Must scope.*
