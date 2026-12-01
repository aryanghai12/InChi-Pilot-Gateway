from rest_framework.throttling import ScopedRateThrottle


class FailedLoginRateThrottle(ScopedRateThrottle):
    """
    TD-04 / NEW-06: Enforce login-scope throttling (default 5/minute) on repeated
    failed login attempts per client IP without blocking legitimate sessions.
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
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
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
