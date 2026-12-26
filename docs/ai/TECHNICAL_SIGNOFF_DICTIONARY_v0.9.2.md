# Technical Sign-off: Attribute Dictionary and Approval Sheet v0.9.2

> **Repository copy of the sign-off as issued on 24 December 2026** and sent to Aryan Ghai the same day as a PDF (`InChi_Alok_Technical_SignOff_Dictionary_v0.9.2_2026-12-24.pdf`). The text below is unchanged from that PDF, except that the signature rows record how it was issued. Decisions made after it, and the work it leads to, are in [HANDOVER.md](HANDOVER.md) §6.

| Field | Entry |
|---|---|
| **To** | Aryan Ghai, Technical Project Coordinator; for BNCS (approver of record: Mohan Das, Venture Build Director and Chief Product Officer) |
| **From** | Alok Tiwari, C7 AI Matching and Data Intelligence Engineer, technical reviewer only |
| **Review date** | 24 December 2026 |
| **Outcome** | **APPROVED WITH CONDITIONS** (technical compatibility only; conditions in section 6) |
| **Replaces** | My v0.9 technical sign-off (23 December 2026, withdrawn) and my v0.9.1 delta review (23 December 2026, Changes required) |

This is a technical compatibility review, not business approval. It covers only the two files identified in section 1 by exact file name and SHA-256 hash. It does not cover any earlier or later version. Business definitions, sources, limits and the decision date stay with BNCS.

## 1. Exact files reviewed

| Document | Exact file name | Version and date |
|---|---|---|
| Dictionary | InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf | 0.9.2, 23 December 2026 |
| Approval Sheet | InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf | 0.9.2, 23 December 2026 |

| Document | SHA-256 of the exact file reviewed |
|---|---|
| Dictionary | `f5f9d4f11fda27ca21117356265015f88c71358e66ff1de0ec5357055a5941b8` |
| Approval Sheet | `cf2405d92d18abbeb72a0dbd753e20981942e9081c61e8b27629e055b2253728` |

## 2. Repository, contract and rules versions

| Item | Value |
|---|---|
| Repository branch | `main` |
| Repository commit reviewed | `c54f264deb227727fb269a4993cb8a66ce44ec65` |
| Engine commit (product type gate) | `50006afbba0be893b4e5675da3783b9c7cd3c82b`, merge of PR #165 into `main` |
| Matching contract version | `0.5.0` (docs/ai/MATCHING_CONTRACT.md) |
| Rules version | `v2.2-rules-r3` |
| Test evidence | PR #165: GitHub Actions CI passed on head commit `d9714f8` before merge (section 5) |

## 3. Summary

- All four corrections from my v0.9.1 delta review (C-1 to C-4) are made in both v0.9.2 files (section 4.2).
- Both files carry the same version, 0.9.2, and agree on attribute IDs, keys, reason codes, the evidence model and the product type gate.
- The product type gate is implemented, tested and merged on `main`. Every other item is compatible with the matching contract and is implemented only after BNCS approves these exact files (section 6).
- No attribute AGF-A-002 to AGF-A-006 is implemented or active. No foreign-matter attribute, threshold or result exists in the code.

## 4. Response to review comments

### 4.1 Mohan Das's comments on my v0.9 sign-off

| Comment | How it is addressed |
|---|---|
| The sign-off covered drafts that still required correction | The v0.9 sign-off is withdrawn. Adrika made the corrections in v0.9.2; this sign-off covers only those exact corrected files. |
| Reissue as a controlled final version; identify the exact commit, contract version and rules version | Section 1 (file names and SHA-256 hashes) and section 2 (commit, contract `0.5.0`, rules `v2.2-rules-r3`). |
| Replace the typed "Signed" statement with a formal sign-off block | Section 8. |
| A4 must include evidence_id, criterion_id, subject_type and subject_id; document names never used for matching | Condition A4. |
| A separate reason code such as EVIDENCE_EXPIRED; expired evidence is not MISSING_EVIDENCE | Conditions A2 and A5. |
| 90-day rule from test_date to the matching evaluation date; submission date is audit metadata | Condition A5. |
| Numeric validation in the UI, API and matching-contract/schema layer; the engine must not rely on upstream validation | Condition A6. |
| dictionary_version on each MatchRun must identify the immutable approved dictionary version or hash | Condition B5. |
| Section 1 count did not match Section 6 | This document states no count that is not listed in full. |
| Do not pre-fill the Q5–Q7 confirmation date | No BNCS date is entered or assumed here. |
| Reformat in Inter 12 pt, black/white/grey | This document uses Inter 12 pt, black, white and grey. |

### 4.2 My v0.9.1 corrections: status in v0.9.2

