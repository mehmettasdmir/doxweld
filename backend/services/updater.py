import hashlib
import hmac
import json
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from backend.core.config import APP_VERSION, TEMP_DIR, get_update_repo
from backend.core.file_utils import sanitize_filename

UPDATES_DIR = TEMP_DIR / "updates"
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_INSTALLER_NAME_RE = re.compile(r"^doxweld-setup-[A-Za-z0-9._-]+\.exe$", re.IGNORECASE)
_SHA256_LINE_RE = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(.+)$")
_ALLOWED_DOWNLOAD_HOSTS = {
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
}
_CHUNK_SIZE = 262144
_MAX_META_BYTES = 2 * 1024 * 1024
_MAX_INSTALLER_BYTES = 500 * 1024 * 1024

_state_lock = threading.Lock()
_update_state: dict = {
    "status": "idle",
    "version": "",
    "installer_name": "",
    "installer_path": "",
    "downloaded_bytes": 0,
    "total_bytes": 0,
    "percent": 0,
    "expected_sha256": "",
    "actual_sha256": "",
    "error": "",
}


def parse_semver(version: str) -> tuple[int, int, int]:
    cleaned = (version or "").strip()
    if cleaned.lower().startswith("v"):
        cleaned = cleaned[1:]
    core = cleaned.split("-", 1)[0].split("+", 1)[0]
    parts = core.split(".")
    nums: list[int] = []
    for part in parts[:3]:
        digits = re.match(r"^\d+", part.strip())
        nums.append(int(digits.group(0)) if digits else 0)
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def is_newer_version(current: str, latest: str) -> bool:
    return parse_semver(latest) > parse_semver(current)


def validate_repo_slug(repo: str) -> str:
    cleaned = (repo or "").strip().strip("/")
    if not _REPO_RE.match(cleaned):
        raise ValueError(f"Geçersiz GitHub repo formatı: {repo}")
    owner, name = cleaned.split("/", 1)
    if owner in (".", "..") or name in (".", ".."):
        raise ValueError(f"Geçersiz GitHub repo formatı: {repo}")
    return cleaned


def validate_download_url(url: str, allowed_repo: str | None = None) -> str:
    parsed = urllib.parse.urlparse((url or "").strip())
    if parsed.scheme.lower() != "https":
        raise ValueError("Güncelleme indirme bağlantısı HTTPS olmalıdır.")
    host = (parsed.hostname or "").lower()
    if host not in _ALLOWED_DOWNLOAD_HOSTS:
        raise ValueError(f"Güvenilmeyen güncelleme sunucusu: {host or 'bilinmiyor'}")
    if allowed_repo and host == "github.com":
        prefix = f"/{allowed_repo.lower()}/releases/download/"
        if not parsed.path.lower().startswith(prefix):
            raise ValueError("İndirme bağlantısı yapılandırılan depoya ait değil.")
    return url.strip()


def validate_release_page_url(url: str, repo_slug: str) -> str:
    fallback = f"https://github.com/{repo_slug}/releases/latest"
    candidate = (url or "").strip()
    if not candidate:
        return fallback
    parsed = urllib.parse.urlparse(candidate)
    if parsed.scheme.lower() != "https" or (parsed.hostname or "").lower() != "github.com":
        return fallback
    if not parsed.path.lower().startswith(f"/{repo_slug.lower()}/"):
        return fallback
    return candidate


class _StrictRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: set[str], allowed_repo: str | None = None):
        super().__init__()
        self._allowed_hosts = allowed_hosts
        self._allowed_repo = allowed_repo

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlparse((newurl or "").strip())
        if parsed.scheme.lower() != "https":
            raise ValueError("Yönlendirme HTTPS dışına engellendi.")
        host = (parsed.hostname or "").lower()
        if host not in self._allowed_hosts:
            raise ValueError(f"Güvenilmeyen yönlendirme sunucusu: {host or 'bilinmiyor'}")
        if self._allowed_repo and host == "github.com":
            prefix = f"/{self._allowed_repo.lower()}/releases/download/"
            if not parsed.path.lower().startswith(prefix):
                raise ValueError("Yönlendirme yapılandırılan depo dışına engellendi.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _urlopen_strict(
    req: urllib.request.Request,
    timeout: float,
    allowed_hosts: set[str],
    allowed_repo: str | None = None,
):
    opener = urllib.request.build_opener(_StrictRedirectHandler(allowed_hosts, allowed_repo))
    return opener.open(req, timeout=timeout)


