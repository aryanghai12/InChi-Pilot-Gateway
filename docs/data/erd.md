# Database diagram (ERD)

| | |
|---|---|
| **Owner** | Vishal Chauhan (Data and Platform Services) |
| **Describes** | The application tables created by `backend/apps/*/migrations/`, as of 31 December 2026 |
| **Details** | Every column, allowed value and database rule is in the [data dictionary](data-dictionary.md) |

The models (`backend/apps/*/models.py`) are authoritative. The diagrams show only the main columns.

**How to read the lines:** `||` is exactly one, `|o` is none or one, and `o{` is none, one or many. `PK` is the table's own ID, `FK` is a link to another table, and `UK` is a value that cannot repeat.

## Business records

```mermaid
erDiagram
    registry_supplier ||--o{ registry_product : "offers"
    registry_supplier ||--o{ registry_supplierversion : "keeps"
    registry_product ||--o{ registry_productversion : "keeps"
    registry_supplierversion |o--o{ matching_matchresult : "is the content used by"
    registry_productversion |o--o{ matching_matchresult : "is the content used by"
    registry_supplier |o--o{ registry_evidenceitem : "has"
    registry_product |o--o{ registry_evidenceitem : "has"
    registry_supplier ||--o{ readiness_readinessassessment : "is assessed in"
    readiness_readinessassessment ||--o{ readiness_readinessassessment_linked_products : "covers"
    registry_product ||--o{ readiness_readinessassessment_linked_products : "is covered by"
    readiness_readinessassessment ||--o{ readiness_assessmentevidence : "records"
    registry_evidenceitem |o--o{ readiness_assessmentevidence : "is used in"
    registry_evidenceitem ||--o{ registry_confirmedevidencefailure : "fails in"
    demand_buyerrequirement |o--o{ registry_confirmedevidencefailure : "limits"
    audit_auditevent ||--o| registry_confirmedevidencefailure : "records"
    demand_buyerrequirement ||--o{ demand_buyerrequirementversion : "keeps"
    demand_buyerrequirement ||--o{ matching_matchrun : "is matched in"
    demand_buyerrequirementversion |o--o{ matching_matchrun : "is the content used by"
    matching_matchrun ||--o{ matching_matchresult : "produces"
    matching_matchresult ||--o{ matching_matchdisposition : "is decided in"
    matching_matchdisposition |o--o{ matching_matchdisposition : "is replaced by"

    registry_supplier {
        uuid id PK
        varchar legal_name
        varchar country_of_registration
        varchar supplier_type
        varchar record_status
        int version
    }
    registry_product {
        uuid id PK
        uuid supplier_id FK
        varchar product_name
        varchar product_category
        varchar product_type_code
        varchar translation_status
        jsonb declared_attributes
        int version
    }
    registry_supplierversion {
        uuid id PK
        uuid supplier_id FK
        int version
        jsonb content
    }
    registry_productversion {
        uuid id PK
        uuid product_id FK
        int version
        jsonb content
    }
    registry_evidenceitem {
        uuid id PK
        varchar subject_type
        uuid subject_id
        uuid supplier_id FK
        uuid product_id FK
        varchar document_type
        varchar evidence_reference
        date expiry_date
        date test_date
        varchar lot_number
        varchar review_status
    }
    registry_confirmedevidencefailure {
        uuid id PK
        uuid evidence_item_id FK
        uuid requirement_id FK
        uuid audit_event_id FK, UK
        varchar criterion_id
        varchar lot_number
        text reason
        timestamptz confirmed_at
    }
    readiness_readinessassessment {
        uuid id PK
        uuid supplier_id FK
        varchar workflow_state
        varchar readiness_outcome
        jsonb answers
        int version
    }
    readiness_readinessassessment_linked_products {
        bigint id PK
        uuid readinessassessment_id FK
        uuid product_id FK
    }
    readiness_assessmentevidence {
        uuid id PK
        uuid assessment_id FK
        uuid evidence_item_id FK
        varchar criterion_id
        varchar evidence_condition
    }
    demand_buyerrequirement {
        uuid id PK
        varchar buyer_organisation_name
        varchar product_category
        varchar product_type_code
        jsonb mandatory_criteria
        varchar requirement_status
        int version
    }
    demand_buyerrequirementversion {
        uuid id PK
        uuid requirement_id FK
        int version
        jsonb content
    }
    matching_matchrun {
        uuid id PK
        uuid requirement_id FK
        uuid requirement_snapshot_id FK
        varchar status
        varchar rules_version
        varchar contract_version
        varchar dictionary_version
        timestamptz started_at
    }
    matching_matchresult {
        uuid id PK
        uuid run_id FK
        varchar candidate_id
        varchar supplier_id
        varchar assessment_id
        uuid supplier_snapshot_id FK
        uuid product_snapshot_id FK
        jsonb evidence_snapshot
        varchar eligibility_result
    }
    matching_matchdisposition {
        uuid id PK
        uuid match_result_id FK
        uuid supersedes_id FK
        varchar outcome
        text reason
        int version
    }
    audit_auditevent {
        uuid id PK
        varchar action
        varchar object_type
        varchar object_id
        varchar outcome
        timestamptz timestamp
    }
```

An evidence item belongs to **one** supplier or **one** product, never both. PostgreSQL enforces this.

## Links to users

`accounts_user` holds the people who can sign in. A line is optional (`|o`) when the link can be empty.

```mermaid
erDiagram
    accounts_user |o--o{ registry_supplier : "created_by"
    accounts_user |o--o{ registry_product : "created_by"
    accounts_user |o--o{ readiness_readinessassessment : "created_by, assigned_analyst, submitted_by, reviewer"
    accounts_user |o--o{ demand_buyerrequirement : "owner, created_by"
    accounts_user |o--o{ matching_matchrun : "actor"
    accounts_user |o--o{ matching_matchdisposition : "actor"
    accounts_user |o--o{ audit_auditevent : "actor"
    accounts_user ||--o{ registry_confirmedevidencefailure : "reviewer"

    accounts_user {
        uuid id PK
        varchar email UK
        varchar role
        boolean is_active
        boolean is_verified
    }
```

## IDs stored without a database link

These columns hold an ID, but PostgreSQL does not check that the record exists:

| Column | Why |
|---|---|
| `matching_matchresult.candidate_id`, `supplier_id`, `assessment_id` | A match result is a fixed record of what the run used |
| `audit_auditevent.object_type`, `object_id` | One history table covers every kind of record |
| `subject_id` in `readiness_assessmentevidence` and `registry_confirmedevidencefailure` | The supplier or product the evidence belonged to at that time |

`registry_evidenceitem.subject_id` always equals its `supplier_id` or `product_id`, and PostgreSQL enforces that.

Django's own tables are not shown. There are no opportunity tables (M8 is Phase 2) and no vector columns.
