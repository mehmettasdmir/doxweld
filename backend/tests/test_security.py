import io
import zipfile
from pathlib import Path
from unittest.mock import patch
import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient
from backend.core import external_tools, file_utils
from backend.main import app
from backend.routers import desktop
from backend.services import organize_security, other_to_pdf, updater

client = TestClient(app)


def test_host_header_and_csrf_protection():
    res_bad_host = client.get("/api/health", headers={"Host": "evil.example.com"})
    assert res_bad_host.status_code == 400

    res_cross = client.get("/api/health", headers={"Sec-Fetch-Site": "cross-site"})
    assert res_cross.status_code == 403

    res_bad_origin = client.post("/api/updater/install", headers={"Origin": "https://evil.example.com"})
    assert res_bad_origin.status_code == 403

    with patch.dict("os.environ", {"DOXWELD_ALLOWED_PORT": "54321"}):
        res_bad_port = client.get("/api/health", headers={"Host": "127.0.0.1:9999"})
        assert res_bad_port.status_code == 400
        res_other_local = client.get("/api/desktop/launch-files", headers={"Origin": "http://127.0.0.1:9999"})
        assert res_other_local.status_code == 403
        res_same_local = client.get("/api/health", headers={"Host": "127.0.0.1:54321"})
        assert res_same_local.status_code == 200
        assert res_same_local.headers.get("x-content-type-options") == "nosniff"


def test_updater_rejects_foreign_repo_and_bad_redirects():
    with pytest.raises(ValueError):
        updater.validate_repo_slug("../evil")

    with pytest.raises(ValueError):
        updater.validate_download_url(
            "https://github.com/evil/malware/releases/download/v1.0/Doxweld-Setup-1.0.0.exe",
            allowed_repo="mehmettasdmir/doxweld",
        )

    assert (
        updater.validate_release_page_url("https://evil.example.com/phish", "mehmettasdmir/doxweld")
        == "https://github.com/mehmettasdmir/doxweld/releases/latest"
    )
    assert (
        updater.validate_release_page_url("javascript:alert(1)", "mehmettasdmir/doxweld")
        == "https://github.com/mehmettasdmir/doxweld/releases/latest"
    )

    handler = updater._StrictRedirectHandler({"github.com"}, allowed_repo="mehmettasdmir/doxweld")
    with pytest.raises(ValueError):
        handler.redirect_request(None, None, 302, "Found", {}, "http://github.com/mehmettasdmir/doxweld/releases/download/v1/a.exe")
    with pytest.raises(ValueError):
        handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example.com/a.exe")
    with pytest.raises(ValueError):
        handler.redirect_request(None, None, 302, "Found", {}, "https://github.com/evil/repo/releases/download/v1/a.exe")

    with pytest.raises(ValueError):
        updater.start_update_download(
            "https://github.com/mehmettasdmir/doxweld/releases/download/v1.2.0/evil.exe",
            "evil.exe",
            "https://github.com/mehmettasdmir/doxweld/releases/download/v1.2.0/SHA256SUMS.txt",
            allowed_repo="mehmettasdmir/doxweld",
        )


def test_desktop_token_ttl_and_save_limit(tmp_path: Path):
    target = tmp_path / "out.pdf"
    token = desktop.register_save_target(target)
    with desktop._lock:
        desktop._pending_saves[token] = (target, 0.0)
    assert desktop.pop_save_target(token) is None

    token2 = desktop.register_save_target(target)
    with patch.object(desktop, "_MAX_SAVE_BYTES", 10):
        res = client.post(f"/api/desktop/save/{token2}", content=b"x" * 64)
    assert res.status_code == 413
    assert not target.exists()


def test_html_sanitizer_blocks_svg_css_and_protocol_bypasses():
    dirty = (
        '<svg><rect fill="url(https://evil.test/x)"/></svg>'
        '<style>@/**/import "https://evil.test/a.css"; @\\69 mport "https://evil.test/b.css";'
        ' @im\\\nport "https://evil.test/d.css";'
        ' body{background:u\\72l("http://evil.test/c");background-image:image-set("https://evil.test/e.png" 1x);}</style>'
        '<a href="//evil.test/share">unc</a>'
        '<a href="search-ms:query=secret">proto</a>'
        '<a href="https://example.com/ok">ok</a>'
        '<a href="#section-1">anchor</a>'
    )
    cleaned = other_to_pdf._sanitize_offline_html(dirty)
    assert "evil.test" not in cleaned
    assert "search-ms:" not in cleaned
    assert "https://example.com/ok" in cleaned
    assert "#section-1" in cleaned


