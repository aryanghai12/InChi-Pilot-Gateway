# Role-Based Access Control (RBAC) & Object-Level Permission Matrix

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Governing Authority** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §4, §4.2 (Target 5-Role Standard); [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §5 & [`../../backend/apps/accounts/policy.py`](../../backend/apps/accounts/policy.py) (Active 3-Role Interim Implementation) |
| **Status** | Dual-Model Reference (Week 8 handover, re-verified 16 Dec 2026 against `policy.py` on `main` `379b814`): **Target Baseline v2.2 (5 Roles)** vs **Currently Implemented Code (3 Roles, Pending Decision D-22 / `NEW-05`)** |
| **Enforcement Point** | `backend/apps/accounts/policy.py` (Abhishek Kumar) |
| **Reviewers** | Adrika T Kumar (Product UX), Abhishek Kumar (Backend), Aryan Ghai (Coordination), Harish Pal (QA) |

---

## 1. Principles of Access Control

The InChi Pilot Gateway enforces access control strictly according to these foundational engineering rules:
1. **The Backend is the Single Authority**: Client-side UI route guarding (`frontend/src/middleware.ts`) only provides usability guidance (`TD-10`, open audit item `NEW-07`). The Django REST Framework backend enforces 100% of authentication, role verification, and object-level scoping (`AGENTS.md` §B rule 10).
2. **Deny-by-Default Architecture**: Any action or resource not explicitly permitted to an authenticated role is denied with an HTTP 403 `permission_denied` response (and logged automatically to `AuditEvent` per PR #87 / `config/exceptions.py`).
3. **No Anonymous Access / No Self-Registration (`D-12`)**: In accordance with Baseline v2.2 §14.1 and D-12, all application functionality requires an authenticated internal session. **Public registration routes were removed in PR #83** (`f20ca31`, merged 29 Nov 2026) and unverified login attempts are rejected across both DRF and Django Admin (`084eff8`).
4. **Least Privilege**: Users are granted access only to data and operations strictly required for their role.
5. **Separation of Assessment Submission and Review (`AC-06`)**: A user who submitted an assessment cannot review or approve that same assessment (`submitted_by != reviewed_by`).

> **Important Distinction (`D-22` Open Reconciliation):**
> * **Sections 2–3** describe the **Target Baseline v2.2 Five-Role Model**, where `Administrator` is defined as a full supervisory/configuration role that also holds `Yes` fallback permissions across workflow actions in v2.2 §4.2 (bounded only from mutating historical results or self-approving configuration changes).
> * **Section 4** documents the **Currently Implemented Three-Role Model** (`backend/apps/accounts/policy.py` + `MVP_FEATURES.md §5`), which enforces strict **commercial write isolation** on `platform_admin` for least privilege.
> * Reconciling whether Target `Administrator` keeps `policy.py` commercial isolation or adopts v2.2 §4.2 operational `Yes` permissions is part of **Decision D-22** awaiting BNCS Product Authority (VBD + CPO) confirmation.

---

## 2. Target Model: Baseline v2.2 Five Roles (§4 — Pending `D-22`)

Baseline v2.2 §4 defines **five target internal roles** for the InChi Pilot:

| Target Role (v2.2 §4) | Permitted Actions (Verbatim v2.2 §4) | Boundary (Verbatim v2.2 §4) |
|---|---|---|
| **Administrator** | Manage internal users, reference values, and configuration versions (plus §4.2 operational actions unless restricted by D-22/CRQ). | Cannot change historical match results or approve its own configuration change without Product Authority approval. |
| **Data Contributor** | Create and edit draft supplier, product, assessment, and buyer requirement records. | Cannot mark evidence as source checked or record final dispositions. |
| **Analyst** | Review completeness, record evidence conditions, request information, and run matching. | Cannot alter locked master data during a match run or record final disposition unless also assigned Reviewer. |
| **Reviewer** | Review assessments and match explanations; record readiness outcomes and dispositions. | Cannot silently alter source responses or evidence history. *(Cannot review self-submitted assessments per AC-06 / `policy.py`.)* |
| **Viewer** | Read approved internal records and reports. | No create, edit, verify, run, or decide permissions (`AC-22`, `SEC-01`). |

---

## 3. Target Permissions Matrix (Baseline v2.2 §4.2 — Pending `D-22`)

This matrix reflects **Baseline v2.2 §4.2 verbatim**. Deviations (such as keeping `Administrator` read-only on commercial records per `MVP_FEATURES §5` open point 2) require a recorded `D-22` decision or `CRQ-###` (v2.2 §15.3).

| Action | Administrator | Data Contributor | Analyst | Reviewer | Viewer | Governed Test ID |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Create or edit draft supplier/product** | **Yes*** | **Yes** | Read | Read | No | AC-01, AC-02, SEC-01 |
| **Submit assessment** | **Yes*** | **Yes** | **Yes** | Read | No | AC-04, SEC-01 |
| **Set evidence condition** | **Yes*** | No | **Yes** | Review | No | AC-05, AC-07, SEC-02 |
| **Mark official source checked** | **Yes*** | No | **Yes** | Review | No | AC-06, SEC-02 |
| **Create buyer requirement** | **Yes*** | **Yes** | **Yes** | Read | No | AC-11, SEC-01 |
| **Run matching** | **Yes*** | No | **Yes** | **Yes** | No | AC-12, SEC-01 |
| **Record final disposition** | **Yes*** | No | No | **Yes** | No | AC-19, SEC-01 |
| **Manage users / configuration** | **Yes** | No | No | No | No | SEC-01, AUD-01 |
| **Audit log access** | View (All) | No | View (Scoped) | View (All) | No | AC-23, SEC-06 |

*\*Note on `Administrator` (`Yes*`): Baseline v2.2 §4.2 grants `Admin` operational `Yes` permissions across pilot workflows (alongside user/config management), whereas the currently active 3-role implementation in `backend/apps/accounts/policy.py` restricts `platform_admin` to **Read-only (`list`/`retrieve`)** on commercial, matching, and disposition records per `MVP_FEATURES §5` least-privilege guidance (`D-09`/`D-22`). See Section 4 for what the running system enforces today.*

---

## 4. Currently Implemented Model: Interim 3 Roles (`backend/apps/accounts/policy.py`)

As verified in the repository (`backend/apps/accounts/models.py`, `policy.py`, marked `UNAPPROVED = True` pending `D-09`/`D-22`), the running application enforces **three roles**:
* `Role.PLATFORM_ADMIN` (`platform_admin`)
* `Role.COMMERCIAL_ANALYST` (`commercial_analyst`)
* `Role.REVIEWER` (`reviewer`)

### 4.1 Authoritative As-Built Permissions Table (Enforced Today in `policy.py`)

| Resource (`policy_resource`) | Actions Implemented | `platform_admin` | `commercial_analyst` | `reviewer` | Verified Security Tests |
|---|---|---|---|---|---|
| **Users** (`user`) | `list`, `create`, `retrieve`, `update`, `deactivate`, `activate` *(reactivation, `ISSUE-010`)* | **Yes** *(blocks self-deactivate / self-role-change)* | **No (403)** | **No (403)** | `test_sec_05`, `07`, `16`, `25`, `PR109ReviewFollowUpTests` |
| **Suppliers** (`supplier`) | `list`, `retrieve` / `create`, `update`, `complete`, `archive` | **Read only** *(403 on write/archive)* | **Full** (`create`, `update`, `complete`, `archive`) | **Read only** *(403 on write)* | `test_sec_06`, `test_sec_25` |
| **Products** (`product`) | `list`, `retrieve` / `create`, `update` | **Read only** *(403 on write)* | **Full** (`create`, `update`) | **Read only** *(403 on write)* | `test_sec_25` |
| **Evidence Metadata** (`evidence`) | `list`, `retrieve` / `create`, `update` / `verify` | **Read + `verify`** *(403 on create/update; `NEW-27`)* | `create`, `update`, `verify` | **Read only** *(403 on `verify` since `NEW-27`)* | `test_issue_86_*`, `test_sec_25` |
| **Readiness Assessment** (`assessment`) | `list`, `retrieve` / `create`, `update`, `submit` / `review` (`start-review`, `complete-review`), `request_info` | **Read only** *(403 on write/review)* | `create`, `update`, `submit` *(403 on `review` & `request_info`)* | **Read + `review` & `request_info`** *(blocks self-review)* | `test_sec_11`, `12`, `23`, `24`, `25`, `26` |
| **Buyer Requirements** (`requirement`) | `list`, `retrieve` / `create`, `update`, `mark_ready`, `close` | **Read only** *(403 on write)* | **Full** (`create`, `update`, `mark_ready`, `close`) | **Read only** *(403 on write)* | `test_sec_13`, `test_sec_25` |
| **Match Runs** (`match_run`) | `list`, `retrieve` / `create` *(M6 API pending integration)* | **Read only** | **Read + `create`** | **Read + `create`** | `policy.py` defined |
| **Match Dispositions** (`disposition`) | `list`, `retrieve` / `create` *(M7 API pending integration)* | **Read only** *(403 on `create`)* | **Read only** *(403 on `create`)* | **Read + `create`** | `test_sec_18` |
| **Opportunities** (`opportunity`) | `list`, `retrieve` / `create`, `update`, `transition`, `close` *(M8 pending `D-24`)* | **Read only** | `create`, `update`, `transition` | `transition`, `close` | `policy.py` defined |
| **Dashboard** (`dashboard`) | `view` | **Yes** | **Yes** | **Yes** | `policy.py` defined |
| **Audit Events** (`audit_event`) | `list`, `retrieve` | **Yes (All)** | **Read only (Business records)** *(404 on `login`/`user`/`access_control`)* | **Read only (Business records)** *(404 on `login`/`user`/`access_control`)* | `test_audit_api` (PR #110), `test_sec_31`, `test_sec_37` |

### 4.2 Interim-to-Target Transition Mapping (`D-22` / `NEW-05`)

| Baseline v2.2 Target Role | Current Interim Role in Code | Transition Gap & Reconciliation Note |
|---|---|---|
| **Administrator** | `platform_admin` | **Policy difference to decide under D-22:** `policy.py` restricts `platform_admin` to user administration and read-only commercial views (`MVP_FEATURES §5` least privilege), whereas v2.2 §4.2 grants operational `Yes` permissions. |
| **Data Contributor** & **Analyst** | `commercial_analyst` (Combined) | Currently combines contributor drafting with commercial analysis (`NEW-05`). Additionally, `1d0bbe8` gates `assessments/{id}/start-review/` to `Role.REVIEWER` (`UNAPPROVED` note in `policy.py`, whereas v2.2 §8.1 names `Analyst`). |
| **Reviewer** | `reviewer` | Matches baseline for readiness outcomes and match dispositions (`test_sec_18`, `test_sec_26`). Since `NEW-27` the Reviewer no longer records registry evidence conditions (`verify` is Analyst + Administrator, v2.2 §4.2 / §7.1). |
| **Viewer** | *Not yet implemented* | Unauthenticated callers return 401; read-only `Viewer` permissions (`AC-22`, `SEC-01`) cannot be tested until `D-22` adds the role. |

---

## 5. Separation of Duties & Conflict-of-Interest Guardrails

1. **Separation of Assessment Submission and Review (`AC-06` / `SEC-TEST-06` — Target v2.2 + Active Interim)**:
   - A Reviewer who submitted a China-readiness assessment is blocked from starting review or approving/completing that same assessment (`submitted_by != reviewed_by`, verified by `test_sec_11`, `test_sec_23`, `test_sec_26`).
2. **Commercial Write Isolation of `platform_admin` (Active Interim 3-Role Policy in `policy.py` / `MVP_FEATURES §5` — Subject to `D-22` Reconciliation)**:
   - In the currently implemented 3-role backend, `Role.PLATFORM_ADMIN` has **read-only (`list`/`retrieve`)** access to commercial workflows and **zero create, edit or disposition permissions** on suppliers, products, evidence, readiness assessments, buyer requirements, or match dispositions (verified by `test_sec_06`, `test_sec_13`, `test_sec_18`, `test_sec_25`). The one exception is registry evidence `verify` (`NEW-27`), which v2.2 §4.2 gives to the Administrator and Analyst; it needs a reason and writes an audit event (`test_sec_25`).
   - Administrators are also blocked from changing their own role or deactivating themselves (`test_sec_07`, `PR109ReviewFollowUpTests`), and cannot grant `is_superuser` via Django Admin (`test_sec_15`).
   - *Reconciliation under `D-22`*: If BNCS/Product Authority adopts Baseline v2.2 §4.2's broader operational `Yes` permissions for `Administrator` rather than keeping `MVP_FEATURES §5` least-privilege commercial isolation, `policy.py` and this guardrail will be updated accordingly alongside a recorded `D-22`/`CRQ` decision.
3. **Disposition & Evidence Verification Exclusivity (`AC-19` / `PR #86` / `NEW-25` / `NEW-27`)**:
   - Under `NEW-27` (PR #118, flagged `UNAPPROVED D-09/D-22`), `commercial_analyst` and `platform_admin` record registry `EvidenceItem` conditions via `/verify/` with mandatory justification (`reason`), while `reviewer` is blocked (`test_issue_86_*`, `test_sec_25`). On readiness assessments (`NEW-25`, PR #118), modifying `evidence_condition` via `PATCH /api/v1/assessment-evidence/{id}/` requires `change_reason`, emits an atomic `AuditEvent`, and `DELETE` is blocked with `405` (`test_sec_34`). Match dispositions remain exclusive to `reviewer` (`test_sec_18`) in the 3-role backend.
4. **Audit History Role Scoping Confirmation (`AUDIT_FULL_VISIBILITY_ROLES`, PR #110 — Confirmed by Security 14 Dec 2026)**:
   - `backend/apps/accounts/policy.py` restricts full audit access (`AUDIT_FULL_VISIBILITY_ROLES = [Role.PLATFORM_ADMIN]`) so `commercial_analyst` and `reviewer` view `BUSINESS_AUDIT_OBJECT_TYPES` (`test_sec_31`, `test_sec_37`), while authentication (`login`), user provisioning (`user`), and access-denial (`access_control`) logs return HTTP 404 to non-admins. Security formally confirms this least-privilege narrowing (protecting attempted emails and denial telemetry while keeping business record History mandatory under M10) subject to BNCS final sign-off under `D-09` / `D-22`.
5. **Append-Only Audit Immutability (`AC-23` / `SEC-06` / `TD-03` — Target v2.2 + Active Interim)**:
   - No role (including `platform_admin`) can update or delete `AuditEvent` records. The PostgreSQL database trigger rejects SQL `UPDATE` and `DELETE` (`test_sec_09`, `test_m10_ac2`).
6. **No Self-Registration or Role Elevation (`AUD-01` Closed)**:
   - Public registration routes removed in PR #83; `/api/v1/auth/users/` strictly enforces `IsPlatformAdmin` (`test_sec_16`, `test_issue_83_*`).

---

## 6. Backend Enforcement Architecture

Every DRF view class enforces permissions via:
```python
# Standard view configuration pattern (ARCHITECTURE.md §5)
permission_classes = [IsAuthenticated, RolePermission]
policy_resource = "<resource_name>"
```
Where `RolePermission` checks the requesting user's `role` against `backend/apps/accounts/policy.py`, and requests with unsupported HTTP methods fall through cleanly to DRF `405 Method Not Allowed` (`fc7cdd0`, PR #85).
