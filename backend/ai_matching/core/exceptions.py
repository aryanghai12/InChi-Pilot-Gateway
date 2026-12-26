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
Status: Contract 0.5.0.
"""


class MatchingEngineException(Exception):
    """Base class for all engine errors. Never raised directly."""

    code = "engine_error"
    http_status = 500
    default_message = "The matching engine failed to process the request."

    def __init__(
        self,
        message: str | None = None,
        field_errors: dict[str, list[str]] | None = None,
    ):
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
    default_message = (
        "The buyer requirement is not Ready for Matching; no match run can be created."
    )


class CategoryNotActiveError(MatchingEngineException):
    """Configuration v1.3: the requirement's category is a Phase 2 category, so it cannot be matched."""

    code = "category_not_active"
    http_status = 409
    # APR-16 text (core.constants.INACTIVE_CATEGORY_TEXT), then what happens.
    default_message = "Category is not active for the MVP demonstration (Phase 2). No match run is created."


class RequirementIncompleteError(MatchingEngineException):
    """The requirement lacks a value every candidate needs (v2.2 §9.1 minimum buyer requirement)."""

    code = "requirement_incomplete"
    http_status = 422
    default_message = (
        "The buyer requirement is missing information that matching needs."
    )


class RuleEvaluationError(MatchingEngineException):
    """Deterministic rule evaluation could not be completed (D-26). The run fails with no results."""

    code = "rule_evaluation_failed"
    http_status = 500
    default_message = "Deterministic rule evaluation could not be completed. No results were produced."


class EngineTokenRejectedError(MatchingEngineException):
    """
    TD-13: the X-Engine-Token header is missing, wrong, or the engine has no token configured.
    One message for all three, so a caller learns nothing about which check failed. Django
    turns the 401 into a Failed run with this error reference (D-26).
    """

    code = "engine_token_rejected"
    http_status = 401
    default_message = (
        "The matching engine refused the call: the service token is missing or invalid."
    )


class ConfigurationError(MatchingEngineException):
    """Engine configuration (environment variables) is invalid."""

    code = "engine_configuration_error"
    http_status = 500
    default_message = "The matching engine is misconfigured."
