"""
Matching API Endpoints.

Defines POST /match for evaluating one buyer requirement version against its
candidate pool with the Baseline v2.2 deterministic rules engine (D-21). The
route is thin: validation is done by the MatchRequest schema, work by
services/matching_pipeline.py, and error mapping (with an error reference,
D-26) by the exception handlers in main.py. Every call must carry the engine service
token (TD-13); the router-level dependency checks it before the body is processed.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.5.0.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from ai_matching.api.dependencies import (
    correlation_id_dependency,
    require_engine_token,
)
from ai_matching.schemas.matching import MatchRequest
from ai_matching.schemas.result import MatchResponse
from ai_matching.services.matching_pipeline import run_pipeline

router = APIRouter(tags=["matching"], dependencies=[Depends(require_engine_token)])


@router.post("/match", response_model=MatchResponse)
def match(
    request: MatchRequest,
    correlation_id: Annotated[str, Depends(correlation_id_dependency)],
) -> MatchResponse:
    if not request.correlation_id:
        request = request.model_copy(update={"correlation_id": correlation_id})
    return run_pipeline(request)
