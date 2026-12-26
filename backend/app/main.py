from __future__ import annotations

import hmac
import logging
import secrets
import time
import uuid
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response

from backend.app.api.admin import router as admin_router
from backend.app.api.auth import router as auth_router
from backend.app.api.catalog import router as catalog_router
from backend.app.api.demo import router as demo_router
from backend.app.api.diagnoses import router as diagnoses_router
from backend.app.api.exercises import router as exercises_router
from backend.app.api.health import router as health_router
from backend.app.api.items import router as items_router
from backend.app.api.reports import router as reports_router
from backend.app.api.student import router as student_router
from backend.app.api.teacher import router as teacher_router
from backend.app.auth.security import CSRF_COOKIE_NAME, CSRF_HEADER_NAME, SESSION_COOKIE_NAME
from backend.app.config import Settings
from backend.app.content.loader import load_content
from backend.app.db.seed import seed_content, seed_demo_users_and_activity
from backend.app.db.session import build_engine, create_session_factory, init_schema
from backend.app.errors import ApiError, error_response, register_exception_handlers
from backend.app.logging_setup import configure_logging, request_id_var
from backend.app.ratelimit import DatabaseRateLimiter
from backend.app.static import mount_spa
from backend.app.verifier.breaker import CircuitBreaker

logger = logging.getLogger("roottrace.access")

MAX_BODY_BYTES = 4096
MAX_PLATFORM_BODY_BYTES = 16384
_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
_DEV_ALLOWED_ORIGINS = {
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:8010",
    "http://localhost:8010",
}


def _extract_origin(raw: str) -> str | None:
    parsed = urlsplit(raw.strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"
    return None


def _is_allowed_origin(request: Request, cfg: Settings, candidate: str) -> bool:
    origin = _extract_origin(candidate)
    if origin is None:
        return False
    host = request.headers.get("host", "").strip().lower()
    if host and origin in {f"http://{host}", f"https://{host}"}:
        return True
    configured = {
        o.strip().lower().rstrip("/") for o in cfg.allowed_origins.split(",") if o.strip()
    }
    if origin in configured:
        return True
    return cfg.app_env != "production" and origin in _DEV_ALLOWED_ORIGINS


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the single-origin RootTrace FastAPI application."""
    cfg = settings or Settings()
    configure_logging(cfg.log_level)

    bundle = load_content(cfg.content_dir, cfg.reviews_dir)
    engine = build_engine(cfg.database_url)
    session_factory = create_session_factory(engine)
    if cfg.auto_create_schema:
        init_schema(engine)
        with session_factory() as db_session:
            seed_content(db_session, bundle, cfg.catalog_dir)
            if cfg.seed_demo_data and cfg.app_env != "production":
                seed_demo_users_and_activity(db_session, bundle)

    secret_key = cfg.auth_secret_key.strip()
    if cfg.app_env == "production" and len(secret_key) < 16:
        raise ValueError(
            "AUTH_SECRET_KEY must be set to at least 16 characters when APP_ENV=production."
        )
    if not secret_key:
        secret_key = secrets.token_urlsafe(32)

    app = FastAPI(
        title="RootTrace API",
        version=cfg.app_version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = cfg
    app.state.content = bundle
    app.state.db_engine = engine
    app.state.db_session_factory = session_factory
    app.state.auth_secret_key = secret_key
    app.state.auth_limiter = DatabaseRateLimiter(
        session_factory, max_requests=20, window_seconds=60.0
    )
    app.state.auth_account_limiter = DatabaseRateLimiter(
        session_factory, max_requests=10, window_seconds=60.0
    )
    app.state.register_limiter = DatabaseRateLimiter(
        session_factory, max_requests=15, window_seconds=60.0
    )
    app.state.diagnosis_limiter = DatabaseRateLimiter(
        session_factory, max_requests=30, window_seconds=60.0
    )
    app.state.exercise_limiter = DatabaseRateLimiter(
        session_factory, max_requests=60, window_seconds=60.0
    )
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
            path = request.url.path
            # CSRF defense for cookie-authenticated or auth-write API mutations
            if request.method in _UNSAFE_METHODS and path.startswith("/api/"):
                auth_header = request.headers.get("authorization", "")
                has_bearer = auth_header.lower().startswith("bearer ")
                if not has_bearer:
                    origin_hdr = request.headers.get("origin")
                    referer_hdr = request.headers.get("referer")
                    if origin_hdr is not None and not _is_allowed_origin(request, cfg, origin_hdr):
                        resp = error_response(
                            403, "csrf_origin_rejected", "Cross-origin request rejected."
                        )
                        status_code = resp.status_code
                        resp.headers["X-Request-Id"] = req_id
                        return resp
                    if (
                        origin_hdr is None
                        and referer_hdr is not None
                        and not _is_allowed_origin(request, cfg, referer_hdr)
                    ):
                        resp = error_response(
                            403, "csrf_origin_rejected", "Cross-origin request rejected."
                        )
                        status_code = resp.status_code
                        resp.headers["X-Request-Id"] = req_id
                        return resp
                    is_csrf_exempt_stateless = path in {
                        "/api/v1/auth/login",
                        "/api/v1/auth/register",
                        "/api/v1/diagnoses",
                    } or path.startswith("/api/v1/exercises/")
                    if SESSION_COOKIE_NAME in request.cookies and not is_csrf_exempt_stateless:
                        csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME, "")
                        csrf_header = request.headers.get(CSRF_HEADER_NAME, "")
                        if (
                            not csrf_cookie
                            or not csrf_header
                            or not hmac.compare_digest(csrf_cookie, csrf_header)
                        ):
                            resp = error_response(
                                403,
                                "csrf_token_invalid",
                                "Missing or invalid CSRF token for cookie-authenticated request.",
                            )
                            status_code = resp.status_code
                            resp.headers["X-Request-Id"] = req_id
                            return resp

            is_platform_write = path.startswith(
                (
                    "/api/v1/admin",
                    "/api/v1/auth",
                    "/api/v1/catalog",
                    "/api/v1/student",
                    "/api/v1/teacher",
                    "/api/v1/reports",
                )
            )
            limit = MAX_PLATFORM_BODY_BYTES if is_platform_write else MAX_BODY_BYTES
            limit_label = "16 KB" if is_platform_write else "4 KB"
            content_length = request.headers.get("content-length")
            if content_length is not None:
                try:
                    if int(content_length) > limit:
                        resp = error_response(
                            413, "payload_too_large", f"Request body exceeds {limit_label} limit."
                        )
                        status_code = resp.status_code
                        resp.headers["X-Request-Id"] = req_id
                        return resp
                except ValueError:
                    pass
            body_bytes = await request.body()
            if len(body_bytes) > limit:
                resp = error_response(
                    413, "payload_too_large", f"Request body exceeds {limit_label} limit."
                )
                status_code = resp.status_code
                resp.headers["X-Request-Id"] = req_id
                return resp

            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-Id"] = req_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            if path.startswith("/api/"):
                response.headers["Cache-Control"] = "no-store"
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
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(catalog_router, prefix="/api/v1")
    app.include_router(student_router, prefix="/api/v1")
    app.include_router(teacher_router, prefix="/api/v1")
    app.include_router(reports_router, prefix="/api/v1")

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
