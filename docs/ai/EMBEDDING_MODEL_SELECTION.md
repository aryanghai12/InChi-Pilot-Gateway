# Embedding Model Selection (D-11): withdrawn, historical record only

> **Withdrawn.** BNCS did not approve semantic similarity (8 Dec 2026, D-28), and D-11 is closed with no model selected. The semantic module this page describes was **removed from the engine** (NEW-29): the provider, similarity code, `download_model`, embedding settings, semantic `/health` fields and `requirements-semantic.txt` on 16 Dec 2026, and the last `providers/` package on 22 Dec 2026. None of the files, settings or variables named below exists any more. Everything below is kept only as the record of the earlier proposal. Do not install or configure any of it.

| | |
|---|---|
| **Decision** | D-11, embedding library and model |
| **Status (before withdrawal)** | **Not recorded and not needed for the MVP.** Under **D-21** (30 Nov 2026) MVP matching is the Baseline v2.2 deterministic rules engine, which uses no embedding model. Semantic similarity is only a v2.2 §3 *Could* (a suggestion needing explicit human confirmation). It could be one isolated experiment under v2.2 §14.2, after every Must criterion passes and with BNCS approval. It is never an eligibility input and never a fallback (D-26). An earlier owner preference (`sentence-transformers/all-MiniLM-L6-v2`, 19 Nov 2026) was never recorded in ARCHITECTURE.md §9. It has been **removed from the committed defaults** (ISSUE-048): `.env.example` now sets `EMBEDDING_PROVIDER=none` and an empty `EMBEDDING_MODEL_NAME`. |
| **Owner** | Alok Tiwari (C7), with Ajendra (security and licence review). Aryan records any future decision in ARCHITECTURE.md §9. |
| **Needed by** | Only if BNCS approves a §14.2 semantic experiment |

## 0. Integration (historical: removed 16 and 22 Dec 2026, NEW-29)

| Aspect | Implementation |
|---|---|
| Used by matching? | **No.** `matching_pipeline.run_pipeline` never calls the provider. `GET /health` reports `semantic_required: false`. |
| Where a name would live | Only in the environment variable `EMBEDDING_MODEL_NAME`, read by `ai_matching/core/config.py`. No model name appears in code or in committed defaults. |
| Provider | `SentenceTransformerEmbeddingProvider` in `ai_matching/providers/embedding_provider.py`, selected with `EMBEDDING_PROVIDER=sentence_transformers` (default `none`) |
| Library present? | `GET /health` reports `semantic_library_available`: whether `sentence-transformers` is actually installed in the running image. The default image does not install it. |
| Loading | Lazy: nothing is imported or loaded at application import or on `/health`. A model would load on first use, then be cached once per process behind a lock. |
| Security | `trust_remote_code=False`, `device="cpu"`. `EMBEDDING_LOCAL_FILES_ONLY=true` (default) means the model is never downloaded at request time. Telemetry is off (`HF_HUB_DISABLE_TELEMETRY=1`) and the hub is offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`). |
| Weights download | Deliberate, one-off: `python -m ai_matching.providers.download_model`, run with the offline flags off. Only weights are fetched; no pilot data is sent. |
| Output | `encode(normalize_embeddings=True)`, then the vectors are validated (count, equal dimension, finite). Dimension 384, observed. |
| Failures | Library missing, model not cached, or inference error all raise `EmbeddingGenerationError` inside the optional module. Matching is unaffected, because it never calls the module. |
| Dependency | `ai_matching/requirements-semantic.txt`: `sentence-transformers==6.3.0`, verified with CPU `torch==2.15.0+cpu`. It's an optional install; the base engine image does not include it. |
| Replacement | Change `EMBEDDING_MODEL_NAME` (and Vishal's vector dimension if it differs). No code change is needed for another sentence-transformers model. |

**Verified 19 Nov 2026** in an isolated venv:
- A load with local files only failed explicitly before the download.
- The download command fetched the model (dimension 384).
- The opt-in real-model tests passed fully offline (`RUN_REAL_MODEL_TESTS=1`).
- In a live engine run, the model loaded once (≈19 s) and was reused on the next run (≈0.05 s).

No accuracy evaluation has been run yet (§3).

## 1. Selection criteria

| # | Criterion | Why | Check |
|---|---|---|---|
| 1 | Runs locally on CPU; weights downloaded once, then offline | Pilot data never leaves the environment (T-ID-03) | Run with `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` |
| 2 | No `trust_remote_code` | No arbitrary code from the model repo | Loads with the flag off |
| 3 | Permissive licence (Apache-2.0 or MIT) on the weights | Reuse and handover | Ajendra verifies on the model card |
| 4 | English quality on short product text | MVP is English only (DS-11) | Evaluation set (§3) |
| 5 | Small: download size, RAM and latency at pilot volume | Compose demo machine, no GPU | Measure embedding 30–300 records |
| 6 | Fixed output dimension | Vishal's pgvector column needs it (TD-01) | Read from the model config |
| 7 | Maintained, widely used | Supportability | Release history |

## 2. Candidate shortlist

These are **candidates to evaluate, not recommendations**. Licences and sizes come from public model cards and must be re-verified by Ajendra at evaluation time.

| Candidate | Library | Dimension | Stated licence | Notes |
|---|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | sentence-transformers | 384 | Apache-2.0 | Very small and fast; widely used baseline |
| `BAAI/bge-small-en-v1.5` | sentence-transformers or FastEmbed | 384 | MIT | Strong retrieval quality for its size |
| `intfloat/e5-small-v2` | sentence-transformers | 384 | MIT | Needs `query:` / `passage:` prefixes |

The library choice (sentence-transformers needs PyTorch; FastEmbed uses ONNX Runtime) is part of D-11. ARCHITECTURE.md §1 records `sentence-transformers` as the evaluated library and FastEmbed as pending confirmation.

## 3. Evaluation plan

1. Build a synthetic set with Harish: requirement texts paired with product texts labelled relevant or irrelevant. It must include near-duplicates, synonyms and unrelated-but-same-category items. No real data.
2. For each candidate, embed with the Stage 1 template (`embedding-text-v0`). Record precision of the top results and how well relevant pairs separate from irrelevant ones, plus load time, RAM and latency.
3. Record model ID, revision and library versions in the results file (M6-AC7, M11-AC8). Report only what was observed on that set.
4. Ajendra reviews licence, offline loading, telemetry and dependency size. The proposal goes to Aryan for §9.

## 4. Only if a §14.2 experiment is approved

- Record D-11 in ARCHITECTURE.md §9 after Ajendra's review. Then set `EMBEDDING_MODEL_NAME` in the environment of the experiment only, never in committed defaults.
- Label every output "AI suggestion; requires human confirmation". It must never feed eligibility or a result.
- Any vector column (TD-01) would be Vishal's, with the recorded dimension.
