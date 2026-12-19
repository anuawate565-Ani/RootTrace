from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from backend.app.api.health import router as health_router
from backend.app.config import Settings
from backend.app.errors import ApiError, register_exception_handlers
from backend.app.logging_setup import configure_logging, request_id_var
from backend.app.static import mount_spa

logger = logging.getLogger("roottrace.access")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the single-origin RootTrace FastAPI application."""
    cfg = settings or Settings()
    configure_logging(cfg.log_level)

    app = FastAPI(
        title="RootTrace API",
        version=cfg.app_version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = cfg

    register_exception_handlers(app)

    @app.middleware("http")
    async def access_log_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        req_id = str(uuid.uuid4())
        token = request_id_var.set(req_id)
        start = time.perf_counter()
        status_code = 500
        try:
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
