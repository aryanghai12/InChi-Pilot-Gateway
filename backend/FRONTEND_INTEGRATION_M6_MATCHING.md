# Frontend Integration Guide — Module M6 (Match Runs and Retry)

**Author:** Abhishek Kumar (Backend & Access Control)  
**Target:** Priyanka Singh (Frontend Web & Client Integration)  
**Status:** Implemented in backend (`backend/apps/matching/views.py`, `serializers.py`, `urls.py`). Role access follows the approved matrix in `policy.py` (`match_run`; D-09, APR-02).  
**Base URL:** `/api/v1/matching/runs/`  
**Contract:** `docs/api/openapi.yaml`. Run `npm run generate-types` to refresh `src/lib/api/schema.d.ts`.  
**Automated tests:** `backend/apps/matching/tests/test_api.py`

---

## 1. What the API does

- Runs the **Baseline v2.2 deterministic rules engine** (D-21) for one buyer requirement against every candidate product, and stores the run. There are **no scores, ranks, weights or percentages**. Each evaluated candidate has one eligibility result: `ELIGIBLE`, `INFORMATION_REQUIRED` or `NOT_ELIGIBLE`.
- Only a requirement with status **Ready for Matching** in the active category (**Agriculture & Food**) can be run (v2.2 AC-12, v1.3-C2/C4). Anything else is a 400 and **no run is created**.
- Candidates that may not be evaluated are listed in `excluded_candidates` with a reason. They get **no** eligibility result (CFG-05 prefilter, v1.3-C1/C4, NEW-31).
- If the engine fails, the run is **stored as `failed`** (D-26): no results, a safe message and an error reference. There is no fallback engine and nothing is decided. An authorised user can **retry**, which creates a new, independent run.
- Runs are immutable snapshots (AC-21). There is no edit or delete.
- Dispositions (M7) have their own endpoint, `/api/v1/matching/dispositions/` ([FRONTEND_INTEGRATION_M7_DISPOSITIONS_NEW28.md](FRONTEND_INTEGRATION_M7_DISPOSITIONS_NEW28.md)). Each result in a run shows its latest one as `current_disposition` (null until a Reviewer decides) and `disposition_count`.

## 2. Endpoints

| Method | Path | Who (D-09, APR-02) | Success |
|---|---|---|---|
| `GET` | `/api/v1/matching/runs/` | Platform Admin, Commercial Analyst, Reviewer | 200, paginated list, newest first |
| `GET` | `/api/v1/matching/runs/{id}/` | all three roles | 200, one run |
| `POST` | `/api/v1/matching/runs/` | Commercial Analyst, Reviewer | **201**, the stored run (completed **or** failed) |
| `POST` | `/api/v1/matching/runs/{id}/retry/` | Commercial Analyst, Reviewer | **201**, a **new** stored run |
| `PUT` / `PATCH` / `DELETE` | any | — | 405 |

### List filters

| Parameter | Meaning | Invalid value |
|---|---|---|
| `requirement_id` | Runs for one requirement (UUID) | 400, `field_errors.requirement_id` |
| `status` | `completed` or `failed` (case-insensitive) | 400, `field_errors.status` |

The list is paginated (`count`, `next`, `previous`, `results`, 25 per page). **The latest run for a requirement** is `results[0]` of `GET /api/v1/matching/runs/?requirement_id=<id>`. An empty `results` means "no run yet". It is not a 404.

## 3. Start a run

```http
POST /api/v1/matching/runs/
Content-Type: application/json
X-CSRFToken: <token>

{ "requirement_id": "30000000-0000-4000-8000-000000000001", "version": 2 }
```

- `requirement_id` (required, UUID).
- `version` (optional): the requirement `version` the user is looking at. If the requirement has changed since, the API returns **409 `conflict`** and creates no run. Refresh and try again.

### Error responses (standard envelope: `code`, `message`, `field_errors`, `correlation_id`)

| Status | `code` | When | Run created? |
|---|---|---|---|
| 400 | `validation_error` | Bad input, **or** the requirement cannot be matched: not Ready for Matching, readiness blockers, or a Phase 2 category. The reason is in `field_errors.requirement_id`. | No |
| 401 | `not_authenticated` | No session | No |
| 403 | `permission_denied` | Role may not run matching (e.g. Platform Admin) | No |
| 404 | `not_found` | Unknown requirement (or unknown run on retry) | No |
| 409 | `conflict` | `version` is stale | No |

## 4. Run response (201 on POST, 200 on GET)

