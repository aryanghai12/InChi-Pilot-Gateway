# InChi Pilot Gateway — Security & DevSecOps Pack

| Attribute | Specification |
|---|---|
| **Workstream Owner** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | **Close-Out Security Handover Pack** (Updated 2 Jan 2027 on `main` `d560d90`, after PRs #195–#225, including PR #219 & PR #222, and BNCS decisions of 23, 30, and 31 Dec 2026). See `REMEDIATION_REGISTER.md` §7–§8 for 25 Dec and 2 Jan (`d560d90`) retests, R8 conditional acceptance (4 advisories left after PR #222), and final scan scope. |
| **Authority & Governance** | [`../../AGENTS.md`](../../AGENTS.md) §C2, [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §8, M11, [`../ARCHITECTURE.md`](../ARCHITECTURE.md) §1, §8 |
| **Reviewers** | Aryan Ghai (Coordination), Abhishek Kumar (Backend), Vishal Chauhan (Data) |

---

## 1. Overview & Workstream Mandate

The Security & DevSecOps workstream provides independent verification, proactive threat modeling, automated CI security gates, and risk posture tracking for the **InChi Pilot Gateway**. 

The pilot operates under a strict principle:
> **"Security and privacy are designed in from Day 1. Technical owners implement fixes; Security identifies, validates, and tracks risk."** (AGENTS.md §B rule 7, §C2)

InChi Pilot Gateway is a **supervised, non-production internal pilot** (v0.1). It is not certified for production or public operation. It relies exclusively on synthetic data.

---

## 2. Security Pack Inventory

This directory comprises the mandatory **Security Handover Pack** defined in [`docs/MVP_FEATURES.md`](../MVP_FEATURES.md) §4 (M11-AC9) and Build Manual §10:

| Document | Purpose & Scope | Status |
|---|---|---|
| **[THREAT_MODEL.md](THREAT_MODEL.md)** | STRIDE Threat Model synced with `main` (`d560d90`), `TD-04`/`DatabaseCache`, `X-Engine-Token` (`TD-13`), `NEW-44`/`46`/`49`/`50`/`52`/`54`, and `D-21`/`D-26`. | Close-Out Sync (2 Jan 2027) |
| **[DATA_CLASSIFICATION.md](DATA_CLASSIFICATION.md)** | Sensitivity classification for all 15 core entities (MVP_FEATURES §6), synthetic data rules, and zero-secrets mandate. Rows updated for D-11, D-21, D-26, NEW-27 and v1.3. | Week 8 Handover (16 Dec) |
| **[ACCESS_CONTROL_MATRIX.md](ACCESS_CONTROL_MATRIX.md)** | Approved three-role RBAC matrix as built (`D-22`, 23 Dec 2026), with the v2.2 five-role reference, `AUDIT_FULL_VISIBILITY_ROLES` (`PR #204`), and close-out endpoint guards (`PR #202–#214`). | Close-Out Sync (2 Jan 2027) |
| **[AUTH_THREAT_REVIEW.md](AUTH_THREAT_REVIEW.md)** | Threat review covering Django Session Auth, CSRF bootstrap, single-origin Next.js proxying (TD-09), 401/403 semantics, and TD-04 throttling UX. | Updated 3 Dec |
| **[SECURITY_HEADERS_AND_CONTAINER_REVIEW.md](SECURITY_HEADERS_AND_CONTAINER_REVIEW.md)** | Audit of Next.js security headers (`ISSUE-028` CSP + COOP review, PR #126 demo fallback & redirect fixes) and CIS Docker benchmarks for all 4 containers. | Week 7 Updated (14 Dec); CSP console check 21 Dec |
| **[REMEDIATION_REGISTER.md](REMEDIATION_REGISTER.md)** | Central vulnerability ledger tracking Week 7–8 retests (§4–§7), **R8 conditional acceptance & PR #222 fix (`SEC-09`)**, and **2 Jan 2027 final scans on `d560d90` (§8)**. | Close-Out Sync (2 Jan 2027) |
| **[STAGING_CHECKLIST.md](STAGING_CHECKLIST.md)** | Pre-deployment verification checklist for optional hosted staging environments (no hosted staging, D-16). | Week 8 Handover (16 Dec); no hosted staging (D-16) |
| **[RESIDUAL_RISK_STATEMENT.md](RESIDUAL_RISK_STATEMENT.md)** | Explicit non-production risk boundary statement & sign-off block naming Mohan Das (Programme Sponsor) and Albert (Senior Technical Mentor), R8 conditional acceptance (4 advisories after PR #222), and Security attestation. | Close-Out Sync (2 Jan 2027) |
| **[SECURITY_TEST_SPECIFICATIONS.md](SECURITY_TEST_SPECIFICATIONS.md)** | Automated negative security test specs and pytest execution evidence (`test_security_posture.py` — 67 tests). | Close-Out Re-run (2 Jan 2027) |
| **[MATCHING_THREAT_REVIEW.md](MATCHING_THREAT_REVIEW.md)** | Threat review of deterministic rules-only MVP matching (`D-21`), fail-closed error handling (`D-26`), disposition RBAC (`D-06`), draft Mandarin boundary, and zero-LLM check (`D-20`). | Formal Baseline (Updated 3 Dec) |
| **[AI_SECURITY_PROPOSAL.md](AI_SECURITY_PROPOSAL.md)** | Reconciled AI & Matching Security Proposal (`main` `d560d90`: contract `0.8.0` / `v2.2-rules-r8`, `X-Engine-Token` `TD-13`, `NEW-29` closed, `NEW-54` dictionary off by default). | Close-Out Sync (2 Jan 2027) |
| **[LOGIN_THROTTLING_DECISION_TD04.md](LOGIN_THROTTLING_DECISION_TD04.md)** | Technical decision & UX specification for TD-04 (`NEW-06`): XFF-safe `FailedLoginRateThrottle` (`5/minute`, `NUM_PROXIES=0`, hashed email key), HTTP 429 UI behaviour, and shared office NAT guidance. | PR #108 Merged (9 Dec) |
| **[WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md](WEEK6_CONFIG_LOCK_AND_BACKUP_REVIEW.md)** | Week 6 review of `next.config.ts` headers (`ISSUE-028`), Compose reference env, `.env.example` lock, database backup protection, and hosted staging (`D-16`). | Week 6 Formal + W7 Retest Note |

---

## 3. DevSecOps CI Automation

Security gates are continuously enforced via GitHub Actions in [`.github/workflows/security.yml`](../../.github/workflows/security.yml):
1. **Secret Leak Detection**: Continuous scanning across repository history via `gitleaks` configured with [`.gitleaks.toml`](../../.gitleaks.toml).
2. **Node.js Dependency Auditing**: `npm audit --omit=dev --audit-level=high` on `frontend/` and `npm audit --audit-level=high` on `e2e/` (`ISSUE-019`).
3. **Python Dependency Auditing**: `pip-audit` scanning all 6 Python requirements manifests (`backend/`, `database/`, `backend/ai_matching/`) (`ISSUE-019`, `TD-12`).
4. **Static Application Security Testing (SAST)**: Automated Python SAST (`bandit`).
5. **Deploy Security Check**: `python manage.py check --deploy` executed against production-like environment flags (`ISSUE-019`).

*(Note per **TD-12**: `.github/dependabot.yml` was removed on 23 Nov 2026 by coordinator decision `64f34e2`; dependency vulnerability monitoring is enforced by the CI `pip-audit` and `npm audit` gates above.)*

---

## 4. Workstream Boundaries & Rules of Engagement

Per **AGENTS.md §C2**:
* **No Direct Code Modifications**: Security does not rewrite application business logic or frontend code to fix findings. Security authors negative test cases, reproduction steps, and remediation guidance. Component owners (Abhishek, Priyanka, Vishal, Alok) implement the fixes.
* **No Unilateral Risk Acceptance**: Material residual security risk is accepted only by BNCS or the Senior Technical Mentor through Aryan.
* **Non-Intrusive Testing**: Security scans and negative tests execute only against local non-production containerized environments.
