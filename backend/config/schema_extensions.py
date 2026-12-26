"""drf-spectacular extensions for project-specific classes (loaded from config/urls.py)."""

from drf_spectacular.authentication import SessionScheme


class CsrfAwareSessionScheme(SessionScheme):
    """Describe CsrfAwareSessionAuthentication (ISSUE-011) as the same cookieAuth scheme."""

    target_class = "config.authentication.CsrfAwareSessionAuthentication"
