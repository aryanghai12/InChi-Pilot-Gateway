# Data Classification & Protection Policy — InChi Pilot Gateway v0.1

| Attribute | Specification |
|---|---|
| **Author** | **Ajendra Nath Tripathi** (Cybersecurity and DevSecOps Engineer) |
| **Status** | Week 8 handover version (re-verified 16 Dec 2026 against `main` `379b814`, D-11, D-21, D-26, NEW-27 and BNCS configuration v1.3) |
| **Authority** | [`../MVP_FEATURES.md`](../MVP_FEATURES.md) §6, §8; [`../../AGENTS.md`](../../AGENTS.md) §B rule 7 |
| **Reviewers** | Vishal Chauhan (Data), Abhishek Kumar (Backend) |

---

## 1. Classification Tiers & Definitions

To guarantee least-privilege data handling and prevent data leakage, data handled by InChi Pilot Gateway is classified into four operational tiers:

| Classification Tier | Definition | Handling & Protection Rules |
|---|---|---|
| **Tier 1: Public** | Information intended for public distribution. | Not applicable to v0.1 pilot data. Only unauthenticated assets (system login page, favicon, static public logos) belong here. |
| **Tier 2: Internal** | Information for internal BNCS operational use. Available to authorized users according to their assigned roles. | Accessible only over authenticated sessions. Transmission protected by TLS in staging. Must never be exposed to unauthenticated endpoints. |
| **Tier 3: Confidential** | Sensitive internal data including authentication secrets, password hashes, session keys, and strategic commercial opportunity notes. | Strong hashing (PBKDF2 for passwords); `HttpOnly` and `SameSite` flags for session tokens; strict field-level redaction in logs and error responses. |
| **Tier 4: Prohibited** | Real personal identifiable information (PII), real passport/national IDs, proprietary trade secrets, live production credentials. | **STRICTLY PROHIBITED in the repository and pilot database.** Only synthetic, anonymized, or approved mock data may be ingested. |

---

## 2. Entity-Level Data Classification Matrix

