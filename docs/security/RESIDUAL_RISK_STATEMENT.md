# Formal Residual Risk Statement — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Living Working Baseline — Prepared for Gate 4 / Gate 5 Handover (Synced 1 Dec 2026) |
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
* **Residual Impact**: Potential undetected vulnerabilities in underlying third-party libraries or browser edge configurations (e.g., pending `Content-Security-Policy` under `ISSUE-028`).
* **Compensating Guardrail**: Restricted strictly to authorized BNCS internal users with admin-provisioned accounts (`PR #83` removed anonymous registration; `TD-04` throttles failed logins at `5/minute`).

---

### Risk 2: Synthetic Data & Decision-Support Scope (`D-21` Rules-Only MVP)
* **Risk Nature**: Match outputs are generated under **BNCS Decision D-21 (30 Nov 2026)** using deterministic Baseline v2.2 eligibility rules and unweighted preference indicators (`Met X of Y`) evaluated exclusively over a synthetic pilot dataset.
* **Residual Impact**: Deterministic outputs on synthetic data cannot validate real-world supplier compliance, customs/regulatory clearance, or commercial suitability.
* **Compensating Guardrail**: **Human-in-the-Loop Mandate (M7 / AC-19)**: No match result autonomously approves a supplier or commits BNCS commercially; authorized `Reviewer` personnel must explicitly record `MatchDisposition` outcomes with a mandatory written reason (`test_sec_18`).

---

### Risk 3: Interim 3-Role Model vs Baseline v2.2 5-Role Standard (`D-22` / `NEW-05`)
* **Risk Nature**: Baseline v2.2 §4 defines five roles (`Administrator`, `Data Contributor`, `Analyst`, `Reviewer`, `Viewer`), whereas the current Django implementation uses three roles (`platform_admin`, `commercial_analyst`, `reviewer`) pending **Decision D-22**.
* **Residual Impact**: Separation between data drafting (`Data Contributor`) and completeness/evidence checks (`Analyst`), as well as a dedicated read-only `Viewer` role (`AC-22` / `SEC-01`), cannot be enforced or tested until BNCS closes `D-22`.
* **Compensating Guardrail**: All authorization rules are centralized in `backend/apps/accounts/policy.py` and follow least-privilege separation between commercial editing (`commercial_analyst`), independent review/verification (`reviewer`), and user administration (`platform_admin`).

---

### Risk 4: Pending Configuration & Pre-Freeze Hardening Items
* **Risk Nature**: Several Medium/Low configuration items remain tracked in `ISSUES.md` and `REMEDIATION_REGISTER.md`: missing `Content-Security-Policy` header (`ISSUE-028`), workspace fallback demo object (`ISSUE-022/023`), insecure non-Compose fallback defaults in `backend/config/settings.py` (`ISSUE-041`), public `/api/schema/`/`/api/docs/` routes (`ISSUE-015`), and `backend/README.md` example passwords (`ISSUE-044`).
* **Residual Impact**: Elevated configuration risk if run outside the Docker Compose reference environment without production env overrides.
* **Compensating Guardrail**: Docker Compose (`docker-compose.yml`) enforces fail-fast required secrets, loopback-only bindings, `CORS_ALLOWED_ORIGINS=""`, and `DEBUG=${DJANGO_DEBUG:-False}`, while CI executes `manage.py check --deploy` against production-like flags (`ISSUE-019`). All tracked items are targeted for closure prior to Gate 4 (11 Dec 2026).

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
