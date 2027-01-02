# Data dictionary: application database

| | |
|---|---|
| **Owner** | Vishal Chauhan (Data and Platform Services) |
| **Requirement** | ISSUE-032 |
| **Describes** | The PostgreSQL database created by the Django migrations in `backend/apps/*/migrations/`, as of 31 December 2026 |
| **Replaces** | `database/docs/data-dictionary.md`, which describes the earlier prototype schema, not this database |

The models (`backend/apps/*/models.py`) are authoritative. If this page and a model disagree, the model is right and this page needs updating.

## How to read the tables

- **Empty?** `NULL` means the column can hold no value. `""` means the column is never `NULL` but can be an empty string. `No` means the database or the model expects a value. The API can require more than the database does.
- **Allowed values** come from the model. PostgreSQL itself enforces only the rules listed under "Database rules"; the API enforces the rest.
- Names ending in `_id` are links to another table. In the models and the API the same field usually has no `_id`.
- Every `id` is a random UUID unless stated otherwise. All times are stored with a time zone.
- **`version`** starts at 1 and goes up by 1 with each change. An edit that sends an old version is refused, so two people cannot overwrite each other's work.
- **UNAPPROVED**, **provisional** or **open** marks a meaning that BNCS or its owner has not confirmed.

## Tables

| Table | Holds | Data tier |
|---|---|---|
| [`accounts_user`](#accounts_user) | People who can sign in | 3 |
| [`registry_supplier`](#registry_supplier) | Supplier companies | 2 |
| [`registry_product`](#registry_product) | Products of a supplier | 2 |
| [`registry_supplierversion`](#registry_supplierversion) | A full copy of a supplier at each recorded version | 2 |
| [`registry_productversion`](#registry_productversion) | A full copy of a product at each recorded version | 2 |
| [`registry_evidenceitem`](#registry_evidenceitem) | Details of a supporting document (no files) | 2 |
| [`registry_confirmedevidencefailure`](#registry_confirmedevidencefailure) | A Reviewer's decision that evidence fails a criterion | 2 |
| [`readiness_readinessassessment`](#readiness_readinessassessment) | China-readiness assessments | 2 |
| [`readiness_readinessassessment_linked_products`](#readiness_readinessassessment_linked_products) | Which products an assessment covers | 2 |
| [`readiness_assessmentevidence`](#readiness_assessmentevidence) | Evidence recorded inside an assessment | 2 |
| [`demand_buyerrequirement`](#demand_buyerrequirement) | What a buyer needs, as it is now | 2 |
| [`demand_buyerrequirementversion`](#demand_buyerrequirementversion) | A full copy of a requirement at each version | 2 |
| [`matching_matchrun`](#matching_matchrun) | One matching run | 2 |
| [`matching_matchresult`](#matching_matchresult) | The result for one candidate product in a run | 2 |
| [`matching_matchdisposition`](#matching_matchdisposition) | A Reviewer's decision on a result | 2 |
| [`audit_auditevent`](#audit_auditevent) | History of actions | 2, or 3 for login, user and access-denied events |

Tier 2 is Internal and Tier 3 is Confidential, as defined in [DATA_CLASSIFICATION.md](../security/DATA_CLASSIFICATION.md). Tables missing from that document (requirement, supplier and product versions, confirmed failures, assessment evidence and the product link) are shown with the tier of the record they belong to; Ajendra to confirm.

The other ten tables belong to Django and are listed under [Django tables](#django-tables). There are no opportunity tables, because M8 is Phase 2, and no embedding or vector columns.

**How the main records connect** (full diagram: [ERD](erd.md))

```text
Supplier ──< Product
Supplier or Product ──< EvidenceItem ──< ConfirmedEvidenceFailure ── AuditEvent
                        EvidenceItem ──< AssessmentEvidence
BuyerRequirement ──< ConfirmedEvidenceFailure
Supplier ──< ReadinessAssessment >──< Product
             ReadinessAssessment ──< AssessmentEvidence
BuyerRequirement ──< BuyerRequirementVersion
Supplier ──< SupplierVersion ──< MatchResult   (the exact content the run used)
Product ──< ProductVersion ──< MatchResult
BuyerRequirement ──< MatchRun ──< MatchResult ──< MatchDisposition
BuyerRequirementVersion ──< MatchRun   (the exact content the run used)
```

`──<` means "one to many" and `>──<` means "many to many".

---

## Accounts

### `accounts_user`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `password` | varchar(128) | No | Password hash made by Django. Never the password itself |
| `email` | varchar(254) | No | Sign-in name. Unique, stored in lower case |
| `first_name` | varchar(150) | `""` | First name |
| `last_name` | varchar(150) | `""` | Last name |
| `role` | varchar(30) | No | `platform_admin`, `commercial_analyst` (default) or `reviewer`. What each role may do is in `backend/apps/accounts/policy.py` |
| `is_active` | boolean | No | `false` stops the person signing in. Accounts are deactivated, not deleted |
| `is_verified` | boolean | No | The account has been verified. An unverified account cannot sign in. Default `false` |
| `verification_token` | varchar(100) | `NULL` | Not used by the application at present |
| `is_staff` | boolean | No | May open the Django admin. Always set to `true` for `platform_admin` |
| `is_superuser` | boolean | No | Has every Django permission |
| `date_joined` | timestamptz | No | When the account was created |
| `last_login` | timestamptz | `NULL` | Last successful sign-in |
| `updated_at` | timestamptz | No | Last change |
| `version` | integer | No | See above |

**Database rules:** `email` is unique.

---

## Registry

### `registry_supplier`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `legal_name` | varchar(255) | `""` | Registered company name. Can be empty in a draft |
| `trade_name` | varchar(255) | `""` | Trading name |
| `country_of_registration` | varchar(2) | No | ISO 3166-1 alpha-2 country code. Default `IN` |
| `supplier_type` | varchar(30) | `""` | `manufacturer`, `merchant_exporter` or `trader` (Trader / Aggregator) |
| `address` | text | `""` | Company address |
| `contact_name` | varchar(150) | `""` | Contact person. Synthetic data only |
| `contact_email` | varchar(254) | `""` | Contact email. Synthetic data only |
| `contact_phone` | varchar(50) | `""` | Contact phone. Synthetic data only |
| `industry_description` | text | `""` | What the supplier does |
| `record_status` | varchar(20) | No | `draft` (default), `complete` or `archived` |
| `version` | integer | No | See above |
| `created_by_id` | uuid | `NULL` | User who created the record. Becomes `NULL` if that user is deleted |
| `created_at` | timestamptz | No | Created |
| `updated_at` | timestamptz | No | Last change |

### `registry_product`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `supplier_id` | uuid | No | The supplier. Deleting a supplier deletes its products |
| `product_name` | varchar(255) | No | Product name in English |
| `product_category` | varchar(100) | No | Category code, see [Approved values](#approved-values). Older text values can still be stored |
| `product_type_code` | varchar(32) | `""` | `CUMIN_SEEDS` or `BLACK_PEPPER`. Matching needs an exact match on this |
| `description` | text | `""` | Description |
| `record_status` | varchar(20) | No | `active` (default) or `archived` |
| `product_name_zh` | varchar(255) | `""` | Product name in Mandarin |
| `short_description_zh` | text | `""` | Short description in Mandarin |
| `translation_status` | varchar(30) | No | `not_provided` (default), `provided_unreviewed` or `reviewed` |
| `origin` | varchar(100) | `""` | Country of origin as an ISO alpha-2 code. Empty means nobody has entered it; no country is assumed |
| `specifications` | text | `""` | Product specification |
| `declared_attributes` | jsonb | `{}` | Values of the four non-grade attributes of dictionary v0.9.2. **Switched off:** the API refuses values until BNCS activates the dictionary (NEW-54, APR-14) |
| `moq_value` | numeric(12,2) | `NULL` | Minimum order quantity |
| `moq_unit` | varchar(30) | `""` | Unit of `moq_value`, see [Approved values](#approved-values) |
| `price_min` | numeric(12,2) | `NULL` | Lowest indicative price |
| `price_max` | numeric(12,2) | `NULL` | Highest indicative price |
| `currency` | varchar(3) | No | `USD` (default), `INR`, `CNY` or `EUR` |
| `price_basis` | varchar(50) | `""` | Trade term for the price, for example FOB or CIF |
| `price_unit` | varchar(30) | `""` | Unit that the price is for, for example per `KILOGRAM` |
| `capacity_quantity` | numeric(12,2) | `NULL` | How much the supplier can produce in one `capacity_period` |
| `capacity_unit` | varchar(30) | `""` | Unit of `capacity_quantity` |
| `capacity_period` | varchar(30) | `""` | `MONTH`, `QUARTER` or `YEAR` |
| `lead_time_value` | integer | `NULL` | Time needed to supply an order |
| `lead_time_unit` | varchar(30) | `""` | `DAYS` is the only approved unit. `WEEKS` and `MONTHS` can still be stored but are flagged |
| `version` | integer | No | See above |
| `created_by_id` | uuid | `NULL` | User who created the record |
| `created_at` | timestamptz | No | Created |
| `updated_at` | timestamptz | No | Last change |

**Database rules:** `product_type_code` must be empty or one of the two codes.

### `registry_supplierversion`

One row for each recorded version of a supplier (NEW-50, APR-46).

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `supplier_id` | uuid | No | The supplier |
| `version` | integer | No | Same number as the supplier's `version` at that time |
| `content` | jsonb | No | Every field of the supplier except `id`, `version` and `updated_at` |
| `backfilled` | boolean | No | `true` if the migration copied it from a supplier that already existed. `false` if it was recorded when the change was made |
| `created_at` | timestamptz | No | When this row was written |

**Database rules:** each version number is used once per supplier. The trigger `trg_supplier_version_immutability` refuses `UPDATE` and `DELETE`. A supplier with a stored version cannot be deleted.

### `registry_productversion`

One row for each recorded version of a product (NEW-50, APR-46).

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `product_id` | uuid | No | The product |
| `version` | integer | No | Same number as the product's `version` at that time |
| `content` | jsonb | No | Every field of the product except `id`, `version` and `updated_at` |
| `backfilled` | boolean | No | `true` if the migration copied it from a product that already existed. `false` if it was recorded when the change was made |
| `created_at` | timestamptz | No | When this row was written |

**Database rules:** each version number is used once per product. The trigger `trg_product_version_immutability` refuses `UPDATE` and `DELETE`. A product with a stored version cannot be deleted.

The API writes a row on every create, edit, complete and archive, in the same transaction (PR #214).

### `registry_evidenceitem`

Details about a document. The document itself is never stored (D-10).

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `subject_type` | varchar(20) | No | What the evidence is about: `supplier` or `product` |
| `subject_id` | uuid | No | ID of that supplier or product |
| `supplier_id` | uuid | `NULL` | Same supplier as `subject_id`, when the subject is a supplier. Kept for the current API |
| `product_id` | uuid | `NULL` | Same product as `subject_id`, when the subject is a product. Kept for the current API |
| `document_type` | varchar(100) | No | Kind of document. Free text |
| `evidence_reference` | varchar(255) | No | Where to find the document, or its reference |
| `document_name` | varchar(255) | `""` | Name of the document |
| `issue_date` | date | `NULL` | Date issued |
| `expiry_date` | date | `NULL` | Date it expires |
| `test_date` | date | `NULL` | Date of the laboratory test (APR-45). The report counts from day 0 to day 90. A future date is refused (NEW-40) |
| `lot_number` | varchar(100) | `""` | Lot or batch that was tested |
| `presence_status` | varchar(50) | No | Whether the document was provided. Free text, default `provided`. Matching treats `not_provided`, `missing` and `absent` as not provided |
| `review_status` | varchar(50) | No | `unreviewed` (default) until someone verifies it, then one of the [evidence conditions](#evidence-conditions). The choice of conditions is UNAPPROVED |
| `created_at` | timestamptz | No | Created |
| `updated_at` | timestamptz | No | Last change |

**Database rules:** exactly one of `supplier_id` and `product_id` is filled, and it must agree with `subject_type` and `subject_id`.

**Product certificates** (ISSUE-030, agreed by Adrika and Alok on 25 December 2026): each certificate is one row here, linked to its product (`subject_type` = `product`). `document_type` says which certificate it is, `review_status` holds its condition, `issue_date` and `expiry_date` hold its dates, and `id` is the evidence ID. The product has no certificate field of its own. Matching already reads certificates from here.

### `registry_confirmedevidencefailure`

Records that a Reviewer confirmed that a piece of evidence fails a mandatory criterion of one buyer requirement (CFG-01, APR-43). It counts only for that requirement, and only while the evidence keeps the subject stored here. It does not end on expiry or when the document's dates are corrected; a renewed document is a new evidence record (BNCS, 25 Dec 2026).

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `evidence_item_id` | uuid | No | The evidence that failed |
| `requirement_id` | uuid | `NULL` | The buyer requirement it applies to. `NULL` on rows made before NEW-39, which no longer apply to any requirement |
| `subject_type` | varchar(20) | `""` | `supplier` or `product`: what the evidence was about when the failure was confirmed |
| `subject_id` | uuid | `NULL` | ID of that supplier or product |
| `issue_date` | date | `NULL` | The document's issue date at that time. History only |
| `expiry_date` | date | `NULL` | The document's expiry date at that time. History only |
| `lot_number` | varchar(100) | `""` | The tested lot at that time. If filled, the failure counts only while the evidence has the same lot |
| `criterion_id` | varchar(100) | No | The criterion it fails |
| `reviewer_id` | uuid | No | Reviewer who confirmed it |
| `reason` | text | No | Why it fails |
| `audit_event_id` | uuid | No | The audit event written with it. One event per failure |
| `confirmed_at` | timestamptz | No | When it was confirmed |

**Database rules:** `criterion_id` and `reason` cannot be blank, and `audit_event_id` is unique. The requirement and subject are filled together or not at all. The application does not delete the linked evidence, requirement, reviewer or audit event. The application refuses changes and deletions; the database has no trigger for this table.

The `confirm-failure/` API copies the lot of the evidence (PR #214).

---

## Readiness

### `readiness_readinessassessment`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `supplier_id` | uuid | No | Supplier being assessed. Deleting the supplier deletes its assessments |
| `questionnaire_version` | varchar(20) | No | Version of the question set. Default `2.2` |
| `workflow_state` | varchar(30) | No | `draft` (default), `submitted`, `under_review`, `information_required`, `review_complete` or `archived` |
| `readiness_outcome` | varchar(30) | `NULL` | Reviewer's outcome: `ready_for_matching`, `information_required` or `not_currently_eligible`. `NULL` until decided |
| `assigned_analyst_id` | uuid | `NULL` | Analyst responsible. Set to the creator |
| `submitted_by_id` | uuid | `NULL` | User who submitted it. Used to stop people reviewing their own submission |
| `reviewer_id` | uuid | `NULL` | User who reviewed it |
| `answers` | jsonb | No | Answers to CR-01 to CR-18, see [JSON fields](#json-fields) |
| `submission_notes` | text | `""` | Analyst's notes |
| `reviewer_notes` | text | `""` | Reviewer's notes |
| `information_request_notes` | text | `""` | What the Reviewer asked for |
| `version` | integer | No | See above |
| `created_by_id` | uuid | `NULL` | User who created the record |
| `created_at` | timestamptz | No | Created |
| `updated_at` | timestamptz | No | Last change |

### `readiness_readinessassessment_linked_products`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | bigint | No | Primary key, a counter |
| `readinessassessment_id` | uuid | No | The assessment |
| `product_id` | uuid | No | A product it covers |

**Database rules:** the same product cannot be linked twice to one assessment.

### `readiness_assessmentevidence`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `assessment_id` | uuid | No | The assessment. Deleting it deletes these rows |
| `criterion_id` | varchar(50) | No | The question it supports, for example `CR-06` |
| `evidence_item_id` | uuid | `NULL` | The registry evidence it refers to. `NULL` on rows made before NEW-36 and on rows with no registry record |
| `subject_type` | varchar(20) | `""` | `supplier` or `product`: what that evidence was about when it was linked |
| `subject_id` | uuid | `NULL` | ID of that supplier or product |
| `document_name` | varchar(255) | No | Name of the document. A label only, never used to find evidence |
| `evidence_condition` | varchar(50) | No | One of the [evidence conditions](#evidence-conditions). Default `document_received_unverified` |
| `issuer_source` | varchar(255) | `""` | Who issued it |
| `reference_number` | varchar(150) | `""` | Document number |
| `issue_date` | date | `NULL` | Date issued |
| `expiry_date` | date | `NULL` | Date it expires |
| `notes` | text | `""` | Notes |
| `created_at` | timestamptz | No | Created |
| `updated_at` | timestamptz | No | Last change |

**Database rules:** `evidence_item_id`, `subject_type` and `subject_id` are all filled or all empty. The same evidence can be linked only once to one criterion of an assessment. The application does not delete registry evidence that is linked here, unless the whole supplier is deleted.

An answer refers to evidence by ID. It is valid only when the evidence ID, criterion, subject type and subject ID all match (APR-18, NEW-36).

### Evidence conditions

`not_provided`, `self_declared`, `document_received_unverified`, `official_source_checked`, `third_party_report_received_unverified`, `third_party_report_source_checked`, `expired`, `discrepancy`, `not_applicable` (Baseline v2.2 §7).

---

## Demand

### `demand_buyerrequirement`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `buyer_organisation_name` | varchar(255) | No | Buyer's name. There is no separate buyer table (D-13) |
| `buyer_reference` | varchar(100) | `""` | Buyer's own reference |
| `owner_id` | uuid | `NULL` | User responsible for the requirement |
| `requirement_title` | varchar(255) | `""` | Short title |
| `target_market` | varchar(100) | No | Destination country as an ISO alpha-2 code. **Open:** the default is still the older text `China`, which the API flags |
| `product_category` | varchar(100) | No | Category code, see [Approved values](#approved-values). Older text values can still be stored |
| `product_type_code` | varchar(32) | `""` | `CUMIN_SEEDS` or `BLACK_PEPPER`. Matching needs an exact match on this |
| `product_specifications` | text | `""` | What the buyer needs |
| `quantity_value` | numeric(14,2) | `NULL` | Quantity needed |
| `quantity_unit` | varchar(50) | `""` | Unit of `quantity_value` |
| `order_frequency` | varchar(50) | No | `one_off` (default), `monthly`, `quarterly` or `annual` |
| `target_price_min` | numeric(14,2) | `NULL` | Lowest target price |
| `target_price_max` | numeric(14,2) | `NULL` | Highest target price |
| `currency_code` | varchar(10) | No | Currency of the target price. Default `USD` |
| `price_basis` | varchar(50) | `""` | Trade term for the price. Default `FOB` |
| `price_unit` | varchar(30) | `""` | Unit that the price is for. Compared exactly with the product's |
| `delivery_location` | varchar(255) | `""` | Destination port or city |
| `delivery_window_start` | date | `NULL` | Earliest delivery date |
| `delivery_window_end` | date | `NULL` | Latest delivery date |
| `required_lead_time_value` | integer | `NULL` | Longest acceptable lead time |
| `required_lead_time_unit` | varchar(30) | `""` | Default `DAYS`, the only approved unit |
| `mandatory_criteria` | jsonb | No | Rules a candidate must pass, see [JSON fields](#json-fields) |
| `preferred_criteria` | jsonb | No | Preferences, reported only as "Met X of Y" |
| `required_evidence` | jsonb | No | Documents a supplier must have |
| `priority_weights` | jsonb | No | Stored, but not used by matching: BNCS does not allow weights (D-21) |
| `buyer_preferences` | jsonb | No | Stored, but not used by matching |
| `requirement_notes` | text | `""` | Notes |
| `requirement_status` | varchar(30) | No | `draft` (default), `ready_for_matching` or `closed`. Changing the content of a Ready requirement returns it to `draft`; changing only the owner or notes does not |
| `version` | integer | No | See above |
| `created_by_id` | uuid | `NULL` | User who created the record |
| `created_at` | timestamptz | No | Created |
| `updated_at` | timestamptz | No | Last change |

**Database rules:** `product_type_code` must be empty or one of the two codes. A requirement with stored versions or match runs cannot be deleted.

### `demand_buyerrequirementversion`

One row for each version of a requirement (ISSUE-008, ISSUE-042).

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `requirement_id` | uuid | No | The requirement |
| `version` | integer | No | Same number as the requirement's `version` at that time |
| `content` | jsonb | No | Every field of the requirement except `id`, `version` and `updated_at` |
| `backfilled` | boolean | No | `true` if the migration copied it from a requirement that already existed. `false` if it was recorded when the change was made |
| `created_at` | timestamptz | No | When this row was written |

**Database rules:** each version number is used once per requirement. The trigger `trg_requirement_version_immutability` refuses `UPDATE` and `DELETE`. Who made the change is in the audit event.

---

## Matching

### `matching_matchrun`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `requirement_id` | uuid | No | The requirement that was matched |
| `requirement_version` | integer | No | Its version at that time |
| `requirement_snapshot_id` | uuid | `NULL` | The stored version row that the run used. Filled when a run is saved (PR #177). `NULL` if that content was never recorded |
| `status` | varchar(20) | No | `completed` or `failed`. A failed run has no results (D-26) |
| `engine` | varchar(50) | No | Always `deterministic_rules` for runs made by the application |
| `rules_version` | varchar(100) | No | Version of the matching rules |
| `contract_version` | varchar(100) | `""` | Version of the engine contract. Filled for every new run (PR #207). Empty on older runs |
| `dictionary_version` | varchar(100) | `""` | Version of the attribute dictionary. Empty while no dictionary attribute is active (APR-14, conditionally approved 31 Dec 2026) |
| `evaluation_date` | date | No | Date used to decide whether evidence has expired |
| `actor_id` | uuid | `NULL` | User who started the run |
| `correlation_id` | varchar(100) | `""` | ID that links the run to its web request and audit events |
| `started_at` | timestamptz | No | Started |
| `finished_at` | timestamptz | No | Finished |
| `candidates_submitted` | integer | No | Candidates sent to the engine |
| `candidates_eligible` | integer | No | Number with result `ELIGIBLE` |
| `candidates_information_required` | integer | No | Number with result `INFORMATION_REQUIRED` |
| `candidates_not_eligible` | integer | No | Number with result `NOT_ELIGIBLE` |
| `input_versions` | jsonb | No | Which record versions were used, see [JSON fields](#json-fields) |
| `error_code` | varchar(100) | `""` | Kind of failure |
| `error_message` | text | `""` | Failure message that is safe to show |
| `error_reference` | varchar(100) | `""` | Reference for finding the failure in the logs |
| `run_warnings` | jsonb | No | Warnings about the whole run |
| `excluded_candidates` | jsonb | No | Candidates left out before evaluation, with the reason |
| `supplier_status_mapping_version` | varchar(100) | `""` | Version of the rule that turns supplier status into a matching input |

**Rules:** the model checks that the snapshot belongs to the same requirement and version. The requirement and the snapshot cannot be deleted while a run uses them. The trigger `trg_match_run_immutability` refuses `UPDATE` and `DELETE`.

### `matching_matchresult`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `run_id` | uuid | No | The run |
| `candidate_id` | varchar(64) | No | Product ID, stored as text and not as a link |
| `supplier_id` | varchar(64) | No | Supplier ID, stored as text and not as a link |
| `supplier_version` | integer | `NULL` | Supplier version used |
| `product_version` | integer | `NULL` | Product version used |
| `supplier_snapshot_id` | uuid | `NULL` | The stored supplier version used. Filled for every new result (PR #207). `NULL` on older results |
| `product_snapshot_id` | uuid | `NULL` | The stored product version used. Filled for every new result (PR #207). `NULL` on older results |
| `evidence_snapshot` | jsonb | No | State of each evidence record used. Filled for every new result (PR #207): `[]` then means that the candidate had no evidence. On older results `[]` means not recorded |
| `assessment_id` | varchar(64) | `NULL` | Assessment used, stored as text |
| `assessment_version` | integer | `NULL` | Assessment version used |
| `readiness_outcome` | varchar(50) | `NULL` | Readiness outcome at that time |
| `eligibility_result` | varchar(30) | No | `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE` |
| `mandatory_findings` | jsonb | No | Result of each mandatory rule |
| `preferences_evaluated` | boolean | No | Whether preferences were checked |
| `preference_findings` | jsonb | No | Result of each preference |
| `preferences_met` | integer | No | The X in "Met X of Y" |
| `preferences_total` | integer | No | The Y in "Met X of Y" |
| `explanation` | jsonb | No | Explanation shown to the user, as a list |
| `warnings` | jsonb | No | Warnings about this candidate |

**Database rules:** a candidate appears once per run. The trigger `trg_match_result_immutability` refuses `UPDATE` and `DELETE`. When a result is saved through the model, a snapshot must belong to the same supplier or product and version. There is no score or percentage (D-21).

### `matching_matchdisposition`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `match_result_id` | uuid | No | The result decided on. Deleting the result deletes its decisions |
| `outcome` | varchar(32) | No | `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION` or `REJECT`. The model marks these as provisional (D-06) |
| `reason` | text | No | Why |
| `actor_id` | uuid | `NULL` | User who decided |
| `created_at` | timestamptz | No | When |
| `version` | integer | No | 1 for the first decision, then 2, 3 and so on |
| `supersedes_id` | uuid | `NULL` | The earlier decision that this one replaces |

**Database rules:** `reason` cannot be blank, `version` is above 0, and each version number is used once per result. A new decision is a new row. The application refuses changes and deletions; the database has no trigger for this table.

---

## Audit

### `audit_auditevent`

| Field | Type | Empty? | Meaning and allowed values |
|---|---|---|---|
| `id` | uuid | No | Primary key |
| `actor_id` | uuid | `NULL` | User who acted. `NULL` for the system or a failed sign-in |
| `action` | varchar(50) | No | What was done, for example `create`, `update`, `complete`, `archive`, `verify`, `mark_ready`, `close`, `match_run`, `login` or `denied` |
| `object_type` | varchar(50) | No | Kind of record |
| `object_id` | varchar(50) | No | ID of the record, stored as text. For a denied request, the path |
| `outcome` | varchar(20) | No | `success` (default), `failure` or `denied` |
| `reason` | text | `""` | Reason or error |
| `changes` | jsonb | No | What changed, usually `before` and `after` for each field |
| `correlation_id` | varchar(50) | `""` | ID that links events from the same web request |
| `timestamp` | timestamptz | No | When |

**Database rules:** the trigger `trg_audit_event_immutability` refuses `UPDATE` and `DELETE` (TD-03). It does not stop `TRUNCATE`, and the database owner can remove it. For the same reason, a user who has audit events cannot be deleted: clearing `actor_id` would be an update.

---

## Approved values

Defined in `backend/apps/registry/controlled_values.py`. The API turns other spellings of an approved unit into its code (`MT` becomes `METRIC_TONNE`). It never converts quantities. A stored value that is not approved is kept as it is and listed in the API's `legacy_fields`, so a user can correct it.

| Kind | Approved | Still stored, but flagged |
|---|---|---|
| Quantity unit (CFG-03) | `PIECE`, `KILOGRAM`, `METRIC_TONNE`, `LITRE`, `CARTON` | `BOXES`, `CONTAINERS` |
| Lead-time unit (CFG-09) | `DAYS` | `WEEKS`, `MONTHS` |
| Country (CFG-12) | Two-letter ISO 3166-1 alpha-2 codes such as `IN` and `CN` | Country names such as `China` |
| Category (D-02, CFG-04) | `AGRICULTURE_FOOD` is the only active category. `MINERALS_METALS`, `MARINE_PRODUCTS`, `CHEMICALS` and `PETROLEUM_PRODUCTS` can be stored but are never matched. Alok confirmed these four codes on 25 December 2026 | `Agriculture and Food`, `Textiles`, `Engineering Goods`, `Electronic Goods`, `Chemicals`, `Minerals & Metals`, `Marine Products` |

## JSON fields

PostgreSQL does not check what is inside these fields.

| Field | Contents |
|---|---|
| Assessment `answers` | One entry per question, `CR-01` to `CR-18`, each with `response` (or `value`), an optional `evidence_id` (the ID of a `registry_evidenceitem` row) and an optional `evidence_reference` (a label). Either an object keyed by question or a list whose items have `question_id` |
| Requirement `mandatory_criteria` | List of `{criterion_key, operator, value}`, where `value` is an object. Anything else needs manual review |
| Requirement `preferred_criteria` | List of `{preference_key, value}`, or free text |
| Requirement `required_evidence` | List of items that name the document (`evidence_type`, `document_type` or `document_name`), say whether it is mandatory (`classification` or `is_mandatory`), and optionally give `verification` (`presence` or `source_check`) and `declaration_permitted` |
| Match run `input_versions` | List with the candidate, supplier, product and assessment IDs and versions |
| Match run `excluded_candidates` | List of `{candidate_id, supplier_id, reason_code, detail}` |
| Match result `mandatory_findings` | List of `{rule, criterion_key, outcome, detail}` |
| Match result `preference_findings` | List of `{preference_key, outcome, detail}` |
| Match result `warnings` | List of `{flag, field, message}` |

No product attributes are defined, because the BNCS attribute dictionary is not built or active yet (APR-14, conditionally approved 31 Dec 2026; NEW-54).

## Django tables

Created and managed by Django. Do not edit them by hand.

| Table | Holds |
|---|---|
| `django_migrations` | Which migrations have run |
| `django_session` | Signed-in sessions (Tier 3) |
| `django_cache` | Counters that limit failed sign-ins. Created by `createcachetable` at start-up, not by a migration |
| `django_admin_log` | Changes made in the Django admin |
| `django_content_type` | List of models |
| `auth_group`, `auth_permission`, `auth_group_permissions` | Django's own groups and permissions. The application uses `role` instead |
| `accounts_user_groups`, `accounts_user_user_permissions` | Links from users to those groups and permissions |
