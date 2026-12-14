"""
Application Configuration and Settings.

Reads FastAPI matching engine configuration from environment variables only
(ARCHITECTURE.md §5 "Configuration").

The MVP engine is the Baseline v2.2 deterministic rules engine (D-21). It needs
no model, weights or scoring configuration: its rules and RULES_VERSION live in
code (core/constants.py). The embedding settings below only configure the
optional semantic module (v2.2 §3 "Could", out of MVP scope), which the rules
engine never calls. This module is the single place where an embedding model
name is read; no other module reads or hard-codes it.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.4.0-proposed.

Environment variables:
    MATCHING_ENGINE_HOST / MATCHING_ENGINE_PORT  bind address (default 127.0.0.1:8001)
    EMBEDDING_PROVIDER             "none" (default) | "sentence_transformers"  — optional module only
    EMBEDDING_MODEL_NAME           model identifier; NO default in code (D-11 not recorded)
    EMBEDDING_MODEL_CACHE_DIR      optional local directory for model weights
    EMBEDDING_LOCAL_FILES_ONLY     "true" (default): never download at request time

NOTE ON ARCHITECTURE & DECISIONS:
# D-11 (embedding model) is not recorded and is not needed after D-21. Committed
#   defaults name no model (ISSUE-048).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from ai_matching.core.exceptions import ConfigurationError

# Values that mean "no model has been configured".
_UNSET_MODEL_MARKERS = {"", "tbd", "none", "tbd-d11-pending-approval"}

SUPPORTED_EMBEDDING_PROVIDERS = ("none", "sentence_transformers")

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}


@dataclass(frozen=True)
class EngineSettings:
    """Immutable engine settings resolved from the environment."""

    host: str
    port: int
    embedding_provider: str
    embedding_model_name: str | None
    embedding_model_cache_dir: str | None = None
    embedding_local_files_only: bool = True

    @property
    def embedding_model_configured(self) -> bool:
        return self.embedding_model_name is not None


def _parse_port(raw: str) -> int:
    try:
        port = int(raw)
    except ValueError as exc:
        raise ConfigurationError("MATCHING_ENGINE_PORT must be an integer.") from exc
    if not 1 <= port <= 65535:
        raise ConfigurationError("MATCHING_ENGINE_PORT must be between 1 and 65535.")
    return port


def _parse_bool(env: dict[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise ConfigurationError(f"{name} must be true or false.")


def load_settings(environ: dict[str, str] | None = None) -> EngineSettings:
    """Build settings from an environment mapping (defaults to os.environ)."""
    env = os.environ if environ is None else environ

    provider = env.get("EMBEDDING_PROVIDER", "none").strip().lower() or "none"
    if provider not in SUPPORTED_EMBEDDING_PROVIDERS:
        raise ConfigurationError(
            f"EMBEDDING_PROVIDER must be one of: {', '.join(SUPPORTED_EMBEDDING_PROVIDERS)}."
        )

    model_raw = env.get("EMBEDDING_MODEL_NAME", "").strip()
    model_name = None if model_raw.lower() in _UNSET_MODEL_MARKERS else model_raw
    if provider != "none" and model_name is None:
        raise ConfigurationError(f"EMBEDDING_MODEL_NAME is required when EMBEDDING_PROVIDER={provider}.")

    return EngineSettings(
        # Default to loopback; containers set MATCHING_ENGINE_HOST explicitly.
        host=env.get("MATCHING_ENGINE_HOST", "127.0.0.1").strip() or "127.0.0.1",
        port=_parse_port(env.get("MATCHING_ENGINE_PORT", "8001").strip() or "8001"),
        embedding_provider=provider,
        embedding_model_name=model_name,
        embedding_model_cache_dir=env.get("EMBEDDING_MODEL_CACHE_DIR", "").strip() or None,
        embedding_local_files_only=_parse_bool(env, "EMBEDDING_LOCAL_FILES_ONLY", True),
    )


@lru_cache(maxsize=1)
def get_settings() -> EngineSettings:
    """Process-wide cached settings (FastAPI dependency)."""
    return load_settings()