def test_area_redaction_deletes_overlapping_annot_widget_and_link(tmp_path: Path):
    src = tmp_path / "area_secret.pdf"
    dst = tmp_path / "area_clean.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=400)
        annot = page.add_text_annot((100, 100), "Hidden popup")
        annot.update()
        widget = fitz.Widget()
        widget.field_name = "secret_box"
        widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        widget.rect = fitz.Rect(80, 120, 200, 150)
        widget.field_value = "Hidden field"
        page.add_widget(widget)
        page.insert_link(
            {
                "kind": fitz.LINK_URI,
                "from": fitz.Rect(80, 160, 200, 185),
                "uri": "https://example.com/secret",
            }
        )
        doc.save(src)

    _, count = organize_security.redact_pdf(
        src,
        dst,
        areas=[{"page": 1, "x0": 60, "y0": 80, "x1": 220, "y1": 200}],
    )
    assert count == 1
    with fitz.open(dst) as out:
        page = out[0]
        assert not list(page.annots() or [])
        assert not list(page.widgets() or [])
        assert not list(page.get_links() or [])


def test_zip_limits_and_filename_sanitization(tmp_path: Path):
    bomb_zip = tmp_path / "bomb.zip"
    with zipfile.ZipFile(bomb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("big.xml", b"a" * (12 * 1024 * 1024))
    with pytest.raises(ValueError):
        file_utils.validate_zip_limits(bomb_zip, max_uncompressed_bytes=5 * 1024 * 1024)

    assert "%" not in file_utils.sanitize_filename("doc%05d.pdf")
    assert not file_utils.sanitize_filename("--flag.pdf").startswith("-")


def test_safe_which_ignores_relative_cwd_entries(tmp_path: Path, monkeypatch):
    fake_exe = tmp_path / "soffice.exe"
    fake_exe.write_bytes(b"MZ")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", ".")
    assert external_tools._safe_which("soffice") is None


def test_redaction_scrubs_annotations_widgets_and_links(tmp_path: Path):
    src = tmp_path / "secret.pdf"
    dst = tmp_path / "redacted.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 72), "Public line only")
        annot = page.add_text_annot((100, 100), "TOPSECRET note")
        annot.update()
        widget = fitz.Widget()
        widget.field_name = "secret_field"
        widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        widget.rect = fitz.Rect(72, 150, 220, 175)
        widget.field_value = "TOPSECRET value"
        page.add_widget(widget)
        page.insert_link(
            {
                "kind": fitz.LINK_URI,
                "from": fitz.Rect(72, 200, 200, 220),
                "uri": "https://example.com/?token=TOPSECRET",
            }
        )
        doc.save(src)

    _, count = organize_security.redact_pdf(src, dst, keywords=["TOPSECRET"], case_sensitive=False)
    assert count >= 3
    with fitz.open(dst) as out:
        page = out[0]
        assert not list(page.annots() or [])
        for w in page.widgets() or []:
            assert "TOPSECRET" not in str(w.field_value or "")
        for link in page.get_links() or []:
            assert "TOPSECRET" not in str(link.get("uri") or "")


def test_nested_css_image_set_fully_stripped():
    from backend.services.other_to_pdf import _sanitize_offline_html

    html = (
        '<style>'
        'body { background-image: image-set(url("https://evil.test/a.png") 1x, "https://evil.test/b.png" 2x); }'
        '.alt { background-image: -webkit-image-set(url(https://evil.test/c.png) 1x, url(https://evil.test/d.png) 2x); }'
        '</style>'
    )
    sanitized = _sanitize_offline_html(html)
    assert "evil.test" not in sanitized
    assert "image-set" not in sanitized.lower()