| ID | Correction | Status in v0.9.2 |
|---|---|---|
| C-1 | Grade scheme: one model in both documents; rule defined | Done. AGF-A-007 withdrawn and not reassigned (Dictionary §10); structured grade_scheme_code in both. Scheme rule stated in Dictionary §13.4 and Approval Sheet Section D: missing gives UNKNOWN / VALUE_MISSING; two recognised schemes give UNKNOWN / SCHEME_AMBIGUOUS; a different scheme gives UNKNOWN / SCHEME_MISMATCH; an unrecognised scheme gives UNKNOWN / SCHEME_UNRECOGNISED. |
| C-2 | verification_mode in both documents | Done. Dictionary §13.7 and Approval Sheet E2: DECLARATION_CHECK, DOCUMENT_CHECK or SOURCE_CHECK, separate from assurance_level and declaration_permitted. |
| C-3 | No foreign-matter limit in the dictionary | Done. Foreign matter is out of MVP scope (Dictionary §13.1, Approval Sheet Q8 and Section F). The black pepper Codex row now shows extraneous vegetable matter 1.0% Grade I and 2.0% Grade II/III, and states that 0.5% is a foreign-matter figure. |
| C-4 | Reason codes for comparisons that cannot be made | Done. UNIT_MISMATCH and the SCHEME_* codes are in Dictionary §7 and §13.3 and Approval Sheet Sections C and D, each giving UNKNOWN. |

## 5. Approval Sheet Section G: my results

