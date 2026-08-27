import logging
import time
from collections import defaultdict
from typing import Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

import config

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Cache-Control"] = "no-store"
        return response


def _extract_rate_limit_key(request: Request) -> tuple[str, Optional[int]]:
    api_key = request.headers.get("x-api-key")
    if api_key and api_key.startswith("cos_"):
        return (api_key[:12], None)
    return (request.client.host if request.client else "unknown", None)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_window: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.requests_per_window = requests_per_window
        self.window_seconds = window_seconds
        self._windows: dict[str, list[float]] = defaultdict(list)
        self._key_windows: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        bucket_key, custom_limit = _extract_rate_limit_key(request)
        effective_limit = custom_limit or self.requests_per_window

        if not config.RATE_LIMIT_ENABLED:
            response = await call_next(request)
            response.headers["X-RateLimit-Limit"] = str(effective_limit)
            response.headers["X-RateLimit-Remaining"] = str(effective_limit)
            response.headers["X-RateLimit-Reset"] = str(int(time.time() + self.window_seconds))
            return response

        now = time.time()
        cutoff = now - self.window_seconds

        if bucket_key.startswith("cos_"):
            window = self._key_windows[bucket_key]
        else:
            window = self._windows[bucket_key]

        window[:] = [t for t in window if t > cutoff]
        window.append(now)

        remaining = max(0, effective_limit - len(window))
        reset_time = int(now + self.window_seconds)

        if len(window) > effective_limit:
            logger.warning("Rate limit exceeded for %s (%d requests)", bucket_key, len(window))
            return Response(
                status_code=429,
                content='{"detail": "Rate limit exceeded. Try again later."}',
                media_type="application/json",
                headers={
                    "Retry-After": str(self.window_seconds),
                    "X-RateLimit-Limit": str(effective_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_time),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(effective_limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_time)
        return response
