import hashlib
import io
import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from backend.core.config import APP_VERSION
from backend.main import app
from backend.services import updater

client = TestClient(app)


class _FakeResponse:
    def __init__(self, payload: bytes, headers: dict | None = None):
        self._stream = io.BytesIO(payload)
        self.headers = headers or {"Content-Length": str(len(payload))}

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_parse_semver_and_compare():
    assert updater.parse_semver("1.0.0") == (1, 0, 0)
    assert updater.parse_semver("v1.2.3") == (1, 2, 3)
    assert updater.parse_semver("v2.0.0-beta.1") == (2, 0, 0)
    assert updater.is_newer_version("1.0.0", "v1.0.1") is True
    assert updater.is_newer_version("1.0.0", "v1.0.0") is False
    assert updater.is_newer_version("1.1.9", "1.2.0") is True
    assert updater.is_newer_version("2.0.0", "1.9.9") is False


def test_parse_sha256_sums_and_url_validation():
    digest = "a" * 64
    sums = updater.parse_sha256_sums(f"{digest}  Doxweld-Setup-1.1.0.exe\n{'b' * 64} *other.zip\n")
    assert sums["doxweld-setup-1.1.0.exe"] == digest
    assert sums["other.zip"] == "b" * 64

    assert (
        updater.validate_download_url("https://github.com/org/doxweld/releases/download/v1.1.0/Doxweld-Setup-1.1.0.exe")
        .startswith("https://github.com/")
    )
    for bad in (
        "http://github.com/org/doxweld/file.exe",
        "https://evil.example.com/file.exe",
        "ftp://github.com/file.exe",
    ):
        try:
            updater.validate_download_url(bad)
            raise AssertionError(f"Expected ValueError for {bad}")
        except ValueError:
            pass


def test_updater_config_and_check_unconfigured():
    with patch("backend.routers.updater.get_update_repo", return_value=""):
        res = client.get("/api/updater/config")
    assert res.status_code == 200
    assert res.json()["configured"] is False

    with (
        patch("backend.services.updater.get_update_repo", return_value=""),
        patch("backend.services.updater.urllib.request.urlopen") as mock_open,
    ):
        res_check = client.get("/api/updater/check")
    assert res_check.status_code == 200
    assert res_check.json()["configured"] is False
    assert res_check.json()["update_available"] is False
    mock_open.assert_not_called()


def test_updater_check_newer_and_current():
    release_payload = {
        "tag_name": "v1.2.0",
        "name": "Doxweld 1.2.0",
        "body": "Yeni özellikler",
        "html_url": "https://github.com/acme/doxweld/releases/tag/v1.2.0",
        "published_at": "2026-12-28T10:00:00Z",
        "assets": [
            {
                "name": "Doxweld-Setup-1.2.0.exe",
                "size": 52428800,
                "browser_download_url": "https://github.com/acme/doxweld/releases/download/v1.2.0/Doxweld-Setup-1.2.0.exe",
            },
            {
                "name": "SHA256SUMS.txt",
                "size": 128,
                "browser_download_url": "https://github.com/acme/doxweld/releases/download/v1.2.0/SHA256SUMS.txt",
            },
        ],
    }
    raw = json.dumps(release_payload).encode("utf-8")

    with (
        patch("backend.services.updater.get_update_repo", return_value="acme/doxweld"),
        patch("backend.services.updater._urlopen_strict", return_value=_FakeResponse(raw)),
    ):
        res = client.get("/api/updater/check")
    assert res.status_code == 200
    data = res.json()
    assert data["configured"] is True
    assert data["update_available"] is True
    assert data["latest_version"] == "1.2.0"
    assert data["installer_name"] == "Doxweld-Setup-1.2.0.exe"
    assert data["sha256_available"] is True
    assert data["can_auto_install"] is True

    same_payload = dict(release_payload, tag_name=f"v{APP_VERSION}")
    with (
        patch("backend.services.updater.get_update_repo", return_value="acme/doxweld"),
        patch(
            "backend.services.updater._urlopen_strict",
            return_value=_FakeResponse(json.dumps(same_payload).encode("utf-8")),
        ),
    ):
        res_same = client.get("/api/updater/check")
    assert res_same.status_code == 200
    assert res_same.json()["update_available"] is False


