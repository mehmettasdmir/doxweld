from concurrent.futures import ThreadPoolExecutor
import glob
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from pydantic import BaseModel

SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
_CACHE_TTL_SECONDS = 15.0
_cache_lock = threading.Lock()
_tools_cache: tuple[float, dict[str, "ToolStatus"]] | None = None


class ToolStatus(BaseModel):
    name: str
    available: bool
    path: str | None = None
    version: str | None = None
    warning: str | None = None


def resolve_console_binary(binary_path: str) -> str:
    if sys.platform == "win32" and binary_path.lower().endswith("soffice.exe"):
        console_binary = Path(binary_path).with_name("soffice.com")
        if console_binary.is_file():
            return str(console_binary)
    return binary_path


def _safe_which(binary_name: str) -> str | None:
    raw_path = os.environ.get("PATH", "")
    safe_dirs: list[str] = []
    for entry in raw_path.split(os.pathsep):
        cleaned = entry.strip()
        if not cleaned or cleaned in (".", ".."):
            continue
        if not os.path.isabs(cleaned):
            continue
        safe_dirs.append(cleaned)
    if not safe_dirs:
        return None
    found = shutil.which(binary_name, path=os.pathsep.join(safe_dirs))
    if not found:
        return None
    if sys.platform == "win32" and Path(found).suffix.lower() not in (".exe", ".com"):
        return None
    return found


def find_libreoffice() -> str | None:
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for candidate in candidates:
        if glob.glob(candidate):
            return candidate
    return _safe_which("soffice")


def find_ghostscript() -> str | None:
    patterns = [
        r"C:\Program Files\gs\gs*\bin\gswin64c.exe",
        r"C:\Program Files (x86)\gs\gs*\bin\gswin32c.exe",
    ]
    for pattern in patterns:
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches:
            return matches[0]
    for name in ("gswin64c", "gswin32c", "gs"):
        which_path = _safe_which(name)
        if which_path:
            return which_path
    return None


def get_tool_version(binary_path: str, args: list[str]) -> str | None:
    effective_binary = resolve_console_binary(binary_path)
    try:
        completed = subprocess.run(
            [effective_binary, *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
        output = (completed.stdout or completed.stderr or "").strip()
        for line in output.splitlines():
            cleaned = line.strip()
            if cleaned:
                return cleaned
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return None
    return None


def detect_ms_office() -> dict[str, bool]:
    apps = {
        "word": "Word.Application",
        "excel": "Excel.Application",
        "powerpoint": "PowerPoint.Application",
    }
    if sys.platform != "win32":
        return {key: False for key in apps}
    import winreg

    detected: dict[str, bool] = {}
    for key, prog_id in apps.items():
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog_id):
                detected[key] = True
        except OSError:
            detected[key] = False
    return detected


def find_ms_office() -> list[str]:
    labels = {"word": "Word", "excel": "Excel", "powerpoint": "PowerPoint"}
    return [labels[key] for key, ok in detect_ms_office().items() if ok]


def check_external_tools(force_refresh: bool = False) -> dict[str, ToolStatus]:
    global _tools_cache
    now = time.monotonic()
    with _cache_lock:
        if not force_refresh and _tools_cache is not None and (now - _tools_cache[0]) < _CACHE_TTL_SECONDS:
            return _tools_cache[1]

    def probe_lo() -> tuple[str | None, str | None]:
        path = find_libreoffice()
        version = get_tool_version(path, ["--version"]) if path else None
        return path, version

    def probe_gs() -> tuple[str | None, str | None]:
        path = find_ghostscript()
        version = get_tool_version(path, ["--version"]) if path else None
        return path, version

    with ThreadPoolExecutor(max_workers=2) as pool:
        lo_future = pool.submit(probe_lo)
        gs_future = pool.submit(probe_gs)
        lo_path, lo_version = lo_future.result()
        gs_path, gs_version = gs_future.result()

    ms_apps = find_ms_office()
    lo_warning = (
        None
        if lo_path
        else (
            "LibreOffice (soffice) kurulu değil. Modern Office/OpenOffice dosyaları "
            "MS Office veya yerleşik Python motoruyla dönüştürülür; Publisher, iWork, DWG "
            "ve eski ikili (.doc, .xls, .ppt) formatlar için LibreOffice gereklidir."
        )
    )

    gs_warning = (
        None
        if gs_path
        else "Ghostscript (gs) kurulu değil. PDF/A, gelişmiş sıkıştırma, onarım ve EPS dönüştürme işlemleri için Ghostscript yüklenmelidir."
    )

    result = {
        "libreoffice": ToolStatus(
            name="LibreOffice",
            available=lo_path is not None,
            path=lo_path,
            version=lo_version,
            warning=lo_warning,
        ),
        "ms_office": ToolStatus(
            name="Microsoft Office",
            available=bool(ms_apps),
            path=None,
            version=", ".join(ms_apps) if ms_apps else None,
            warning=None,
        ),
        "ghostscript": ToolStatus(
            name="Ghostscript",
            available=gs_path is not None,
            path=gs_path,
            version=gs_version,
            warning=gs_warning,
        ),
    }
    with _cache_lock:
        _tools_cache = (time.monotonic(), result)
    return result
