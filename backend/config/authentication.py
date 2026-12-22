"""Session authentication that reports CSRF failures with the API's own error code."""

from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied


class CsrfFailed(PermissionDenied):
    """CSRF check failed on a session-authenticated API call (403 csrf_failed, TD-06).

    Defined here, not in config.exceptions, because this module is imported while DRF loads
    its settings; config.exceptions imports rest_framework.views and would be circular.
    """

    default_detail = "CSRF verification failed. Request rejected."
    default_code = "csrf_failed"


class CsrfAwareSessionAuthentication(SessionAuthentication):
    """
    DRF's SessionAuthentication raises a plain PermissionDenied ("CSRF Failed: ...") for a
    session-authenticated request without a valid CSRF token, which the API reported as
    403 permission_denied. The frontend refreshes the token and retries only on csrf_failed
    (ARCHITECTURE.md §7, TD-06), so raise the dedicated CsrfFailed error instead (ISSUE-011).
    """

    def enforce_csrf(self, request):
        try:
            super().enforce_csrf(request)
        except PermissionDenied as exc:
            raise CsrfFailed(exc.detail) from exc