Mapping of all 15 core entities defined in [`docs/MVP_FEATURES.md §6`](../MVP_FEATURES.md#6-core-data-entities):

| # | Entity | Description & Key Fields | Sensitivity Tier | Access Restrictions | Logging & Masking Rules |
|---|---|---|---|---|---|
| 1 | **User** | `id`, `email`, `role`, `password_hash`, `is_active` | **Tier 3 (Confidential)** | Platform Administrator only for edits; user self-view for role. | Passwords never logged. PBKDF2 with SHA-256 hashing. |
| 2 | **Supplier** | `id`, `name`, `country`, `status`, `synthetic_contact` | **Tier 2 (Internal)** | Commercial Analyst (create/edit), Reviewer (view), Admin (view). | Synthetic contacts only; never use real supplier personal details. |
| 3 | **Product** | `id`, `supplier_id`, `category`, `specifications`, `MOQ`, `price_range` | **Tier 2 (Internal)** | Commercial Analyst (create/edit), Reviewer and Admin (view). | No embedding column: semantic similarity is not approved and D-11 is closed (BNCS, 8 Dec 2026). Only `AGRICULTURE_FOOD` (cumin seeds, black pepper) is active (v1.3). |
| 4 | **EvidenceItem** | `id`, `type`, `description_ref`, `status`, `expiry_date` | **Tier 2 (Internal)** | Commercial Analyst (create/edit); Analyst and Admin record the evidence condition (`verify`, NEW-27, reason required); Reviewer views. | **Metadata only (D-10).** No physical file uploads permitted in v0.1. Each condition change is audited with its reason. |
| 5 | **ReadinessQuestionSet** | `version`, `questions_json`, `effective_date` | **Tier 2 (Internal)** | Read-only in application; updated via versioned configuration. | Unapproved questions tagged `UNAPPROVED - D-03`. |
| 6 | **ReadinessAssessment** | `supplier_id`, `question_set_version`, `answers`, `status`, `outcome`, `reviewer_notes` | **Tier 2 (Internal)** | Analyst (draft/submit), Reviewer (outcome/notes). | Outcome set exclusively by human reviewer. |
| 7 | **BuyerRequirement** | `buyer_name`, `category`, `specs`, `required_evidence` (with assurance level), `version`, `status` | **Tier 2 (Internal)** | Commercial Analyst (create/edit/mark ready/close), Reviewer and Admin (view). | Synthetic buyer organizations (D-13). Status changes only through `mark-ready/` and `close/`, each audited. |
| 8 | **Criterion** | `requirement_id`, `type` (`mandatory` / `preference`), `value` | **Tier 2 (Internal)** | Commercial Analyst (configure within approved set). | Mandatory vs preference distinctly stored. No weights (D-21): preferences are reported only as "Met X of Y". |
| 9 | **CriteriaVersion** | `rules_version`, `contract_version`, `approver`, `date` | **Tier 2 (Internal)** | Read-only reference; updated via versioned configuration. | Rules version is part of every engine response and MatchRun. No weights. |
| 10 | **MatchRun** | `run_id`, `requirement_id`, `rules_version`, `input_versions`, `status`, `error_reference`, `actor` | **Tier 2 (Internal)** | All three roles view; Analyst and Reviewer create (`policy.py`). | **Model not built yet (O-4, Vishal).** A technical failure is stored as `Failed` with its error reference and a safe message, never partial results or a fallback (D-26). |
| 11 | **MatchResult** | `run_id`, `product_id`, `eligibility` (Pass / Unknown / Fail per criterion), `preferences_met`, `explanation`, `warnings` | **Tier 2 (Internal)** | All three roles view. | **Model not built yet (O-4).** No scores or percentages (D-21). Explanations are deterministic Python; no LLM (D-20). |
| 12 | **MatchDisposition** | `result_id`, `outcome` (`Accepted`/`Rejected`/`On hold`), `reason`, `actor` | **Tier 2 (Internal)** | Reviewer/Approver only (M7-AC1). | Mandatory reason required; immutable history. |
| 13 | **Opportunity** | `disposition_id`, `stage`, `owner`, `notes`, `blocked_flag`, `outcome` | **Tier 2 (Internal)** | Commercial Analyst, Reviewer. | Created only from `Accepted` disposition. |
| 14 | **OpportunityActivity** | `opportunity_id`, `date`, `activity_type`, `summary`, `actor` | **Tier 2 (Internal)** | Opportunity owner, Reviewer. | Interaction notes; synthetic parties only. |
| 15 | **AuditEvent** | `id`, `actor`, `action`, `object_type`, `object_id`, `outcome`, `changes`, `correlation_id` | **Tier 2 (Internal)**; login, user and access-denial events **Tier 3** (attempted emails) / Append-Only | Read-only. Admin sees all events; Analyst and Reviewer see only business-record events (`AUDIT_FULL_VISIBILITY_ROLES`, PR #110). | **Never log passwords, tokens, or session IDs (M10-AC3).** Failed logins store the attempted email, so these events stay Admin-only. |

---

## 3. Synthetic Data Mandate & Guardrails

1. **Synthetic Data Policy (Build Manual §2, AGENTS.md §B rule 7)**:
   - All supplier companies, product specifications, contact details, buyer names, and pricing ranges used in the application, test suites, and database seed scripts (`manage.py seed_demo`) must be entirely synthetic.
   - Any contributor discovering real personal or corporate data in the codebase must immediately notify the DevSecOps Engineer (Ajendra) and Technical Coordinator (Aryan) for removal.
2. **Zero-Secret Codebase Policy**:
   - Environment variables (`os.environ`) are the single authorized source for configuration secrets.
   - The repository tracks only [`.env.example`](../../.env.example) containing non-sensitive placeholder tokens.
   - All `.env` and `.env.*` files are blocked by the root [`.gitignore`](../../.gitignore) and monitored via continuous CI `gitleaks` checks.

---

## 4. Cryptographic & Data Protection Standards

* **Data in Transit**: Enforce TLS 1.3 (fallback TLS 1.2) for any hosted staging deployment. Single-origin proxy ensures browser traffic never traverses unsecured inter-service paths without encryption.
* **Passwords**: Django standard PBKDF2 algorithm with a SHA-256 hash and a minimum 600,000 iterations.
* **Database Immutability**: `AuditEvent` table is protected by application-level immutability and an explicit PostgreSQL database trigger preventing `UPDATE` and `DELETE` commands (TD-03).