```json
{
  "id": "5d0c...e1",
  "run_id": "5d0c...e1",
  "requirement_id": "30000000-0000-4000-8000-000000000001",
  "requirement_title": "Synthetic cumin seeds",
  "requirement_version": 2,
  "requirement_snapshot": { "id": "ver-uuid", "version": 2, "content": { "...": "..." }, "created_at": "2026-12-18T09:50:00Z" },
  "status": "completed",
  "engine": "deterministic_rules",
  "rules_version": "v2.2-rules-r8",
  "contract_version": "0.8.0",
  "dictionary_version": "",
  "evaluation_date": "2026-12-18",
  "supplier_status_mapping_version": "mvp-supplier-status-v1",
  "actor": "user-uuid",
  "correlation_id": "c0ffee...",
  "started_at": "2026-12-18T10:00:00Z",
  "finished_at": "2026-12-18T10:00:01Z",
  "candidates_submitted": 1,
  "candidates_eligible": 1,
  "candidates_information_required": 0,
  "candidates_not_eligible": 0,
  "candidates_not_included": 1,
  "input_versions": [
    { "candidate_id": "product-uuid", "supplier_id": "supplier-uuid", "supplier_version": 1,
      "product_version": 1, "assessment_id": "assessment-uuid", "assessment_version": 3 }
  ],
  "excluded_candidates": [
    { "candidate_id": "product-uuid-2", "supplier_id": "supplier-uuid-2",
      "reason_code": "no_review_complete_assessment",
      "detail": "No Review Complete readiness assessment is linked to this product." }
  ],
  "run_warnings": [],
  "error_code": "",
  "error_message": "",
  "error_reference": "",
  "results": [
    {
      "id": "result-uuid",
      "candidate_id": "product-uuid",
      "supplier_id": "supplier-uuid",
      "supplier_version": 1,
      "supplier_snapshot": { "id": "sup-ver-uuid", "version": 1, "content": { "...": "..." }, "created_at": "2026-12-18T09:30:00Z" },
      "product_version": 1,
      "product_snapshot": { "id": "prod-ver-uuid", "version": 1, "content": { "...": "..." }, "created_at": "2026-12-18T09:35:00Z" },
      "evidence_snapshot": [ { "id": "evidence-uuid", "document_type": "LAB_REPORT", "test_date": "2026-12-01", "lot_number": "LOT-001", "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED" } ],
      "assessment_id": "assessment-uuid",
      "assessment_version": 3,
      "readiness_outcome": "ready_for_matching",
      "eligibility_result": "ELIGIBLE",
      "mandatory_findings": [
        { "rule": "CATEGORY_FIT", "criterion_key": "category_code", "outcome": "PASS", "reason_code": null, "detail": "..." }
      ],
      "preferences_evaluated": true,
      "preference_findings": [ { "preference_key": "free_text_1", "outcome": "UNKNOWN", "detail": "..." } ],
      "preferences_met": 0,
      "preferences_total": 1,
      "explanation": ["Result ELIGIBLE: all 2 mandatory criteria passed."],
      "warnings": [ { "flag": "missing_value", "field": "lead_time_days", "message": "..." } ],
      "current_disposition": null,
      "disposition_count": 0
    }
  ]
}
```

### A failed run (D-26)

A failed run comes back with **201** too. Show it as a failure, not as "no matches":

```json
{
  "status": "failed",
  "results": [],
  "candidates_eligible": 0,
  "error_code": "matching_engine_unavailable",
  "error_message": "Matching could not be completed, so no results were produced. Nothing has been decided. An authorised user can retry; quote the error reference if the problem persists.",
  "error_reference": "MRD-1A2B3C4D5E6F7A8B9C0D"
}
```

Show `error_message` and `error_reference` as they are, and offer **Retry** to Analysts and Reviewers. `error_code` is a fixed code (`matching_engine_unavailable`, `matching_engine_timeout`, `matching_engine_rejected` or `matching_engine_error`); it never contains internal details.

### `excluded_candidates` reason codes

| `reason_code` | Meaning |
|---|---|
| `supplier_not_active` | Supplier is not Complete/Active (v1.3-C5 mapping) |
| `product_archived` | Product is archived |
| `no_review_complete_assessment` | No Review Complete assessment is linked to **this product** (v1.3-C1) |
| `assessment_not_ready_for_matching` | The product's latest Review Complete assessment is not Ready for Matching |
| `category_not_active` | Phase 2 category, not evaluated (v1.3-C4) |

Show these as "Not included", with the `detail`. Never as "Not eligible".

## 5. Retry (D-26)

```http
POST /api/v1/matching/runs/{id}/retry/
{ "version": 2 }
```

`version` is optional and works as in section 3. The retry runs the **same requirement** again with the same checks and returns a **new** run (new `id`). The original run is not changed. Refresh the run list for the requirement after a retry.

## 6. Mapping from the current `types.ts` `MatchRun`

`frontend/src/lib/api/types.ts` and `matching/page.tsx` were written before the API existed. The backend shape differs:

| Current frontend field | Backend field |
|---|---|
| `run_id` | `run_id` (same value as `id`) |
| `requirement_id`, `requirement_title`, `requirement_version` | same names |
| `criteria_version` | `rules_version` |
| `status: "completed" \| "in_progress" \| "failed"` | `"completed" \| "failed"` only (runs are synchronous) |
| `created_at` | `started_at` / `finished_at` |
| `total_candidates` | `candidates_submitted` |
| `eligible_count` | `candidates_eligible` |
| `insufficient_data_count` | `candidates_information_required` |
| `excluded_count` | `candidates_not_included` (not evaluated); `candidates_not_eligible` is a separate count |
| `ranked`, `insufficient_data`, `excluded` | `results` filtered by `eligibility_result`, plus `excluded_candidates`. **Do not rank or sort by score**: keep the order returned (neutral, D-21) |
| `GET ...?requirement_id=` returning one run | returns a **paginated list**; use `results[0]` |

## 7. Tips

- Always send `X-CSRFToken` on POST (`apiFetch` does this).
- Disable **Run matching** unless the requirement status is `ready_for_matching`. The backend checks again and returns 400 with the reason.
- A run can take a few seconds. Disable the button while the POST is in flight to avoid duplicate runs.
- Seeded demo runs (ISSUE-029) have `engine: "issue_029_synthetic_fixture"` and a `run_warnings` entry. Label them as synthetic fixtures.
