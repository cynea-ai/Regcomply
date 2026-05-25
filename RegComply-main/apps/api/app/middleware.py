"""Application middleware: structured logging, rate limiting, data isolation audit."""
import json
import time
import uuid
import logging
from datetime import datetime, timezone
from collections import defaultdict
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("regcomply")


# ── Structured JSON Logging ───────────────────────────────────────────────


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request/response as structured JSON."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start = time.time()

        # Extract user info from token if available
        user_id = None
        org_id = None
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                from app.services.auth_service import decode_token
                payload = decode_token(auth_header[7:])
                user_id = payload.get("sub")
                org_id = payload.get("org_id")
            except Exception:
                pass

        response = await call_next(request)
        duration_ms = round((time.time() - start) * 1000, 2)

        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "method": request.method,
            "path": str(request.url.path),
            "status": response.status_code,
            "duration_ms": duration_ms,
            "user_id": user_id,
            "org_id": org_id,
            "client_ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent", "")[:100],
        }

        if response.status_code >= 500:
            logger.error(json.dumps(log_data))
        elif response.status_code >= 400:
            logger.warning(json.dumps(log_data))
        else:
            logger.info(json.dumps(log_data))

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id
        return response


# ── Rate Limiting ─────────────────────────────────────────────────────────


class RateLimitState:
    """In-memory rate limit tracking. Replace with Redis for multi-instance."""

    def __init__(self):
        self.requests: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, max_requests: int, window_seconds: int) -> bool:
        """Returns True if request is allowed, False if rate limited."""
        now = time.time()
        cutoff = now - window_seconds

        # Clean old entries
        self.requests[key] = [t for t in self.requests[key] if t > cutoff]

        if len(self.requests[key]) >= max_requests:
            return False

        self.requests[key].append(now)
        return True


rate_limit_state = RateLimitState()

# Rate limits by path prefix
RATE_LIMITS = {
    "/api/copilot": {"max_requests": 30, "window_seconds": 60},
    "/api/pipeline/trigger": {"max_requests": 5, "window_seconds": 300},
    "/api/pipeline/upload": {"max_requests": 10, "window_seconds": 300},
    "/api/auth/login": {"max_requests": 10, "window_seconds": 60},
    "/api/auth/register": {"max_requests": 5, "window_seconds": 300},
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-org rate limiting on sensitive endpoints."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = str(request.url.path)

        # Find applicable rate limit
        limit_config = None
        for prefix, config in RATE_LIMITS.items():
            if path.startswith(prefix):
                limit_config = config
                break

        if limit_config:
            # Use org_id from token, or IP as fallback
            rate_key = request.client.host if request.client else "unknown"
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                try:
                    from app.services.auth_service import decode_token
                    payload = decode_token(auth_header[7:])
                    rate_key = payload.get("org_id", rate_key)
                except Exception:
                    pass

            rate_key = f"{path.split('/')[2]}:{rate_key}"  # e.g. "copilot:org-uuid"

            if not rate_limit_state.check(
                rate_key, limit_config["max_requests"], limit_config["window_seconds"]
            ):
                return Response(
                    content=json.dumps({
                        "detail": "Rate limit exceeded. Please try again later.",
                    }),
                    status_code=429,
                    media_type="application/json",
                    headers={
                        "Retry-After": str(limit_config["window_seconds"]),
                        "X-RateLimit-Limit": str(limit_config["max_requests"]),
                    },
                )

        return await call_next(request)
