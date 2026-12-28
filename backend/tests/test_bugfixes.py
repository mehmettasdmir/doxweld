import io
import zipfile
from pathlib import Path
from unittest.mock import patch
import openpyxl
import pikepdf
import pymupdf as fitz
import pytest
from PIL import Image
from backend.services import (
    office_fallback,
    office_xlsx_renderer,
    organize_security,
    pdf_enhance,
    pdf_to_other,
)


def test_rotated_pdf_area_redaction_removes_visual_pixels_and_text(tmp_path: Path):
    src = tmp_path / "rot_src.pdf"
    dst = tmp_path / "rot_dst.pdf"
    img_buf = io.BytesIO()
    Image.new("RGB", (100, 100), (255, 0, 0)).save(img_buf, format="PNG")
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=600)
        page.insert_image(fitz.Rect(0, 0, 150, 150), stream=img_buf.getvalue())
        page.insert_text((20, 40), "TOPSECRET_ROT", fontsize=14)
        page.set_rotation(90)
        doc.save(src)

    with fitz.open(src) as check:
        assert check[0].rect.width == 600
        assert check[0].rect.height == 400

    _, count = organize_security.redact_pdf(
        src,
        dst,
        areas=[{"page": 1, "x0": 0.72, "y0": 0.0, "x1": 1.0, "y1": 0.42}],
    )
    assert count == 1
    with fitz.open(dst) as out:
        text = out[0].get_text()
        assert "TOPSECRET_ROT" not in text
        pix = out[0].get_pixmap(dpi=72)
        im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        r, g, b = im.getpixel((520, 75))
        assert r < 30 and g < 30 and b < 30


def test_rotated_pdf_sign_watermark_and_page_numbers(tmp_path: Path):
    src = tmp_path / "rot_base.pdf"
    sig_dst = tmp_path / "rot_signed.pdf"
    wm_dst = tmp_path / "rot_wm.pdf"
    pn_dst = tmp_path / "rot_pn.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=400, height=600)
        page.set_rotation(90)
        doc.save(src)

    sig_buf = io.BytesIO()
    Image.new("RGB", (80, 40), (0, 0, 255)).save(sig_buf, format="PNG")
    pdf_enhance.sign_pdf(src, sig_dst, sig_buf.getvalue(), page_num=1, x=0.05, y=0.05, width_ratio=0.15)
    with fitz.open(sig_dst) as out:
        pix = out[0].get_pixmap(dpi=72)
        im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        blue_hits = [
            (x, y)
            for x in range(0, im.width, 4)
            for y in range(0, im.height, 4)
            if im.getpixel((x, y))[2] > 200 and im.getpixel((x, y))[0] < 50
        ]
        assert blue_hits
        assert max(x for x, _ in blue_hits) < 160
        assert max(y for _, y in blue_hits) < 120

    pdf_enhance.add_watermark_pdf(src, wm_dst, text="TASLAK", position="top-left", angle=0, opacity=1.0, font_size=24)
    with fitz.open(wm_dst) as out:
        assert "TASLAK" in out[0].get_text()

    pdf_enhance.add_page_numbers_pdf(src, pn_dst, position="bottom-right", format_template="PG{n}", font_size=14)
    with fitz.open(pn_dst) as out:
        assert "PG1" in out[0].get_text()


def test_xlsx_merged_range_past_max_col_does_not_crash():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws["A1"] = "Header"
    ws.merge_cells("A1:E1")
    sheet_html, active_c = office_xlsx_renderer._render_sheet_html(ws, "Sheet1")
    assert "Header" in sheet_html
    assert active_c >= 1


