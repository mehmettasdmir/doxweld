from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.core.config import APP_NAME, APP_VERSION, get_resource_root
from backend.routers import (
    desktop,
    health,
    office_to_pdf,
    organize_security,
    other_to_pdf,
    pdf_enhance,
    pdf_preview,
    pdf_to_other,
    pdf_tools,
    updater,
)

app = FastAPI(title=APP_NAME, version=APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(desktop.router)
app.include_router(office_to_pdf.router)
app.include_router(other_to_pdf.router)
app.include_router(pdf_to_other.router)
app.include_router(organize_security.router)
app.include_router(pdf_tools.router)
app.include_router(pdf_preview.router)
app.include_router(pdf_enhance.router)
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
