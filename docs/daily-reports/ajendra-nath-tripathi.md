# Weekly reports — Ajendra Nath Tripathi

Cybersecurity and DevSecOps Engineer. Process, template and rules: [README.md](README.md)

Only Ajendra Nath Tripathi writes in this file. Newest report first.

<!-- Add new reports directly below this line. -->

## Week 8 - 14-18 December 2026

_Recorded on 22 December 2026, after the due date. The follow-up work of 21-22 December is listed under "In progress" because its pull request is not yet merged._

**Completed**
- Addressed the PR #133 review: checks that need a repository checkout are skipped inside the backend image; PR #133 (Week 7 retests and hardening) merged on 15 Dec - merged - evidence: PR #133, commit `3dd1b41`
- Week 8 security handover pack for Gate 5: threat model, data classification, access-control matrix, staging checklist, remediation register with the 16 Dec scan evidence (§4), and the residual-risk statement with residuals R1 to R10 for decision by BNCS; `NEW-06` status updated - merged on 17 Dec - evidence: PR #139, commit `01437a9`, [`docs/security/`](../security/)
- Follow-up to PR #140 (`NEW-29`): `test_sec_19` no longer imports `ai_matching.providers`, three security tests updated for the removed semantic module, and the CI audit loop no longer reads `requirements-semantic.txt` - merged on 17 Dec - evidence: PR #142, commit `d79e3ee`, [`.github/workflows/security.yml`](../../.github/workflows/security.yml)

**Meetings, reviews and coordination**
- Security review of PR #138 (`NEW-33`, Abhishek Kumar) posted on 15 Dec: the denied `mark_ready` audit event survives the rolled-back transition and there is no bypass path; two Low notes. PR #138 merged on 18 Dec - evidence: PR #138, [`docs/security/REMEDIATION_REGISTER.md`](../security/REMEDIATION_REGISTER.md) §4
- Sent Security's conditions to Abhishek Kumar on 15 Dec for engine service authentication (`X-Engine-Token`, `O-3`), removal of the unused CORS line (`ISSUE-017`) and the shared `DatabaseCache` for the login throttle (`TD-04`) - evidence: [`docs/security/RESIDUAL_RISK_STATEMENT.md`](../security/RESIDUAL_RISK_STATEMENT.md) Risk 4
- Reviewed PR #140 (Alok Tiwari, `NEW-29`), where I was mentioned; the security-test follow-up is PR #142 - evidence: PR #140, PR #142

