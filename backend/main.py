import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
STATUS_PAGES = frozenset({403, 404, 500, 503})
MAINTENANCE_PATHS = frozenset({
    "/favicon.svg",
    "/logo.svg",
    "/status.css",
    "/updates",
    "/updates/",
    "/updates/index.html",
})

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def error_page(status_code, headers=None):
    response_headers = dict(headers or {})
    response_headers.setdefault("cache-control", "no-store")
    return FileResponse(
        FRONTEND / f"{status_code}.html",
        status_code=status_code,
        headers=response_headers,
    )


@app.exception_handler(HTTPException)
async def render_http_error(request: Request, exc: HTTPException):
    if exc.status_code in STATUS_PAGES:
        return error_page(exc.status_code, exc.headers)
    return await http_exception_handler(request, exc)


@app.exception_handler(Exception)
async def render_server_error(request: Request, exc: Exception):
    return error_page(500)


@app.middleware("http")
async def maintenance_mode(request: Request, call_next):
    if os.getenv("LENDY_MAINTENANCE") == "1" and request.url.path not in MAINTENANCE_PATHS:
        return error_page(503)
    return await call_next(request)


# Keep application routes above the static frontend mount.
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
