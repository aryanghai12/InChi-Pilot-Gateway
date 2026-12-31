# Demonstration runbook

| | |
|---|---|
| **Owner** | Aryan Ghai. Test steps and UAT record: Harish ([closure review](../qa/closure-2026-12-24.md)) |
| **State** | **Not yet done by hand.** Written on 25 December 2026. Harish ran the main steps automatically through the API on a clean Compose stack the same day, including the engine failure and the retry, and they passed ([QA record](../qa/closure-2026-12-25.md)). The screens still need a full walkthrough. |
| **Requirement** | M11-AC4 as approved by BNCS on 30 Dec 2026 ([record](BNCS_DECISIONS_2026-12-30_CONSOLIDATED_RESPONSE.md) §6), APR-37 |
| **Environment** | Docker Compose on one computer (D-16). Synthetic data only. |

## What can and cannot be shown

| Can be shown | Cannot be shown yet |
|---|---|
| Sign-in, supplier, product, evidence, readiness, requirement, run, results, disposition, dashboard, audit history | A live **Eligible** result, and preferences: specifications stay Unknown until dictionary attributes are built and active (NEW-54, APR-14). **BNCS asks for all three outcomes, so report this step as outstanding** |
| Live results *Information Required* and *Not Eligible* | A live *Accept for Follow-up*: it is allowed only for an Eligible result |
| A denied action and a failed run with retry | The opportunity pipeline: Phase 2 (D-24) |

The seeded runs, including the Eligible example, are **stored examples**, not live results. The screen labels them *Synthetic Demo Fixture*. Say this to the audience. They do not count as evidence for a live demonstration, and neither do screenshots alone. BNCS has not named its representatives yet, so record the session: a recording may go with the handover.

## 1. Prepare (30 minutes before)

1. Use the nominated commit. Write down its SHA.
2. Create `.env` as in [IMPLEMENTATION §3.2](../IMPLEMENTATION.md#32-create-your-env-file). Also set `DEMO_USER_PASSWORD` to a synthetic password. Do not show `.env` on the shared screen.
3. Start the stack and load the data:

   ```bash
   docker compose up --build -d
   docker compose ps          # all four services: healthy
   docker compose exec backend python manage.py seed_demo
   ```

4. Sign in once with each account: `demo-commercial-analyst@bncs.local`, `demo-reviewer@bncs.local`, `demo-platform-admin@bncs.local`. Use separate browser profiles.
5. Check that the computer has internet access. The API page used for the denied-access step loads its scripts from `cdn.jsdelivr.net`. Open http://localhost:3000/api/docs/ once while signed in.
6. **To start clean.** `docker compose down -v` deletes the whole local database. Use it only on a demonstration copy, then repeat step 3.

## 2. Demonstrate

| # | Who | Do | Expect |
|---|---|---|---|
| 1 | Analyst | Sign in | Dashboard with counts. The history section shows 0, because no demo product has more than one review (five of the six have one) |
| 2 | Analyst | Create a supplier, complete it, and add a cumin seeds product | Both saved |
| 3 | Analyst | Add evidence to the product and record its condition | The condition is shown. No "Verified" badge |
| 4 | Analyst | Create a readiness assessment for that product. Try to submit it with a required answer missing | Submit is blocked and the missing item is named |
| 5 | Analyst | Complete the answers and submit. **Answer CR-05** and check that no linked evidence is expired or disputed | State is Submitted. The system does not check this at review yet (APR-47 approved 30 Dec; NEW-44, NEW-49 to build) |
| 6 | Reviewer | Review it and record *Ready for Matching* with a reason | Review Complete |
| 7 | Analyst | Create a cumin seeds requirement. Add a mandatory evidence item with its level and the declaration answer. Mark it ready | Ready for Matching |
| 8 | Analyst | Run matching | A completed run. Candidates left out are listed with a reason. Results are grouped, with a reason for each finding. A black pepper product is *Not Eligible* because the product type differs |
| 9 | Reviewer | Open a result, choose *Hold for Information* and give a reason | Saved, and still there after a reload |
| 10 | Reviewer | Open Audit and Dashboard | The actions above are listed with user and time |
| 11 | Analyst | Edit the requirement, then open the earlier run again | The old result still shows its findings and its requirement version. After an edit of a **supplier or product**, the old content cannot be shown yet (NEW-50); report it as outstanding |

### Denied access

Sign in as the **Analyst** and open a result. The disposition buttons are disabled. To show that the server refuses too, send `POST /api/v1/matching/dispositions/` as the Analyst from http://localhost:3000/api/docs/.

Expect 403 with code `permission_denied`. If the code is `csrf_failed`, the test did not reach the permission check, so do not count it.

### Controlled failure

1. Stop the engine only: `docker compose stop matching`
2. As the Analyst, run matching. Expect a **Failed** run with an error reference and a safe message, and no results.
3. As the Reviewer, show the audit event. A Reviewer can also select **Retry** in step 5.
4. Start the engine: `docker compose start matching`. Wait until `docker compose ps` shows it as healthy.
5. Select **Retry**. Expect a new completed run. The failed run is unchanged.

## 3. If something goes wrong

| Problem | Do |
|---|---|
| A service is not healthy | `docker compose logs <service>`, then [IMPLEMENTATION §10](../IMPLEMENTATION.md#10-troubleshooting) |
| Compose stops with `Set MATCHING_INTERNAL_TOKEN in .env` | Add the variable and start again |
| Every run fails with `engine_token_rejected` | Backend and engine have different tokens. Run `docker compose up -d` after correcting `.env` |
| A demo account cannot sign in | Set `DEMO_USER_PASSWORD`, run `docker compose up -d backend`, then `seed_demo` again |
| A step fails | Stop, write it down as a defect and say so. Do not edit the database and do not show a stored run as if it were live |

## 4. Record

Record the commit SHA, date, participants, the result of each step, defects and screenshots without passwords. Harish keeps the record in `docs/qa/`. Only BNCS accepts the result.