def test_odp_table_text_not_duplicated(tmp_path: Path):
    odp_path = tmp_path / "deck.odp"
    out_pdf = tmp_path / "deck.pdf"
    content_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        '<office:body><office:presentation>'
        '<draw:page draw:name="Slide1">'
        '<text:p>IntroLine</text:p>'
        '<table:table>'
        '<table:table-row><table:table-cell><text:p>UNIQUECELL</text:p></table:table-cell></table:table-row>'
        '</table:table>'
        '</draw:page>'
        '</office:presentation></office:body></office:document-content>'
    )
    with zipfile.ZipFile(odp_path, "w") as zf:
        zf.writestr("content.xml", content_xml.encode("utf-8"))

    office_fallback._odp_to_pdf(odp_path, out_pdf)
    with fitz.open(out_pdf) as doc:
        text = doc[0].get_text()
    assert "IntroLine" in text
    assert text.count("UNIQUECELL") == 1


def test_pdf_to_word_rejects_encrypted_before_pdf2docx(tmp_path: Path):
    src = tmp_path / "enc.pdf"
    dst = tmp_path / "out.docx"
    with fitz.open() as doc:
        doc.new_page().insert_text((72, 72), "Protected")
        doc.save(src)
    enc_path = tmp_path / "locked.pdf"
    with pikepdf.open(src) as pdf:
        pdf.save(enc_path, encryption=pikepdf.Encryption(user="1234", owner="1234", R=6))

    with pytest.raises(ValueError, match="şifreli"):
        pdf_to_other.pdf_to_word(enc_path, dst)


def test_merge_pdfs_rejects_zero_total_pages(tmp_path: Path):
    a = tmp_path / "a.pdf"
    b = tmp_path / "b.pdf"
    out = tmp_path / "merged.pdf"
    a.write_bytes(b"")
    b.write_bytes(b"")
    with pytest.raises(ValueError):
        organize_security.merge_pdfs([a, b], out)


def test_updater_install_returns_will_exit(tmp_path: Path):
    import hashlib
    from unittest.mock import MagicMock
    from backend.services import updater
    from backend.routers import updater as updater_router

    exe = tmp_path / "Doxweld-Setup-1.2.0.exe"
    payload = b"MZfake"
    exe.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    updater.reset_update_state()
    updater._set_state(status="ready", installer_path=str(exe), expected_sha256=digest, version="1.2.0")

    with (
        patch.object(updater, "UPDATES_DIR", tmp_path),
        patch("backend.services.updater.subprocess.Popen", MagicMock()),
    ):
        res = updater_router.updater_install()
    assert res["launched"] is True
    assert "will_exit" in res


def test_corrupt_pdf_word_endpoint_returns_clean_400_without_temp_path():
    from fastapi.testclient import TestClient
    from backend.main import app

    client = TestClient(app)
    res = client.post(
        "/api/pdf-to-other/word",
        files={"file": ("a.pdf", b"x", "application/pdf")},
    )
    assert res.status_code == 400
    detail = res.json()["detail"]
    assert "geçersiz" in detail.lower() or "bozuk" in detail.lower()
    assert "Temp" not in detail
    assert "AppData" not in detail
    assert "Doxweld\\" not in detail


def test_corrupt_pdf_inspect_endpoint_flags_corrupt():
    from fastapi.testclient import TestClient
    from backend.main import app

    client = TestClient(app)
    res = client.post(
        "/api/pdf-tools/inspect",
        files={"file": ("a.pdf", b"x", "application/pdf")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["corrupt"] is True
    assert data["pages"] is None
    assert data["encrypted"] is False


def test_sanitize_error_text_strips_windows_temp_path():
    from backend.core.file_utils import sanitize_error_text

    raw = (
        "Failed to open file "
        "'C:\\\\Users\\\\mdmeh\\\\AppData\\\\Local\\\\Temp\\\\Doxweld\\\\871beecb303642579604c28f0ab1f124\\\\a.pdf' "
        "as type pdf."
    )
    cleaned = sanitize_error_text(raw)
    assert "C:\\" not in cleaned
    assert "AppData" not in cleaned
    assert "Temp" not in cleaned
    assert "871beecb303642579604c28f0ab1f124" not in cleaned
    assert "'a.pdf'" in cleaned
