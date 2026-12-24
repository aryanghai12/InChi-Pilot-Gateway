# Migration impact: scope of a confirmed evidence failure (NEW-39)

| | |
|---|---|
| **Owner of this change** | Vishal Chauhan. NEW-39 is owned by Abhishek |
| **Migration** | `registry.0006_confirmed_failure_scope` |
| **Basis** | BNCS decision APR-43 (amended, 23 Dec 2026) and CFG-01 |
| **Reviewers** | Abhishek (API), Alok (matching), Priyanka (screen), Harish, Ajendra |

## What changes

Before, a confirmed failure counted against **every** requirement that asked for the same document type. Now it counts only when all of these match:

| BNCS wording | How it is stored and checked |
|---|---|
| The specific evidence record | `evidence_item`, as before |
| The requirements that rely on that evidence | The Reviewer names one requirement per confirmation (`requirement`). It must ask for that document type as mandatory evidence |
| The relevant supplier or product | `subject_type` and `subject_id`, copied from the evidence. If the evidence is moved, the failure stops counting |
| The validity period | `issue_date` and `expiry_date`, copied from the evidence. If the document is renewed with other dates, the failure stops counting. **UNAPPROVED reading, see below** |
| The tested lot | Not stored yet. It comes with NEW-40 |

The whole scope is also written to the audit event. Permission and the mandatory reason have not changed: Reviewer only.

## What happens to existing data

- The migration only adds columns and a rule. Existing confirmations are kept.
- **Existing confirmations have no scope, so they stop counting.** Nobody can tell which requirement they were about. In the next run, that evidence gives Unknown (`INFORMATION_REQUIRED`) where it gave Fail, until a Reviewer confirms again.
- Match runs already stored do not change.
- Reversing the migration removes the scope. All confirmations then count for every requirement again.

## What the screen needs (Priyanka)

`POST /api/v1/evidence/<id>/confirm-failure/` now needs `requirement_id`:

```json
{"criterion_id": "BUY-022", "requirement_id": "<requirement id>", "reason": "Certificate revoked by the issuer"}
```

- **Until the screen sends it, Confirm Failure returns 400.**
- Let the Reviewer choose the requirement, and show the supplier or product and the document dates before they confirm.
- `GET /api/v1/evidence/<id>/confirmed-failures/` now returns the scope. A `null` requirement means an old confirmation that no longer counts.

## Who else is affected

| Area | Effect | Owner |
|---|---|---|
| Matching | `supplier_selector` sends a failure only for the requirement being matched. The engine and its contract (0.5.0) are unchanged. `MATCHING_CONTRACT.md` and `HANDOVER.md` still describe the old reach | Alok |
| API | `openapi.yaml` updated. Frontend types need regenerating | Abhishek, Priyanka |
| Risk register | RSK-16 can be reviewed once this is merged and the screen is updated | Aryan |

## Questions to confirm

| Question | Built as | Who |
|---|---|---|
| What does "validity period" mean for a failure? | It counts while the document keeps the dates it had when confirmed. Ending it on the expiry date would stop a Reviewer confirming a failure *because* a document has expired, which CFG-01 allows | Adrika, or BNCS through Aryan |
| Two documents of the same type, one failed and one only unverified: Fail or Unknown? | Not changed. The engine gives Fail unless one document satisfies the requirement | Alok |
