"""
Shared API Dependencies.

FastAPI dependency providers for settings and the request correlation ID.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.4.0-proposed.

NOTE ON ARCHITECTURE & DECISIONS:
# OPEN (ISSUE-048): service-to-service authentication between Django and this
# engine (THREAT_MODEL Boundary 3). Today the engine is reachable only on the
# internal Compose network (`expose`, no published port) and accepts any caller
# there. Ajendra and Abhishek decide whether to add a shared-secret header
# (ARCHITECTURE.md §9); if they do, it belongs here as a dependency. Proposal:
# docs/ai/MATCHING_CONTRACT.md §9, O-3.
"""

from __future__ import annotations

import re
import uuid
from typing import Annotated

from fastapi import Header

from ai_matching.core.config import EngineSettings, get_settings

_SAFE_CORRELATION_ID = re.compile(r"^[A-Za-z0-9\-_.]{1,100}$")


def settings_dependency() -> EngineSettings:
    return get_settings()


def resolve_correlation_id(raw: str | None) -> str:
    """Accept the caller's X-Correlation-ID only if it is a safe token; otherwise generate one."""
    if raw and _SAFE_CORRELATION_ID.match(raw):
        return raw
    return str(uuid.uuid4())


def correlation_id_dependency(x_correlation_id: Annotated[str | None, Header()] = None) -> str:
    return resolve_correlation_id(x_correlation_id)
