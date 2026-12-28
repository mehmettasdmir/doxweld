import threading
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

router = APIRouter(prefix="/api/desktop", tags=["desktop"])

_lock = threading.Lock()
_pending_saves: dict[str, Path] = {}
_pending_launch_files: list[Path] = []
_launch_tokens: dict[str, Path] = {}


def register_save_target(target_path: Path) -> str:
    token = uuid.uuid4().hex
    with _lock:
        _pending_saves[token] = target_path
    return token


def pop_save_target(token: str) -> Path | None:
    with _lock:
        return _pending_saves.pop(token, None)


def register_launch_files(paths: list[Path]) -> int:
    valid = [p.resolve() for p in paths if p and p.is_file()][:20]
    with _lock:
        _pending_launch_files.extend(valid)
        del _pending_launch_files[20:]
    return len(valid)


@router.get("/launch-files")
def list_launch_files() -> dict:
    items: list[dict] = []
    with _lock:
        queued = list(_pending_launch_files)
        _pending_launch_files.clear()
        for path in queued:
            if not path.is_file():
                continue
            token = uuid.uuid4().hex
            _launch_tokens[token] = path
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
    with _lock:
        path = _launch_tokens.pop(token, None)
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="Başlatma dosyası bulunamadı veya süresi doldu.")
    return FileResponse(path=str(path), filename=path.name)


@router.post("/save/{token}")
async def save_streamed_file(token: str, request: Request):
    target_path = pop_save_target(token)
    if target_path is None:
        raise HTTPException(status_code=404, detail="Kaydetme oturumu geçersiz veya süresi doldu.")
    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        total = 0
        with target_path.open("wb") as handle:
            async for chunk in request.stream():
                if chunk:
                    handle.write(chunk)
                    total += len(chunk)
        return {"saved": True, "path": str(target_path), "bytes": total}
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Dosya kaydedilemedi: {exc}") from exc
