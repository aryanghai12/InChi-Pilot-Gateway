# Demonstration runbook

| | |
|---|---|
| **Owner** | Aryan Ghai. Test steps and UAT record: Harish ([closure review](../qa/closure-2026-12-24.md)) |
| **State** | **Not yet done by hand.** Written on 25 December 2026. Harish ran the main steps automatically through the API on a clean Compose stack the same day, including the engine failure and the retry, and they passed ([QA record](../qa/closure-2026-12-25.md)). On 31 December the matching steps were run through the API for **both products** (coordinator, `main` at `25e94b5`, PostgreSQL and the real engine, without Compose): results, *Hold for Information*, the denied disposition, engine failure and retry. **The screens still need a full walkthrough for both products.** |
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

BNCS wants the journey for **both products** (direction of 31 December, [record](BNCS_DECISIONS_2026-12-31_FINAL_DIRECTION.md#4-handover) §4). Do steps 2 to 11 once for **cumin seeds** and once for **black pepper**. Steps 1 and 12 are done once.

### Values for each round

| | Round A: cumin seeds | Round B: black pepper |
|---|---|---|
| New supplier (synthetic) | Runbook Cumin Exporter | Runbook Pepper Exporter |
| Product type | Cumin seeds (`CUMIN_SEEDS`) | Black pepper (`BLACK_PEPPER`) |
| Category, origin | Agriculture & Food, `IN` | Agriculture & Food, `IN` |
| Mandatory evidence type | `PHYTOSANITARY_CERTIFICATE` | `QUALITY_CERTIFICATE` |
| Buyer maximum price | 1200 USD per metric tonne, FOB | 1300 USD per metric tonne, FOB |
| Seeded requirement for step 8 | Synthetic cumin seeds - buyer requirement | Synthetic black pepper - buyer requirement |

### Steps

| # | Who | Do | Expect |
|---|---|---|---|
| 1 | Analyst | Sign in | Dashboard with counts. The history section shows 0, because no demo product has more than one review (five of the six have one) |
| 2 | Analyst | Create the supplier of this round, complete it, and add its product | Both saved |
| 3 | Analyst | Add the evidence type of this round to the product and record its condition | The condition is shown. No "Verified" badge |
| 4 | Analyst | Create a readiness assessment for that product. Try to submit it with a required answer missing | Submit is blocked and the missing item is named |
| 5 | Analyst | Complete the answers and submit. **Answer CR-05** and check that no linked evidence is expired or disputed | State is Submitted. The system does not check this at review yet (APR-47 approved 30 Dec; NEW-44, NEW-49 to build) |
| 6 | Reviewer | Review it and record *Ready for Matching* with a reason | Review Complete |
| 7 | Analyst | Create a requirement for the product of this round. Add the mandatory evidence type with its level and the declaration answer. Mark it ready | Ready for Matching |
| 8 | Analyst | Run matching for the new requirement, then for the seeded requirement of this round | Two completed runs. Results are grouped, with a reason for each finding. The seeded requirement gives the results in the next table. The new product of this round is now also a candidate |
| 9 | Reviewer | Open an *Information Required* result, choose *Hold for Information* and give a reason | Saved, and still there after a reload |
| 10 | Reviewer | Open Audit | The actions of this round are listed with user and time |
| 11 | Analyst | Edit the requirement created in step 7, then open its earlier run again | The old result still shows its findings and its requirement version. After an edit of a **supplier or product**, the old content cannot be shown yet: the database can store versions (PR #204), but edits and runs do not use them (NEW-50). Report it as outstanding |
| 12 | Reviewer | After both rounds, open the Dashboard | The counts include the records of both rounds |

### Results of the seeded requirements

Expected from a **live** run with contract `0.5.0` and rules `v2.2-rules-r5`. If rules or seed data change, check this table again.

| Seeded candidate | Round A: cumin seeds requirement | Round B: black pepper requirement |
|---|---|---|
| Demo Cumin and Spice Exports, cumin seeds | *Information Required*: specification cannot be compared | *Not Eligible*: product type differs |
| Demo Cumin and Spice Exports, black pepper | Left out: no completed readiness review | Left out: no completed readiness review |
| Demo Pepper Cooperative, cumin seeds | *Information Required*: certificate expired | *Not Eligible*: product type differs |
| Demo Pepper Cooperative, black pepper | *Not Eligible*: product type differs | *Information Required*: certificate has a discrepancy |
| Demo Spice Producers, cumin seeds | *Not Eligible*: minimum price 1500 is above the maximum 1200 | *Not Eligible*: product type differs, and the price is above the maximum 1300 |
| Demo Spice Producers, black pepper | *Not Eligible*: product type differs | *Information Required*: specification cannot be compared |

Every evaluated candidate also has an Unknown specification finding, because no dictionary attribute is active. So neither round gives a live *Eligible* result, and preferences are not evaluated (APR-14, NEW-54).

### Denied access

Sign in as the **Analyst** and open a result. The disposition buttons are disabled. To show that the server refuses too, send `POST /api/v1/matching/dispositions/` as the Analyst from http://localhost:3000/api/docs/.

Expect 403 with code `permission_denied`. If the code is `csrf_failed`, the test did not reach the permission check, so do not count it.

### Controlled failure

Run this once with the cumin seeds requirement and once with the black pepper requirement. Both can fail while the engine is stopped, before it is started again.

1. Stop the engine only: `docker compose stop matching`
2. As the Analyst, run matching for each requirement. Expect a **Failed** run each time, with an error reference and a safe message, and no results.
3. As the Reviewer, show the audit event. A Reviewer can also select **Retry** in step 5.
4. Start the engine: `docker compose start matching`. Wait until `docker compose ps` shows it as healthy.
5. Select **Retry** on each failed run. Expect a new completed run. The failed run is unchanged.

## 3. If something goes wrong

| Problem | Do |
|---|---|
| A service is not healthy | `docker compose logs <service>`, then [IMPLEMENTATION §10](../IMPLEMENTATION.md#10-troubleshooting) |
| Compose stops with `Set MATCHING_INTERNAL_TOKEN in .env` | Add the variable and start again |
| Every run fails with `engine_token_rejected` | Backend and engine have different tokens. Run `docker compose up -d` after correcting `.env` |
| A demo account cannot sign in | Set `DEMO_USER_PASSWORD`, run `docker compose up -d backend`, then `seed_demo` again |
| A step fails | Stop, write it down as a defect and say so. Do not edit the database and do not show a stored run as if it were live |

## 4. Record

Record the commit SHA, date, participants, the result of each step **for each product**, defects and screenshots without passwords. Harish keeps the record in `docs/qa/`. Only BNCS accepts the result.
