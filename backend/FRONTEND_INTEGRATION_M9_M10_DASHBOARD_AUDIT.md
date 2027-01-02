# Frontend Integration Guide — Modules M9 (Dashboard) & M10 (Audit History)

**Author:** Abhishek Kumar (Backend & Access Control)  
**Target:** Priyanka Singh (Frontend Web & Client Integration)  
**Status:** Implemented in backend (`backend/apps/dashboard/`, `backend/apps/audit/`). Metric definitions follow D-08 (SCR-01; readiness count APR-17); role access follows the approved matrix (D-09, APR-02).  
**Base URLs:** `/api/v1/dashboard/summary/`, `/api/v1/audit/events/`  
**Contract:** `docs/api/openapi.yaml` (regenerated 29 Nov 2026). Run `npm run generate-types` to refresh `src/lib/api/schema.d.ts`.  
**Automated Tests:** `apps/dashboard/tests/test_dashboard.py` (19) and `apps/audit/tests/test_audit_api.py` (18), both run in CI on PostgreSQL

---

## 1. Overview & Architecture Alignment

- **M9 Dashboard (IF-07, Baseline v2.2 SCR-01):** one read-only endpoint returning current-state counts and a bounded work queue. Every figure is a live query; an empty database returns zeros and an empty queue (M9-AC3).
- **M10 Audit History (IF-06 read side, SCR-07):** a read-only list and detail of append-only audit events, newest first, with filters and search. There is no create, update or delete path (M10-AC2). What each role sees is scoped on the server (section 4B).

### Baseline v2.2 SCR-01 exclusions (Adrika, 29 Nov 2026)

The dashboard API **does not return**, and the UI must not show or compute:

| Removed from the UI | Reason |
|---|---|
| `average_readiness` / any readiness % | v2.2 §1: readiness output is categorical; no numeric readiness score. |
| `% Match`, `active_matches`, `recent_matches` scores | v2.2 §9.4: no confidence percentage; matching (M6) has no API yet. |
| `open_opportunities` | Opportunities (M8) are pending D-24. |

Show `readiness_outcomes` as three labelled counts instead. Show `readiness_outcomes_history` apart from them, with its own label (section 3B).

---

## 2. API Endpoints Reference

