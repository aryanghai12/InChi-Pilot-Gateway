# InChi Pilot Gateway — Security & DevSecOps Pack

| Attribute | Specification |
|---|---|
| **Workstream Owner** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | **Week 8 Security Handover Pack** for Gate 5 (18 Dec 2026). Re-verified 16 Dec 2026 on `main` `379b814` (adds PRs #130, #133 to the 14 Dec sync on `339a6b4`). Follow-up retests of 25 Dec 2026 on `14980b1` (TD-13, NEW-39, NEW-05, R10) in `REMEDIATION_REGISTER.md` §7. |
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
| **[THREAT_MODEL.md](THREAT_MODEL.md)** | STRIDE Threat Model synced with `upstream/main` (`339a6b4`), PRs #108/#113/#116/#118/#123/#126/#132, `TD-04`, and `D-21`/`D-26`. | Week 8 Handover (16 Dec) |
| **[DATA_CLASSIFICATION.md](DATA_CLASSIFICATION.md)** | Sensitivity classification for all 15 core entities (MVP_FEATURES §6), synthetic data rules, and zero-secrets mandate. Rows updated for D-11, D-21, D-26, NEW-27 and v1.3. | Week 8 Handover (16 Dec) |
| **[ACCESS_CONTROL_MATRIX.md](ACCESS_CONTROL_MATRIX.md)** | Approved three-role RBAC matrix as built (`D-22`, 23 Dec 2026), with the v2.2 five-role standard kept for reference, plus `AUDIT_FULL_VISIBILITY_ROLES` & `NEW-25`/`27` verification. | Week 8 Handover (16 Dec; evidence `verify` row corrected for `NEW-27`) |
| **[AUTH_THREAT_REVIEW.md](AUTH_THREAT_REVIEW.md)** | Threat review covering Django Session Auth, CSRF bootstrap, single-origin Next.js proxying (TD-09), 401/403 semantics, and TD-04 throttling UX. | Updated 3 Dec |
| **[SECURITY_HEADERS_AND_CONTAINER_REVIEW.md](SECURITY_HEADERS_AND_CONTAINER_REVIEW.md)** | Audit of Next.js security headers (`ISSUE-028` CSP + COOP review, PR #126 demo fallback & redirect fixes) and CIS Docker benchmarks for all 4 containers. | Week 7 Updated (14 Dec) |
| **[REMEDIATION_REGISTER.md](REMEDIATION_REGISTER.md)** | Central vulnerability ledger tracking Week 7 formal retests across PRs #108/#113/#116/#118/#123/#126/#132, `O-3` (`ISSUE-048`), `NEW-25`/`27`, and `TD-12`. | Week 8 Handover (16 Dec §4 scans; 21 Dec §5 retests; 24 Dec §6 closure checks) |
| **[STAGING_CHECKLIST.md](STAGING_CHECKLIST.md)** | Pre-deployment verification checklist for optional hosted staging environments (pending D-16). | Week 8 Handover (16 Dec); execution pending D-16 |
| **[RESIDUAL_RISK_STATEMENT.md](RESIDUAL_RISK_STATEMENT.md)** | Explicit non-production risk boundary statement prepared for Gate 4 / Gate 5 BNCS & Mentor acceptance. | Gate 5 Version (16 Dec; R1–R11; BNCS decision of 23 Dec recorded in §3.1, 24 Dec) |
| **[SECURITY_TEST_SPECIFICATIONS.md](SECURITY_TEST_SPECIFICATIONS.md)** | Automated negative security test specs and pytest execution evidence (`test_security_posture.py` — 62 tests). | Week 8 Re-run (16 Dec) |
| **[MATCHING_THREAT_REVIEW.md](MATCHING_THREAT_REVIEW.md)** | Threat review of deterministic rules-only MVP matching (`D-21`), fail-closed error handling (`D-26`), disposition RBAC (`D-06`), draft Mandarin boundary, and zero-LLM check (`D-20`). | Formal Baseline (Updated 3 Dec) |
| **[AI_SECURITY_PROPOSAL.md](AI_SECURITY_PROPOSAL.md)** | Reconciled AI & Matching Security Proposal (`D-04`/`D-05`/`D-06`/`D-21`/`D-26`/`D-28`, `upstream/main 339a6b4`, DB acceptance evidence §4.1, findings `F1`–`F5`, `O-3` recommendation, Week 7–8 roadmap). | Week 7 Synced (14 Dec) |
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
