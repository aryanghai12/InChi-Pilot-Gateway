# Frontend Integration Guide — Module M4: China Readiness Assessment

**Author:** Abhishek Kumar (Application Backend & Access-Control Engineer)  
**Target:** Priyanka Singh (Frontend Web & Client Integration Engineer)  
**Baseline Authority:** *InChi China Readiness Implementation Baseline Version 2.2*  
**Base URL:** `/api/v1/assessments/` and `/api/v1/assessment-evidence/`  
**Test Suite:** 100% Passing (`project-documentation/tests/readiness/test_readiness.py`)

---

## 1. Overview & Architecture Alignment

Module M4 evaluates Indian exporters against the China trade compliance baseline before supplier-demand matching occurs (M6/M7).

### Key Architectural Rules (Mentor Baseline v2.2):
1. **Separation of Supplier & Readiness State (§2.3):**
   - Core `Supplier` and `Product` records remain separate.
   - An assessment links to 1 `Supplier` and $\ge 1$ `Product`.
2. **Read-Only Workflow Fields; Transitions Only Through Actions (PR #109, #101):**
   - `status` and `outcome` are **read-only output aliases** of `workflow_state` and `readiness_outcome`.
   - `workflow_state`, `status`, `readiness_outcome`, `outcome`, `submitted_by` and `reviewer` are **read-only**.
     DRF ignores them in `PATCH`/`PUT` bodies: the request still returns 200, but the value does not change.
   - **No-op contract (issue #112, W4-06):** a `PATCH` that changes nothing, because it carries only read-only fields or only values identical to the stored ones, returns **200** with the record unchanged. `version` is **not** incremented and **no** `update` audit event is written, so other clients holding the same `version` are not blocked by a false 409. Only a real change increments `version` and records a before/after diff.
   - Change state **only** with the action endpoints: `submit/`, `start-review/`, `request-information/`, `complete-review/`.
     Do not send `status` or `outcome` in a `PATCH` to move an assessment through the workflow.
   - Answers may be sent as a structured list `[{question_id, response, notes}]` or a dict `{"CR-01": {"response": "..."}}`.
3. **Strict Categorical Outcomes — NO Percentage Scores (§8.1):**
   - Evaluated outcome is strictly qualitative: `READY_FOR_MATCHING`, `INFORMATION_REQUIRED`, or `NOT_CURRENTLY_ELIGIBLE`.
   - The UI shows `completeness` (0–100%) indicating question progress, but readiness disposition is never a numeric score.
4. **RBAC & Object Rules (`deny_self_review`):**
   - **Commercial Analyst:** Creates drafts, edits answers, links products, and submits (`POST /submit/`).
   - **Reviewer:** Starts review (`POST /start-review/`), then requests more information (`POST /request-information/`) or records the outcome (`POST /complete-review/`).
   - **Self-Review Guard:** If a Reviewer submitted the assessment, they **cannot** start or complete its review. A 403 Forbidden is raised with message `"Reviewer cannot approve an assessment they submitted."`
   - `start-review` is a Reviewer action (approved as built, D-09 / APR-02).

---

## 2. API Endpoints Reference

| Method | Endpoint | Action Description | Allowed Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/assessments/` | List assessments (supports filter by supplier, status, outcome) | Admin, Analyst, Reviewer |
| `POST` | `/api/v1/assessments/` | Create a new assessment draft | Commercial Analyst |
| `GET` | `/api/v1/assessments/{id}/` | Retrieve assessment details with linked products & evidence | Admin, Analyst, Reviewer |
| `PATCH` | `/api/v1/assessments/{id}/` | Update questionnaire answers, notes, linked products | Commercial Analyst |
| `GET` | `/api/v1/assessments/{id}/submission-gate/` | Live pre-submission check (returns blocking reasons) | Admin, Analyst, Reviewer |
| `POST` | `/api/v1/assessments/{id}/submit/` | `draft`/`information_required` → `submitted` (validates Section 6.1 gate) | Commercial Analyst |
| `POST` | `/api/v1/assessments/{id}/start-review/` | `submitted` → `under_review`; sets `reviewer` to the caller | Reviewer (Non-submitter) |
| `POST` | `/api/v1/assessments/{id}/request-information/` | `under_review` → `information_required` | Reviewer |
| `POST` | `/api/v1/assessments/{id}/complete-review/` | `under_review` → `review_complete`; records the outcome (blocks `ready_for_matching` if `CR-05` is blank, CR-14 evidence is missing, expired or in discrepancy, or `CR-14 == "Yes"` has no audited resolution) | Reviewer (Non-submitter) |
| `GET` | `/api/v1/assessments/criteria/` | Get full 18-question reference metadata | Admin, Analyst, Reviewer |
| `GET` | `/api/v1/assessment-evidence/` | List evidence items attached to assessments | Admin, Analyst, Reviewer |
| `POST` | `/api/v1/assessment-evidence/` | Upload / attach evidence record to assessment | Commercial Analyst |

---

## 3. Workflow States & Outcomes

### Workflow States (`workflow_state` / `status`):
- `draft` — "Draft"
- `submitted` — "Submitted"
- `under_review` — "Under Review"
- `information_required` — "Information Required"
- `review_complete` — "Review Complete"
- `archived` — "Archived"

### Readiness Outcomes (`readiness_outcome` / `outcome`):
- `ready_for_matching` — "Ready for matching" (Supplier is eligible for Alok's matching engine)
- `information_required` — "Information required" (More docs/clarifications required)
- `not_currently_eligible` — "Not currently eligible" (Exclusion criteria / non-compliant)

### 9 Categorical Evidence Conditions (`evidence_condition` per §7):
1. `NOT_PROVIDED`
2. `SELF_DECLARED`
3. `DOCUMENT_RECEIVED_UNVERIFIED` (Default upon upload)
4. `OFFICIAL_SOURCE_CHECKED` (Verified by analyst against DGFT/GACC/ROC portal)
5. `THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED`
6. `THIRD_PARTY_REPORT_SOURCE_CHECKED`
7. `EXPIRED`
8. `DISCREPANCY`
9. `NOT_APPLICABLE`

---

## 4. The 18 China Readiness Questions (Baseline v2.2 §6)

`GET /api/v1/assessments/criteria/` returns these 18 questions verbatim from Baseline v2.2 §6 (NEW-23), in the same wording as `frontend/src/lib/readiness/evaluation.ts`. Each item has: `id`, `question_text` (also `title`), `response` (the baseline's Response column) and machine `response_type`, `options` (for choice questions), `required` (`yes` / `conditional`) and `mandatory` (boolean), `in_submission_gate` (checked by `submit/`, §6.1), `evidence_rule` (also `description`) and `category` (UI grouping only). The response also carries `questionnaire_version: "2.2"`.

| ID | Question | Response | Required (§6) | In submission gate (§6.1) | Evidence and validation rule |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **CR-01** | What is the supplier legal name and registered Indian address? | Text | Yes | Yes | No evidence required at draft; identity document may be referenced. |
| **CR-02** | What is the supplier type and its relationship to the product? | Enum + text | Yes | Yes | If not manufacturer, record authorisation or supply relationship as self-declared or document received. |
| **CR-03** | What GSTIN applies? | Text / N/A | Conditional | No | Required when legally applicable. Syntax check only; no legal conclusion. |
| **CR-04** | What IEC applies to the proposed export? | Text / Unknown | Yes | Yes | Unknown permitted in draft; blocks Ready for Matching when export is proposed. |
| **CR-05** | Which countries or regions has the supplier exported to in the last three years? | List / None | Yes | No | Self-declaration is sufficient for MVP; optional document reference. |
| **CR-06** | What specific product, model, grade or variant is being assessed? | Linked product | Yes | Yes | Must link at least one Product record. |
| **CR-07** | What product category and declared HS code apply? | Enum + text | Yes | Yes | Category required. HS code may be Unknown and is never treated as customs confirmation. |
| **CR-08** | Are the technical specifications complete enough for buyer comparison? | Yes / No / Partial | Yes | Yes | No or Partial produces Information Required. |
| **CR-09** | What available capacity can be supplied and over what period? | Number + unit + period | Yes | Yes | All three values required; value must be greater than zero. |
| **CR-10** | What are the MOQ and declared lead time? | Number + unit + days | Yes | Yes | MOQ and lead time must be positive and use approved units. |
| **CR-11** | What indicative price, currency and price basis apply? | Amount + text / Unknown | Conditional | Yes | Required only when the buyer requirement includes price as mandatory. |
| **CR-12** | What packaging and shipping configuration is offered? | Text | Yes | Yes | Must state pack size and shipping unit. |
| **CR-13** | Which quality certificates, test reports or product documents are available? | Multi-select | Yes | Yes | None is allowed but must be explicit; each referenced item receives an evidence condition. |
| **CR-14** | Are any required documents expired, inconsistent or limited in scope? | Yes / No / Unknown | Yes | Yes | Yes requires a note and condition Expired or Discrepancy. |
| **CR-15** | What is known about China-specific product or market requirements? | Text / Unknown | Yes | Yes | A declaration only; no automatic regulatory or customs conclusion. |
| **CR-16** | Are English product information and Mandarin-ready fields available? | Status pair | Yes | Yes | Mandarin may be Not Available, Draft or Human Reviewed. Machine output alone is Draft. |
| **CR-17** | What logistics route, dispatch point and proposed Incoterm are available? | Text / Unknown | Yes | Yes | Unknown is allowed but may block a requirement with mandatory delivery terms. |
| **CR-18** | Has the contributor declared all known limitations and discrepancies? | Checkbox + text | Yes | Yes | Submission blocked until checked. Notes required when any limitation exists. |

> **APR-47 / NEW-44 & NEW-49 (decided 30 Dec 2026) + NEW-40 (31 Dec 2026):** `CR-05` remains optional at `submit/` and `submission-gate/` (§6.1 / `APR-07`), but `complete-review/` blocks `outcome: "ready_for_matching"` (`400 validation_error`, `field_errors.CR-05`) until `CR-05` is answered (`"None"` is valid); `information_required` and `not_currently_eligible` remain allowed. Similarly, `CR-14` evidence defects (`expired`, `discrepancy`, or `not_provided` on records linked to `CR-14`) block `ready_for_matching` regardless of whether `CR-14` is answered `"Yes"`, `"No"`, or `"Unknown"`, and `CR-14 == "Yes"` requires a reasoned audit resolution off `discrepancy` or `expired` via either `PATCH /api/v1/assessment-evidence/{id}/` or `POST /api/v1/evidence/{id}/verify/` (`not_provided` never clears CR-14; `information_required` and `not_currently_eligible` remain allowed). Under `NEW-40` (`APR-45`, `APR-48`), laboratory reports also count as expired at the readiness check when their linked `EvidenceItem.test_date` is older than 90 calendar days (measured to the check date), and any future `test_date` warns as invalid and blocks `CR-14`. Naming another record in the CR-14 answer does not clear an open discrepancy, but a renewed document linked to `CR-14` can replace an expired or missing one. If the answer names a record (`assessment_evidence_id` or `evidence_id`) that is not linked to `CR-14` on this assessment, `ready_for_matching` is refused with `field_errors.CR-14`: evidence of another criterion never counts for `CR-14`. Expired, future-dated or discrepant `AssessmentEvidence` items are flagged in `evidence_warnings`. A flag does not block by itself; its `message` says "blocks Ready for Matching" when the CR-14 gate blocks on that record, so do not title the list "non-blocking". Flags distinguish explicitly optional criteria (`CR-01`, `CR-05`: `mandatory: false`, `mandatory_status: "optional"`) from unmapped evidence awaiting `APR-14` (`mandatory: null`, `mandatory_status: "undetermined_pending_apr14"`).

## 5. Request & Response Payload Examples

### A. Create Assessment Draft
`POST /api/v1/assessments/`
```json
{
  "supplier": "e0b57116-c875-4fc1-a8bb-37d4554b7c12",
  "linked_products": [
    "f27a69cb-6ec8-49ee-848e-f182c814b727"
  ],
  "submission_notes": "Initial assessment for Organic Herbal extracts.",
  "answers": {
    "CR-01": { "response": "Himalayan Extracts Ltd", "notes": "Verified ROC" },
    "CR-04": { "response": "0512019988", "notes": "Active IEC" }
  }
}
```

### B. Response Structure
`GET /api/v1/assessments/{id}/`
```json
{
  "id": "b160b73c-23a1-4048-b39b-e8df9911e860",
  "supplier": "e0b57116-c875-4fc1-a8bb-37d4554b7c12",
  "supplier_name": "Himalayan Herbal Extracts Ltd",
  "linked_products": ["f27a69cb-6ec8-49ee-848e-f182c814b727"],
  "linked_product_details": [
    {
      "id": "f27a69cb-6ec8-49ee-848e-f182c814b727",
      "product_name": "Organic Ashwagandha Extract KSM-66",
      "category": "Agriculture and Food"
    }
  ],
  "questionnaire_version": "2.2",
  "workflow_state": "draft",
  "status": "draft",
  "state_display": "Draft",
  "readiness_outcome": null,
  "outcome": null,
  "outcome_display": null,
  "assigned_analyst": "466c4233-363b-4fa5-b475-52d2ba4b257e",
  "submitted_by": null,
  "reviewer": null,
  "answers": { ... },
  "submission_notes": "Initial assessment for Organic Herbal extracts.",
  "reviewer_notes": "",
  "information_request_notes": "",
  "version": 1,
  "completeness": 35,
  "evidence_items": [],
  "evidence_warnings": [],
  "created_by": "466c4233-363b-4fa5-b475-52d2ba4b257e",
  "created_at": "2026-11-19T14:30:00Z",
  "updated_at": "2026-11-19T14:35:00Z"
}
```

### C. Live Submission Gate Evaluation (Pre-check)
`GET /api/v1/assessments/{id}/submission-gate/`
```json
{
  "can_submit": false,
  "blocking_reasons": [
    "Mandatory criterion CR-06 must be answered.",
    "CR-18 China Readiness Assessment Limitation Confirmation must be explicitly confirmed."
  ],
  "evidence_warnings": [
    {
      "assessment_evidence_id": "2c845123-0000-0000-0000-000000000001",
      "criterion_id": "CR-05",
      "document_name": "export-history.pdf",
      "flag": "expired_evidence",
      "mandatory": false,
      "mandatory_status": "optional",
      "message": "Optional evidence 'export-history.pdf' on CR-05 is expired (flagged without blocking)."
    }
  ],
  "completeness": 88,
  "workflow_state": "draft"
}
```

### D. Submit Assessment
`POST /api/v1/assessments/{id}/submit/`
```json
{
  "submission_notes": "All 18 compliance criteria completed and verified."
}
```

### D2. Start Review (Reviewer)
`POST /api/v1/assessments/{id}/start-review/` with an empty body. Allowed only from `submitted`.

Invalid source state returns 400:
```json
{
  "code": "invalid_transition",
  "message": "Cannot start review in state 'Draft'. Assessment must be in 'Submitted'.",
  "field_errors": {},
  "correlation_id": "..."
}
```
`request-information/` and `complete-review/` return the same `invalid_transition` shape unless the assessment is `under_review`.

### E. Request More Information (Reviewer)
`POST /api/v1/assessments/{id}/request-information/`
```json
{
  "request_notes": "Please provide Chinese packaging layout showing GB 7718 nutrition declaration."
}
```

### F. Complete Review (Reviewer Final Outcome)
`POST /api/v1/assessments/{id}/complete-review/`
```json
{
  "readiness_outcome": "ready_for_matching",
  "reviewer_notes": "GACC registration verified on single window portal. Ready for buyer matching."
}
```

---

## 6. TypeScript Types for Frontend (`src/lib/api/types.ts`)

```typescript
export type WorkflowState =
  | 'draft'
  | 'submitted'
  | 'under_review'
  | 'information_required'
  | 'review_complete'
  | 'archived';

export type ReadinessOutcome =
  | 'ready_for_matching'
  | 'information_required'
  | 'not_currently_eligible';

export type EvidenceCondition =
  | 'not_provided'
  | 'self_declared'
  | 'document_received_unverified'
  | 'official_source_checked'
  | 'third_party_report_received_unverified'
  | 'third_party_report_source_checked'
  | 'expired'
  | 'discrepancy'
  | 'not_applicable';

export interface AssessmentEvidence {
  id: string;
  assessment: string;
  criterion_id: string;
  document_name: string;
  evidence_condition: EvidenceCondition;
  condition_display: string;
  issuer_source: string;
  reference_number: string;
  issue_date?: string | null;
  expiry_date?: string | null;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface LinkedProductSummary {
  id: string;
  product_name: string;
  category: string;
}

export interface ReadinessAssessment {
  id: string;
  supplier: string;
  supplier_name: string;
  linked_products: string[];
  linked_product_details: LinkedProductSummary[];
  questionnaire_version: string;
  workflow_state: WorkflowState;
  status: string; // Read-only alias of workflow_state
  state_display: string;
  readiness_outcome: ReadinessOutcome | null;
  outcome: string | null; // Read-only alias of readiness_outcome
  outcome_display: string | null;
  assigned_analyst?: string | null;
  submitted_by?: string | null;
  reviewer?: string | null;
  answers: Record<string, { response: string; notes?: string; evidence_reference?: string } | string>;
  submission_notes: string;
  reviewer_notes: string;
  information_request_notes: string;
  version: number;
  completeness: number; // 0 to 100
  evidence_items: AssessmentEvidence[];
  evidence_warnings: Array<{
    assessment_evidence_id: string;
    criterion_id: string;
    document_name: string;
    flag: "expired_evidence" | "evidence_discrepancy";
    mandatory: boolean | null;
    mandatory_status: "optional" | "undetermined_pending_apr14";
    message: string;
  }>;
  created_by?: string | null;
  created_at: string;
  updated_at: string;
}
```

---

## 7. Troubleshooting & Frontend Tips

1. **CSRF & Cookie Protection:**  
   Next.js fetches must include credentials (`credentials: 'include'`) and send the `X-CSRFToken` header for all `POST`, `PATCH`, and `PUT` calls.
2. **Workflow Sequence:**  
   `draft` →(`submit/`)→ `submitted` →(`start-review/`)→ `under_review` →(`request-information/`)→ `information_required` →(`submit/`)→ `submitted`, or `under_review` →(`complete-review/`)→ `review_complete`. Each transition writes an audit event with a `workflow_state` before/after diff.
3. **Optimistic Locking:**  
   Always submit the current `version` integer when sending `PATCH` updates. If another user edited the assessment concurrently, the backend will respond with HTTP 409 Conflict.
4. **Submission Gate Validation:**  
   Use `/submission-gate/` to display real-time feedback (e.g., an alert banner with remaining criteria) so the user doesn't hit a submission error unexpectedly.
5. **Locked After Submission (NEW-24, v2.2 §8.1):**  
   `PATCH`/`PUT` on an assessment works only in `draft` and `information_required`. In `submitted`, `under_review`, `review_complete` or `archived` it returns **400** `invalid_transition` and nothing changes. Disable the edit form outside those two states.
6. **Evidence Condition Changes Need a Reason (NEW-25, v2.2 §7.1):**  
   When `PATCH /api/v1/assessment-evidence/{id}/` changes `evidence_condition`, send `change_reason` (text). Without it the API returns **400** with `field_errors.change_reason`. Every evidence change writes an audit event (the reason is stored there, not on the record). Evidence cannot be deleted (**405**).
7. **CSRF Errors (ISSUE-011):**  
   A signed-in request without a valid `X-CSRFToken` now returns **403** `csrf_failed` (not `permission_denied`), so the client's refresh-and-retry applies.