| Method | Endpoint | Description | Allowed roles | Other responses |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/dashboard/summary/` | Counts and work queue | Admin, Analyst, Reviewer | 401 anonymous; 405 for any write method |
| `GET` | `/api/v1/audit/events/` | Paginated audit events, newest first | Admin (all events); Analyst and Reviewer (business-record events only) | 401 anonymous; 400 bad date |
| `GET` | `/api/v1/audit/events/{id}/` | One audit event | Admin (any event); Analyst and Reviewer (business-record events only) | 401; 404 unknown id, or an auth event requested by a non-admin |

Commercial Analysts now get **200**, no longer 403. `login`, `user` and `access_control` events are **Platform Admin only**: other roles never receive them, in the list or by id (section 4B). Role access follows the approved matrix (D-09, APR-02).

`POST`, `PUT`, `PATCH` and `DELETE` on any of these return **405** `method_not_allowed`. Errors use the standard shape `{code, message, field_errors, correlation_id}`.

---

## 3. Dashboard Summary (`GET /api/v1/dashboard/summary/`)

### A. Sample response
```json
{
  "generated_at": "2026-11-29T10:15:02.120Z",
  "total_suppliers": 12,
  "suppliers_by_status": { "draft": 4, "complete": 8, "archived": 1 },
  "total_products": 27,
  "assessments_needing_review": 3,
  "assessments_by_state": {
    "draft": 2, "submitted": 1, "under_review": 2,
    "information_required": 1, "review_complete": 5, "archived": 0
  },
  "readiness_outcomes": {
    "ready_for_matching": 3, "information_required": 1, "not_currently_eligible": 1
  },
  "readiness_outcomes_history": {
    "ready_for_matching": 0, "information_required": 2, "not_currently_eligible": 0
  },
  "open_requirements": 4,
  "requirements_by_status": { "draft": 2, "ready_for_matching": 2, "closed": 3 },
  "work_queue": [
    {
      "record_id": "6f1c3a1e-7d2b-4c51-9a0e-2b7f4d9c1a10",
      "type": "readiness_assessment",
      "title": "Readiness assessment: Bharat Precision Components Pvt Ltd",
      "state": "under_review",
      "state_display": "Under Review",
      "owner": "reviewer@bncs.local",
      "age_days": 1,
      "updated_at": "2026-11-28T09:40:11.500Z",
      "action": "complete_review",
      "route": "/readiness"
    },
    {
      "record_id": "0b9e5d44-1f6a-4b3c-8e2d-7c6a5f4e3d21",
      "type": "buyer_requirement",
      "title": "Stainless valve bodies for Shanghai",
      "state": "draft",
      "state_display": "Draft",
      "owner": "analyst@bncs.local",
      "age_days": 4,
      "updated_at": "2026-11-25T14:02:00.000Z",
      "action": "mark_ready",
      "route": "/requirements"
    }
  ]
}
```

### B. Metric definitions (M9-AC2, D-08)

| Field | Definition |
|---|---|
| `total_suppliers` | Suppliers whose `record_status` is not `archived`. |
| `suppliers_by_status` | All suppliers per `record_status` (archived included, so the three sum to all records). |
| `total_products` | Products whose parent supplier is not archived. |
| `assessments_needing_review` | Assessments in `submitted` or `under_review`, excluding archived suppliers. |
| `assessments_by_state` | Assessments per `workflow_state`, excluding archived suppliers. |
| `readiness_outcomes` | Products per outcome of their latest Review Complete assessment, excluding archived suppliers and archived products (APR-49). Products never reviewed are not counted. |
| `readiness_outcomes_history` | Outcomes of each product's earlier Review Complete assessments, once per product and review, excluding archived suppliers and archived products (APR-49). |
| `open_requirements` | Requirements in `draft` or `ready_for_matching`. |
| `requirements_by_status` | All requirements per `requirement_status`. |
| `work_queue` | Assessments in `submitted`, `under_review`, `information_required` (archived suppliers excluded) and requirements in `draft`, `ready_for_matching`; most recently updated first; at most 20 rows. |

Archived suppliers appear only as the `archived` count in `suppliers_by_status`. Readiness outcome counts and history exclude both archived suppliers and archived products (`APR-49`).

`readiness_outcomes` counts **products**: each product once, by the outcome of its latest Review Complete assessment (APR-17, BNCS 23 Dec 2026; NEW-35, PR #182). Earlier reviews are not counted there; products never reviewed are left out. Other assessment figures count records.

`readiness_outcomes_history` counts those earlier reviews (PR #189). It counts **review outcomes, not products**: a product reviewed three times adds two, and one earlier review of two products adds one for each. Do not add it to `readiness_outcomes`, and do not label it as a number of products. On 31 Dec 2026 BNCS approved this rule (`APR-49`): count only the latest Review Complete assessment once per exact product, treat earlier results as separate audit history, exclude archived suppliers/products, and do not backfill.

### C. Work queue columns (SCR-01: Record ID | Type | State | Owner | Age | Action)

| `type` | `state` | `action` | Next step in the UI |
|---|---|---|---|
| `readiness_assessment` | `submitted` | `start_review` | Reviewer: `POST /assessments/{id}/start-review/` |
| `readiness_assessment` | `under_review` | `complete_review` | Reviewer: `complete-review/` or `request-information/` |
| `readiness_assessment` | `information_required` | `submit_assessment` | Analyst: update answers, then `submit/` |
| `buyer_requirement` | `draft` | `mark_ready` | Analyst: `POST /requirements/{id}/mark-ready/` |
| `buyer_requirement` | `ready_for_matching` | `ready_for_matching` | No action yet; waiting for a match run (M6 has no API). Show as a status, not a button. |

- `owner`: the reviewer while `under_review`, otherwise the assigned analyst or creator (requirements: owner or creator). It is `null` when nobody is recorded.
- `age_days`: whole days since `updated_at` (UTC).
- `route`: the frontend page to open (`/readiness` or `/requirements`); select the record by `record_id`.
- Action buttons are suggestions. The backend still enforces role and state on every action, so show the 403/400 message if a user cannot act.

---

## 4. Audit Events (`GET /api/v1/audit/events/`)

### A. Query parameters

| Parameter | Match | Example |
|---|---|---|
| `object_type` | exact, case-insensitive | `readinessassessment`, `supplier`, `evidenceitem`, `login`, `access_control` |
| `object_id` | exact | the record's UUID (record History tab) |
| `action` | exact, case-insensitive | `create`, `update`, `submit`, `start_review`, `review`, `verify`, `login`, `denied` |
| `outcome` | exact, case-insensitive | `success`, `failure`, `denied` |
| `actor` | user UUID, or email (case-insensitive) | `reviewer@bncs.local` |
| `date_from` | at or after | `2026-11-01` (start of UTC day) or `2026-11-01T09:00:00Z` |
| `date_to` | at or before | `2026-11-30` (end of UTC day) or a datetime |
| `search` | contains, across reason, object type, object id, action, actor email | `CR-09` |
| `page` | page number (25 per page) | `2` |

A malformed date, or `date_to` earlier than `date_from`, returns 400 `validation_error` with the parameter in `field_errors`. URL-encode `+` in a timezone offset (`%2B`) or use `Z`.

Record History tab: `GET /api/v1/audit/events/?object_id=<record id>`. Results are ordered newest first, with ties broken by id, so paging is stable.

### B. Role scoping (D-09, APR-02)

| Role | Sees |
|---|---|
| Platform Admin | Every event, including `login` (sign-in attempts), `user` (account management) and `access_control` (denied requests). |
| Commercial Analyst, Reviewer | Only business-record events: `supplier`, `product`, `evidenceitem`, `readinessassessment`, `assessmentevidence`, `buyerrequirement` (plus `matchrun`, `matchresult`, `matchdisposition` once matching exists). |

For a non-admin, filtering by `object_type=login`, `user` or `access_control` returns `count: 0` (not an error), and fetching such an event by id returns 404. Do not show "login", "user" or "denied" filter options to non-admins; use `/api/v1/auth/me/` to read the role.

### C. Sample list response
```json
{
  "count": 42,
  "next": "http://localhost:3000/api/v1/audit/events/?page=2",
  "previous": null,
  "results": [
    {
      "id": "9a7d6c5b-4e3f-4a2b-9c1d-0e8f7a6b5c4d",
      "timestamp": "2026-11-28T09:40:11.512Z",
      "actor": "3c2b1a09-8f7e-4d6c-b5a4-938271605f4e",
      "actor_email": "reviewer@bncs.local",
      "actor_role": "reviewer",
      "action": "start_review",
      "object_type": "readinessassessment",
      "object_id": "6f1c3a1e-7d2b-4c51-9a0e-2b7f4d9c1a10",
      "outcome": "success",
      "reason": "Reviewer started review of the submitted assessment.",
      "changes": {
        "workflow_state": { "before": "submitted", "after": "under_review" },
        "reviewer": { "before": null, "after": "3c2b1a09-8f7e-4d6c-b5a4-938271605f4e" }
      },
      "correlation_id": "b1f0e2d3-...",
      "user_email": "reviewer@bncs.local",
      "event_type": "readinessassessment.start_review",
      "summary": "Reviewer started review of the submitted assessment."
    }
  ]
}
```

- `actor`, `actor_email`, `actor_role` and `user_email` are `null` for events with no signed-in actor (for example failed logins).
- `user_email`, `event_type` and `summary` are read-only aliases for the existing reports page: `user_email = actor_email`, `event_type = "<object_type>.<action>"`, `summary = reason`.
- `changes` holds `{field: {before, after}}`. For a foreign key, `before`/`after` are record ids, with `before_display`/`after_display` names alongside. Passwords and hashes are never recorded; a password change shows `"[redacted]"`.

---

## 5. TypeScript Types for Frontend

Prefer the generated types in `src/lib/api/schema.d.ts` after `npm run generate-types`. Equivalent hand-written shapes:

```typescript
export type WorkflowState =
  | 'draft' | 'submitted' | 'under_review' | 'information_required' | 'review_complete' | 'archived';
