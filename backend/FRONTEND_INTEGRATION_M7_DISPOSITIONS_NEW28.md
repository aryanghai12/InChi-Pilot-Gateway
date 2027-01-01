# Frontend Integration Guide — Module M7 (Dispositions) and NEW-28 (Confirmed Evidence Failure)

**Author:** Abhishek Kumar (Backend & Access Control)  
**Target:** Priyanka Singh (Frontend Web & Client Integration)  
**Status:** Implemented in backend (`backend/apps/matching/views.py`, `serializers.py`, `urls.py`; `backend/apps/registry/views.py`, `serializers.py`). Role access follows the approved matrix in `policy.py` (D-09, APR-02; Reviewer-only disposition, APR-03). The outcome codes are decided (D-06).  
**Base URLs:** `/api/v1/matching/dispositions/` and `/api/v1/evidence/{id}/confirm-failure/`  
**Contract:** `docs/api/openapi.yaml`. Run `npm run generate-types` to refresh `src/lib/api/schema.d.ts`.  
**Automated tests:** `backend/apps/matching/tests/test_dispositions_api.py`, `backend/apps/registry/tests/test_confirm_failure_api.py`, `backend/apps/matching/tests/test_confirmed_failure_flow.py`

---

## 1. What the APIs do

**Dispositions (M7).** A disposition is a person's decision on one evaluated candidate (one `MatchResult` in one match run).

- Only a **Reviewer** can record one (M7-AC1). Every role can read them.
- The reason is **mandatory** (M7-AC2). Actor, time, outcome, reason, run ID and result ID are stored and audited.
- **`ACCEPT_FOR_FOLLOW_UP` only for a current `ELIGIBLE` result** (M7-AC5, APR-20): the candidate must be `ELIGIBLE` and the buyer requirement, supplier, product, readiness assessment, supporting evidence (items, assessment links, and in-scope confirmed failures) and matching rules must all still match the versions evaluated in the run. Otherwise Accept returns `400` and asks for a new match run. `HOLD_FOR_INFORMATION` and `REJECT` stay allowed for any completed result.
- A result of a **failed run** (D-26) cannot get a disposition.
- **History is never overwritten** (v2.2 AC-21). A change of mind is a **new** disposition: it gets the next `version` and its `supersedes` points to the previous one. There is no edit or delete.
- The system **never** records a disposition on its own (M7-AC4). A new run's results all have `current_disposition: null`.

**Confirmed evidence failure (NEW-28, BNCS CFG-01 / CFG-02).** Missing, expired, discrepant or unverified mandatory evidence makes a match result **Unknown** (`INFORMATION_REQUIRED`), never Fail, unless a Reviewer records an objective confirmed failure.

- Only a **Reviewer** can record one, on one evidence item, for **one named buyer requirement** (`requirement_id`) and one **structured** evidence criterion, with a mandatory reason (APR-43, NEW-39).
- It applies **only to that requirement**. Another requirement needs its own confirmation.
- **The failure stays with that evidence record** (APR-43, clarified 25 Dec 2026). It does not end on expiry, when the dates are corrected, or after an official source check: a document with a confirmed failure can no longer satisfy the criterion. A renewed or re-issued document must be added as a **new** evidence record, which is assessed on its own.
- In the next match run of that requirement, the result for that evidence type is **FAIL** (so the candidate becomes **`NOT_ELIGIBLE`**) only when **every** document of that type has a confirmed failure in scope. If another document satisfies the criterion, it passes; otherwise it stays Unknown. The finding shows the reason and the audit event ID (rules `v2.2-rules-r4` and later).
- Free text and non-evidence criteria are refused (CFG-02): something the engine cannot interpret never becomes a confirmed failure.
- The record is append-only.

## 2. Endpoints

| Method | Path | Who (D-09, APR-02 / APR-03) | Success |
|---|---|---|---|
| `GET` | `/api/v1/matching/dispositions/` | Platform Admin, Commercial Analyst, Reviewer | 200, paginated list, newest first |
| `GET` | `/api/v1/matching/dispositions/{id}/` | all three roles | 200, one disposition |
| `POST` | `/api/v1/matching/dispositions/` | **Reviewer only** | **201**, the stored disposition |
| `PUT` / `PATCH` / `DELETE` | `/api/v1/matching/dispositions/{id}/` | — | 405 |
| `POST` | `/api/v1/evidence/{id}/confirm-failure/` | **Reviewer only** | **201**, the stored confirmed failure |
| `GET` | `/api/v1/evidence/{id}/confirmed-failures/` | all three roles | 200, array (not paginated), newest first |

`/api/v1/dispositions/` (without `matching/`) does not exist and returns a JSON 404.

