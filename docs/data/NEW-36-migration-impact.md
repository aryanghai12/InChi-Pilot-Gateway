# Migration impact: readiness evidence linked by ID (NEW-36)

| | |
|---|---|
| **Owner** | Vishal Chauhan |
| **Migration** | `readiness.0002_evidence_link_by_id` |
| **Basis** | BNCS decision APR-18 (23 Dec 2026): a reference is valid only when `evidence_id`, `criterion_id`, `subject_type` and `subject_id` all match. The document name is only a label |
| **Reviewers** | Abhishek (gate and API), Priyanka (evidence picker), Harish, Ajendra |

## What changes

| Area | Before | After |
|---|---|---|
| `AssessmentEvidence` | No link to the registry | New `evidence_item`, `subject_type` and `subject_id`: all filled or all empty |
| Submission gate | Compared the document name and criterion | Compares the four IDs. Names are ignored |
| Attaching evidence | Any document name | The registry record must be about the assessment's supplier or one of its linked products. The same record can be linked once per criterion |
| Deleting registry evidence | Allowed in the database | The application refuses it while an assessment uses the record. Deleting a whole supplier still works |

If the registry record is later moved to another supplier or product, the reference stops being valid until a user links it again.

## What happens to existing data

- The migration only adds columns and rules. **Existing rows are kept as they are and stay unlinked**, because linking by name could pick the wrong document.
- Submitted and completed assessments are not affected. The gate runs only when someone submits.
- A Draft or Information Required assessment whose answer has only a typed document name **cannot be submitted** until the evidence is selected. The message says: "Select the evidence record for '…' on criterion CR-…".
- Answers without an evidence reference work as before.
- Reversing the migration removes the links. Everything else is kept.

## What the evidence picker needs (Priyanka)

1. List the records to choose from: `GET /api/v1/evidence/?subject_type=supplier&subject_id=<supplier>`, and the same with `subject_type=product` for each linked product.
2. Attach the chosen record: `POST /api/v1/assessment-evidence/`

   ```json
   {"assessment": "<assessment id>", "criterion_id": "CR-13", "evidence_item": "<evidence id>", "document_name": "Lab report"}
   ```

   `subject_type` and `subject_id` are filled in by the server. A record about something else returns 400 with an error on `evidence_item`.
3. Save the same evidence ID in the answer: `PATCH /api/v1/assessments/<id>/`. This replaces all answers, so send the complete set.

   ```json
   {"answers": {"CR-13": {"response": "Yes", "evidence_id": "<evidence id>", "evidence_reference": "Lab report"}}}
   ```

**Until the picker is live,** a reference typed on the readiness screen cannot be submitted. That was already so: the screen saves the text but never creates the evidence row that the server looks for.

## Who else is affected

| Area | Effect | Owner |
|---|---|---|
| API | New fields in `openapi.yaml`. Existing requests are still accepted. Frontend types need regenerating (`npm run generate-types`) | Abhishek, Priyanka |
| Matching | None. It reads registry evidence directly | Alok |
| Seed | `seed_demo` links its two assessment evidence rows | Vishal |
| Tests | New `readiness/test_evidence_links.py`. It replaces the three name-matching tests, and `e2e/backend/test_week4_workflows.py` now expects matching by ID | Harish |

## Not done here

| Item | Owner |
|---|---|
| Evidence picker on the readiness screen | Priyanka |
| Assessment evidence can still be edited after the assessment is submitted, as before. Should it be locked with the answers? | Adrika, Abhishek |
| Which condition counts when `AssessmentEvidence.evidence_condition` and the registry's `review_status` differ | Adrika |
| How far a confirmed evidence failure reaches (NEW-39); test date and lot number (NEW-40) | See those issues |
