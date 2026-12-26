import uuid

from django.http import JsonResponse
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

from config.authentication import CsrfFailed


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This record has been modified by another process. Please refresh and try again."
    default_code = "conflict"


class InvalidTransition(APIException):
    """A workflow action or edit that the record's current state does not allow (400 invalid_transition)."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This action is not allowed in the record's current state."
    default_code = "invalid_transition"


def ensure_version_current(instance, validated_version, message=None):
    """
    Optimistic-concurrency check shared by every versioned serializer (409 on conflict).

    Compares the *validated* client version (an int from the serializer's IntegerField,
    so "1.0" is already 1 and "abc" was already rejected with 400) with the stored one.
    Nothing to check on create or when the client sent no version.
    """
    if instance is None or validated_version is None:
        return
    if validated_version != instance.version:
        raise ConflictError(message or ConflictError.default_detail)


def csrf_failure(request, reason=""):
    """
    QA-005 / M1-AC3 / TD-05: Standardized JSON CSRF failure view.
    Invoked by Django's CsrfViewMiddleware when CSRF cookie/token validation fails.
    Returns HTTP 403 with Content-Type: application/json and code 'csrf_failed'.
    """
    correlation_id = getattr(request, "correlation_id", str(uuid.uuid4()))
    return JsonResponse(
        {
            "code": "csrf_failed",
            "message": "CSRF verification failed. Request rejected.",
            "field_errors": {},
            "correlation_id": correlation_id,
        },
        status=status.HTTP_403_FORBIDDEN,
        content_type="application/json",
    )


def custom_404_handler(request, exception=None):
    """
    QA-006 / TD-09: API-aware 404 handler.
    Returns structured JSON 404 response for any /api/ request.
    Non-API requests retain standard HTML error page.
    """
    correlation_id = getattr(request, "correlation_id", str(uuid.uuid4()))
    if request.path.startswith("/api/") or "application/json" in request.headers.get(
        "Accept", ""
    ):
        return JsonResponse(
            {
                "code": "not_found",
                "message": "The requested API endpoint was not found.",
                "field_errors": {},
                "correlation_id": correlation_id,
            },
            status=status.HTTP_404_NOT_FOUND,
            content_type="application/json",
        )
    from django.views.defaults import page_not_found

    return page_not_found(request, exception)


def api_catchall_404(request, *args, **kwargs):
    """
    Catch-all view mounted at the end of /api/ patterns.
    Ensures unmatched API endpoints return JSON 404 in both DEBUG=True and DEBUG=False.
    """
    return custom_404_handler(request)


def custom_exception_handler(exc, context):
    """
    Standardized DRF Exception Handler.
    Enforces the response shape:
    {
        "code": "string",
        "message": "string",
        "field_errors": { "field_name": ["error"] },
        "correlation_id": "uuid"
    }

    Specific error code mappings:
    - NotAuthenticated -> 401 with code "not_authenticated"
    - PermissionDenied -> 403 with code "permission_denied"
    - ValidationError  -> 400 with code "validation_error"
    """
    # Call DRF's default exception handler first to get the standard response
    response = exception_handler(exc, context)

    # Get correlation_id from request if available
    request = context.get("request")
    correlation_id = getattr(request, "correlation_id", str(uuid.uuid4()))

    if response is None:
        # Unhandled 500 server error
        return Response(
            {
                "code": "internal_error",
                "message": "An unexpected server error occurred. Please contact support.",
                "field_errors": {},
                "correlation_id": correlation_id,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Determine standard code and message
    error_code = "error"
    message = "An error occurred."
    field_errors = {}

    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        error_code = "not_authenticated"
        message = "Authentication credentials were not provided or are invalid."
        response.status_code = status.HTTP_401_UNAUTHORIZED

    elif isinstance(exc, CsrfFailed):
        error_code = "csrf_failed"
        message = getattr(exc, "detail", CsrfFailed.default_detail)
        response.status_code = status.HTTP_403_FORBIDDEN

    elif isinstance(exc, InvalidTransition):
        error_code = "invalid_transition"
        message = getattr(exc, "detail", InvalidTransition.default_detail)
        response.status_code = status.HTTP_400_BAD_REQUEST

    elif isinstance(exc, PermissionDenied):
        error_code = "permission_denied"
        message = getattr(
            exc, "detail", "You do not have permission to perform this action."
        )
        response.status_code = status.HTTP_403_FORBIDDEN

    elif (
        isinstance(exc, ConflictError) or getattr(response, "status_code", None) == 409
    ):
        error_code = "conflict"
        message = getattr(
            exc,
            "detail",
            "This record has been modified by another process. Please refresh and try again.",
        )
        response.status_code = status.HTTP_409_CONFLICT

    elif isinstance(exc, ValidationError):
        error_code = "validation_error"
        message = "Input validation failed. Please check field errors."
        response.status_code = status.HTTP_400_BAD_REQUEST

        if isinstance(response.data, dict):
            for key, val in response.data.items():
                if isinstance(val, list):
                    field_errors[key] = [str(item) for item in val]
                else:
                    field_errors[key] = [str(val)]
        elif isinstance(response.data, list):
            field_errors["non_field_errors"] = [str(item) for item in response.data]

        # Preserve non_field_errors or detail as primary descriptive message
        if field_errors.get("non_field_errors"):
            message = field_errors["non_field_errors"][0]
        elif field_errors.get("detail"):
            message = field_errors["detail"][0]

    elif isinstance(exc, NotFound):
        error_code = "not_found"
        message = getattr(exc, "detail", "The requested resource was not found.")
        response.status_code = status.HTTP_404_NOT_FOUND

    elif isinstance(exc, MethodNotAllowed):
        error_code = "method_not_allowed"
        message = getattr(exc, "detail", f"Method '{request.method}' not allowed.")
        response.status_code = status.HTTP_405_METHOD_NOT_ALLOWED

    elif isinstance(exc, Throttled):
        error_code = "throttled"
        message = getattr(exc, "detail", "Request was throttled.")
        response.status_code = status.HTTP_429_TOO_MANY_REQUESTS

    else:
        # Default fallback
        if isinstance(response.data, dict) and "detail" in response.data:
            message = str(response.data["detail"])
        elif isinstance(response.data, str):
            message = response.data

    response.data = {
        "code": error_code,
        "message": str(message),
        "field_errors": field_errors,
        "correlation_id": correlation_id,
    }

    # Automatically audit denied actions (AC-23, §14.1)
    if response.status_code == status.HTTP_403_FORBIDDEN:
        try:
            from apps.audit.services import record_event

            user = getattr(request, "user", None) if request else None
            path = getattr(request, "path", "") if request else ""
            method = getattr(request, "method", "") if request else ""
            record_event(
                actor=user if (user and user.is_authenticated) else None,
                action="denied",
                object_type="access_control",
                object_id=path or "/",
                outcome="denied",
                reason=f"Forbidden access to {method} {path}: {message}",
                changes={"method": method, "path": path},
                correlation_id=correlation_id,
            )
        except Exception:  # noqa: BLE001, S110 - auditing must never change the error response
            pass

    return response
