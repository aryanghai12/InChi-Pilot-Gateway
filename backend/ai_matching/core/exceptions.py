"""
Core Domain Exceptions for the FastAPI Matching Engine.

Every engine failure is an explicit, typed exception carrying a stable error
code. The API layer converts them into the error envelope
{"code", "message", "field_errors", "correlation_id", "error_reference"}
(ARCHITECTURE.md §5, D-26). No exception message may contain request payload
values or secrets.

D-26: when deterministic rule evaluation cannot be completed the engine raises,
so the run fails with an error reference and NO results. It never produces an
eligibility result, bypasses a mandatory rule or invokes an alternative engine.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.4.0-proposed.
"""


class MatchingEngineException(Exception):
    """Base class for all engine errors. Never raised directly."""

    code = "engine_error"
    http_status = 500
    default_message = "The matching engine failed to process the request."

    def __init__(self, message: str | None = None, field_errors: dict[str, list[str]] | None = None):
        self.message = message or self.default_message
        self.field_errors = field_errors or {}
        super().__init__(self.message)


class InvalidRequestError(MatchingEngineException):
    """The request is structurally valid JSON but violates the contract."""

    code = "validation_error"
    http_status = 422
    default_message = "The matching request failed validation."


class RequirementNotReadyError(MatchingEngineException):
    """v2.2 §9.2 rule 1 (requirement gate): the requirement is not Ready for Matching (AC-12)."""

    code = "requirement_not_ready"
    http_status = 409
    default_message = "The buyer requirement is not Ready for Matching; no match run can be created."


class CategoryNotActiveError(MatchingEngineException):
    """Configuration v1.3: the requirement's category is a Phase 2 category, so it cannot be matched."""

    code = "category_not_active"
    http_status = 409
    default_message = "The buyer requirement's category is not active for the MVP; no match run can be created."


class RequirementIncompleteError(MatchingEngineException):
    """The requirement lacks a value every candidate needs (v2.2 §9.1 minimum buyer requirement)."""

    code = "requirement_incomplete"
    http_status = 422
    default_message = "The buyer requirement is missing information that matching needs."


class RuleEvaluationError(MatchingEngineException):
    """Deterministic rule evaluation could not be completed (D-26). The run fails with no results."""

    code = "rule_evaluation_failed"
    http_status = 500
    default_message = "Deterministic rule evaluation could not be completed. No results were produced."


class ConfigurationError(MatchingEngineException):
    """Engine configuration (environment variables) is invalid."""

    code = "engine_configuration_error"
    http_status = 500
    default_message = "The matching engine is misconfigured."


# ---------------------------------------------------------------------------
# Optional semantic module only (v2.2 §3 "Could", out of MVP scope; never used by
# the MVP rules engine and never a fallback for it).
# ---------------------------------------------------------------------------


class EmbeddingGenerationError(MatchingEngineException):
    """Embedding provider unavailable or embedding generation failed."""

    code = "embedding_generation_failed"
    http_status = 503
    default_message = "Embedding generation failed."


class SimilarityComputationError(MatchingEngineException):
    """Vectors cannot be compared (empty, dimension mismatch, zero norm, non-finite)."""

    code = "similarity_computation_failed"
    http_status = 500
    default_message = "Semantic similarity could not be computed."
