import threading
import time
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from backend.core.config import MAX_UPLOAD_MB

router = APIRouter(prefix="/api/desktop", tags=["desktop"])

_TOKEN_TTL_SECONDS = 300.0
_MAX_TOKENS = 100
_MAX_SAVE_BYTES = MAX_UPLOAD_MB * 1024 * 1024

_lock = threading.Lock()
_pending_saves: dict[str, tuple[Path, float]] = {}
_pending_launch_files: list[Path] = []
_launch_tokens: dict[str, tuple[Path, float]] = {}


def _prune_expired(store: dict[str, tuple[Path, float]], now: float) -> None:
    expired = [key for key, (_, expires_at) in store.items() if expires_at <= now]
    for key in expired:
        store.pop(key, None)
    if len(store) > _MAX_TOKENS:
        oldest = sorted(store.items(), key=lambda item: item[1][1])[: len(store) - _MAX_TOKENS]
        for key, _ in oldest:
            store.pop(key, None)


def register_save_target(target_path: Path) -> str:
    token = uuid.uuid4().hex
    now = time.monotonic()
    with _lock:
        _prune_expired(_pending_saves, now)
        _pending_saves[token] = (target_path, now + _TOKEN_TTL_SECONDS)
    return token


def pop_save_target(token: str) -> Path | None:
    now = time.monotonic()
    with _lock:
        _prune_expired(_pending_saves, now)
        entry = _pending_saves.pop(token, None)
        if not entry:
            return None
        path, expires_at = entry
        return path if expires_at > now else None


def register_launch_files(paths: list[Path]) -> int:
    valid = [p.resolve() for p in paths if p and p.is_file()][:20]
    with _lock:
        _pending_launch_files.extend(valid)
        del _pending_launch_files[20:]
    return len(valid)


@router.get("/launch-files")
def list_launch_files() -> dict:
    items: list[dict] = []
    now = time.monotonic()
    with _lock:
        _prune_expired(_launch_tokens, now)
        queued = list(_pending_launch_files)
        _pending_launch_files.clear()
        for path in queued:
            if not path.is_file():
                continue
            token = uuid.uuid4().hex
            _launch_tokens[token] = (path, now + _TOKEN_TTL_SECONDS)
            items.append(
                {
                    "token": token,
                    "name": path.name,
                    "size": path.stat().st_size,
                }
            )
    return {"files": items}


@router.get("/launch-file/{token}")
def get_launch_file(token: str):
    now = time.monotonic()
    with _lock:
        _prune_expired(_launch_tokens, now)
        entry = _launch_tokens.pop(token, None)
    if not entry:
        raise HTTPException(status_code=404, detail="Başlatma dosyası bulunamadı veya süresi doldu.")
    path, expires_at = entry
    if expires_at <= now or not path.is_file():
        raise HTTPException(status_code=404, detail="Başlatma dosyası bulunamadı veya süresi doldu.")
    return FileResponse(path=str(path), filename=path.name)


@router.post("/save/{token}")
async def save_streamed_file(token: str, request: Request):
    target_path = pop_save_target(token)
    if target_path is None:
        raise HTTPException(status_code=404, detail="Kaydetme oturumu geçersiz veya süresi doldu.")
    temp_path = target_path.with_name(f".{target_path.name}.{uuid.uuid4().hex}.tmp")
    moved = False
    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        total = 0
        too_large = False
        with temp_path.open("wb") as handle:
            async for chunk in request.stream():
                if not chunk:
                    continue
                total += len(chunk)
                if total > _MAX_SAVE_BYTES:
                    too_large = True
                    break
                handle.write(chunk)
        if too_large:
            raise HTTPException(
                status_code=413,
                detail=f"Dosya boyutu {MAX_UPLOAD_MB} MB sınırını aşıyor.",
            )
        temp_path.replace(target_path)
        moved = True
        return {"saved": True, "path": str(target_path), "bytes": total}
    except HTTPException:
        raise
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Dosya diske kaydedilemedi.") from exc
    finally:
        if not moved:
            temp_path.unlink(missing_ok=True)
