# Formal Residual Risk Statement — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Close-out Handover Version (2 Jan 2027, `main` `e9d42ac`: PRs #195–#216 merged; incorporates 23 Dec, 30 Dec, and 31 Dec 2026 BNCS decisions; R8 conditionally accepted 30 Dec; close-out retests in `REMEDIATION_REGISTER.md` §8). |
| **Authority** | [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §4 (M11-AC9), §15; Build Manual §9, §10 |
| **Sign-Off Authority** | BNCS Product Authority, Mohan Das (approver of record, D-25); Senior Technical Mentor advises; recorded via Aryan Ghai. Final pilot acceptance stays with the BNCS Programme Sponsor (Mohan Das, named 30 Dec 2026). The Senior Technical Mentor is Albert. |

---

## 1. Context & Purpose of Statement

This statement sets out the known residual security, architectural, and operational risks associated with **InChi Pilot Gateway v0.1**. 

InChi Pilot Gateway is an **internship pilot project** developed for supervised internal decision-support demonstration. In accordance with **Build Manual §9** and **AGENTS.md §B rule 12**, neither the DevSecOps Engineer nor the development team has the authority to unilaterally accept material residual security risks or certify the system as production-secure. Final risk acceptance belongs exclusively to BNCS and the Senior Technical Mentor.

---

## 2. Documented Non-Production Limitations & Residual Risks

### Risk 1: Non-Production Software Baseline (No External Penetration Certification)
* **Risk Nature**: The application undergoes internal threat modeling, automated static analysis (`bandit`), secret scanning (`gitleaks`), multi-manifest dependency audits (`pip-audit`, `npm audit`), and negative RBAC regression testing. However, it has **not** undergone third-party penetration testing or regulatory certification (SOC 2 / ISO 27001).
* **Residual Impact**: Potential undetected vulnerabilities in underlying third-party libraries or browser edge configurations. Retested 14 Dec 2026 on `upstream/main` (`339a6b4`): `ISSUE-022/023` (`FALLBACK_DEMO_USER` / `demo-session` removed) and `ISSUE-024` (`sanitizeNextUrl`) are closed via PR #126. For `ISSUE-028`, `next.config.ts` enforces CSP, `COOP: same-origin`, and `X-DNS-Prefetch-Control: off`, with `script-src 'unsafe-inline'` (Next.js App Router without nonces), explicit `object-src 'none'` (`PR #155`), and a live browser console check with no CSP violations (21 Dec, closed 26 Dec). `npm audit --omit=dev --audit-level=high` (`frontend/`) and `npm audit --audit-level=high` (`e2e/`) return **0 vulnerabilities** (`2 Jan 2027` retest on `e9d42ac`), while frontend dev tooling keeps 8 dev-only advisories (4 High, 4 Moderate, 0 Critical): 4 packages are conditionally accepted under R8 on 30 Dec (`parse5` and `jsdom` [High], `vitest` and `@vitest/mocker` [Moderate]; requiring major `jsdom` 29.x / `vitest` 5.x upgrades), while the other 4 dev-only advisories (`js-yaml` [High], `@redocly/openapi-core` [High], `minimatch` [Moderate], `@isaacs/nonrecursive-glob-match` [Moderate]) are **open and not covered by the R8 decision** (a non-major lockfile fix via `npm audit fix --package-lock-only` clears them without changing `package.json`; fix owner: Priyanka Singh). `manage.py check --deploy` reports `security.W004` (no HSTS) and `security.W008` (no SSL redirect): the local Compose stack serves HTTP, so TLS, HSTS and redirect must come from the HTTPS proxy of any hosted environment (`STAGING_CHECKLIST.md`, `D-16`). **Acceptance of these residuals is requested from the mentor/BNCS; the team does not accept them.**
* **Compensating Guardrail**: Restricted strictly to authorized BNCS internal users with admin-provisioned accounts (`PR #83` removed anonymous registration; XFF-hardened `TD-04` throttles failed logins strictly on `LoginView`, merged in `PR #108` on 9 Dec with `NUM_PROXIES=0`; the shared `DatabaseCache` was merged in PR #150 and retested on 21 Dec).
* **Closed Limitation (`TD-04` Multi-Worker Limit, R5)**: The throttle used to count per Gunicorn worker (up to 15 failed attempts/minute on 3 workers). PR #150 moved it to a shared `DatabaseCache`; the 21 Dec retest across two processes confirmed one limit of 5/minute (`LOGIN_THROTTLING_DECISION_TD04.md` §3.4).
* **Residual (`TD-04` Targeted Short Lockout, Low)**: The throttle is keyed on the attempted email, so anyone who knows a user's sign-in email can block that account's logins for up to one minute with 5 wrong passwords. Chosen over an IP key, which behind the shared Next.js proxy IP would lock out every user at once. The lockout self-clears, the triggering failed attempts are audited with the attempted email, and there is no public sign-up. See `LOGIN_THROTTLING_DECISION_TD04.md` §4.1. Acceptance requested from the mentor/BNCS.

---

### Risk 2: Synthetic Data & Decision-Support Scope (`D-04`, `D-05`, `D-06`, `D-21`, `D-26`, `D-28`)
* **Risk Nature**: Under **BNCS Decisions D-04, D-05, D-06, D-21, D-26, and D-28**, MVP matching uses deterministic Baseline v2.2 rules and neutral deterministic preference treatment (`Met X of Y` — semantic similarity is **not approved**) evaluated exclusively over synthetic pilot data (`AGRICULTURE_FOOD`: `CUMIN_SEEDS`, `BLACK_PEPPER`), with fail-closed `Failed` run handling (`D-26`).
* **Residual Impact**: Deterministic rules over synthetic data cannot validate real-world supplier compliance, customs/regulatory clearance, or commercial suitability. `F1` (expired/unverified evidence) and `F2` (atomic run + audit persistence) are merged on `main` (PRs #116/#118) and retested (`ai_matching` tests and `test_audit_failure_is_not_silent` pass on SQLite), while PostgreSQL `F2` rollback proof remains pending (Vishal). **PR #130** (`NEW-30`/`NEW-31`, rules `r2`, contract `0.4.0-proposed`) was merged on 14 Dec with the BNCS v1.3 conditions, but configuration is not closed and implementation is not accepted (`v1.3-C8`); the Reviewer evidence-failure action (`NEW-28`) and the Ready-gate checks (`NEW-33`, open PR #138) are still pending, and unreachable semantic code (`NEW-29`) remains on disk pending removal.
* **Compensating Guardrail**: **Human-in-the-Loop Mandate (`D-06` / `AC-19` / `M7-AC4`)**: No match result autonomously approves a supplier or commits BNCS commercially; authorized `Reviewer` personnel (and `Administrator` under decided `D-06` / `v2.2 §4.2` once `D-22` is applied) must explicitly record `MatchDisposition` outcomes with a mandatory written reason (`test_sec_18`), and any proposed draft Mandarin translation (`D-28`) stays separated and human-confirmed (`v2.2 §14.2`).

---

### Risk 3: Interim 3-Role Model vs Baseline v2.2 5-Role Standard (`D-22` / `NEW-05`)
* **Risk Nature**: Baseline v2.2 §4 defines five roles (`Administrator`, `Data Contributor`, `Analyst`, `Reviewer`, `Viewer`), whereas the current Django implementation uses three roles (`platform_admin`, `commercial_analyst`, `reviewer`) pending **Decision D-22** (**D-25** resolved on 11–14 Dec: **Mohan Das**, VBD and CPO). `NEW-27` (`evidence.verify` role reconciliation, `test_sec_25`) and `AUDIT_FULL_VISIBILITY_ROLES` (`PR #110`, confirmed by Security via `test_sec_31`/`test_sec_37`) remain flagged `UNAPPROVED (D-09)` pending BNCS confirmation.
* **Residual Impact**: Separation between data drafting (`Data Contributor`) and completeness/evidence checks (`Analyst`), as well as a dedicated read-only `Viewer` role (`AC-22`, `SEC-01`), cannot be enforced or tested until BNCS closes `D-22`.
* **Compensating Guardrail**: All authorization rules are centralized in `backend/apps/accounts/policy.py` and enforce least-privilege separation between commercial editing (`commercial_analyst`), independent review/disposition (`reviewer`), and user administration + full audit read visibility (`platform_admin`), verified by automated negative tests (`test_sec_25`, `test_sec_31`, `test_sec_34`, `test_sec_37`).

---

### Risk 4: Pending Integrations, Internal Engine Auth (`F3` / `O-3`) & Staging Governance (`D-16`)
* **Risk Nature**: All Week 6–7 security PRs (`#108`, `#110`, `#113`, `#116`, `#118`, `#123`, `#126`, `#127`, `#132`) are merged on `main` (`339a6b4`) with **zero open Critical access-control defects**. Still pending before final Gate 5 handover: internal Compose bridge auth (`F3` / `ISSUE-048` / `MATCHING_CONTRACT.md` O-3, where Security recommends `X-Engine-Token` via `MATCHING_INTERNAL_TOKEN`), unused `CORS_ALLOWED_ORIGINS` line in `docker-compose.yml` (`ISSUE-017`), `NEW-29` cleanup of unreachable semantic files, PostgreSQL `TD-03`/`F2` live trigger & rollback proof on `audit_auditevent` (`ISSUE-032`), and open `D-16` (no BNCS hosted staging server provisioned).
* **Week 8 retest (16 Dec 2026, `379b814`)**: `O-3`, `ISSUE-017` line 78, `NEW-29` and the `DatabaseCache` upgrade are all still open on `main`. Security sent its conditions for `X-Engine-Token`, the CORS clean-up and `DatabaseCache` to Abhishek on 15 Dec. No Critical access-control defect is open. **21 Dec (`a794399`):** `DatabaseCache` is merged and retested; the semantic files of `NEW-29` are removed except `providers/`; `O-3` and the `ISSUE-017` line are still open.
* **Residual Impact**: Running outside the Docker Compose reference network (without `expose: ["8001"]` isolation) without an explicit `X-Engine-Token` header, or running without PostgreSQL 17 triggers (`TD-03`), elevates integrity risk.
* **Compensating Guardrail**: Docker Compose (`docker-compose.yml`) enforces fail-fast required secrets, loopback-only bindings, `expose`-only `backend`/`matching`, no CORS middleware (`django-cors-headers` removed, PR #118), a matching engine that loads no model (`NEW-29`, so no Hugging Face offline flags are needed), and `DEBUG=${DJANGO_DEBUG:-False}`; CI executes `manage.py check --deploy` (`ISSUE-019`); root `.gitignore` blocks backup dumps (`test_sec_21`); and [`STAGING_CHECKLIST.md`](STAGING_CHECKLIST.md) gates any future `D-16` staging host.

---

## 3. Residuals Submitted for Acceptance at Gate 5

The team does not accept any of these. Each needs a decision by the BNCS Product Authority (Mohan Das, approver of record, D-25), with the Senior Technical Mentor advising, recorded through Aryan in the risk register.

| # | Residual | Severity | Owner of the fix | Decision requested |
|---|---|---|---|---|
| R1 | No third-party penetration test or certification; pilot is non-production only | Medium | — | Accept for a supervised internal pilot |
| R2 | `W004`/`W008`: no HSTS or HTTPS redirect on the local HTTP Compose stack | Low (local) | Hosting owner, if `D-16` | Accept locally; must be cleared before any hosted staging (`STAGING_CHECKLIST.md` §2.2) |
| R3 | CSP keeps `script-src 'unsafe-inline'` (Next.js without nonces) | Low | Priyanka | Accept for the pilot; nonces are Phase 2 |
| R4 | `TD-04` targeted short lockout (email-keyed throttle) | Low | — (design choice) | Accept |
| R5 | **Closed 21 Dec:** the `TD-04` limit was per Gunicorn worker. The shared `DatabaseCache` (PR #150) was retested across two processes (SQLite). One Low hardening follow-up on the cache settings goes to the owner directly | Low | Abhishek | None for the per-worker limit |
| R6 | No Django → engine service authentication (`O-3`, `ISSUE-048`); relies on the internal Compose network. **25 Dec: `X-Engine-Token` built (PRs #180, #181) and reviewed; what remains is the placeholder token in `.env.example`, which any shared environment must replace** | Low (security rating 25 Dec; was Medium) | Abhishek, Alok | Accept for local Compose only; set a long random `MATCHING_INTERNAL_TOKEN` before any hosted staging |
| R7 | Unapproved semantic module still in the engine image (`NEW-29`), not reachable from `/match` | Medium | Alok | Accept until removed, or require removal before Gate 5 |
| R8 | Frontend `npm` advisories: 11 dev-only and 1 Moderate production (`semver` via `sharp`) (`SEC-09`) | Medium | Priyanka | Accept dev-only items for the pilot; the `npm audit fix` is recommended before handover |
| R9 | Interim 3-role model instead of the v2.2 five roles; `policy.py` remains `UNAPPROVED` (`D-22`, `NEW-05`) | Medium | BNCS decision, then Abhishek | Decide `D-22`, or accept the interim model for the demonstration |
| R10 | PostgreSQL proof of audit rollback (`F2`) and post-restore `audit_auditevent` trigger (`ISSUE-032`) not yet shown | Low | Vishal | Accept with the SQLite evidence, or require the PostgreSQL proof |
| R11 | Match-run `create` and `retry` endpoints have no request throttle (`F4`); only signed-in Analysts and Reviewers can call them | Low | Abhishek | Accept for the supervised pilot |

### 3.1 BNCS Decision Recorded (23 Dec 2026)

From the BNCS response of 23 Dec 2026 to approval request v1.2 (Mohan Das; recorded by Aryan in PR #143). Security records these outcomes; it does not decide them.

| # | Outcome | Security note (24 Dec 2026, `main` `c54f264`) |
|---|---|---|
| R1, R2, R3, R4, R6, R11 | **Accepted** for the supervised pilot | R6: the engine token (TD-13) is built (PRs #180, #181) and reviewed 25 Dec (`REMEDIATION_REGISTER.md` §7); any shared or hosted environment must replace the placeholder token with a long random value. R3: `object-src 'none'` is now set; `'unsafe-inline'` remains |
| R5 | Closed before the decision | Shared `DatabaseCache` (PR #150), retested 21 Dec |
| R7 | Not approved; to be removed | Verified removed: `providers/` deleted (PR #157), Hugging Face and CORS settings removed (PR #164); `test_sec_19` now requires `providers/` to stay deleted |
| R8 | **Conditionally accepted (30 Dec 2026) — 4 named packages only** for the supervised, non-production pilot ([record](../governance/BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §7): `parse5` and `jsdom` (High), `vitest` and `@vitest/mocker` (Moderate) (requiring major `jsdom` 29.x / `vitest` 5.x upgrades). **Owner:** Priyanka Singh · **Target date:** Before any production or Phase 2 use. **Conditions:** the vulnerable dev-only packages stay out of the deployed runtime (`frontend/Dockerfile` runner stage copies `/app/.next/standalone` only, not `devDependencies`), and test environments remain restricted to synthetic data. **Separate open dev-only findings not covered by R8 (4 packages):** `js-yaml` (High), `@redocly/openapi-core` (High), `minimatch` (Moderate), and `@isaacs/nonrecursive-glob-match` (Moderate) remain open and outside the 30 Dec R8 decision; a non-major lockfile fix (`npm audit fix --package-lock-only`) resolves all four without changing `package.json` (**Fix owner:** Priyanka Singh). **Retest (2 Jan 2027, `e9d42ac`):** `npm audit --omit=dev --audit-level=high` (`frontend/`) and `e2e/` → 0 vulnerabilities; `npm audit` (`frontend/`, all) → 8 dev-only advisories total (4 R8-accepted + 4 non-R8 open; 0 Critical). Albert validates this assessment (`REMEDIATION_REGISTER.md` §2 `SEC-09`, §6, §8) |
| R9 | Closed with APR-01, APR-02, APR-12 | Three roles approved as built (`ACCESS_CONTROL_MATRIX.md` §4) |
| R10 | Proof submitted; **not closed** (Albert reviews) | PostgreSQL proof provided (Vishal, PR #176; repeated by Harish, PR #190) and reviewed by Ajendra 25 Dec; restore and `NEW-50` version-table proof (`SupplierVersion`, `ProductVersion`) verified in PR #204 / #216 (`docs/data/application-restore-evidence.md`). The `F2` matching audit rollback is shown on PostgreSQL in CI (`test_requirement_snapshot.py::test_audit_failure_stores_neither_the_run_nor_its_link`; `REMEDIATION_REGISTER.md` §7–§8). Albert reviews the evidence; closure is for BNCS to decide |

**Security record (2 January 2027, `main` `e9d42ac`):** R8's conditional acceptance (limited to `parse5`, `jsdom`, `vitest`, and `@vitest/mocker`, while `js-yaml`, `@redocly/openapi-core`, `minimatch`, and `@isaacs/nonrecursive-glob-match` remain open and not covered by R8), owner (`Priyanka Singh`), target date (before any production/Phase 2 use), runtime isolation check (`frontend/Dockerfile` copies standalone output only), and 2 Jan `npm audit` retest are recorded in the [remediation register](REMEDIATION_REGISTER.md) (`SEC-09`, §8) for Albert's validation. Close-out controls `NEW-44`, `NEW-46`, `NEW-49`, `NEW-50`, `NEW-52`, `NEW-54` (`MATCHING_DICTIONARY_ENABLED` off by default), and `NEW-40` / `APR-43` lot-scoping were also retested (`test_sec_38`–`test_sec_42`). No Gate 5 MVP acceptance is claimed.

## 4. Formal Statement of Residual Risk Acceptance & Security Attestation

```
To be executed at Final Pilot Handover (Submission by 3 January 2027):

[ ] The undersigned acknowledge the residual risks R1 to R11 (with R5 and R9 closed,
    R7 resolved, R8 conditionally accepted for supervised pilot, and R10 under review)
    and the non-production limitations documented above.
[ ] It is agreed that InChi Pilot Gateway v0.1 is accepted strictly as an internal,
    supervised pilot using synthetic data only and will not be operated as a production
    commercial marketplace without independent security certification and hardening.

Signed: _____________________________________   Date: ________________________
        Programme Sponsor & BNCS Product Authority (Mohan Das, Venture Build Director and CPO)

Signed: _____________________________________   Date: ________________________
        Senior Technical Mentor & BNCS UAT Representative (Albert — advisory & technical validation)

Security & DevSecOps Pre-Close-Out Verification:
Submitted by: Ajendra Nath Tripathi (Cybersecurity and DevSecOps Engineer)   Date: 2027-01-02
Scope note: Covers `main` `e9d42ac` and close-out branch security checks recorded in
             REMEDIATION_REGISTER.md §8; final commit scans/tag attestation apply to
             the final merged commit on `main`.
```
