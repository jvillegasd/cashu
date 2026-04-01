import time

from src.settings import settings
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class ResponseTimeMiddleware(BaseHTTPMiddleware):
    """Middleware to add X-Response-Time header to all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        process_time_to_ms = process_time * 1000
        response.headers["X-Response-Time"] = f"{process_time_to_ms:.2f}ms"
        return response  # type: ignore[no-any-return]


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        # Security headers
        response.headers["X-Frame-Options"] = "DENY"  # Prevent clickjacking
        response.headers["X-Content-Type-Options"] = (
            "nosniff"  # Prevent MIME type sniffing
        )
        response.headers["X-XSS-Protection"] = "1; mode=block"  # XSS protection
        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"  # Referrer policy
        )
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"  # Feature policy
        )

        # Content Security Policy (CSP)
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none';"
        )
        if settings.API_ENV.is_deployed:
            response.headers["Content-Security-Policy"] = csp_policy

        # Strict Transport Security (HSTS) - only for HTTPS
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )

        return response  # type: ignore[no-any-return]
