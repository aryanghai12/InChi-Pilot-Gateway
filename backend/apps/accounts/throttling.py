import hashlib

from rest_framework.exceptions import ParseError, UnsupportedMediaType
from rest_framework.throttling import ScopedRateThrottle


def normalise_attempted_email(data):
    """Normalise the submitted login email without trusting client-supplied types."""
    raw = data.get("email") if hasattr(data, "get") else None
    if isinstance(raw, str):
        return raw.strip().lower()[:254] or None
    return None


class FailedLoginRateThrottle(ScopedRateThrottle):
    """
    TD-04 / NEW-06: Enforce login-scope throttling (default 5/minute per Gunicorn
    worker, i.e. up to 5 * GUNICORN_WORKERS across the default 3-worker Compose
    runtime while Django uses default LocMemCache) on repeated failed login attempts
    per normalised attempted email (with REMOTE_ADDR fallback when email is omitted),
    ignoring untrusted X-Forwarded-For headers behind the Next.js proxy.
    """

    scope_attr = "throttle_scope"

    def allow_request(self, request, view):
        scope = getattr(view, self.scope_attr, None)
        if not scope:
            return True

        self.scope = scope
        self.rate = self.get_rate()
        self.num_requests, self.duration = self.parse_rate(self.rate)
        if self.rate is None or self.num_requests is None or self.duration is None:
            return True

        self.key = self.get_cache_key(request, view)
        if self.key is None:
            return True

        self.history = list(self.cache.get(self.key, []))
        self.now = self.timer()

        while self.history and self.history[-1] <= self.now - self.duration:
            self.history.pop()

        if len(self.history) >= self.num_requests:
            return self.throttle_failure()
        return True

    def get_cache_key(self, request, view):
        # Behind Next.js (TD-09), client-supplied X-Forwarded-For headers cannot be trusted.
        # Key on normalised attempted email (hashed to avoid raw PII in cache keys), falling
        # back strictly to REMOTE_ADDR when email is absent or body cannot be parsed.
        try:
            body = getattr(request, "data", None)
        except (ParseError, UnsupportedMediaType):
            body = None
        attempted_email = normalise_attempted_email(body)
        if attempted_email:
            digest = hashlib.sha256(attempted_email.encode("utf-8")).hexdigest()
            ident = f"email:{digest}"
        else:
            remote_addr = request.META.get("REMOTE_ADDR") or "unknown"
            ident = f"ip:{remote_addr}"
        return self.cache_format % {
            "scope": self.scope,
            "ident": ident,
        }

    def record_failure(self, request):
        """Record a failed login timestamp against the caller's throttle bucket."""
        if not getattr(self, "key", None) or self.rate is None:
            return
        history = list(self.cache.get(self.key, []))
        now = self.timer()
        while history and history[-1] <= now - self.duration:
            history.pop()
        history.insert(0, now)
        self.cache.set(self.key, history, self.duration)