### Disposition list filters

| Parameter | Meaning | Invalid value |
|---|---|---|
| `match_result_id` | One evaluated candidate (UUID) | 400, `field_errors.match_result_id` |
| `match_run_id` | One match run (UUID) | 400, `field_errors.match_run_id` |
| `requirement_id` | One buyer requirement (UUID) | 400, `field_errors.requirement_id` |
| `outcome` | `ACCEPT_FOR_FOLLOW_UP`, `HOLD_FOR_INFORMATION` or `REJECT` (case-insensitive) | 400, `field_errors.outcome` |

The list is paginated (`count`, `next`, `previous`, `results`, 25 per page).

## 3. Record a disposition

```http
POST /api/v1/matching/dispositions/
X-CSRFToken: <csrftoken cookie>
Content-Type: application/json

{
  "match_result": "result-uuid",
  "outcome": "ACCEPT_FOR_FOLLOW_UP",
  "reason": "Meets every mandatory rule; buyer asked for samples."
}
```

| Field | Rules |
|---|---|
| `match_result` | Required. The `id` of a result in `GET /api/v1/matching/runs/{id}/` → `results[]`. |
| `outcome` | Required. `ACCEPT_FOR_FOLLOW_UP` (label "Accept for Follow-up"), `HOLD_FOR_INFORMATION` ("Hold for Information") or `REJECT` ("Reject"). Decided D-06 codes. |
| `reason` | Required. Leading and trailing spaces are trimmed; blank or whitespace only is rejected. |

**201 response**

```json
{
  "id": "disposition-uuid",
  "match_result": "result-uuid",
  "match_run_id": "run-uuid",
  "candidate_id": "product-uuid",
  "requirement_id": "requirement-uuid",
  "outcome": "ACCEPT_FOR_FOLLOW_UP",
  "outcome_label": "Accept for Follow-up",
  "reason": "Meets every mandatory rule; buyer asked for samples.",
  "actor": "user-uuid",
  "actor_email": "reviewer@example.test",
  "version": 1,
  "supersedes": null,
  "created_at": "2026-12-20T10:15:00Z"
}
```

A second disposition on the same result returns `"version": 2` and `"supersedes": "<id of version 1>"`.

### Error responses (standard envelope: `code`, `message`, `field_errors`, `correlation_id`)

| Status | `code` | When | Show |
|---|---|---|---|
| 400 | `validation_error` | `field_errors.reason`: blank reason | "A reason is required." |
| 400 | `validation_error` | `field_errors.outcome`: unknown outcome, Accept on a result that is not `ELIGIBLE` (M7-AC5), **or Accept when inputs or rules changed since the run** (APR-20, NEW-52) | Show `field_errors.outcome`; run matching again before accepting, or offer Hold / Reject |
| 400 | `validation_error` | `field_errors.match_result`: unknown result, or a result of a failed run (D-26) | The message |
| 401 | `not_authenticated` | No session | Log out (existing `apiFetch` behaviour) |
| 403 | `permission_denied` | Commercial Analyst or Platform Admin tried to POST | Access-denied state; keep the session |
| 405 | `method_not_allowed` | PUT, PATCH or DELETE | Never send these |
| 409 | `conflict` | Another disposition on the same result was saved at the same moment | Reload the result and let the user decide again |

**Show success only after the 201** (M7-AC3). On any error, the result must not look accepted.

## 4. `current_disposition` on match-run results

`GET /api/v1/matching/runs/` and `/{id}/` now include two read-only fields on each item of `results[]`. All the M6 fields are unchanged.

```json
{
  "id": "result-uuid",
  "eligibility_result": "ELIGIBLE",
  "...": "M6 fields as before",
  "current_disposition": {
    "id": "disposition-uuid",
    "outcome": "HOLD_FOR_INFORMATION",
    "outcome_label": "Hold for Information",
    "version": 2,
    "supersedes": "previous-disposition-uuid",
    "reason": "Waiting for the latest certificate.",
    "actor_email": "reviewer@example.test",
    "created_at": "2026-12-20T10:20:00Z",
    "match_result": "result-uuid",
    "match_run_id": "run-uuid",
    "candidate_id": "product-uuid",
    "requirement_id": "requirement-uuid",
    "actor": "user-uuid"
  },
  "disposition_count": 2
}
```

- `current_disposition` is the **latest version**, or `null` when no one has decided yet. Show `null` as "Pending" (not an outcome).
- For the full history of one candidate: `GET /api/v1/matching/dispositions/?match_result_id=<result id>` (newest first).

## 5. Confirm an evidence failure (NEW-28)

