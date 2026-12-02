"""
Semantic Similarity Coordinator — OPTIONAL module, OUT OF MVP SCOPE.

Under D-21 the MVP engine is the Baseline v2.2 deterministic rules engine; it does
not call this module, and matching never requires it. Semantic similarity is only
a v2.2 §3 "Could": a suggestion that needs explicit human confirmation, never an
eligibility input and never a fallback or alternative engine (D-26).

compute_semantic_similarities() embeds the requirement text and every candidate
text in one provider call, validates the provider output, and returns raw cosine
similarities in candidate order. Any provider or vector problem raises; there is
no partial or default result.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Kept, unused by the pipeline, for a possible approved v2.2 §14.2 experiment.

NOTE ON ARCHITECTURE & DECISIONS:
# D-11 (embedding model) is not recorded; any use needs BNCS approval (v2.2 §14.2).
"""

from __future__ import annotations

from collections.abc import Sequence

from ai_matching.core.exceptions import EmbeddingGenerationError
from ai_matching.providers.base import EmbeddingProvider
from ai_matching.services.similarity import cosine_similarities


def compute_semantic_similarities(
    provider: EmbeddingProvider, requirement_text: str, candidate_texts: Sequence[str]
) -> list[float]:
    """Raw cosine similarity of the requirement against each candidate text, in order."""
    if not requirement_text:
        raise EmbeddingGenerationError("Requirement text for embedding is empty.")
    if not candidate_texts:
        return []

    texts = [requirement_text, *candidate_texts]
    try:
        vectors = provider.embed(texts)
    except EmbeddingGenerationError:
        raise
    except Exception as exc:  # provider internals must never leak or be swallowed
        raise EmbeddingGenerationError("The embedding provider raised an unexpected error.") from exc

    if len(vectors) != len(texts):
        raise EmbeddingGenerationError(
            f"Embedding provider returned {len(vectors)} vectors for {len(texts)} texts."
        )
    return cosine_similarities(vectors[0], vectors[1:])