export type ReadinessOutcome = 'ready_for_matching' | 'information_required' | 'not_currently_eligible';
export type RequirementStatus = 'draft' | 'ready_for_matching' | 'closed';

export interface WorkQueueItem {
  record_id: string;
  type: 'readiness_assessment' | 'buyer_requirement';
  title: string;
  state: WorkflowState | RequirementStatus;
  state_display: string;
  owner: string | null;
  age_days: number;
  updated_at: string; // ISO 8601 UTC
  action: 'start_review' | 'complete_review' | 'submit_assessment' | 'mark_ready' | 'ready_for_matching';
  route: '/readiness' | '/requirements';
}

export interface DashboardSummaryResponse {
  generated_at: string;
  total_suppliers: number;
  suppliers_by_status: Record<'draft' | 'complete' | 'archived', number>;
  total_products: number;
  assessments_needing_review: number;
  assessments_by_state: Record<WorkflowState, number>;
  readiness_outcomes: Record<ReadinessOutcome, number>;
  readiness_outcomes_history: Record<ReadinessOutcome, number>;
  open_requirements: number;
  requirements_by_status: Record<RequirementStatus, number>;
  work_queue: WorkQueueItem[];
}

export interface AuditEventItem {
  id: string;
  timestamp: string;
  actor: string | null;
  actor_email: string | null;
  actor_role: 'platform_admin' | 'commercial_analyst' | 'reviewer' | null;
  action: string;
  object_type: string;
  object_id: string;
  outcome: string;
  reason: string;
  changes: Record<string, unknown>;
  correlation_id: string;
  user_email: string | null; // alias of actor_email
  event_type: string;        // "<object_type>.<action>"
  summary: string;           // alias of reason
}
```

---

## 6. Connecting Frontend Pages to the Live Backend

### `src/app/(workspace)/dashboard/page.tsx`
1. Replace the local `DashboardSummaryResponse` with the type above (or the generated one).
2. Remove `active_matches`, `open_opportunities`, `average_readiness` and `recent_matches`, and the cards that display them (section 1 exclusions).
3. The summary already includes `total_suppliers` and `total_products`, so the separate `/suppliers/` and `/products/` list calls are no longer needed for the counts.
4. Render `work_queue` as the SCR-01 table. Link each row to `route` with `record_id`. When `work_queue` is empty, show an empty state with guidance, not zeros alone (M9-AC3).

### `src/app/(workspace)/audit/page.tsx`
1. The endpoint is now live, so remove the "under backend development" message.
2. All three roles now get **200**. Analysts and Reviewers receive business-record events only, so an empty result for them may just mean no business activity matches. Show "No matching events", not an access-denied message. Offer the `login`/`user`/`access_control` filters to Platform Admins only.
3. Wire filters to the query parameters in section 4A, and paginate with `next`/`previous` or `page`.
4. The API provides no cryptographic verification or hash chain. Remove wording that claims records are "cryptographically verifiable".

### `src/app/(workspace)/reports/page.tsx`
1. The existing `AuditEventItem` fields (`id`, `event_type`, `timestamp`, `user_email`, `summary`, `action`) are all returned, so the current mapping works.
2. Map the period buttons to `date_from`: `7d` → today minus 7 days, `30d` → today minus 30 days, `all` → omit.
3. `unwrapPaginated` returns only the first 25 rows. "Events Recorded" should use the response `count`, and the CSV export should follow `next` (or state that it covers the current page only).
4. All three roles get 200 here too. Only Platform Admins see sign-in, account and denied-request events, so label the export "Business record activity" for other roles. Keep the generic error state for real failures (5xx), and don't turn them into `[]`.
5. The backend has no hash chain or integrity check. Remove "100% Intact", "Tamper-evident hash chain active" and "cryptographically verifiable" (v2.2 §9.4: no unsupported claims). Immutability comes from the application having no edit path plus the PostgreSQL trigger (TD-03).

### Regenerate types
```bash
cd frontend
npm run generate-types   # openapi-typescript ../docs/api/openapi.yaml -o src/lib/api/schema.d.ts
```

---

## 7. Troubleshooting & Frontend Tips

1. **Credentials:** use `apiFetch()` (same-origin session cookie). These are GET-only endpoints, so no CSRF token is needed.
2. **401 vs 403:** log out only on 401 `not_authenticated`. The audit endpoints no longer return 403 to any of the three roles; a 404 on an event id means it does not exist or is not visible to that role.
3. **Freshness:** the dashboard is computed on every request; a `staleTime` of about 30 seconds in TanStack Query is enough.
4. **Dates:** all timestamps are UTC ISO 8601. Format them in the user's locale for display only.
