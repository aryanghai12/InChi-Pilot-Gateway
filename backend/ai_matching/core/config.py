"""
Application Configuration and Settings.

Reads FastAPI matching engine configuration from environment variables only
(ARCHITECTURE.md §5 "Configuration").

The MVP engine is the Baseline v2.2 deterministic rules engine (D-21). It needs
no model, weights or scoring configuration: its rules and RULES_VERSION live in
code (core/constants.py). BNCS did not approve semantic similarity (8 Dec 2026,
D-28) and D-11 is closed, so the engine reads no embedding settings (NEW-29).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.8.0.

Environment variables:
    MATCHING_ENGINE_HOST / MATCHING_ENGINE_PORT  bind address (default 127.0.0.1:8001)
    MATCHING_INTERNAL_TOKEN                      shared secret Django must send in X-Engine-Token
                                                 (TD-13); no default, never logged
    MATCHING_DICTIONARY_ENABLED                  dictionary v0.9.2 attributes; off by default and
                                                 only BNCS turns it on (NEW-54, APR-14)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from ai_matching.core.constants import DICTIONARY_ENV, ENGINE_TOKEN_ENV
from ai_matching.core.exceptions import ConfigurationError


@dataclass(frozen=True)
class EngineSettings:
    """Immutable engine settings resolved from the environment."""

    host: str
    port: int


def _parse_port(raw: str) -> int:
    try:
        port = int(raw)
    except ValueError as exc:
        raise ConfigurationError("MATCHING_ENGINE_PORT must be an integer.") from exc
    if not 1 <= port <= 65535:
        raise ConfigurationError("MATCHING_ENGINE_PORT must be between 1 and 65535.")
    return port


def load_settings(environ: dict[str, str] | None = None) -> EngineSettings:
    """Build settings from an environment mapping (defaults to os.environ)."""
    env = os.environ if environ is None else environ
    return EngineSettings(
        # Default to loopback; containers set MATCHING_ENGINE_HOST explicitly.
        host=env.get("MATCHING_ENGINE_HOST", "127.0.0.1").strip() or "127.0.0.1",
        port=_parse_port(env.get("MATCHING_ENGINE_PORT", "8001").strip() or "8001"),
    )


@lru_cache(maxsize=1)
def get_settings() -> EngineSettings:
    """Process-wide cached settings (FastAPI dependency)."""
    return load_settings()


def configured_engine_token(environ: dict[str, str] | None = None) -> str:
    """
    The engine token (TD-13) from MATCHING_INTERNAL_TOKEN, or "" when it is not set.

    Read on every call rather than cached, so the value in force is always the current
    environment's. There is deliberately no default: an unset token makes every /match
    call fail with 401 instead of silently accepting any caller. The value is a secret and
    is never logged or returned.
    """
    env = os.environ if environ is None else environ
    return env.get(ENGINE_TOKEN_ENV, "").strip()


def dictionary_attributes_enabled(environ: dict[str, str] | None = None) -> bool:
    """
    NEW-54 / APR-14 (BNCS, 31 Dec 2026): whether the four non-grade dictionary v0.9.2
    attributes are active. Switched OFF by default until BNCS activates them.
    """
    env = os.environ if environ is None else environ
    raw = env.get(DICTIONARY_ENV, "").strip().lower()
    return raw in {"1", "true", "yes", "on"}