**In progress**
- Branch `security/week8-unblock-reviews` (pushed 22 Dec, pull request to be opened): `test_sec_22` accepts an absent `CORS_ALLOWED_ORIGINS`, so Abhishek can remove the Compose line (`ISSUE-017`); throttle docstring; R5 closed after a two-process retest of the shared throttle (PR #150); `ISSUE-028` browser CSP check recorded; permission retest of PRs #148 and #153 - `NEW-06`, `ISSUE-017`, `ISSUE-028` - review and merge remain
- `NEW-29`: make `test_sec_19` strict and update the `MATCHING_THREAT_REVIEW.md` row once Alok Tiwari's PR #157 merges
- Access-control matrix: align to the three roles and add the new match-run, evidence-failure and disposition permissions once PR #143 (`D-22` record) merges

**Tests and validation**
- 16 Dec, `main` `379b814`: `pip-audit -r` on all six Python manifests -> `No known vulnerabilities found`; `bandit -r backend/ -ll -ii` (CI flags) -> no Medium or High findings; Gitleaks 8.24.3 working tree and history (219 commits) -> no leaks.
- 16 Dec: `npm audit --omit=dev --audit-level=high` (frontend) -> passes, 1 Moderate (`semver` via `sharp`, `SEC-09`); `npm audit` (frontend, all) -> 12 advisories; `npm audit` (e2e) -> 0.
- 16 Dec: `manage.py check --deploy` (non-dev settings) -> only `security.W004` and `security.W008` security warnings (local HTTP, residual R2).
- 16 Dec: `pytest --ds=config.settings apps/accounts/tests/test_security_posture.py` -> `62 passed`; `pytest --ds=config.settings apps` -> `283 passed, 12 skipped`; the CI backend list -> `270 passed, 10 skipped`.
- 17 Dec, PR #142 on `19e0e7b`: security tests -> `62 passed`; `pytest apps` -> `283 passed, 12 skipped`; simulated backend-only image -> `54 passed, 8 skipped`.
- Not run in Week 8: Docker Compose stack, PostgreSQL-only behaviour, Playwright, live browser CSP check (run later, on 21 Dec, for the branch above).

**Blocked, dependencies and decisions needed**
- `O-3` / `ISSUE-048` engine service authentication - waiting on Abhishek Kumar's agreement and Aryan Ghai's ARCHITECTURE §9 record - since 2026-12-03 - `ISSUES.md`, PR #154
- `ISSUE-017` CORS line removal - waiting on my branch above, then Abhishek Kumar - since 2026-12-15 - `ISSUES.md`
- `NEW-05` five-role matrix - waiting on BNCS (`D-22`) - since 2026-11-21 - `ISSUES.md`, `docs/governance/AUDIT_2026-11-21.md`
- `F2` / `ISSUE-032` PostgreSQL rollback and trigger proof - waiting on Vishal Chauhan - since 2026-12-08 - remediation register
- `SEC-09` frontend advisories - waiting on Priyanka Singh - since 2026-12-14 - remediation register
- Decisions on residuals R1 to R10 - waiting on BNCS (Mohan Das), mentor advising - since 2026-12-16 - `RESIDUAL_RISK_STATEMENT.md` §3

**Next week**
- Handover follow-ups: open and merge the PR for `security/week8-unblock-reviews`, then retest `ISSUE-017`, `ISSUE-048` and `SEC-09` once their owners have changed them - `NEW-06`, `ISSUE-017`, `ISSUE-048`

## Week 7 - 7-11 December 2026

_Recorded on 14 December 2026. The Week 7 retests listed under "Completed on branch" were finished on 14 Dec and are in a pull request awaiting review._

**Completed**
- Resolved the PR #108 merge conflict requested in review by merging `upstream/main` (`4a6bd9c`) into the branch; aligned four security tests with behaviour merged in PRs #116 and #118 (`NEW-27` evidence verify roles, `D-21` engine re-base, D-26 explicit failure) — merged - evidence: PR #108, commit `b6f7d65`
- Week 7 remediation retest of PRs #113, #116 and #118 (`ISSUE-011`, `015`, `017`, `041`, `044`, `F1`, `F2`, `F5`, `ISSUE-028`, `NEW-07`) recorded in the remediation register and residual-risk statement; added the hard-fail Gitleaks rule `inchi-published-demo-password` for the withdrawn demo passwords (`ISSUE-044`) — merged - evidence: PR #108, commit `01f5ca8`, [`.gitleaks.toml`](../../.gitleaks.toml), [`docs/security/REMEDIATION_REGISTER.md`](../security/REMEDIATION_REGISTER.md)
- Fixed the failing CI step "Django Deploy Configuration Check" after PR #118 removed the SQLite fallback: the step now sets a non-secret placeholder `DATABASE_URL` — merged - evidence: PR #108, commit `46f73de`, [`.github/workflows/security.yml`](../../.github/workflows/security.yml)
- PR #108 approved and merged by Aryan Ghai on 9 Dec 2026, closing `ISSUE-019` and `ISSUE-020` and partly resolving `NEW-06` (TD-04) — merged - evidence: PR #108

**Completed on branch `security/week7-retests-and-hardening` (pull request awaiting review)**
- Retested `NEW-25` (assessment evidence-condition audit, no DELETE), `NEW-27`, `AUDIT_FULL_VISIBILITY_ROLES` (PR #110), the PR #126/#132 frontend closures (`ISSUE-022/023` demo fallback removed, `ISSUE-024` `next` redirect sanitised) and the PR #123 restore evidence; added security tests `test_sec_34` to `test_sec_37` — verified - evidence: [`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py)
- Recorded the security recommendation for engine service authentication (`O-3`, `ISSUE-048`): shared-secret `X-Engine-Token` header, required before any hosted staging (`D-16`) — drafted, needs Abhishek's co-decision and Aryan's ARCHITECTURE §9 record - evidence: [`docs/security/REMEDIATION_REGISTER.md`](../security/REMEDIATION_REGISTER.md) (`F3`)
- Week 7 dependency review: all six Python manifests and the frontend runtime and e2e dependencies are clean; 11 frontend development-only advisories (1 Critical `cross-spawn`, 1 High `ws`, Moderate `vitest`, `minimatch`, `@typescript-eslint/*`) recorded for Priyanka under `SEC-09` — reviewed - evidence: [`docs/security/REMEDIATION_REGISTER.md`](../security/REMEDIATION_REGISTER.md)
- Documented the TD-04 targeted short-lockout trade-off raised in Aryan's PR #108 review — drafted - evidence: [`docs/security/LOGIN_THROTTLING_DECISION_TD04.md`](../security/LOGIN_THROTTLING_DECISION_TD04.md) §4.1, [`docs/security/RESIDUAL_RISK_STATEMENT.md`](../security/RESIDUAL_RISK_STATEMENT.md) Risk 1
- Synced the security pack (`README.md`, threat model, access matrix, headers review, AI security proposal, test specifications) with `main` at `fda1e99` — updated - evidence: [`docs/security/`](../security/)

**Meetings, reviews and coordination**
- PR #108: addressed Aryan Ghai's review requests (conflict resolution, CI failure); approved by Aryan on 9 Dec.
- Reviewer for PR #118 (Abhishek Kumar), PR #116 (Alok Tiwari) and PRs #113/#126/#132 (Priyanka Singh): retest results recorded in the remediation register.

**In progress**
- `NEW-29` (removal of the unapproved semantic module): review pending Alok Tiwari's change.
- Live browser CSP console check for `ISSUE-028` (needs the Compose stack running).

**Tests and validation**
- `pytest --ds=config.settings apps` (SQLite, 14 Dec) -> `261 passed, 7 skipped`.
- `pytest --ds=config.settings apps/accounts/tests/test_security_posture.py` -> `61 passed`.
- `pytest apps/readiness/tests.py apps/demand/tests.py` -> `22 passed`; `pytest ai_matching/tests` -> `164 passed, 2 skipped`.
- `manage.py makemigrations --check` -> `No changes detected`. `manage.py spectacular` on SQLite differs from the committed schema only in integer bounds (int32 vs int64), because the schema is generated on PostgreSQL (PR #127); not checked on PostgreSQL.
- `pip-audit -r` over all six Python manifests (pip-audit 2.10.1) -> `No known vulnerabilities found` for each.
- `npm audit --omit=dev --audit-level=high` (frontend) and `npm audit --audit-level=high` (e2e) -> `found 0 vulnerabilities`; `npm audit` (frontend, all) -> 11 dev-only advisories (above).
- Gitleaks 8.24.3 on 8 Dec: working tree, PR commit range and full history -> no leaks; a planted literal was detected.
- PR #108 CI on `46f73de` -> all 9 checks passed.
- Not run: PostgreSQL-only behaviour (audit trigger, `F2` rollback), Docker Compose stack, Playwright E2E, live browser CSP check.

**Blocked, dependencies and decisions needed**
- `O-3` engine service authentication — needs Abhishek Kumar's co-decision and Aryan Ghai's ARCHITECTURE §9 record.
- `TD-04` shared cache (`DatabaseCache`) and backend sign-off — Abhishek Kumar; TD-04 §9 record — Aryan Ghai; 429 UI — Priyanka Singh.
- `NEW-05` five-role matrix — blocked on BNCS decision `D-22`.
- `F2` PostgreSQL rollback proof — Vishal Chauhan.
- Mentor/BNCS acceptance of residuals: `security.W004`/`W008`, CSP `'unsafe-inline'`, TD-04 targeted short lockout.

**Next week**
- Week 8: deliver the security pack and residual-risk statement for handover, retest `NEW-29` and any frontend dependency upgrades, and confirm Gate 5 evidence.

## Week 6 - 30 November - 4 December 2026

_Recorded on 1 December 2026; updated 3 December 2026 (PR #108 Product UX review follow-up)._

**Completed**
- Reconciled PR #108 Product UX review feedback from Adrika T Kumar: added complete frontend rate-limit UX & shared office NAT / reverse-proxy guidance (`Retry-After` countdown, disabled submit, `D-12` support route) in [`docs/security/LOGIN_THROTTLING_DECISION_TD04.md`](../security/LOGIN_THROTTLING_DECISION_TD04.md) §4 & [`docs/security/AUTH_THREAT_REVIEW.md`](../security/AUTH_THREAT_REVIEW.md) §2.5, and separated Target Baseline v2.2 (5-role) vs As-Built `policy.py` (3-role) matrices to resolve Administrator permission contradictions in [`docs/security/ACCESS_CONTROL_MATRIX.md`](../security/ACCESS_CONTROL_MATRIX.md) — updated - evidence: PR #108 (`09f1154` follow-up)
- Formally retested and verified closure of **AUD-01** (`PR #83`, routes `/register/`, `/verify/`, `/verify/status/` returning 404, unverified logins rejected) and **AUD-15** (`PR #84` / `084eff8`, Django Admin PBKDF2 hashing, `is_superuser` guard, self-edit/self-deactivation blocks, secret-free password audit) against merged `upstream/main` (`61d99ae`) — verified - evidence: [`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py), [`docs/security/REMEDIATION_REGISTER.md`](../security/REMEDIATION_REGISTER.md)
- Implemented and verified **TD-04 / NEW-06** brute-force protection via `FailedLoginRateThrottle` (`ScopedRateThrottle` on `login` scope at `5/minute`) and HTTP `429 throttled` exception handling while preserving multi-session Playwright E2E login flows — implemented & verified - evidence: [`backend/apps/accounts/throttling.py`](../../backend/apps/accounts/throttling.py), [`backend/apps/accounts/views.py`](../../backend/apps/accounts/views.py), [`docs/security/LOGIN_THROTTLING_DECISION_TD04.md`](../security/LOGIN_THROTTLING_DECISION_TD04.md)
- Fixed **ISSUE-019** in `.github/workflows/security.yml`: expanded `pip-audit` across all 6 Python requirements manifests (`backend/`, `database/`, `backend/ai_matching/`), added `npm audit` for `e2e/`, and added `python manage.py check --deploy` with production-like environment guards — implemented - evidence: [`.github/workflows/security.yml`](../../.github/workflows/security.yml)
- Executed Week 6 Configuration Lock, `next.config.ts` Headers, Docker Compose Reference Environment, and Database Backup Protection Review (`AGENTS.md §C2` Week 6) — drafted & locked - evidence: [`docs/security/WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md`](../security/WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md)
- Locked root [`.env.example`](../../.env.example) (`DJANGO_DEBUG=False`, `EMBEDDING_PROVIDER=none`, empty `EMBEDDING_MODEL_NAME=` per `D-21`/`AUD-07`) and hardened [`.gitignore`](../../.gitignore) against accidental commit of database backup dumps (`*.dump`, `*.sql`, `*.sql.gz`, `*.bak`, `backups/`) — implemented & verified - evidence: [`.env.example`](../../.env.example), [`.gitignore`](../../.gitignore)
- Expanded security regression suite to **49 tests** in `test_security_posture.py` covering Week 6 configuration/Compose/readiness locks (`test_sec_21`–`24`), actual Django Admin add-user HTTP flow (`test_sec_15`), strict AUD-01 & privilege-escalation denial (`test_sec_16`), live HTTP 429 throttle + window recovery (`test_sec_20`), and comprehensive cross-role RBAC & two-person review boundaries (`test_sec_25`–`26`) — verified - evidence: [`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py)
- Synchronized **Security & DevSecOps Pack** (`ISSUE-020`, `TD-12`, `D-21`, `D-26`): updated `THREAT_MODEL.md`, `ACCESS_CONTROL_MATRIX.md`, `REMEDIATION_REGISTER.md`, `MATCHING_THREAT_REVIEW.md`, `SECURITY_HEADERS_AND_CONTAINER_REVIEW.md`, `SECURITY_TEST_SPECIFICATIONS.md`, `RESIDUAL_RISK_STATEMENT.md`, and `docs/security/README.md` with merged PRs `#78`–`#109` and 30 Nov BNCS decisions — drafted - evidence: [`docs/security/`](../security/)

**Meetings, reviews and coordination**
- Reconciled branch `security/devsecops-baseline-and-security-pack` with merged PRs from Abhishek Kumar (`#83`–`#87`, `#101`, `#104`, `#109`), Vishal Chauhan (`#80`), Priyanka Singh (`#78`), and Aryan Ghai (`#107` / `TD-12`).
- Documented review readiness for remaining open cross-owner security items (`ISSUE-011`, `ISSUE-015`, `ISSUE-017`, `ISSUE-022/023`, `ISSUE-024`, `ISSUE-028`, `ISSUE-041`, `ISSUE-044`, `NEW-05`, `NEW-07`).

**In progress**
- Awaiting Abhishek Kumar's cleanup of example passwords in `backend/README.md` (`ISSUE-044`) before adding the `Pass123!` literal block rule in `.gitleaks.toml`.
- Week 6 security review of upcoming Next.js CSP header (`ISSUE-028`) and deterministic `D-21`/`D-26` matching integration (`NEW-01`).

**Tests and validation**
- `cd backend; .\.venv\Scripts\python.exe manage.py check` -> `System check identified no issues (0 silenced).`
- `cd backend; .\.venv\Scripts\python.exe -m pytest apps\accounts\tests\test_security_posture.py --ds=config.settings -v` -> `49 passed, 37 warnings, 5 subtests passed in 120.53s`.
- `cd backend; .\.venv\Scripts\python.exe -m pytest --ds=config.settings apps/readiness/tests.py apps/demand/tests.py -v` -> `16 passed, 13 subtests passed in 21.48s`.
- `python manage.py check --deploy` (with production-like `DEBUG=False`, generated `SECRET_KEY`, secure cookies) -> 0 errors; tracked warnings `security.W004`, `security.W008`, `drf_spectacular.W001`.

**Blocked, dependencies and decisions needed**
- `D-22` (Five-role RBAC ratification vs CRQ) — awaiting BNCS decision via Aryan — blocks `NEW-05` / `SEC-01` Viewer tests.
- `ISSUE-044` (Remove example passwords in `backend/README.md`) — waiting on Abhishek Kumar — blocks strict `.gitleaks.toml` rule activation.

**Next week**
- Week 7: UAT negative security regression, review CSP (`ISSUE-028`), `settings.py` deploy hardening (`ISSUE-041`), and finalize `RESIDUAL_RISK_STATEMENT.md` for Gate 4.


## Week 5 - 23-27 November 2026

_Recorded on 23 November 2026._

**Completed**
- Authored Matching & AI Threat Review covering input manipulation, unredacted logging, and match-review RBAC - drafted - evidence: [`docs/security/MATCHING_THREAT_REVIEW.md`](../security/MATCHING_THREAT_REVIEW.md)
- Conducted security and license audit of embedding model candidate `sentence-transformers/all-MiniLM-L6-v2` under D-11 (Apache 2.0 verified, `trust_remote_code=False` enforced, offline execution guaranteed) - drafted - evidence: [`docs/security/MATCHING_THREAT_REVIEW.md`](../security/MATCHING_THREAT_REVIEW.md) §4
- Formally resolved and implemented Login Throttling (TD-04) via DRF `ScopedRateThrottle` (`5/minute` on `/api/v1/auth/login/`) with uniform HTTP 429 error mapping - resolved - evidence: [`docs/security/LOGIN_THROTTLING_DECISION_TD04.md`](../security/LOGIN_THROTTLING_DECISION_TD04.md), [`backend/config/settings.py`](../../backend/config/settings.py)
- Verified zero external LLM dependencies and zero network telemetry across matching engine (D-20 / Baseline v2.2 §14.2) - drafted - evidence: [`docs/security/MATCHING_THREAT_REVIEW.md`](../security/MATCHING_THREAT_REVIEW.md) §5
- Expanded automated negative security test suite to 19 tests in `test_security_posture.py` covering TD-04 rate limit semantics, match disposition Reviewer exclusivity, and LLM absence - drafted - evidence: [`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py)

**Meetings, reviews and coordination**
- Coordinated with Alok Tiwari (AI Lead) on embedding model security constraints (offline weights, CPU-only execution, D-11).
- Coordinated with Abhishek Kumar on login rate limiting (TD-04) and match disposition permissions.
- Reviewed Aryan Ghai's Week 5 integration plan and logged TD-04 resolution.

**In progress**
- Monitoring upcoming backend integration of MatchRun and MatchResult models for audit and version consistency (AC-18).

**Tests and validation**
- `cd backend; .\.venv\Scripts\python.exe -m pytest apps\accounts\tests\test_security_posture.py --ds=config.settings -v` -> 19 passed, 0 failed, 13 warnings in 49.93s.
- `python manage.py check` (backend) -> `System check identified no issues (0 silenced)`.
- Static code audit of `ai_matching/` -> confirmed zero generative LLM packages or external HTTP client calls.

**Blocked, dependencies and decisions needed**
- AUD-01 (Critical: Anonymous registration as platform_admin) - waiting on Abhishek Kumar for remediation - since 2026-11-21 - blocks Gate 4.
- D-21 (Deterministic rules-only matching approach) - waiting on BNCS and mentor - since 2026-11-21 - blocks Week 5 matching integration.
- D-22 (Five-role RBAC ratification) - waiting on BNCS via Aryan - since 2026-11-21.

**Next week**
- Week 6: Security regression and configuration lock. Review the security headers set in `next.config.ts`, Docker Compose reference environment, and backup protection.
- Staging checklist execution upon provision of hosted staging (D-16).


## Week 4 - 16-20 November 2026

_Recorded on 23 November 2026._

**Completed**
- Executed comprehensive security posture review for Gate 2 and updated STRIDE threat model to incorporate Baseline v2.2 §14.3 threat-focused specifications - drafted - evidence: [`docs/security/THREAT_MODEL.md`](../security/THREAT_MODEL.md)
- Implemented and validated 16 automated negative security and RBAC posture tests covering 401/403 semantics, two-person assessment review rule (AC-06), platform admin isolation, audit immutability, and serializer secret masking - drafted - evidence: [`backend/apps/accounts/tests/test_security_posture.py`](../../backend/apps/accounts/tests/test_security_posture.py)
- Completed Security Headers and Container Hardening Review covering Next.js edge headers and CIS Docker benchmarks - drafted - evidence: [`docs/security/SECURITY_HEADERS_AND_CONTAINER_REVIEW.md`](../security/SECURITY_HEADERS_AND_CONTAINER_REVIEW.md)
- Realigned Access Control Matrix with Baseline v2.2 5-role taxonomy and mapped transition under Decision D-22 - drafted - evidence: [`docs/security/ACCESS_CONTROL_MATRIX.md`](../security/ACCESS_CONTROL_MATRIX.md)
- Triaged and logged Critical defect AUD-01 (anonymous self-registration / privilege escalation) and High defect AUD-15 (admin plaintext passwords) in remediation ledger - drafted - evidence: [`docs/security/REMEDIATION_REGISTER.md`](../security/REMEDIATION_REGISTER.md)
- Aligned Security & Negative Test Specifications with Baseline v2.2 acceptance criteria (AC-06, AC-19, AC-22, AC-23) - drafted - evidence: [`docs/security/SECURITY_TEST_SPECIFICATIONS.md`](../security/SECURITY_TEST_SPECIFICATIONS.md)

**Meetings, reviews and coordination**
- Participated in Gate 2 sprint review on 20 Nov 2026; confirmed security review status and identified D-22 role divergence against Baseline v2.2 §4.2.
- Escalated Critical finding AUD-01 to Abhishek Kumar (Backend lead) and Aryan Ghai (Coordination). Provided failing reproduction test and remediation specification.
- Coordinated with Harish Pal (QA) on integrating negative security test fixtures into CI automation.

**In progress**
- Validation of Abhishek's upcoming remediation patch for AUD-01 (anonymous registration removal) and AUD-15 (admin password hashing).

**Tests and validation**
- `cd backend; .\.venv\Scripts\python.exe -m pytest apps\accounts\tests\test_security_posture.py --ds=config.settings -v` -> 16 passed, 0 failed, 13 warnings in 41.24s.
- `python manage.py check` (backend) -> `System check identified no issues (0 silenced)`.
- Automated secret scan -> verified zero plaintext secrets committed across repository.

**Blocked, dependencies and decisions needed**
- AUD-01 (Critical: Anonymous registration as platform_admin) - waiting on Abhishek Kumar for remediation - since 2026-11-21 - blocks Gate 4.
- D-22 (Five-role RBAC ratification) - waiting on BNCS via Aryan - since 2026-11-21 - tracked in decision register.
- D-21 (Deterministic rules-only matching approach) - waiting on BNCS and mentor - since 2026-11-21 - blocks Week 5 matching integration.

**Next week**
- Week 5: Validate and retest AUD-01 and AUD-15 fixes upon submission by Abhishek.
- Review deterministic matching engine input sanitization and verify no LLM/external dependencies are introduced (D-20).

## Week 3 - 9-13 November 2026

_Recorded late on 23 November 2026._

**Completed**
- Conducted security review of Supplier & Product registry schemas (M2/M3) and confirmed metadata-only evidence model (D-10) - drafted - evidence: [`docs/security/DATA_CLASSIFICATION.md`](../security/DATA_CLASSIFICATION.md)
- Evaluated Docker Compose container configurations and non-root user execution (`USER inchi:1001` in backend, `USER nextjs:1001` in frontend) - drafted - evidence: [`docs/security/SECURITY_HEADERS_AND_CONTAINER_REVIEW.md`](../security/SECURITY_HEADERS_AND_CONTAINER_REVIEW.md)
- Formulated negative test specifications for M2/M3 commercial data isolation (preventing platform_admin from editing suppliers/products) - drafted - evidence: [`docs/security/SECURITY_TEST_SPECIFICATIONS.md`](../security/SECURITY_TEST_SPECIFICATIONS.md)

**Meetings, reviews and coordination**
- Reviewed Vishal's `AuditEvent` model and PostgreSQL immutability trigger migration (`TD-03`).
- Coordinated with Priyanka on Next.js `rewrites()` edge proxying and `BACKEND_ORIGIN` configuration (`TD-09`).

**In progress**
- Assessment workflow (M4) and buyer requirement (M5) security and permission boundary review.

**Tests and validation**
- `git status` -> confirmed no sensitive `.env` files or credentials committed.
- CI security workflow verification -> `.github/workflows/security.yml` passed dependency checks (`pip-audit`, `npm audit`) and `gitleaks`.

**Blocked, dependencies and decisions needed**
- D-09 (RBAC Matrix approval) - waiting on BNCS via Aryan - since 2026-10-26 - active under interim baseline.
- D-10 (File upload exclusion) - resolved as metadata-only in Week 3.

**Next week**
- Perform security and workflow state transition review for China Readiness (M4) and Buyer Requirements (M5).
- Prepare security evaluation pack for Gate 2 review on 20 November 2026.


## Week 2 - 2-6 November 2026

_Recorded on 9 November 2026._

**Completed**
- Authored canonical root `.env.example` defining sanitized environment variables across Django, FastAPI, Next.js, and PostgreSQL - drafted - evidence: [`.env.example`](../../.env.example)
- Created automated negative security test specifications and Pytest reference implementation covering CSRF, RBAC, IDOR, and audit immutability - drafted - evidence: [`docs/security/SECURITY_TEST_SPECIFICATIONS.md`](../security/SECURITY_TEST_SPECIFICATIONS.md)
- Conducted security headers and container hardening review for Next.js CSP and Docker CIS benchmarks - drafted - evidence: [`docs/security/SECURITY_HEADERS_AND_CONTAINER_REVIEW.md`](../security/SECURITY_HEADERS_AND_CONTAINER_REVIEW.md)
- Established DevSecOps CI automation workflow including Gitleaks secret scanning, frontend `npm audit`, backend `pip-audit`, and Bandit SAST - drafted - evidence: [`.github/workflows/security.yml`](../../.github/workflows/security.yml)
- Configured automated multi-ecosystem dependency monitoring - drafted - evidence: [`.github/dependabot.yml`](../../.github/dependabot.yml)

**Meetings, reviews and coordination**
- Coordinated with Abhishek on Django authentication, CSRF token bootstrap (`TD-05`), session key rotation, and 401/403 semantics (`TD-06`).
- Coordinated with Harish on negative security test cases and automated Pytest execution plan.
- Coordinated with Priyanka on Next.js security headers and frontend Dockerfile non-root configuration.

**In progress**
- Verify Abhishek's merged `backend/apps/accounts/` implementation against `AUTH_THREAT_REVIEW.md` requirements - Gate 1 / TD-05 / TD-08.

**Tests and validation**
- `git status` -> verified tracked files and confirmed zero plaintext credentials or real `.env` files.
- `git diff --stat origin/main` -> verified baseline alignment with latest upstream contributions.
- Secret scanning syntax check -> validated regex allowlist in `.gitleaks.toml` against `.env.example`.

**Blocked, dependencies and decisions needed**
- D-09 (RBAC Matrix approval) - waiting on BNCS via Aryan - since 2026-10-26 - tracked in decision register (`UNAPPROVED` baseline active).
- D-11 (Embedding model selection) - waiting on mentor and AI lead (Alok) - since 2026-10-26 - tracked in decision register (strict CPU local baseline active).
- D-16 (Hosted staging decision) - waiting on BNCS confirmation - since 2026-10-26 - tracked in decision register (`STAGING_CHECKLIST` ready).

**Next week**
- Review Supplier & Product registry schemas and evidence metadata security controls (D-10) in merged `backend/` and `database/`.
- Coordinate with Harish Pal on integrating negative security test fixtures into CI test runner.

## Week 1 - 26-30 October 2026

_Recorded on 9 November 2026._

**Completed**
- Established complete Security Handover Pack v0.1: STRIDE Threat Model, Data Classification Matrix (15 entities), RBAC Matrix, Auth Threat Review, Active Remediation Register, Staging Checklist, and Residual Risk Statement - drafted - evidence: [`docs/security/`](../security/)
- Enforced secrets baseline and repository exclusion rules - drafted - evidence: [`.gitignore`](../../.gitignore) and [`.gitleaks.toml`](../../.gitleaks.toml)

**Meetings, reviews and coordination**
- Conducted sprint planning on security workstream boundaries and initial threat surface analysis.
- Reviewed architectural decisions regarding single-origin proxying (`TD-09`) and rendering boundary (`TD-10`).

**In progress**
- Initial threat modeling and access-control matrix formulation - M11-AC9.

**Tests and validation**
- Validated GitHub Actions workflow YAML syntax for `.github/workflows/security.yml` and `.github/dependabot.yml`.
- Local inspection of repository tree to ensure zero unapproved `.env` or credential files are tracked.

**Blocked, dependencies and decisions needed**
- D-09 (RBAC Matrix approval) - waiting on BNCS via Aryan - since 2026-10-26.
- D-19 (Timeline approval) - waiting on BNCS & University Coordinator - since 2026-10-26.

**Next week**
- Deliver canonical `.env.example` template and negative test specifications for Week 2 vertical-slice workflows.
