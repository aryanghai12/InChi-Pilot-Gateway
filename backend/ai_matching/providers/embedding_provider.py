"""
Pending removal (NEW-29). Not part of the matching engine.

BNCS did not approve semantic similarity (8 Dec 2026, D-28) and D-11 is closed,
so the semantic module (providers, similarity, configuration, health fields and
optional requirements) was removed from the engine.

Only this loader remains, because Ajendra's security test `test_sec_19` in
apps/accounts/tests/test_security_posture.py imports it to check its safe
defaults (CPU only, no remote code). Nothing in ai_matching imports this module,
and the engine image does not install sentence-transformers. Delete the whole
providers/ package once test_sec_19 no longer imports it (NEW-29; Ajendra reviews).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

from __future__ import annotations

from typing import Any


def _load_sentence_transformer(
    model_name: str, cache_dir: str | None, local_files_only: bool
) -> Any:
    """Unused by the engine. Kept only for test_sec_19 until NEW-29 is closed."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        model_name,
        device="cpu",
        cache_folder=cache_dir,
        trust_remote_code=False,
        local_files_only=local_files_only,
    )
