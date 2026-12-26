"""
Shared API Dependencies.

FastAPI dependency providers for settings, the request correlation ID and the engine
service token.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.5.0.

NOTE ON ARCHITECTURE & DECISIONS:
# TD-13 (ARCHITECTURE.md §9; ISSUE-048, O-3; decided by Ajendra and Abhishek, 21 Dec 2026):
# every POST /match must carry the shared secret from MATCHING_INTERNAL_TOKEN in the
# X-Engine-Token header. require_engine_token() compares it in constant time and refuses the
# call with 401 when the header is missing or wrong, or when the engine has no token
# configured. The token is never logged or returned. GET /health stays open for the internal
# Docker health check. The engine is still reachable only on the internal Compose network.
"""

from __future__ import annotations

import hmac
import re
import uuid
from typing import Annotated

from fastapi import Header

from ai_matching.core.config import (
    EngineSettings,
    configured_engine_token,
    get_settings,
)
from ai_matching.core.exceptions import EngineTokenRejectedError
from ai_matching.core.logging import get_logger

_SAFE_CORRELATION_ID = re.compile(r"^[A-Za-z0-9\-_.]{1,100}$")

logger = get_logger("auth")


def settings_dependency() -> EngineSettings:
    return get_settings()


def resolve_correlation_id(raw: str | None) -> str:
    """Accept the caller's X-Correlation-ID only if it is a safe token; otherwise generate one."""
    if raw and _SAFE_CORRELATION_ID.match(raw):
        return raw
    return str(uuid.uuid4())


def correlation_id_dependency(
    x_correlation_id: Annotated[str | None, Header()] = None,
) -> str:
    return resolve_correlation_id(x_correlation_id)


def require_engine_token(
    x_engine_token: Annotated[str | None, Header()] = None,
) -> None:
    """
    TD-13: allow the call only when X-Engine-Token equals MATCHING_INTERNAL_TOKEN.

    The reason for a refusal (not configured, missing or invalid) is logged as a category only;
    neither the expected nor the supplied value is ever logged. The caller gets the same 401 in
    every case.
    """
    expected = configured_engine_token()
    if not expected:
        reason = "not_configured"
    elif not x_engine_token:
        reason = "missing"
    elif hmac.compare_digest(x_engine_token.encode("utf-8"), expected.encode("utf-8")):
        return
    else:
        reason = "invalid"
    logger.warning("engine_token_rejected reason=%s", reason)
    raise EngineTokenRejectedError()
