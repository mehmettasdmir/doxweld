from functools import lru_cache
import re
import shutil
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import quote
from fastapi import HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from backend.core.config import MAX_UPLOAD_MB, TEMP_DIR
from backend.core.exceptions import ExternalToolMissingError

_WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_XML_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_WIN_QUOTED_PATH_RE = re.compile(r"(?P<q>['\"])(?P<p>[A-Za-z]:\\[^'\"<>|\r\n]+)(?P=q)")
_WIN_PATH_RE = re.compile(r"[A-Za-z]:\\[^\s'\"<>|]+")
_POSIX_PATH_RE = re.compile(r"(?<![A-Za-z0-9:/])/(?:tmp|var|home|Users|root|opt|etc|private)/[^\s'\"<>|]+")


MAX_UPLOAD_FILES = 100
MAX_TOTAL_UPLOAD_BYTES = 400 * 1024 * 1024
MAX_PIXMAP_PIXELS = 36_000_000
MAX_PDF_PROCESS_PAGES = 1000
_STALE_TEMP_SECONDS = 24 * 3600


def create_job_dir() -> Path:
    job_dir = TEMP_DIR / uuid.uuid4().hex
    job_dir.mkdir(parents=True, exist_ok=True)
    return job_dir


def cleanup_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def prune_stale_temp_dirs(max_age_seconds: float = _STALE_TEMP_SECONDS) -> int:
    if not TEMP_DIR.is_dir():
        return 0
    cutoff = time.time() - max_age_seconds
    removed = 0
    for entry in TEMP_DIR.iterdir():
        try:
            if entry.name == "doxweld.log":
                continue
            if entry.stat().st_mtime >= cutoff:
                continue
            if entry.is_dir():
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
            elif entry.is_file():
                entry.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return removed


def validate_zip_limits(
    zip_path: Path,
    max_uncompressed_bytes: int = 250 * 1024 * 1024,
    max_entries: int = 10000,
    max_ratio: float = 200.0,
) -> None:
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > max_entries:
                raise ValueError("Arşiv çok fazla dosya içeriyor.")
            total_uncompressed = 0
            total_compressed = 0
            for info in infos:
                if info.file_size < 0:
                    raise ValueError("Geçersiz arşiv girdisi.")
                total_uncompressed += info.file_size
                total_compressed += max(info.compress_size, 0)
                if total_uncompressed > max_uncompressed_bytes:
                    raise ValueError("Arşivin açılmış boyutu güvenlik sınırını aşıyor.")
                if info.file_size > 10 * 1024 * 1024 and info.compress_size > 0:
                    if (info.file_size / info.compress_size) > max_ratio:
                        raise ValueError("Şüpheli sıkıştırma oranı (arşiv bombası koruması).")
            if total_uncompressed > 10 * 1024 * 1024 and total_compressed > 0:
                if (total_uncompressed / total_compressed) > max_ratio:
                    raise ValueError("Şüpheli sıkıştırma oranı (arşiv bombası koruması).")
    except zipfile.BadZipFile as exc:
        raise ValueError("Geçersiz veya bozuk arşiv dosyası.") from exc


def sanitize_filename(filename: str | None, fallback: str = "file") -> str:
    raw = Path(filename or fallback).name.strip()
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f;%]', "_", raw)
    cleaned = cleaned.rstrip(". ").lstrip("-")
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


@lru_cache(maxsize=1)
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


async def save_upload(
    upload: UploadFile,
    target_dir: Path,
    prefix: str = "",
    max_bytes: int | None = None,
) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(upload.filename)
    destination = target_dir / f"{prefix}{safe_name}"
    effective_max = max_bytes if max_bytes is not None else MAX_UPLOAD_MB * 1024 * 1024
    written = 0
    too_large = False
    try:
        with destination.open("wb") as handle:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > effective_max:
                    too_large = True
                    break
                handle.write(chunk)
    finally:
        await upload.close()
    if too_large:
        destination.unlink(missing_ok=True)
        limit_mb = round(effective_max / (1024 * 1024), 1)
        raise HTTPException(
            status_code=413,
            detail=f"Dosya boyutu {limit_mb:g} MB sınırını aşıyor.",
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


def sanitize_error_text(message: str) -> str:
    text = str(message or "").strip()
    if not text:
        return "Beklenmeyen bir hata oluştu."

    def _win_basename(raw: str) -> str:
        normalized = raw.replace("\\\\", "\\").rstrip(".,;:)")
        return PureWindowsPath(normalized).name or "dosya"

    def _replace_win_quoted(match: re.Match) -> str:
        quote_char = match.group("q")
        raw = match.group("p")
        stripped = raw.rstrip(".,;:)")
        trailing = raw[len(stripped):]
        return f"{quote_char}{_win_basename(raw)}{trailing}{quote_char}"

    def _replace_win(match: re.Match) -> str:
        raw = match.group(0)
        stripped = raw.rstrip(".,;:)")
        trailing = raw[len(stripped):]
        return f"{_win_basename(raw)}{trailing}"

    def _replace_posix(match: re.Match) -> str:
        raw = match.group(0)
        stripped = raw.rstrip(".,;:)")
        trailing = raw[len(stripped):]
        return f"{PurePosixPath(stripped).name or 'dosya'}{trailing}"

    text = _WIN_QUOTED_PATH_RE.sub(_replace_win_quoted, text)
    text = _WIN_PATH_RE.sub(_replace_win, text)
    text = _POSIX_PATH_RE.sub(_replace_posix, text)
    return text


def map_service_error(exc: Exception, fallback_prefix: str) -> HTTPException:
    if isinstance(exc, HTTPException):
        return exc
    if isinstance(exc, ExternalToolMissingError):
        return HTTPException(status_code=503, detail=sanitize_error_text(str(exc)))
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=sanitize_error_text(str(exc)))

    import pikepdf
    import pymupdf as fitz
    from PIL import UnidentifiedImageError

    if isinstance(exc, (fitz.EmptyFileError, fitz.FileDataError, pikepdf.PdfError)):
        return HTTPException(
            status_code=400,
            detail="PDF dosyası geçersiz, boş veya bozuk görünüyor.",
        )
    if isinstance(exc, UnidentifiedImageError):
        return HTTPException(
            status_code=400,
            detail="Görsel dosyası geçersiz veya bozuk görünüyor.",
        )
    return HTTPException(
        status_code=500,
        detail=f"{fallback_prefix}: {sanitize_error_text(str(exc))}",
    )
