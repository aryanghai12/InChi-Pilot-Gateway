# Frontend Integration Guide — Module M7 (Dispositions) and NEW-28 (Confirmed Evidence Failure)

**Author:** Abhishek Kumar (Backend & Access Control)  
**Target:** Priyanka Singh (Frontend Web & Client Integration)  
**Status:** Implemented in backend (`backend/apps/matching/views.py`, `serializers.py`, `urls.py`; `backend/apps/registry/views.py`, `serializers.py`). Role access is **UNAPPROVED** in `policy.py` (`disposition`, `evidence.confirm_failure`; D-09). Outcome values are provisional (D-06).  
**Base URLs:** `/api/v1/matching/dispositions/` and `/api/v1/evidence/{id}/confirm-failure/`  
**Contract:** `docs/api/openapi.yaml`. Run `npm run generate-types` to refresh `src/lib/api/schema.d.ts`.  
**Automated tests:** `backend/apps/matching/tests/test_dispositions_api.py`, `backend/apps/registry/tests/test_confirm_failure_api.py`, `backend/apps/matching/tests/test_confirmed_failure_flow.py`

---

## 1. What the APIs do

**Dispositions (M7).** A disposition is a person's decision on one evaluated candidate (one `MatchResult` in one match run).

- Only a **Reviewer** can record one (M7-AC1). Every role can read them.
- The reason is **mandatory** (M7-AC2). Actor, time, outcome, reason, run ID and result ID are stored and audited.
- **`ACCEPT_FOR_FOLLOW_UP` only for an `ELIGIBLE` result** (M7-AC5). `HOLD_FOR_INFORMATION` and `REJECT` are allowed for any result.
- A result of a **failed run** (D-26) cannot get a disposition.
- **History is never overwritten** (v2.2 AC-21). A change of mind is a **new** disposition: it gets the next `version` and its `supersedes` points to the previous one. There is no edit or delete.
- The system **never** records a disposition on its own (M7-AC4). A new run's results all have `current_disposition: null`.

**Confirmed evidence failure (NEW-28, BNCS CFG-01 / CFG-02).** Missing, expired, discrepant or unverified mandatory evidence makes a match result **Unknown** (`INFORMATION_REQUIRED`), never Fail, unless a Reviewer records an objective confirmed failure.

- Only a **Reviewer** can record one, on one evidence item, for one **structured** evidence criterion, with a mandatory reason.
- The next match run sends it to the engine. That evidence criterion then gives **FAIL**, so the candidate becomes **`NOT_ELIGIBLE`**, and the finding shows the reason and the audit event ID. If the evidence later satisfies the criterion (for example after an official source check), it passes again.
- Free text and non-evidence criteria are refused (CFG-02): something the engine cannot interpret never becomes a confirmed failure.
- The record is append-only.

## 2. Endpoints

| Method | Path | Who (UNAPPROVED, D-09) | Success |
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
| `outcome` | Required. `ACCEPT_FOR_FOLLOW_UP` (label "Accept for Follow-up"), `HOLD_FOR_INFORMATION` ("Hold for Information") or `REJECT` ("Reject"). Provisional D-06 values. |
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
| 400 | `validation_error` | `field_errors.outcome`: unknown outcome, **or Accept on a result that is not `ELIGIBLE`** (M7-AC5) | The message; offer Hold or Reject |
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
  "criterion_id": "BUY-022",
  "reason": "Issuing authority register shows this certificate number was revoked."
}
```

| Field | Rules |
|---|---|
| `criterion_id` | Required. A structured ID: letters, digits and `_ . : -` only, no spaces, starts and ends with a letter or digit, at most 100 characters. Valid: `BUY-022`, `CR-07`, `ISO_9001`, `REQUIRED_EVIDENCE:ISO_9001`. Refused: free text (`"certificate looks wrong"`), and the engine's non-evidence criteria `product_category`, `category_code`, `origin_country`, `supplier_country`, `moq`, `capacity`, `lead_time`, `price_min`, `price_max`, `requested_quantity_vs_capacity`, `requested_quantity_vs_moq`, `max_lead_time`, `target_price_max` and anything starting `spec.`, `export.` or `language.` (CFG-02). |
| `reason` | Required. Trimmed; blank is rejected; at most **255** characters (the engine's limit). |

The evidence item must have a document type; otherwise 400 `field_errors.document_type`.

**201 response**

```json
{
  "id": "failure-uuid",
  "evidence_item": "evidence-uuid",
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
| 400 | `validation_error` | `field_errors.criterion_id`, `field_errors.reason` or `field_errors.document_type` as above |
| 401 | `not_authenticated` | No session |
| 403 | `permission_denied` | Commercial Analyst or Platform Admin |
| 404 | `not_found` | Unknown evidence item |

The confirmation does **not** change existing runs (they are snapshots). Start a new match run to see the candidate become `NOT_ELIGIBLE`; the evidence finding then reads "a Reviewer confirmed a failure (<reason>; audit event <id>)".

## 6. Tips

- Show the **Record disposition** control only to Reviewers (`/api/v1/auth/me/` role `reviewer`), and offer **Accept for Follow-up** only on `ELIGIBLE` results. The backend checks both again.
- Ask for confirmation before submitting a disposition or a confirmed failure (MVP_FEATURES M7).
- Disable the submit button while the POST is in flight to avoid duplicate versions.
- Always send `X-CSRFToken` on POST (`apiFetch` does this).

## 7. Known limitations

- **Roles and labels are UNAPPROVED.** The deciding role (D-09, five roles under D-22) and the outcome labels (D-06) may change.
- **A confirmed failure applies to the evidence type, not one requirement.** The engine contract (0.4.0) attaches it to the evidence item, so any later run whose mandatory evidence criterion needs that document type gets Fail for that candidate, unless the evidence satisfies the criterion. `criterion_id` is stored for traceability; the engine does not use it.
- A confirmed failure cannot be withdrawn through the API (append-only). Record new, satisfying evidence instead.
- The opportunity created from an accepted disposition (M8) is not built (scope pending D-24).
