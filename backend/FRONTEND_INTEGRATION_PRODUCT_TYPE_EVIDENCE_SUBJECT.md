# Integration Guide — Product Type Code and Evidence Subject

**Author:** Abhishek Kumar (Backend & Access Control)  
**For:** Priyanka Singh (frontend), Alok Tiwari (matching selector, contract 0.5.0), Harish Pal (QA fixtures)  
**Status:** Implemented in `backend/apps/registry/` and `backend/apps/demand/` (serializers, views, services) on top of the PR #159 models.  
**Contract:** `docs/api/openapi.yaml`. Run `npm run generate-types` after it changes.  
**Automated tests:** `backend/apps/registry/tests/test_product_type_and_subject_api.py`, `backend/apps/demand/test_product_type_code.py`

---

## 1. `product_type_code` (products and buyer requirements)

The active product types are `CUMIN_SEEDS` and `BLACK_PEPPER` (CFG-04, BNCS v1.3 confirmation, 14 Dec 2026).

| Operation | Rule |
|---|---|
| `POST /api/v1/products/`, `POST /api/v1/requirements/` | **Required.** Exactly `CUMIN_SEEDS` or `BLACK_PEPPER` (upper case). Missing, `""`, spaces or any other value: 400 `field_errors.product_type_code`. |
| `PUT` (full update) | Required, as above. |
| `PATCH` | Checked only when sent; `""` and unknown codes are 400. Other fields of an old record without a code can still be edited. |
| Response | Always includes `product_type_code`. Records saved before this change show `""`. |
| List filter | `?product_type_code=CUMIN_SEEDS` on `/products/` and `/requirements/`. Case-insensitive; an unknown code is 400 `field_errors.product_type_code`. |

**Ready for Matching.** A requirement needs a product type to reach Ready for Matching, on every path (`mark-ready/`, creating it as Ready, `PATCH` of a Ready requirement). A requirement saved before this change (`""`):

- shows `"Product type is required for matching: choose CUMIN_SEEDS or BLACK_PEPPER (CFG-04)."` in `blocking_reasons`, and `completeness_status: "Incomplete"`;
- gets 400 from `mark-ready/` with that message in `field_errors.product_type_code` and `field_errors.blocking_reasons`;
- if it is already Ready, shows `matching_ready: false`, and any `PATCH` must include a valid `product_type_code`.

Fix: `PATCH {"product_type_code": "CUMIN_SEEDS", "version": <current>}`, then mark it ready.

**Frontend:** add a required "Product type" select (Cumin seeds / Black pepper) to the product and requirement forms, send the code, and show it in lists and details.

## 2. Evidence subject (`subject_type` + `subject_id`)

Evidence is linked by a canonical pair (PR #159):

| Field | Values |
|---|---|
| `subject_type` | `"supplier"` or `"product"` (lower case) |
| `subject_id` | UUID of that supplier or product |

**Create** (`POST /api/v1/evidence/`), preferred form:

```json
{
  "subject_type": "product",
  "subject_id": "product-uuid",
  "document_type": "PHYTOSANITARY_CERTIFICATE",
  "evidence_reference": "PHYTO-2026-001"
}
```

The older inputs still work during the cutover and give the same result: `{"supplier": "<uuid>"}`, `{"product": "<uuid>"}`, or `{"entity_type": "product", "entity_id": "<uuid>"}`.

| Case | Result |
|---|---|
| No link at all | 400 `non_field_errors`: "Evidence must be linked to exactly one supplier or one product." |
| Only one of `subject_type` / `subject_id` | 400 on the missing field: they must be sent together |
| `subject_type` not `supplier` / `product` | 400 `field_errors.subject_type` |
| `subject_id` not a UUID, or no such supplier / product | 400 `field_errors.subject_id` (never a 500) |
| Subject pair and legacy fields name different records | 400 `non_field_errors` |
| Subject pair and legacy fields name the same record | Accepted |

**Update.** `PATCH` with `subject_type` + `subject_id` moves the evidence to another supplier or product; the legacy `supplier` / `product` fields follow automatically, and the audit event records the before and after of all four. Patching other fields leaves the link unchanged.

**Response.** Every evidence item returns both forms: `subject_type`, `subject_id`, and the transitional `supplier`, `product`, `entity_type`, `entity_id`, along with `test_date` (nullable ISO date, cannot be in the future; `APR-48`, `NEW-40`) and `lot_number` (string, `default ""`; cannot be changed once a Reviewer has confirmed a failure for that lot, `APR-43`). Read `subject_type` / `subject_id`; the transitional fields will be removed after the cutover.

**List filters.** `?subject_type=supplier|product` (case-insensitive) and `?subject_id=<uuid>`; an invalid value is 400. `?supplier_id=` and `?product_id=` still work.

## 3. Not in this change

- The matching selector and engine contract 0.5.0 / rules r3 that read `product_type_code` and the evidence subject (Alok, next PR in the chain).
- Removing the legacy evidence fields (after the frontend and QA fixtures use the subject pair).
- QA fixtures in `e2e/` that create products or requirements must now send `product_type_code` (Harish).
