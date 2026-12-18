"""
Health and Diagnostic Endpoints.

GET /health reports liveness, the contract and rules versions, and the engine
mode. The engine has no semantic module (BNCS, 8 Dec 2026, D-28; NEW-29), so
there is nothing else to report. No secret or payload value is reported.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.4.0.
"""

from fastapi import APIRouter

from ai_matching.core.constants import (
    CONTRACT_VERSION,
    RULES_VERSION,
    SERVICE_NAME,
    EngineMode,
)

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "contract_version": CONTRACT_VERSION,
        "engine": EngineMode.DETERMINISTIC_RULES.value,
        "rules_version": RULES_VERSION,
    }