def test_updater_download_verify_and_install(tmp_path: Path):
    updater.reset_update_state()
    installer_bytes = b"MZfake-installer-binary-content"
    expected_hash = hashlib.sha256(installer_bytes).hexdigest()
    sums_bytes = f"{expected_hash}  Doxweld-Setup-1.2.0.exe\n".encode("utf-8")
    release_info = {
        "configured": True,
        "repo": "acme/doxweld",
        "current_version": APP_VERSION,
        "latest_version": "1.2.0",
        "update_available": True,
        "installer_name": "Doxweld-Setup-1.2.0.exe",
        "installer_url": "https://github.com/acme/doxweld/releases/download/v1.2.0/Doxweld-Setup-1.2.0.exe",
        "checksums_url": "https://github.com/acme/doxweld/releases/download/v1.2.0/SHA256SUMS.txt",
    }

    def fake_urlopen(req, timeout=15.0, allowed_hosts=None, allowed_repo=None):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if url.endswith("SHA256SUMS.txt"):
            return _FakeResponse(sums_bytes)
        return _FakeResponse(installer_bytes)

    with (
        patch.object(updater, "UPDATES_DIR", tmp_path),
        patch("backend.services.updater.check_for_updates", return_value=release_info),
        patch("backend.services.updater._urlopen_strict", side_effect=fake_urlopen),
    ):
        start_res = client.post("/api/updater/download")
        assert start_res.status_code == 200
        for _ in range(40):
            status = client.get("/api/updater/status").json()
            if status["status"] in ("ready", "error"):
                break
            time.sleep(0.05)

    assert status["status"] == "ready"
    assert status["actual_sha256"] == expected_hash
    downloaded = tmp_path / "Doxweld-Setup-1.2.0.exe"
    assert downloaded.is_file()

    mock_popen = MagicMock()
    with (
        patch.object(updater, "UPDATES_DIR", tmp_path),
        patch("backend.services.updater.subprocess.Popen", mock_popen),
    ):
        install_res = client.post("/api/updater/install")
    assert install_res.status_code == 200
    assert install_res.json()["launched"] is True
    args = mock_popen.call_args[0][0]
    assert args[0] == str(downloaded.resolve())
    assert "/SILENT" in args
    assert "/CLOSEAPPLICATIONS" in args
    assert "/RESTARTAPPLICATIONS" in args


def test_updater_download_sha256_mismatch_deletes_file(tmp_path: Path):
    updater.reset_update_state()
    installer_bytes = b"MZtampered-content"
    wrong_hash = "0" * 64
    sums_bytes = f"{wrong_hash}  Doxweld-Setup-1.2.0.exe\n".encode("utf-8")
    release_info = {
        "configured": True,
        "repo": "acme/doxweld",
        "current_version": APP_VERSION,
        "latest_version": "1.2.0",
        "update_available": True,
        "installer_name": "Doxweld-Setup-1.2.0.exe",
        "installer_url": "https://github.com/acme/doxweld/releases/download/v1.2.0/Doxweld-Setup-1.2.0.exe",
        "checksums_url": "https://github.com/acme/doxweld/releases/download/v1.2.0/SHA256SUMS.txt",
    }

    def fake_urlopen(req, timeout=15.0, allowed_hosts=None, allowed_repo=None):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if url.endswith("SHA256SUMS.txt"):
            return _FakeResponse(sums_bytes)
        return _FakeResponse(installer_bytes)

    with (
        patch.object(updater, "UPDATES_DIR", tmp_path),
        patch("backend.services.updater.check_for_updates", return_value=release_info),
        patch("backend.services.updater._urlopen_strict", side_effect=fake_urlopen),
    ):
        res = client.post("/api/updater/download")
        assert res.status_code == 200
        for _ in range(40):
            status = client.get("/api/updater/status").json()
            if status["status"] in ("ready", "error"):
                break
            time.sleep(0.05)

    assert status["status"] == "error"
    assert "SHA-256" in status["error"]
    assert not (tmp_path / "Doxweld-Setup-1.2.0.exe").exists()
