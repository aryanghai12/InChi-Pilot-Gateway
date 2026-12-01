# Role-Based Access Control (RBAC) & Object-Level Permission Matrix

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Governing Authority** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §4, §4.2; [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §5 |
| **Status** | Governing Baseline: **Baseline v2.2 Five-Role Standard** / Interim Code: **3 Roles (Blocked on Decision D-22 / `NEW-05`)** |
| **Enforcement Point** | `backend/apps/accounts/policy.py` (Abhishek Kumar) |
| **Reviewers** | Abhishek Kumar (Backend), Aryan Ghai (Coordination), Harish Pal (QA) |

---

## 1. Principles of Access Control

The InChi Pilot Gateway enforces access control strictly according to these foundational engineering rules:
1. **The Backend is the Single Authority**: Client-side UI route guarding (`frontend/src/middleware.ts`) only provides usability guidance (`TD-10`, open audit item `NEW-07`). The Django REST Framework backend enforces 100% of authentication, role verification, and object-level scoping (AGENTS.md §B rule 10).
2. **Deny-by-Default Architecture**: Any action or resource not explicitly permitted to an authenticated role is denied with an HTTP 403 `permission_denied` response (and logged automatically to `AuditEvent` per PR #87 / `config/exceptions.py`).
3. **No Anonymous Access / No Self-Registration (`D-12`)**: In accordance with Baseline v2.2 §14.1 and D-12, all application functionality requires an authenticated internal session. **Public registration routes were removed in PR #83** (`f20ca31`, merged 29 Nov 2026) and unverified login attempts are rejected across both DRF and Django Admin (`084eff8`).
4. **Least Privilege**: Users are granted access only to data and operations strictly required for their role.
5. **Separation of Assessment Submission and Review (`AC-06`)**: A user who submitted an assessment cannot review or approve that same assessment (`submitted_by != reviewed_by`).

---

## 2. Governing Baseline v2.2 Roles (§4)

Baseline v2.2 defines exactly **five internal roles** for the InChi Pilot:

| Role | Permitted Actions (v2.2 §4) | Operational Boundary (v2.2 §4) |
|---|---|---|
| **Administrator** | Manage internal users, reference values, and configuration versions. | Cannot change historical match results or approve own configuration changes without Product Authority approval. Cannot edit commercial data. |
| **Data Contributor** | Create and edit draft supplier, product, assessment, and buyer requirement records. | Cannot mark evidence as source checked, verify evidence, or record final dispositions. |
| **Analyst** | Review completeness, record evidence conditions (including official source checks), request information, and run matching. | Cannot alter locked master data during a match run or record final disposition unless also assigned Reviewer. |
| **Reviewer** | Review assessments and match explanations; record readiness outcomes and final dispositions. | Cannot silently alter source responses or evidence history. Cannot review assessments they submitted. |
| **Viewer** | Read approved internal records and reports. | Strict read-only. Zero create, edit, verify, run, or decide permissions (AC-22, SEC-01). |

---

## 3. Governing Permissions Matrix (Baseline v2.2 §4.2)

This matrix governs product behavior for the MVP build. Any deviation requires an approved Change Request (`CRQ-###` per v2.2 §15.3).

| Action | Administrator | Data Contributor | Analyst | Reviewer | Viewer | Governed Test ID |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Create or edit draft supplier/product** | **Yes** | **Yes** | Read | Read | No | AC-01, AC-02, SEC-01 |
| **Submit assessment** | **Yes** | **Yes** | **Yes** | Read | No | AC-04, SEC-01 |
| **Set evidence condition** | **Yes** | No | **Yes** | Review | No | AC-05, AC-07, SEC-02 |
| **Mark official source checked** | **Yes** | No | **Yes** | Review | No | AC-06, SEC-02 |
| **Create buyer requirement** | **Yes** | **Yes** | **Yes** | Read | No | AC-11, SEC-01 |
| **Run matching** | **Yes** | No | **Yes** | **Yes** | No | AC-12, SEC-01 |
| **Record final disposition** | **Yes** | No | No | **Yes** | No | AC-19, SEC-01 |
| **Manage users / configuration** | **Yes** | No | No | No | No | SEC-01, AUD-01 |
| **Audit log access** | View (All) | No | View (Scoped) | View (All) | No | AC-23, SEC-06 |

---

## 4. Current As-Built Implementation & Transition (`D-22` / `NEW-05`)

### 4.1 Interim 3-Role Mapping in Code (`policy.py`)

As verified in the 30 Nov 2026 re-audit (`ISSUES.md` `NEW-05`), `backend/apps/accounts/models.py` and `policy.py` currently implement three roles:
* `Role.PLATFORM_ADMIN`
* `Role.COMMERCIAL_ANALYST`
* `Role.REVIEWER`

**Notable Merged Updates (PRs #83–#87, #109, `1d0bbe8`):**
- **User Provisioning & Soft Delete (`PR #83`, `#85`, `084eff8`)**: `POST /api/v1/auth/users/` is restricted to `Role.PLATFORM_ADMIN`; `DELETE /auth/users/{id}/` is disallowed (`405 Method Not Allowed`). Note: `user.activate` policy entry remains tracked under `ISSUE-010`.
- **Evidence Verification Gate (`PR #86`, `d427a9f`)**: Only `Role.REVIEWER` may invoke `/api/v1/evidence/{id}/verify/`; Analysts cannot bypass via plain `PATCH`.
- **Readiness Start-Review (`1d0bbe8`)**: `assessment.review` gates `/start-review/`, `/request-information/`, and `/complete-review/` to `Role.REVIEWER` (annotated `UNAPPROVED` in `policy.py` as Baseline v2.2 §8.1 assigns `start-review` to Analyst, pending `D-09`/`D-22`).
- **Disposition Policy**: `disposition.create` is gated strictly to `Role.REVIEWER` (`test_sec_18`).

Under **Decision D-22** (overdue BNCS escalation), the team will either transition to the v2.2 five-role model (`Data Contributor`, `Analyst`, `Viewer`, `Reviewer`, `Administrator`) or record an approved CRQ retaining three roles:

| Baseline v2.2 Target Role | Current Interim Role in Code | Temporary Permission Compromise |
|---|---|---|
| **Administrator** | `platform_admin` | Matches baseline for user management; blocked from commercial creates (`test_sec_06`, `13`, `18`). |
| **Data Contributor** & **Analyst** | `commercial_analyst` (Combined) | Currently combines contributor drafting with commercial analysis (`NEW-05`). |
| **Reviewer** | `reviewer` | Matches baseline; records readiness outcomes, evidence verification, and match dispositions. |
| **Viewer** | *Unimplemented in code* | Unauthenticated calls return 401; read-only Viewer role cannot be tested (`AC-22`, `SEC-01`) until `D-22` resolves. |

---

## 5. Separation of Duties & Conflict-of-Interest Guardrails

1. **Separation of Assessment Submission and Review (`AC-06` / `SEC-TEST-06`)**:
   - A Reviewer who submitted a China-readiness assessment is blocked from approving or setting the outcome on that assessment (`submitted_by != reviewed_by`, verified by `test_sec_11`).
2. **Exclusion of Administrator from Commercial Editing**:
   - Platform Administrators possess zero create/edit/disposition permissions on suppliers, products, buyer requirements, or match dispositions (`test_sec_06`, `test_sec_13`, `test_sec_18`) and cannot alter their own role or deactivate themselves (`test_sec_07`, `PR109ReviewFollowUpTests`).
3. **Disposition & Evidence Verification Exclusivity (`AC-19` / `PR #86`)**:
   - Analysts cannot mark evidence verified (`test_issue_86_*`) or create dispositions (`test_sec_18`). Both require mandatory justification reasons.
4. **Append-Only Audit Immutability (`AC-23` / `SEC-06` / `TD-03`)**:
   - PostgreSQL trigger rejects SQL `UPDATE` and `DELETE` on `AuditEvent` (`test_sec_09`, `test_m10_ac2`).
5. **No Self-Registration or Role Elevation (`AUD-01` Closed)**:
   - Public registration routes removed in PR #83 (`test_sec_16`, `test_issue_83_*`).

---

## 6. Backend Enforcement Architecture

Every DRF view class enforces permissions via:
```python
# Standard view configuration pattern (ARCHITECTURE.md §5)
permission_classes = [IsAuthenticated, RolePermission]
policy_resource = "<resource_name>"
```
Where `RolePermission` checks the requesting user's `role` against `backend/apps/accounts/policy.py`, and requests with unsupported HTTP methods fall through cleanly to DRF `405 Method Not Allowed` (`fc7cdd0`, PR #85).
