import os
import re
import sys
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from backend.core.config import APP_NAME, APP_VERSION, get_resource_root
from backend.routers import (
    desktop,
    health,
    office_to_pdf,
    organize_security,
    other_to_pdf,
    pdf_advanced,
    pdf_enhance,
    pdf_preview,
    pdf_to_other,
    pdf_tools,
    updater,
)

_ALLOWED_HOSTNAMES = {"127.0.0.1", "localhost", "::1", "testserver"}
_LOCAL_ORIGIN_RE = re.compile(r"^https?://(127\.0\.0\.1|localhost|\[::1\])(?::(\d+))?$", re.IGNORECASE)


def _parse_host_header(raw_host: str) -> tuple[str, str | None]:
    host = (raw_host or "").strip().lower()
    if not host:
        return "", None
    if host.startswith("["):
        end = host.find("]")
        if end < 0:
            return host, None
        hostname = host[1:end]
        rest = host[end + 1 :]
        port = rest[1:] if rest.startswith(":") else None
        return hostname, port
    if host.count(":") == 1:
        hostname, port = host.split(":", 1)
        return hostname, port
    return host, None


def _is_allowed_origin(origin: str, allowed_port: str) -> bool:
    match = _LOCAL_ORIGIN_RE.match((origin or "").strip())
    if not match:
        return False
    origin_port = match.group(2)
    if allowed_port:
        if origin_port == allowed_port:
            return True
        return not getattr(sys, "frozen", False) and origin_port == "5173"
    return True


app = FastAPI(title=APP_NAME, version=APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def localhost_security_middleware(request: Request, call_next):
    allowed_port = os.environ.get("DOXWELD_ALLOWED_PORT", "").strip()
    raw_host = request.headers.get("host", "")
    hostname, port = _parse_host_header(raw_host)
    if raw_host and hostname not in _ALLOWED_HOSTNAMES:
        return JSONResponse(status_code=400, content={"detail": "Geçersiz Host başlığı."})
    if allowed_port and hostname in {"127.0.0.1", "localhost", "::1"} and port != allowed_port:
        return JSONResponse(status_code=400, content={"detail": "Geçersiz port."})

    path = request.url.path
    if path.startswith("/api/"):
        sec_fetch = request.headers.get("sec-fetch-site", "").strip().lower()
        if sec_fetch == "cross-site":
            return JSONResponse(status_code=403, content={"detail": "Çapraz site isteği engellendi."})
        origin = request.headers.get("origin", "").strip()
        is_sensitive = request.method not in ("GET", "HEAD", "OPTIONS") or path.startswith(
            ("/api/desktop/", "/api/updater/")
        )
        if origin and is_sensitive and not _is_allowed_origin(origin, allowed_port):
            return JSONResponse(status_code=403, content={"detail": "Yetkisiz kaynak (Origin) engellendi."})
        if allowed_port and origin and not _is_allowed_origin(origin, allowed_port):
            return JSONResponse(status_code=403, content={"detail": "Yetkisiz kaynak (Origin) engellendi."})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


app.include_router(health.router)
app.include_router(desktop.router)
app.include_router(office_to_pdf.router)
app.include_router(other_to_pdf.router)
app.include_router(pdf_to_other.router)
app.include_router(organize_security.router)
app.include_router(pdf_tools.router)
app.include_router(pdf_preview.router)
app.include_router(pdf_enhance.router)
app.include_router(pdf_advanced.router)
app.include_router(updater.router)

FRONTEND_DIST = get_resource_root() / "frontend" / "dist"
FRONTEND_ASSETS = FRONTEND_DIST / "assets"
FRONTEND_INDEX = FRONTEND_DIST / "index.html"

if FRONTEND_ASSETS.is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS)), name="assets")


@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Endpoint bulunamadı.")
    if FRONTEND_DIST.is_dir() and full_path:
        dist_root = FRONTEND_DIST.resolve()
        candidate = (FRONTEND_DIST / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(dist_root):
            return FileResponse(str(candidate))
    if FRONTEND_INDEX.is_file():
        return FileResponse(str(FRONTEND_INDEX))
    raise HTTPException(status_code=404, detail="Frontend derlemesi bulunamadı.")
