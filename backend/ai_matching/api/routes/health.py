"""
Health and Diagnostic Endpoints.

GET /health reports liveness, the contract and rules versions, and the real
state of the OPTIONAL semantic module (v2.2 §3 "Could", out of MVP scope):
which provider is configured, whether a model name is configured, and whether
the sentence-transformers library is actually importable in this image
(ISSUE-048). Matching never requires the semantic module (D-21).

Nothing is imported or loaded to answer: the library check only looks the
package up. No model path, secret or payload value is reported.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.4.0-proposed.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from ai_matching.api.dependencies import settings_dependency
from ai_matching.core.config import EngineSettings
from ai_matching.core.constants import (
    CONTRACT_VERSION,
    RULES_VERSION,
    SERVICE_NAME,
    EngineMode,
)
from ai_matching.providers.embedding_provider import semantic_library_available

router = APIRouter(tags=["health"])


@router.get("/health")
def health(settings: Annotated[EngineSettings, Depends(settings_dependency)]) -> dict:
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "contract_version": CONTRACT_VERSION,
        "engine": EngineMode.DETERMINISTIC_RULES.value,
        "rules_version": RULES_VERSION,
        "semantic_required": False,
        "embedding_provider": settings.embedding_provider,
        "embedding_model_configured": settings.embedding_model_configured,
        "semantic_library_available": semantic_library_available(),
    }
