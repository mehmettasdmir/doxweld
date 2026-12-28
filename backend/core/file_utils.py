import re
import shutil
import uuid
import zipfile
from pathlib import Path
from urllib.parse import quote
from fastapi import HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from backend.core.config import MAX_UPLOAD_MB, TEMP_DIR

_WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_XML_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def create_job_dir() -> Path:
    job_dir = TEMP_DIR / uuid.uuid4().hex
    job_dir.mkdir(parents=True, exist_ok=True)
    return job_dir


def cleanup_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def sanitize_filename(filename: str | None, fallback: str = "file") -> str:
    raw = Path(filename or fallback).name.strip()
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f;]', "_", raw)
    cleaned = cleaned.rstrip(". ")
    if not cleaned or cleaned in (".", ".."):
        cleaned = fallback
    stem = Path(cleaned).stem
    suffix = Path(cleaned).suffix
    if stem.upper() in _WINDOWS_RESERVED:
        stem = f"_{stem}"
    if len(stem) > 120:
        stem = stem[:120]
    result = f"{stem}{suffix}".rstrip(". ")
    return result or fallback


def strip_xml_control_chars(text: str) -> str:
    return _XML_CONTROL_RE.sub("", text or "")


def turkish_fold(text: str) -> str:
    return (
        (text or "")
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
    )


def get_unicode_font_path() -> str | None:
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return None


def ensure_not_encrypted(doc, label: str = "Bu işlem") -> None:
    if getattr(doc, "is_encrypted", False) or getattr(doc, "needs_pass", False):
        raise ValueError(f"{label} şifreli PDF dosyalarında kullanılamaz. Önce 'PDF kilidini aç' aracını kullanın.")


async def save_upload(upload: UploadFile, target_dir: Path, prefix: str = "") -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(upload.filename)
    destination = target_dir / f"{prefix}{safe_name}"
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024
    written = 0
    too_large = False
    try:
        with destination.open("wb") as handle:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    too_large = True
                    break
                handle.write(chunk)
    finally:
        await upload.close()
    if too_large:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=413,
            detail=f"Dosya boyutu {MAX_UPLOAD_MB} MB sınırını aşıyor.",
        )
    return destination


def parse_page_spec(spec: str, total_pages: int) -> list[int]:
    if total_pages <= 0:
        raise ValueError("Belgede hiç sayfa bulunamadı.")
    normalized = (spec or "").strip().lower()
    if normalized == "all":
        return list(range(total_pages))
    if not normalized:
        raise ValueError("Sayfa aralığı belirtilmedi.")
    selected: set[int] = set()
    for part in normalized.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            bounds = token.split("-")
            if len(bounds) != 2 or not bounds[0].strip().isdigit() or not bounds[1].strip().isdigit():
                raise ValueError(f"Geçersiz sayfa aralığı: {token}")
            start = int(bounds[0].strip())
            end = int(bounds[1].strip())
            if start < 1 or end < start or end > total_pages:
                raise ValueError(f"Sayfa aralığı sınır dışında (1-{total_pages}): {token}")
            selected.update(range(start - 1, end))
        elif token.isdigit():
            page_num = int(token)
            if page_num < 1 or page_num > total_pages:
                raise ValueError(f"Sayfa numarası sınır dışında (1-{total_pages}): {token}")
            selected.add(page_num - 1)
        else:
            raise ValueError(f"Geçersiz sayfa ifadesi: {token}")
    if not selected:
        raise ValueError("Seçili sayfa bulunamadı.")
    return sorted(selected)


def parse_split_ranges(spec: str, total_pages: int) -> list[list[int]]:
    if total_pages <= 0:
        raise ValueError("Belgede hiç sayfa bulunamadı.")
    normalized = (spec or "").strip()
    if not normalized:
        raise ValueError("Bölme aralığı belirtilmedi.")
    groups: list[list[int]] = []
    for part in normalized.split(","):
        token = part.strip()
        if not token:
            continue
        if "-" in token:
            bounds = token.split("-")
            if len(bounds) != 2 or not bounds[0].strip().isdigit() or not bounds[1].strip().isdigit():
                raise ValueError(f"Geçersiz bölme aralığı: {token}")
            start = int(bounds[0].strip())
            end = int(bounds[1].strip())
            if start < 1 or end < start or end > total_pages:
                raise ValueError(f"Sayfa aralığı sınır dışında (1-{total_pages}): {token}")
            groups.append(list(range(start - 1, end)))
        elif token.isdigit():
            page_num = int(token)
            if page_num < 1 or page_num > total_pages:
                raise ValueError(f"Sayfa numarası sınır dışında (1-{total_pages}): {token}")
            groups.append([page_num - 1])
        else:
            raise ValueError(f"Geçersiz bölme ifadesi: {token}")
    if not groups:
        raise ValueError("Geçerli bölme aralığı bulunamadı.")
    return groups


def zip_files(file_paths: list[Path], zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in file_paths:
            archive.write(file_path, arcname=file_path.name)
    return zip_path


def build_file_response(
    file_path: Path,
    download_name: str,
    media_type: str,
    job_dir: Path,
    headers: dict[str, str] | None = None,
) -> FileResponse:
    safe_download = sanitize_filename(download_name)
    ascii_name = re.sub(r"[^\x20-\x7e]", "_", safe_download).replace('"', "_").replace(";", "_")
    encoded_name = quote(safe_download)
    response_headers = {
        "Content-Disposition": f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{encoded_name}',
        "Access-Control-Expose-Headers": "Content-Disposition, X-Doxweld-Notice, X-Doxweld-Count",
    }
    if headers:
        for key, value in headers.items():
            response_headers[key] = quote(value, safe=" .,:-_/()[]")
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        headers=response_headers,
        background=BackgroundTask(cleanup_dir, job_dir),
    )


def ensure_extension(path: Path, allowed: set[str], label: str) -> None:
    if path.suffix.lower() not in allowed:
        supported = ", ".join(sorted(allowed))
        raise ValueError(f"{label} için desteklenmeyen dosya formatı: {path.suffix or 'yok'}. Desteklenenler: {supported}")