```http
POST /api/v1/evidence/{evidence_id}/confirm-failure/
X-CSRFToken: <csrftoken cookie>
Content-Type: application/json

{
  "requirement_id": "requirement-uuid",
  "criterion_id": "BUY-022",
  "reason": "Issuing authority register shows this certificate number was revoked.",
  "lot_number": "LOT-001"
}
```

| Field | Rules |
|---|---|
| `criterion_id` | Required. A structured ID: letters, digits and `_ . : -` only, no spaces, starts and ends with a letter or digit, at most 100 characters. Valid: `BUY-022`, `CR-07`, `ISO_9001`, `REQUIRED_EVIDENCE:ISO_9001`. Refused: free text (`"certificate looks wrong"`), and the engine's non-evidence criteria `product_category`, `category_code`, `origin_country`, `supplier_country`, `moq`, `capacity`, `lead_time`, `price_min`, `price_max`, `requested_quantity_vs_capacity`, `requested_quantity_vs_moq`, `max_lead_time`, `target_price_max` and anything starting `spec.`, `export.` or `language.` (CFG-02). |
| `requirement_id` | **Required** (APR-43, NEW-39). The buyer requirement the failure applies to. It must ask for this evidence's document type as **mandatory** evidence; otherwise 400 `field_errors.requirement_id`. Other requirements are not affected. |
| `reason` | Required. Trimmed; blank is rejected; at most **255** characters (the engine's limit). |
| `lot_number` | Optional (NEW-40, APR-43). The evidence item's recorded `lot_number` is always the one stored. If sent, it must match it (400 `field_errors.lot_number`), also when the evidence states no lot: record the lot on the evidence first. After the confirmation, that evidence item's `lot_number` cannot be changed (`PATCH /evidence/{id}/` gives 400 `field_errors.lot_number`); add the other report as a new evidence record. |

The evidence item must have a document type; otherwise 400 `field_errors.document_type`.

**201 response**

```json
{
  "id": "failure-uuid",
  "evidence_item": "evidence-uuid",
  "requirement": "requirement-uuid",
  "subject_type": "product",
  "subject_id": "product-uuid",
  "issue_date": "2026-06-01",
  "expiry_date": "2027-05-31",
  "lot_number": "LOT-001",
  "criterion_id": "BUY-022",
  "reviewer": "user-uuid",
  "reviewer_email": "reviewer@example.test",
  "reason": "Issuing authority register shows this certificate number was revoked.",
  "audit_event_id": "audit-event-uuid",
  "confirmed_at": "2026-12-20T10:30:00Z"
}
```

| Status | `code` | When |
|---|---|---|
| 400 | `validation_error` | `field_errors.requirement_id`, `field_errors.criterion_id`, `field_errors.reason` or `field_errors.document_type` as above |
| 401 | `not_authenticated` | No session |
| 403 | `permission_denied` | Commercial Analyst or Platform Admin |
| 404 | `not_found` | Unknown evidence item |

`subject_type`, `subject_id`, `issue_date` and `expiry_date` record the evidence as it was when the failure was confirmed. The failure keeps applying to that requirement while the evidence stays linked to the same supplier or product; changing the dates does not end it. A failure stored before NEW-39 has `requirement: null` and no longer applies to any run.

The confirmation does **not** change existing runs (they are snapshots). Start a new match run of that requirement to see the effect; the evidence finding then shows the Reviewer's reason and the audit event ID.

**Screen text:** where a Reviewer confirms a failure or a user edits evidence dates, say that a renewed document is added as a new evidence record (APR-43).

## 6. Tips

- Show the **Record disposition** control only to Reviewers (`/api/v1/auth/me/` role `reviewer`), and offer **Accept for Follow-up** only on current `ELIGIBLE` results. The backend checks role, eligibility, and input/rule currency on POST (APR-20); if an input changed since the run, prompt the user to run matching again (Hold and Reject remain available).
- Ask for confirmation before submitting a disposition or a confirmed failure (MVP_FEATURES M7).
- Disable the submit button while the POST is in flight to avoid duplicate versions.
- Always send `X-CSRFToken` on POST (`apiFetch` does this).

## 7. Known limitations

- The three roles and the matrix are approved as built (D-22, D-09: APR-01, APR-02); the disposition `Superseded` state from D-06 is not built.
- A confirmed failure cannot be withdrawn through the API (append-only). Add the renewed document as a new evidence record instead.
- `lot_number` is recorded in the evidence item and confirmed-failure scope APIs (`NEW-40`); the engine applies the 90-day and lot rules since rules `v2.2-rules-r7` (PR #210).
- The opportunity created from an accepted disposition (M8) is not built (scope pending D-24).
