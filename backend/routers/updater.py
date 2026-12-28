import os
import sys
import urllib.error
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.core.config import APP_VERSION, get_update_repo
from backend.services.updater import (
    check_for_updates,
    get_update_status,
    launch_downloaded_installer,
    start_update_download,
)

router = APIRouter(prefix="/api/updater", tags=["updater"])


class UpdateDownloadRequest(BaseModel):
    installer_url: str
    installer_name: str
    checksums_url: str
    version: str = ""


def _exit_after_installer() -> None:
    if getattr(sys, "frozen", False):
        os._exit(0)


@router.get("/config")
def updater_config() -> dict:
    repo = get_update_repo()
    return {
        "current_version": APP_VERSION,
        "repo": repo,
        "configured": bool(repo),
    }


@router.get("/check")
def updater_check() -> dict:
    try:
        return check_for_updates()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except urllib.error.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"GitHub API hatası (HTTP {exc.code}).") from exc
    except urllib.error.URLError as exc:
        raise HTTPException(status_code=503, detail=f"Güncelleme sunucusuna ulaşılamadı: {exc.reason}") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Güncelleme kontrolü başarısız: {exc}") from exc


@router.post("/download")
def updater_download(payload: UpdateDownloadRequest) -> dict:
    try:
        return start_update_download(
            installer_url=payload.installer_url,
            installer_name=payload.installer_name,
            checksums_url=payload.checksums_url,
            version=payload.version,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/status")
def updater_status() -> dict:
    return get_update_status()


@router.post("/install")
def updater_install() -> dict:
    try:
        return launch_downloaded_installer(shutdown_callback=_exit_after_installer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Kurulum başlatılamadı: {exc}") from exc
