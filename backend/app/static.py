from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, HTMLResponse

from backend.app.errors import ApiError


def mount_spa(app: FastAPI, dist_dir: Path) -> None:
    """Serve built frontend static files and SPA fallback for non-API GET routes."""
    resolved_dist = dist_dir.resolve()
    index_file = resolved_dist / "index.html"

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(request: Request, full_path: str) -> Response:
        if request.url.path.startswith("/api"):
            raise ApiError(404, "not_found", "API endpoint not found.")

        if full_path:
            candidate = (resolved_dist / full_path).resolve()
            if resolved_dist in candidate.parents and candidate.is_file():
                return FileResponse(candidate)

        if index_file.is_file():
            return FileResponse(index_file, media_type="text/html")

        return HTMLResponse(
            content=(
                "<!doctype html><html><head><title>RootTrace</title></head>"
                "<body><p>Frontend build not found.</p></body></html>"
            ),
            status_code=200,
        )
