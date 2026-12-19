from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from backend.app.api.demo import router as demo_router
from backend.app.api.diagnoses import router as diagnoses_router
from backend.app.api.exercises import router as exercises_router
from backend.app.api.health import router as health_router
from backend.app.api.items import router as items_router
from backend.app.config import Settings
from backend.app.content.loader import load_content
from backend.app.errors import ApiError, error_response, register_exception_handlers
from backend.app.logging_setup import configure_logging, request_id_var
from backend.app.ratelimit import InMemoryRateLimiter
from backend.app.static import mount_spa
from backend.app.verifier.breaker import CircuitBreaker

logger = logging.getLogger("roottrace.access")

MAX_BODY_BYTES = 4096


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the single-origin RootTrace FastAPI application."""
    cfg = settings or Settings()
    configure_logging(cfg.log_level)

    bundle = load_content(cfg.content_dir, cfg.reviews_dir)

    app = FastAPI(
        title="RootTrace API",
        version=cfg.app_version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = cfg
    app.state.content = bundle
    app.state.diagnosis_limiter = InMemoryRateLimiter(max_requests=20, window_seconds=60.0)
    app.state.exercise_limiter = InMemoryRateLimiter(max_requests=60, window_seconds=60.0)
    app.state.verifier_breaker = CircuitBreaker(failure_threshold=3, cooldown_seconds=120.0)

    register_exception_handlers(app)

    @app.middleware("http")
    async def access_log_and_size_limit_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        req_id = str(uuid.uuid4())
        token = request_id_var.set(req_id)
        start = time.perf_counter()
        status_code = 500
        try:
            content_length = request.headers.get("content-length")
            if content_length is not None:
                try:
                    if int(content_length) > MAX_BODY_BYTES:
                        resp = error_response(
                            413, "payload_too_large", "Request body exceeds 4 KB limit."
                        )
                        status_code = resp.status_code
                        resp.headers["X-Request-Id"] = req_id
                        return resp
                except ValueError:
                    pass
            body_bytes = await request.body()
            if len(body_bytes) > MAX_BODY_BYTES:
                resp = error_response(413, "payload_too_large", "Request body exceeds 4 KB limit.")
                status_code = resp.status_code
                resp.headers["X-Request-Id"] = req_id
                return resp

            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-Id"] = req_id
            return response
        finally:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                "request",
                extra={
                    "request_id": req_id,
                    "route": request.url.path,
                    "status": status_code,
                    "latency_ms": latency_ms,
                },
            )
            request_id_var.reset(token)

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(items_router, prefix="/api/v1")
    app.include_router(demo_router, prefix="/api/v1")
    app.include_router(diagnoses_router, prefix="/api/v1")
    app.include_router(exercises_router, prefix="/api/v1")

    @app.api_route(
        "/api/{rest:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
        include_in_schema=False,
    )
    async def unknown_api_route(rest: str) -> Response:
        raise ApiError(404, "not_found", f"Unknown API path: /api/{rest}")

    mount_spa(app, cfg.frontend_dist_dir)
    return app


app = create_app()
