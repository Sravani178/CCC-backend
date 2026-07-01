from __future__ import annotations

import time
import uuid

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.responses import error_response
from app.config import API_KEY
from app.utils.logger import logger


PUBLIC_PATHS = {
    "/docs",
    "/openapi.json",
    "/redoc",
    "/api/health",
    "/api/health/quick",
    "/api/slack/events",
}


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()

        response = await call_next(request)

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = str(duration_ms)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"

        logger.info(
            f"[HTTP] {request.method} {request.url.path} "
            f"status={response.status_code} duration_ms={duration_ms} "
            f"request_id={request_id}"
        )

        return response


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if not API_KEY:
            return await call_next(request)

        path = request.url.path

        if path in PUBLIC_PATHS:
            return await call_next(request)

        if not path.startswith("/api"):
            return await call_next(request)

        provided_key = request.headers.get("X-API-Key")

        if provided_key != API_KEY:
            return JSONResponse(
                status_code=401,
                content=error_response(
                    code="UNAUTHORIZED",
                    message="Invalid or missing API key",
                    trace_id=getattr(request.state, "request_id", None)
                )
            )

        return await call_next(request)