def parse_sha256_sums(content: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in (content or "").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = _SHA256_LINE_RE.match(stripped)
        if not match:
            continue
        digest = match.group(1).lower()
        name = Path(match.group(2).strip()).name.lower()
        if name:
            mapping[name] = digest
    return mapping


def select_release_assets(assets: list[dict]) -> tuple[dict | None, dict | None]:
    installer = None
    checksums = None
    for asset in assets or []:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        lower = name.lower()
        if lower == "sha256sums.txt":
            checksums = asset
        elif lower.startswith("doxweld-setup-") and lower.endswith(".exe"):
            installer = asset
    return installer, checksums


def _fetch_bytes(
    url: str,
    timeout: float = 15.0,
    headers: dict[str, str] | None = None,
    allowed_hosts: set[str] | None = None,
    allowed_repo: str | None = None,
    max_bytes: int = _MAX_META_BYTES,
) -> bytes:
    req_headers = {"User-Agent": f"Doxweld/{APP_VERSION}"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    hosts = allowed_hosts or {"api.github.com"}
    with _urlopen_strict(req, timeout=timeout, allowed_hosts=hosts, allowed_repo=allowed_repo) as resp:
        data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("Uzak yanıt boyut sınırını aşıyor.")
    return data


def check_for_updates(repo: str | None = None, current_version: str = APP_VERSION) -> dict:
    raw_repo = get_update_repo() if repo is None else repo.strip()
    if not raw_repo:
        return {
            "configured": False,
            "repo": "",
            "current_version": current_version,
            "latest_version": "",
            "update_available": False,
            "can_auto_install": False,
        }

    slug = validate_repo_slug(raw_repo)
    api_url = f"https://api.github.com/repos/{slug}/releases/latest"
    raw = _fetch_bytes(
        api_url,
        timeout=12.0,
        headers={"Accept": "application/vnd.github+json"},
    )
    data = json.loads(raw.decode("utf-8"))
    tag = str(data.get("tag_name") or "").strip()
    latest_version = tag[1:] if tag.lower().startswith("v") else tag
    update_available = bool(latest_version) and is_newer_version(current_version, latest_version)
    installer, checksums = select_release_assets(data.get("assets") or [])
    installer_url = str(installer.get("browser_download_url") or "") if installer else ""
    checksums_url = str(checksums.get("browser_download_url") or "") if checksums else ""
    if installer_url:
        try:
            installer_url = validate_download_url(installer_url, allowed_repo=slug)
        except ValueError:
            installer_url = ""
    if checksums_url:
        try:
            checksums_url = validate_download_url(checksums_url, allowed_repo=slug)
        except ValueError:
            checksums_url = ""
    sha256_available = bool(checksums_url)
    can_auto_install = bool(installer_url and sha256_available and sys.platform == "win32")

    return {
        "configured": True,
        "repo": slug,
        "current_version": current_version,
        "latest_version": latest_version,
        "update_available": update_available,
        "release_name": str(data.get("name") or tag or latest_version),
        "release_notes": str(data.get("body") or ""),
        "release_url": validate_release_page_url(str(data.get("html_url") or ""), slug),
        "published_at": str(data.get("published_at") or ""),
        "installer_name": str(installer.get("name") or "") if installer else "",
        "installer_size": int(installer.get("size") or 0) if installer else 0,
        "installer_url": installer_url,
        "checksums_url": checksums_url,
        "sha256_available": sha256_available,
        "can_auto_install": can_auto_install,
    }


def _snapshot_state() -> dict:
    with _state_lock:
        return dict(_update_state)


def get_update_status() -> dict:
    return _snapshot_state()


def reset_update_state() -> None:
    with _state_lock:
        _update_state.clear()
        _update_state.update(
            {
                "status": "idle",
                "version": "",
                "installer_name": "",
                "installer_path": "",
                "downloaded_bytes": 0,
                "total_bytes": 0,
                "percent": 0,
                "expected_sha256": "",
                "actual_sha256": "",
                "error": "",
            }
        )


def _set_state(**updates) -> None:
    with _state_lock:
        _update_state.update(updates)


def _compute_file_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(_CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def _download_and_verify_worker(
    installer_url: str,
    safe_name: str,
    checksums_url: str,
    version: str,
    allowed_repo: str | None = None,
) -> None:
    target_path = UPDATES_DIR / safe_name
    temp_path = UPDATES_DIR / f".{safe_name}.tmp"
    try:
        UPDATES_DIR.mkdir(parents=True, exist_ok=True)
        checksum_bytes = _fetch_bytes(
            checksums_url,
            timeout=15.0,
            allowed_hosts=_ALLOWED_DOWNLOAD_HOSTS,
            allowed_repo=allowed_repo,
            max_bytes=256 * 1024,
        )
        sums = parse_sha256_sums(checksum_bytes.decode("utf-8", errors="replace"))
        expected = sums.get(safe_name.lower(), "")
        if not expected:
            raise ValueError(f"SHA256SUMS.txt içinde '{safe_name}' kaydı bulunamadı.")

        _set_state(expected_sha256=expected, status="downloading")
        req = urllib.request.Request(installer_url, headers={"User-Agent": f"Doxweld/{APP_VERSION}"})
        hasher = hashlib.sha256()
        downloaded = 0
        with _urlopen_strict(
            req,
            timeout=60.0,
            allowed_hosts=_ALLOWED_DOWNLOAD_HOSTS,
            allowed_repo=allowed_repo,
        ) as resp:
            content_len = resp.headers.get("Content-Length")
            total = int(content_len) if content_len and content_len.isdigit() else 0
            if total > _MAX_INSTALLER_BYTES:
                raise ValueError("Kurulum dosyası boyut sınırını aşıyor.")
            _set_state(total_bytes=total)
            with temp_path.open("wb") as out:
                while True:
                    chunk = resp.read(_CHUNK_SIZE)
                    if not chunk:
                        break
                    downloaded += len(chunk)
                    if downloaded > _MAX_INSTALLER_BYTES:
                        raise ValueError("Kurulum dosyası boyut sınırını aşıyor.")
                    out.write(chunk)
                    hasher.update(chunk)
                    pct = int((downloaded / total) * 100) if total > 0 else 0
                    _set_state(downloaded_bytes=downloaded, percent=min(pct, 99))

        _set_state(status="verifying", downloaded_bytes=downloaded, percent=99)
        actual = hasher.hexdigest().lower()
        if not hmac.compare_digest(actual, expected):
            temp_path.unlink(missing_ok=True)
            raise ValueError("SHA-256 doğrulaması başarısız oldu; indirilen dosya silindi.")

        temp_path.replace(target_path)
        _set_state(
            status="ready",
            version=version,
            installer_path=str(target_path),
            actual_sha256=actual,
            percent=100,
            error="",
        )
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        target_path.unlink(missing_ok=True)
        _set_state(status="error", installer_path="", error=str(exc))


def start_update_download(
    installer_url: str,
    installer_name: str,
    checksums_url: str,
    version: str = "",
    allowed_repo: str | None = None,
) -> dict:
    repo_slug = validate_repo_slug(allowed_repo) if allowed_repo else None
    valid_installer_url = validate_download_url(installer_url, allowed_repo=repo_slug)
    valid_checksums_url = validate_download_url(checksums_url, allowed_repo=repo_slug)
    safe_name = sanitize_filename(installer_name)
    if not _INSTALLER_NAME_RE.match(safe_name):
        raise ValueError("Geçersiz kurulum dosyası adı (Doxweld-Setup-*.exe bekleniyor).")

    with _state_lock:
        if _update_state.get("status") in ("downloading", "verifying"):
            return dict(_update_state)
        _update_state.clear()
        _update_state.update(
            {
                "status": "downloading",
                "version": version.strip(),
                "installer_name": safe_name,
                "installer_path": "",
                "downloaded_bytes": 0,
                "total_bytes": 0,
                "percent": 0,
                "expected_sha256": "",
                "actual_sha256": "",
                "error": "",
            }
        )

    thread = threading.Thread(
        target=_download_and_verify_worker,
        args=(valid_installer_url, safe_name, valid_checksums_url, version.strip(), repo_slug),
        daemon=True,
    )
    thread.start()
    return _snapshot_state()


def start_update_download_latest() -> dict:
    info = check_for_updates()
    if not info.get("configured"):
        raise ValueError("Güncelleme deposu yapılandırılmamış.")
    if not info.get("update_available"):
        raise ValueError("İndirilecek yeni bir güncelleme bulunamadı.")
    if not info.get("installer_url") or not info.get("checksums_url") or not info.get("installer_name"):
        raise ValueError("Bu sürüm için doğrulanabilir kurulum dosyası bulunamadı.")
    return start_update_download(
        installer_url=info["installer_url"],
        installer_name=info["installer_name"],
        checksums_url=info["checksums_url"],
        version=info.get("latest_version", ""),
        allowed_repo=info.get("repo"),
    )


def launch_downloaded_installer(shutdown_callback=None) -> dict:
    if sys.platform != "win32":
        raise RuntimeError("Otomatik kurulum yalnızca Windows üzerinde desteklenir.")
    state = _snapshot_state()
    if state.get("status") != "ready" or not state.get("installer_path"):
        raise ValueError("Kuruluma hazır doğrulanmış bir güncelleme dosyası bulunamadı.")

    updates_root = UPDATES_DIR.resolve()
    installer_path = Path(state["installer_path"]).resolve()
    if not installer_path.is_file() or not installer_path.is_relative_to(updates_root):
        raise ValueError("Doğrulanmış kurulum dosyası bulunamadı.")

    expected = state.get("expected_sha256", "")
    actual = _compute_file_sha256(installer_path)
    if not expected or not hmac.compare_digest(actual, expected):
        installer_path.unlink(missing_ok=True)
        _set_state(status="error", installer_path="", error="Kurulum öncesi SHA-256 doğrulaması başarısız.")
        raise ValueError("Kurulum öncesi SHA-256 doğrulaması başarısız.")

    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        [str(installer_path), "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
        creationflags=flags,
        close_fds=True,
    )

    if callable(shutdown_callback):
        timer = threading.Timer(0.8, shutdown_callback)
        timer.daemon = True
        timer.start()

    return {
        "launched": True,
        "installer_name": installer_path.name,
        "version": state.get("version", ""),
    }