| Review item | Alok result / evidence |
|---|---|
| Exact artifacts | Confirmed: both file names, version 0.9.2, dated 23 December 2026, SHA-256 in section 1. |
| Contract version | Contract `0.5.0`, commit `c54f264` on `main`. Field names, enums, operators and outcomes for AGF attributes are added only under conditions A2, A3 and A6. |
| Rules version | `v2.2-rules-r3`. It contains the product type gate. The 90-day rule is not yet in the rules; it is condition A5. |
| Engine behaviour | **Implemented and tested.** product_type_code is evaluated once, as its own rule (PRODUCT_TYPE) after category fit, never in attribute rows. A requirement without a valid value cannot become Ready for Matching (demand gate, PR #160) and is refused by the engine with 422 requirement_incomplete. A candidate with a missing, invalid or different value gives FAIL and NOT_ELIGIBLE. Merged in PR #165 (`50006af`). |
| Reason codes | Compatible; condition A2. Product type codes are not used in attribute rows. |
| Evidence linkage | Partly in place: subject_type and subject_id are stored on evidence records (PRs #159 and #160). The evidence-to-criterion link with evidence_id and criterion_id, and its use in matching, is condition A4. |
| Evidence fields and recency | Compatible; conditions A5 and A7. |
| Schema/UI validation | Compatible; condition A6. |
| Foreign matter scope | Confirmed: no foreign-matter attribute, criterion, threshold or readiness result exists in the code on `c54f264`. |
| FSSAI/Codex source handling | Compatible; condition C6. Exact Codex edition and amendment identifiers are still pending verification (Approval Sheet Q9 and Section F); no grade rule is configured until BNCS records them. |
| Tests | Product type gate: PR #165 CI passed on `d9714f8`. Local run of the same commit, 24 December 2026: engine 180 passed; Django apps 425 passed; QA suite 268 passed, 20 skipped, 1 failed. The failure is the "unreachable engine" timeout case, which fails only on Windows, also fails on `main` locally and passes in Linux CI. Cases for expired, wrong-lot, invalid schema and attribute values are delivered with conditions A2 to A6 (condition T1). |
| Activation guard | Confirmed: no AGF-A-002 to AGF-A-006 key is configured in seed data, forms or rules. Condition A3 adds an engine allowlist so that only approved keys can be used. |

## 6. Conditions for implementation

All conditions except A1 apply only after BNCS approves the exact files in section 1. None is activated before then.

| ID | Item | Result | Condition and owner |
|---|---|---|---|
| A1 | Product type gate | **Implemented and merged** | As in section 5, Engine behaviour. Contract `0.5.0`, rules `v2.2-rules-r3`, commit `50006af`. Owner: Alok. |
| A2 | Reason codes | Compatible with condition | reason_code on each attribute finding, separate from the PASS / FAIL / UNKNOWN outcome and from the candidate result, using exactly the codes in Dictionary §13.3 and Approval Sheet Section D. EVIDENCE_EXPIRED and EVIDENCE_SCOPE_MISMATCH are never reported as MISSING_EVIDENCE. Owner: Alok. |
| A3 | Keys and operators | Compatible with condition | Only the five approved keys (spec.product_form, spec.grade, spec.moisture_content, spec.extraneous_matter, spec.packaging_type) are accepted, through an engine allowlist. Codes use equals and in; PCT_MASS values use lte, gte, equals and between (inclusive [min, max]). not_equals and any other operator are refused for AGF attributes. Owner: Alok. |
| A4 | Evidence linkage | Compatible with condition | Each evidence-to-criterion link stores **evidence_id, criterion_id, subject_type and subject_id**, and matching uses only these stable identifiers. Document names, filenames and free text are never used for matching (APR-18). Owners: Vishal (storage), Abhishek (API), Alok (contract and engine). |
| A5 | Evidence recency and scope | Compatible with condition | For E-004 and E-005, count calendar days from **test_date to the matching evaluation date**; 0 to 90 days is current. Older evidence gives UNKNOWN / EVIDENCE_EXPIRED; a different lot or subject gives UNKNOWN / EVIDENCE_SCOPE_MISMATCH; a future test_date is invalid. submitted_at is audit metadata only. Owners: Vishal (data), Abhishek (API), Alok (engine). |
| A6 | Numeric validation | Compatible with condition | PCT_MASS 0.0 to 100.0 inclusive, at most one decimal place, enforced in **the UI, the API and the matching-contract/schema layer**. The engine refuses an out-of-range or over-precise value itself and does not rely on upstream checks. Nothing is rounded or converted; a different unit gives UNKNOWN / UNIT_MISMATCH. Owners: Priyanka (UI), Abhishek (API), Alok (contract and engine). |
| A7 | Evidence metadata | Compatible with condition | assurance_level, verification_mode and declaration_permitted are three separate fields, set per buyer criterion. Evidence stores test_date, submitted_at, lot_batch_id, report_number, test_method, method_reference and basis (Dictionary §13.7, Approval Sheet E3). Owners: Vishal (data), Abhishek (API), Alok (engine). |
| B5 | Dictionary version on each run | Compatible with condition | Each MatchRun records the **immutable approved dictionary version or its SHA-256 hash** used for that run, so a past run is never re-read under a later dictionary. Owners: Vishal (storage); Alok sends it in the request. |
| C6 | Grade and grade scheme | Compatible with condition | Grade is compared only together with its scheme, never across schemes, with the outcomes in section 4.2 (C-1). The scheme reference stores standard_code, edition, amendment (or NONE), effective date and source reference; no grade rule is configured until BNCS records the exact Codex edition (Q9). UNGRADED applies to cumin only and is never treated as Grade III by itself. Owner: Alok. |
| T1 | Tests | Condition | Each of A2 to A7, B5 and C6 is delivered with tests for positive, negative, missing, expired, wrong-lot, invalid schema and no-activation cases, and its test report or CI run is linked in the Approval Sheet before any checkbox is marked complete (Approval Sheet Section K). Owner: Alok, with Harish for QA. |

## 7. Scope and limits

- I did not verify the FSSAI or Codex reference values or editions. BNCS approves sources and limits (Approval Sheet Q9).
- Reference values in Dictionary §5.2 are not used by the engine. For Adrika's attention only, not a condition of this review: the cumin whole FSSAI cell reads "3%5%", and the black pepper whole FSSAI row repeats the Codex text.
- Formatting and document-control items in the two files are Adrika's and are outside this technical review.
- This sign-off covers only the two files in section 1. If either file changes, its hash changes and a new delta review is needed.
- No BNCS decision date is entered or assumed in this document.

## 8. Formal sign-off

| Field | Entry |
|---|---|
| Outcome | **APPROVED WITH CONDITIONS** (technical compatibility only; conditions A1 to C6 and T1, section 6) |
| Reviewer | Alok Tiwari, C7 AI Matching and Data Intelligence Engineer (technical reviewer only) |
| Review date | 24 December 2026 |
| Dictionary file and SHA-256 | InChi_Attribute_Dictionary_v0.9.2_FINAL.pdf; `f5f9d4f11fda27ca21117356265015f88c71358e66ff1de0ec5357055a5941b8` |
| Approval Sheet file and SHA-256 | InChi_BNCS_Approval_Sheet_v0.9.2_FINAL.pdf; `cf2405d92d18abbeb72a0dbd753e20981942e9081c61e8b27629e055b2253728` |
| Contract / API version | `0.5.0` |
| Rules / configuration version | `v2.2-rules-r3` |
| Repository commit | `main` `c54f264deb227727fb269a4993cb8a66ce44ec65` |
| Engine commit | `50006afbba0be893b4e5675da3783b9c7cd3c82b` (PR #165) |
| Test report / CI run | PR #165 GitHub Actions CI, head commit `d9714f8`, passed; local results in section 5 |
| Signature / recorded confirmation | Issued by Alok Tiwari and sent to Aryan Ghai as a PDF, 24 December 2026 |
| Date | 24 December 2026 |
