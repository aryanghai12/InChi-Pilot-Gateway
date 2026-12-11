# Formal Residual Risk Statement — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Week 7 Gate 4 Readiness Baseline (Updated 8 Dec 2026 — Aligned with `upstream/main` at `4a6bd9c` (PRs #105, #110, #111, #113, #116, #117, #118 merged) and open PR #108) |
| **Authority** | [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §4 (M11-AC9), §15; Build Manual §9, §10 |
| **Sign-Off Authority** | BNCS Programme Sponsor & Senior Technical Mentor (via Aryan Ghai) |

---

## 1. Context & Purpose of Statement

This statement sets out the known residual security, architectural, and operational risks associated with **InChi Pilot Gateway v0.1**. 

InChi Pilot Gateway is an **internship pilot project** developed for supervised internal decision-support demonstration. In accordance with **Build Manual §9** and **AGENTS.md §B rule 12**, neither the DevSecOps Engineer nor the development team has the authority to unilaterally accept material residual security risks or certify the system as production-secure. Final risk acceptance belongs exclusively to BNCS and the Senior Technical Mentor.

---

## 2. Documented Non-Production Limitations & Residual Risks

### Risk 1: Non-Production Software Baseline (No External Penetration Certification)
* **Risk Nature**: The application undergoes internal threat modeling, automated static analysis (`bandit`), secret scanning (`gitleaks`), multi-manifest dependency audits (`pip-audit`, `npm audit`), and negative RBAC regression testing. However, it has **not** undergone third-party penetration testing or regulatory certification (SOC 2 / ISO 27001).
* **Residual Impact**: Potential undetected vulnerabilities in underlying third-party libraries or browser edge configurations. Retested 8 Dec on `main`: the CSP (`ISSUE-028`, PR #113) still allows `script-src 'unsafe-inline'` (Next.js without nonces); `FALLBACK_DEMO_USER` (`ISSUE-022/023`) and the unvalidated `next` redirect (`ISSUE-024`) remain open in the frontend (UI-only; the backend still denies). `manage.py check --deploy` reports `security.W004` (no HSTS) and `security.W008` (no SSL redirect): the local Compose stack serves HTTP, so TLS, HSTS and redirect must come from the HTTPS proxy of any hosted environment (`STAGING_CHECKLIST.md`, `D-16`). **Acceptance of these residuals is requested from the mentor/BNCS; the team does not accept them.**
* **Compensating Guardrail**: Restricted strictly to authorized BNCS internal users with admin-provisioned accounts (`PR #83` removed anonymous registration; XFF-hardened `TD-04` throttles failed logins strictly on `LoginView` in open PR #108 with `NUM_PROXIES=0`, awaiting `@Abhishekkumar071` sign-off and merge).
* **Accepted Pilot Limitation (`TD-04` Multi-Worker `LocMemCache`)**: Because no shared Django `CACHES` backend is configured yet (`backend/Dockerfile` runs `GUNICORN_WORKERS=3`), the throttle operates per Gunicorn worker (effective ceiling `5 × workers` = up to `15` failed attempts/minute across 3 workers), and `test_sec_20`/`20b` verify single-process behaviour only, until `@Abhishekkumar071` configures shared `DatabaseCache` (`createcachetable`).

---

### Risk 2: Synthetic Data & Decision-Support Scope (`D-04`, `D-05`, `D-06`, `D-21`, `D-26`)
* **Risk Nature**: Under **BNCS Decisions D-04, D-05, D-21, and D-26**, MVP matching uses deterministic Baseline v2.2 rules and neutral deterministic preference treatment (`Met X of Y` — semantic similarity is **not approved**) evaluated exclusively over synthetic pilot data, with fail-closed `Failed` run handling (`D-26`).
* **Residual Impact**: Deterministic rules over synthetic data cannot validate real-world supplier compliance, customs/regulatory clearance, or commercial suitability. `F1` (expired/unverified evidence) and `F2` (atomic run + audit persistence) are fixed on `main` (PRs #116/#118) and were retested on 8 Dec (`ai_matching` 164 passed; `test_audit_failure_is_not_silent` passes on SQLite). The PostgreSQL rollback proof for `F2` is still outstanding (Vishal).
* **Compensating Guardrail**: **Human-in-the-Loop Mandate (`D-06` / `AC-19` / `M7-AC4`)**: No match result autonomously approves a supplier or commits BNCS commercially; authorized `Reviewer` personnel (and `Administrator` under decided `D-06` / `v2.2 §4.2` once `D-22` is applied) must explicitly record `MatchDisposition` outcomes with a mandatory written reason (`test_sec_18`), and any proposed draft Mandarin translation stays separated and human-confirmed (`v2.2 §14.2`).

---

### Risk 3: Interim 3-Role Model vs Baseline v2.2 5-Role Standard (`D-22` / `NEW-05`) & Product Authority (`D-25`)
* **Risk Nature**: Baseline v2.2 §4 defines five roles (`Administrator`, `Data Contributor`, `Analyst`, `Reviewer`, `Viewer`), whereas the current Django implementation uses three roles (`platform_admin`, `commercial_analyst`, `reviewer`) pending **Decision D-22**, alongside open **D-25** (Product Authority structure). `NEW-27` (`evidence.verify` role reconciliation) and `AUDIT_FULL_VISIBILITY_ROLES` (`PR #110`) remain flagged `UNAPPROVED (D-09)` pending BNCS confirmation.
* **Residual Impact**: Separation between data drafting (`Data Contributor`) and completeness/evidence checks (`Analyst`), as well as a dedicated read-only `Viewer` role (`AC-22` / `SEC-01`), cannot be enforced or tested until BNCS closes `D-22`.
* **Compensating Guardrail**: All authorization rules are centralized in `backend/apps/accounts/policy.py` and follow least-privilege separation between commercial editing (`commercial_analyst`), independent review/disposition (`reviewer`), and user administration + full audit read visibility (`platform_admin`), verified by automated negative tests (`test_sec_25`, `test_sec_31`).

---

### Risk 4: Pending PR Integrations, Internal Engine Auth (`F3`) & Staging Governance (`D-16`)
* **Risk Nature**: PRs #113, #116 and #118 are merged on `main`, and their security fixes (`ISSUE-011/015/017/041/044`, `NEW-25/27`, `F1`, `F2`, `F5`, `ISSUE-028`) were retested on 8 Dec 2026 (`REMEDIATION_REGISTER.md`). Still pending before Gate 4: PR #108 (`TD-04` login throttle, `ISSUE-019` CI checks, `ISSUE-044` gitleaks rule) awaiting review and merge, and Vishal's database/backup proofs (`ISSUE-032`, PostgreSQL `TD-03` trigger verification — inactive under local SQLite). Additionally, internal Compose bridge auth between Django and FastAPI (`F3` / `ISSUE-048`) has no shared header yet, and BNCS has not provisioned a hosted staging environment (`D-16`).
* **Residual Impact**: Running outside the Docker Compose reference network (without `expose: ["8001"]` isolation), running on SQLite instead of PostgreSQL 17 (`TD-03`), or deploying before PR `#108` is merged elevates configuration and integrity risk.
* **Compensating Guardrail**: Docker Compose (`docker-compose.yml`) enforces fail-fast required secrets, loopback-only bindings, `expose`-only `backend`/`matching`, no CORS middleware (`django-cors-headers` removed, PR #118), offline matching flags (`HF_HUB_DISABLE_TELEMETRY=1`, `TRANSFORMERS_OFFLINE=1`), and `DEBUG=${DJANGO_DEBUG:-False}`; CI executes `manage.py check --deploy` (`ISSUE-019`); root `.gitignore` blocks backup dumps (`test_sec_21`); and [`STAGING_CHECKLIST.md`](STAGING_CHECKLIST.md) gates any future `D-16` staging host.

---

## 3. Formal Statement of Residual Risk Acceptance

```
To be executed at Gate 4 (Week 7, 11 Dec 2026) & Gate 5 (Week 8 Handover, 18 Dec 2026):

[ ] The undersigned BNCS Programme Sponsor and Senior Technical Mentor acknowledge the 
    residual risks and limitations documented above.
[ ] It is agreed that InChi Pilot Gateway v0.1 is accepted strictly as an internal, 
    supervised pilot and will not be operated as a production commercial marketplace 
    without independent security certification and production hardening.

Signed: _____________________________________   Date: ________________________
        BNCS Programme Sponsor

Signed: _____________________________________   Date: ________________________
        Senior Technical Mentor
```
