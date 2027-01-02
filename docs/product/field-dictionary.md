# Field dictionary

**Draft, 2 January 2027.** It shows where each approved field is in the system. Types, units and allowed values are in the [data dictionary](../data/data-dictionary.md).

- **Sources:** M2/M3 dictionary of 4 November 2026 and Buyer Requirement dictionary v1.4, both approved by BNCS.
- **Rule for conflicts with Baseline v2.2:** what is built stays, for the seven points of D-27 (APR-05, APR-13).
- **Required** means required for *Complete* (supplier) or *Ready for Matching* (requirement). A Draft may be incomplete.
- **ID "—"** means that the field is built, but the approved dictionaries give it no ID.

## Supplier

| ID | Field in the system | Required | Note |
|---|---|---|---|
| SUP-01 | `id` | System | |
| SUP-02 | `legal_name` | Yes | |
| — | `trade_name` | No | Trading name, text |
| SUP-03 | `country_of_registration` | Yes | Two-letter country code |
| SUP-04 | `address` | No | |
| SUP-05 | `contact_name`, `contact_email`, `contact_phone` | No | |
| SUP-06 | `supplier_type` | Yes | Manufacturer, Merchant Exporter, Trader / Aggregator (APR-04) |
| SUP-07 | `industry_description` | No | |
| SUP-08 | `record_status` | System | Draft, Complete, Archived. Matching reads Complete as Active |
| SUP-09 | — | No | Not built. Capacity, price and lead time are on the product |
| SUP-10 | Evidence records of the supplier | No | |
| SUP-11 | `version` | System | |

## Product

| ID | Field in the system | Required | Note |
|---|---|---|---|
| PRD-01, PRD-02 | `id`, `supplier` | System, Yes | |
| PRD-03 | `product_name` | Yes | |
| PRD-04 | `product_category` | Yes | Only `AGRICULTURE_FOOD` is active |
| — | `product_type_code` | Yes | `CUMIN_SEEDS` or `BLACK_PEPPER` (APR-42) |
| PRD-05 | `description` | No | |
| PRD-06 | `specifications` | No | Free text |
| — | `declared_attributes` | No | Four attributes of dictionary v0.9.2. **Switched off** (APR-14) |
| PRD-07 | `origin` | No | Two-letter country code. Empty means unknown |
| PRD-08 | `moq_value`, `moq_unit` | No | Both or neither |
| PRD-09 | `price_min`, `price_max`, `currency`, `price_basis` | No | A price needs a currency. The form starts with `USD` and `FOB`; without the form, `price_basis` stays empty |
| — | `price_unit` | No | Unit that the price applies to (CFG-07). Prices cannot be compared without it |
| PRD-10 | `capacity_quantity`, `capacity_unit`, `capacity_period` | No | |
| PRD-11 | `lead_time_value`, `lead_time_unit` | No | Calendar days |
| PRD-12 | Evidence records of the product | No | Also used for certificates |
| PRD-13, PRD-14 | `product_name_zh`, `short_description_zh` | No | Entered by a person. No machine translation |
| PRD-15 | `translation_status` | System | One status for both texts: Not provided, Provided – unreviewed, Reviewed. The screens cannot set Reviewed |
| — | `record_status` | System | Active or Archived |
| PRD-16 | `version` | System | |

## Evidence

| ID | Field in the system | Note |
|---|---|---|
| EVD-01, EVD-10 | `id`, `created_at`, `updated_at` | The user is in the audit event |
| EVD-02 | `subject_type`, `subject_id` | One supplier or one product |
| EVD-03 | `document_type` | Free text. Matching compares it by name |
| EVD-04, EVD-05 | `evidence_reference`, `document_name` | No file is stored (D-10) |
| EVD-06, EVD-07 | `issue_date`, `expiry_date` | |
| — | `test_date`, `lot_number` | Laboratory reports (APR-45, APR-48) |
| EVD-08 | `presence_status` | |
| EVD-09 | `review_status` | One of nine conditions |

## Buyer requirement

| ID | Field in the system | Required | Note |
|---|---|---|---|
| BUY-001 | `requirement_id` | System | The same value as `id` |
| BUY-002 | `buyer_organisation_name` | Yes | Text, no separate buyer record (APR-04) |
| BUY-003 | `buyer_reference` | No | |
| BUY-004 | `owner` | No | The dictionary calls it `owner_user_id`; the system has only `owner` |
| BUY-005 | `target_market` | Yes | The form starts with China (`CN`) |
| BUY-006 | `product_category` | Yes | |
| — | `product_type_code` | Yes | APR-42 |
| BUY-007 | `requirement_title` | No | The screen asks for it; the API does not |
| BUY-008 | `product_specifications` | Yes | |
| BUY-009, BUY-010 | `quantity_value`, `quantity_unit` | Yes | |
| BUY-011 | `order_frequency` | No | |
| BUY-012, BUY-013 | `target_price_min`, `target_price_max` | No | |
| BUY-014 | `currency_code` | With a price | Default `USD` |
| BUY-015 | `price_basis` | With a price | Default `FOB` |
| — | `price_unit` | No | Unit that the price applies to (CFG-07). Not checked before Ready for Matching, but prices cannot be compared without it |
| BUY-016 | `required_evidence` | No | Each mandatory entry needs an accepted level |
| BUY-017 | `delivery_location` | Yes | Any text. The system checks only that it is filled in, not that the place is in China |
| BUY-018, BUY-019 | `delivery_window_start`, `delivery_window_end` | No | |
| BUY-020, BUY-021 | `required_lead_time_value`, `required_lead_time_unit` | No | Calendar days |
| BUY-022 | `mandatory_criteria` | No | Must be valid if given. Ready for Matching does not need one |
| BUY-023 | `preferred_criteria` | No | Shown as "Met X of Y" for Eligible results. Never used for ranking |
| BUY-024 | `priority_weights` | No | **Not used.** Weights are not approved (D-05) |
| BUY-025, BUY-026 | `buyer_preferences`, `requirement_notes` | No | |
| BUY-028 | `requirement_status` | System | Draft, Ready for Matching, Closed |
| BUY-029, BUY-032 | Calculated | System | The list of missing fields |
| BUY-030, BUY-031 | `version`, `created_by`, `created_at`, `updated_at` | System | There is no `updated_by`; the audit event names the user |

The dictionary has no BUY-027.

## Criteria

The format of `mandatory_criteria`, `preferred_criteria` and `required_evidence` is in the [matching contract](../ai/MATCHING_CONTRACT.md). The screens, the API and the engine use the same format. An invalid entry is refused when it is saved.
