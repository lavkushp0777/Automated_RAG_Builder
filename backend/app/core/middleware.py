"""
Custom middleware for rate limiting and request logging
"""
import time
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import structlog
from app.core.config import settings

logger = structlog.get_logger()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiting (use Redis in production for distributed)."""

    def __init__(self, app, requests: int = 100, window: int = 60):
        super().__init__(app)
        self.requests = requests or settings.RATE_LIMIT_REQUESTS
        self.window = window or settings.RATE_LIMIT_WINDOW
        self._requests: dict = {}

    async def dispatch(self, request: Request, call_next):
        if settings.ENVIRONMENT == "development":
            return await call_next(request)
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # Clean old entries
        self._requests = {
            k: [(t, c) for t, c in v if now - t < self.window]
            for k, v in self._requests.items()
        }

        # Count requests for this client
        if client_ip not in self._requests:
            self._requests[client_ip] = []
        self._requests[client_ip] = [
            (t, c) for t, c in self._requests[client_ip] if now - t < self.window
        ]

        if len(self._requests[client_ip]) >= self.requests:
            return Response(
                content='{"detail":"Rate limit exceeded"}',
                status_code=429,
                media_type="application/json",
            )

        self._requests[client_ip].append((now, 1))
        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests with timing and status."""

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
        )
        return response
