# Role-Based Access Control (RBAC) & Object-Level Permission Matrix

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Governing Authority** | [`InChi_China_Readiness_Implementation_Baseline_v2.2.pdf`](../source-documents/InChi_China_Readiness_Implementation_Baseline_v2.2.pdf) §4, §4.2 (5-role reference, not adopted: CRQ-002); [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §5 & [`../../backend/apps/accounts/policy.py`](../../backend/apps/accounts/policy.py) (approved 3-role model, D-22) |
| **Status** | **Three roles approved as built** (D-22, D-09; APR-01, APR-02; difference from v2.2 approved as CRQ-002, APR-12), per the BNCS response of 23 Dec 2026 to approval request v1.2 (Mohan Das; recorded by Aryan in PR #143). Re-verified 2 Jan 2027 against `policy.py` and endpoints on `main` `d560d90` (PRs #202–#225: `NEW-44`, `NEW-46`, `NEW-49`, `NEW-50`, `NEW-52`, `NEW-40`, `NEW-54` `DictionaryAttributesView`). §4 is the approved model; §2 and §3 keep the v2.2 five-role standard for reference only. |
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

> **Important Distinction (`D-22` decided by BNCS, 23 Dec 2026):**
> * **Sections 2–3** describe the **Target Baseline v2.2 Five-Role Model**, where `Administrator` is defined as a full supervisory/configuration role that also holds `Yes` fallback permissions across workflow actions in v2.2 §4.2 (bounded only from mutating historical results or self-approving configuration changes).
> * **Section 4** documents the **approved Three-Role Model as built** (`backend/apps/accounts/policy.py` + `MVP_FEATURES.md §5`), which enforces strict **commercial write isolation** on `platform_admin` for least privilege.
> * **D-22 is decided:** BNCS approved the three roles as built, including the Administrator's commercial write isolation in `policy.py`, instead of the v2.2 §4.2 operational `Yes` permissions (APR-01, APR-02; difference approved as CRQ-002, APR-12; BNCS response of 23 Dec 2026, recorded by Aryan in PR #143).

---

## 2. Reference Only: Baseline v2.2 Five Roles (§4 — Not Adopted, CRQ-002)

Baseline v2.2 §4 defines **five target internal roles** for the InChi Pilot:

| Target Role (v2.2 §4) | Permitted Actions (Verbatim v2.2 §4) | Boundary (Verbatim v2.2 §4) |
|---|---|---|
| **Administrator** | Manage internal users, reference values, and configuration versions (plus §4.2 operational actions unless restricted by D-22/CRQ). | Cannot change historical match results or approve its own configuration change without Product Authority approval. |
| **Data Contributor** | Create and edit draft supplier, product, assessment, and buyer requirement records. | Cannot mark evidence as source checked or record final dispositions. |
| **Analyst** | Review completeness, record evidence conditions, request information, and run matching. | Cannot alter locked master data during a match run or record final disposition unless also assigned Reviewer. |
| **Reviewer** | Review assessments and match explanations; record readiness outcomes and dispositions. | Cannot silently alter source responses or evidence history. *(Cannot review self-submitted assessments per AC-06 / `policy.py`.)* |
| **Viewer** | Read approved internal records and reports. | No create, edit, verify, run, or decide permissions (`AC-22`, `SEC-01`). |

---

## 3. Reference Only: Baseline v2.2 §4.2 Matrix (Not Adopted, CRQ-002)

This matrix reflects **Baseline v2.2 §4.2 verbatim**. BNCS approved the three-role model as built instead (D-22, CRQ-002, 23 Dec 2026), including the read-only Administrator on commercial records, so this table is kept for reference only.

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

## 4. Approved Model: Three Roles as Built (`backend/apps/accounts/policy.py`)

As verified in the repository (`backend/apps/accounts/models.py`, `policy.py`), the running application enforces **three roles**. BNCS approved them and the matrix as built on 23 Dec 2026 (D-22, D-09). Under NEW-05 (PR #179) the `UNAPPROVED = True` marker is removed from `policy.py` and the `opportunity` entries are marked `INACTIVE: Phase 2 (D-24), no routes`. Checked 25 Dec on `14980b1`: the entries below match `policy.py`:
* `Role.PLATFORM_ADMIN` (`platform_admin`)
* `Role.COMMERCIAL_ANALYST` (`commercial_analyst`)
* `Role.REVIEWER` (`reviewer`)

### 4.1 Approved As-Built Permissions Table (Enforced in `policy.py`)

| Resource (`policy_resource`) | Actions Implemented | `platform_admin` | `commercial_analyst` | `reviewer` | Verified Security Tests |
|---|---|---|---|---|---|
| **Users** (`user`) | `list`, `create`, `retrieve`, `update`, `deactivate`, `activate` *(reactivation, `ISSUE-010`)* | **Yes** *(blocks self-deactivate / self-role-change)* | **No (403)** | **No (403)** | `test_sec_05`, `07`, `16`, `25`, `PR109ReviewFollowUpTests` |
| **Suppliers** (`supplier`) | `list`, `retrieve` / `create`, `update`, `complete`, `archive` | **Read only** *(403 on write/archive)* | **Full** (`create`, `update`, `complete`, `archive`) | **Read only** *(403 on write)* | `test_sec_06`, `test_sec_25` |
| **Products** (`product`) | `list`, `retrieve` / `create`, `update` | **Read only** *(403 on write)* | **Full** (`create`, `update`) | **Read only** *(403 on write)* | `test_sec_25` |
| **Evidence Metadata** (`evidence`) | `list`, `retrieve` / `create`, `update` / `verify` / `confirm_failure`, `confirmed_failures` (`NEW-28`) | **Read + `verify`** *(403 on create/update and `confirm_failure`; `NEW-27`)* | `create`, `update`, `verify` *(403 on `confirm_failure`)* | **Read + `confirm_failure`** *(403 on `verify` since `NEW-27`)*; reason mandatory, audited | `test_issue_86_*`, `test_sec_25`, `test_confirm_failure_api.py` (PR #153); live retest 21 Dec |
| **Readiness Assessment** (`assessment`) | `list`, `retrieve` / `create`, `update`, `submit` / `review` (`start-review`, `complete-review`), `request_info` | **Read only** *(403 on write/review)* | `create`, `update`, `submit` *(403 on `review` & `request_info`)* | **Read + `review` & `request_info`** *(blocks self-review)* | `test_sec_11`, `12`, `23`, `24`, `25`, `26` |
| **Buyer Requirements** (`requirement`) | `list`, `retrieve` / `create`, `update`, `mark_ready`, `close` | **Read only** *(403 on write)* | **Full** (`create`, `update`, `mark_ready`, `close`) | **Read only** *(403 on write)* | `test_sec_13`, `test_sec_25` |
| **Match Runs** (`match_run`) | `list`, `retrieve` / `create`, `retry` (API live, PR #148) | **Read only** *(403 on `create`/`retry`)* | **Read + `create`, `retry`** | **Read + `create`, `retry`** | `apps/matching` tests (PR #148); live retest 21 Dec. No throttle (F4, R11 accepted) |
| **Match Dispositions** (`disposition`) | `list`, `retrieve` / `create` (API live, PR #153; append-only, `PUT`/`PATCH`/`DELETE` 405; `NEW-52` stale-Accept block, PR #211) | **Read only** *(403 on `create`)* | **Read only** *(403 on `create`)* | **Read + `create`** *(reason mandatory; `ACCEPT_FOR_FOLLOW_UP` only on current `ELIGIBLE` evaluation)* | `test_sec_18`, `test_sec_41`, `test_dispositions_api.py` (PR #153, #211) |
| **Opportunities** (`opportunity`) | `list`, `retrieve` / `create`, `update`, `transition`, `close` — **inactive: Phase 2 (D-24), no routes** | **Read only** | `create`, `update`, `transition` | `transition`, `close` | `policy.py` defined only; no endpoint |
| **Dashboard** (`dashboard`) | `view` | **Yes** | **Yes** | **Yes** | `policy.py` defined; archived suppliers & products excluded (`APR-49`, PR #216) |
| **Audit Events** (`audit_event`) | `list`, `retrieve` | **Yes (All)** | **Read only (Business records, incl. `supplierversion` / `productversion`)** *(404 on `login`/`user`/`access_control`)* | **Read only (Business records, incl. `supplierversion` / `productversion`)** *(404 on `login`/`user`/`access_control`)* | `test_audit_api` (PR #110, #204), `test_sec_31`, `test_sec_37`, `test_sec_40` |

### 4.2 Mapping to the v2.2 Roles (Approved Difference, CRQ-002)

| Baseline v2.2 Role (reference) | Approved Role in Code (D-22) | Difference and Approval Note |
|---|---|---|
| **Administrator** | `platform_admin` | **Approved difference (D-22, 23 Dec):** `policy.py` restricts `platform_admin` to user administration and read-only commercial views (`MVP_FEATURES §5` least privilege), whereas v2.2 §4.2 grants operational `Yes` permissions. |
| **Data Contributor** & **Analyst** | `commercial_analyst` (Combined) | Currently combines contributor drafting with commercial analysis (`NEW-05`). Additionally, `1d0bbe8` gates `assessments/{id}/start-review/` to `Role.REVIEWER` (v2.2 §8.1 names `Analyst`; approved as built under APR-02). |
| **Reviewer** | `reviewer` | Matches baseline for readiness outcomes and match dispositions (`test_sec_18`, `test_sec_26`). Since `NEW-27` the Reviewer no longer records registry evidence conditions (`verify` is Analyst + Administrator, v2.2 §4.2 / §7.1). |
| **Viewer** | *No MVP role (D-22)* | Not part of the approved model. Unauthenticated callers return 401; `AC-22` and `SEC-01` are re-scoped to the three roles (NEW-05, Harish). |

---

## 5. Separation of Duties & Conflict-of-Interest Guardrails

1. **Separation of Assessment Submission and Review (`AC-06` / `SEC-TEST-06` — v2.2 and the approved 3-role model)**:
   - A Reviewer who submitted a China-readiness assessment is blocked from starting review or approving/completing that same assessment (`submitted_by != reviewed_by`, verified by `test_sec_11`, `test_sec_23`, `test_sec_26`).
2. **Commercial Write Isolation of `platform_admin` (Approved 3-Role Policy in `policy.py` / `MVP_FEATURES §5` — `D-22` decided 23 Dec 2026)**:
   - In the currently implemented 3-role backend, `Role.PLATFORM_ADMIN` has **read-only (`list`/`retrieve`)** access to commercial workflows and **zero create, edit or disposition permissions** on suppliers, products, evidence, readiness assessments, buyer requirements, or match dispositions (verified by `test_sec_06`, `test_sec_13`, `test_sec_18`, `test_sec_25`). The one exception is registry evidence `verify` (`NEW-27`), which v2.2 §4.2 gives to the Administrator and Analyst; it needs a reason and writes an audit event (`test_sec_25`).
   - Administrators are also blocked from changing their own role or deactivating themselves (`test_sec_07`, `PR109ReviewFollowUpTests`), and cannot grant `is_superuser` via Django Admin (`test_sec_15`).
   - *`D-22` decided (BNCS, 23 Dec 2026)*: BNCS kept this least-privilege commercial isolation as built (APR-01, APR-02, CRQ-002). Any later change to the Administrator's permissions needs a new BNCS decision and a change request.
3. **Disposition & Evidence Verification Exclusivity (`AC-19` / `PR #86` / `NEW-25` / `NEW-27`)**:
   - Under `NEW-27` (PR #118; approved as built with D-09 and D-22 on 23 Dec 2026, APR-02), `commercial_analyst` and `platform_admin` record registry `EvidenceItem` conditions via `/verify/` with mandatory justification (`reason`), while `reviewer` is blocked (`test_issue_86_*`, `test_sec_25`). On readiness assessments (`NEW-25`, PR #118), modifying `evidence_condition` via `PATCH /api/v1/assessment-evidence/{id}/` requires `change_reason`, emits an atomic `AuditEvent`, and `DELETE` is blocked with `405` (`test_sec_34`). Match dispositions remain exclusive to `reviewer` (`test_sec_18`) in the 3-role backend.
4. **Audit History Role Scoping (`AUDIT_FULL_VISIBILITY_ROLES`, PR #110 & PR #204)**:
   - `backend/apps/accounts/policy.py` restricts full audit access (`AUDIT_FULL_VISIBILITY_ROLES = [Role.PLATFORM_ADMIN]`) so `commercial_analyst` and `reviewer` view `BUSINESS_AUDIT_OBJECT_TYPES` (extended in PR #204 with `supplierversion` and `productversion` while excluding `user`, `login`, and `access_control`; verified by `test_sec_31`, `test_sec_37`, `test_sec_40`). Security confirms this least-privilege narrowing under `D-09` / `D-22`.
5. **Append-Only History, Immutable Version Tables & Database Triggers (`AC-23` / `SEC-06` / `TD-03` / `NEW-50` — v2.2 and 3-role model)**:
   - No role (including `platform_admin`) can update or delete `AuditEvent`, `BuyerRequirementVersion`, `SupplierVersion`, or `ProductVersion` records.
   - **Django ORM layer:** `test_sec_09`, `test_sec_40` (SQLite/PostgreSQL), and `apps/registry/tests/test_version_history_and_lab_fields.py` verify model `.save()` updates and `.delete()` rejections (`ValidationError` / `PROTECT`).
   - **PostgreSQL database triggers (`audit` `0002`, `demand` `0005`, `registry` `0007`):** local SQLite runs skip database triggers; PostgreSQL trigger proof is established separately by `e2e/backend/test_controls.py::test_m10_ac2` (`audit_auditevent`) and `apps/demand/test_versions.py::test_database_refuses_update_and_delete` (`demand_buyerrequirementversion`), both passed in PostgreSQL CI run `53237169662` on `9f0c1bd` (see [closure-2027-01-01.md](../qa/closure-2027-01-01.md)), by Vishal's 1 Jan 2027 PostgreSQL 17.11 restore verification ([application-restore-evidence.md](../data/application-restore-evidence.md), `NEW-50` on `adf2107`: `12/12` `UPDATE`/`DELETE` statements blocked across all 6 protected tables including `registry_supplierversion` and `registry_productversion`), and by automated SQL `UPDATE`/`DELETE` assertions added to `test_sec_40` for `registry_supplierversion` and `registry_productversion` (executes on PostgreSQL in PR #219 CI; skipped on local SQLite).
6. **Close-Out Workflow & Integrity Controls (`NEW-44`, `NEW-46`, `NEW-49`, `NEW-52`, `APR-43`)**:
   - Readiness `complete-review/` enforces `CR-05` non-blank and resolved/scoped `CR-14` evidence before `ready_for_matching` (`test_sec_38`), keeping `Reviewer`-only and `deny_self_review` guards intact. Gate-breaking `PATCH` on a Ready buyer requirement demotes atomically to Draft and audits (`NEW-46`, `test_sec_39`). `ACCEPT_FOR_FOLLOW_UP` is blocked when inputs or rules changed since the run (`NEW-52`, `test_sec_41`), and a lab item's `lot_number` cannot be mutated once a failure is confirmed (`APR-43`, `test_sec_42`).
7. **No Self-Registration or Role Elevation (`AUD-01` Closed)**:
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
