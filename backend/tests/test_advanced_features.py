import io
import json
import sys
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch
import pikepdf
import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient
from backend.core.file_utils import get_unicode_font_path
from backend.main import app
from backend.routers import desktop as desktop_router
from backend.services import pdf_ocr


def _make_pdf(path: Path, lines: list[str], rotation: int = 0) -> Path:
    font_path = get_unicode_font_path()
    font = fitz.Font(fontfile=font_path) if font_path else fitz.Font("helv")
    with fitz.open() as doc:
        page = doc.new_page(width=420, height=595)
        tw = fitz.TextWriter(page.rect)
        y = 72
        for line in lines:
            tw.append((48, y), line, font=font, fontsize=16)
            y += 28
        tw.write_text(page)
        if rotation:
            page.set_rotation(rotation)
        doc.save(path)
    return path


def _make_scanned_pdf(path: Path, text: str, rotation: int = 0) -> Path:
    font_path = get_unicode_font_path()
    font = fitz.Font(fontfile=font_path) if font_path else fitz.Font("helv")
    with fitz.open() as tmp_doc:
        tmp_page = tmp_doc.new_page(width=520, height=160)
        tw = fitz.TextWriter(tmp_page.rect)
        tw.append((30, 88), text, font=font, fontsize=28)
        tw.write_text(tmp_page)
        png_bytes = tmp_page.get_pixmap(dpi=200, alpha=False).tobytes("png")
    with fitz.open() as doc:
        if rotation == 90:
            from PIL import Image

            with Image.open(io.BytesIO(png_bytes)) as im:
                buf = io.BytesIO()
                im.rotate(90, expand=True).save(buf, format="PNG")
                png_bytes = buf.getvalue()
            page = doc.new_page(width=160, height=520)
        else:
            page = doc.new_page(width=520, height=160)
        page.insert_image(page.rect, stream=png_bytes)
        if rotation:
            page.set_rotation(rotation)
        doc.save(path)
    return path


@pytest.mark.skipif(sys.platform != "win32", reason="Windows OCR test")
def test_ocr_windows_searchable_pdf_and_text_mode(tmp_path: Path):
    if not pdf_ocr.detect_windows_ocr_languages():
        pytest.skip("No Windows OCR languages installed")
    src = _make_scanned_pdf(tmp_path / "scan.pdf", "Merhaba Dünya Şeker 123")
    client = TestClient(app)

    res_pdf = client.post(
        "/api/pdf-advanced/ocr",
        files={"file": ("scan.pdf", src.read_bytes(), "application/pdf")},
        data={"language": "tr", "output_mode": "searchable_pdf", "dpi": "200"},
    )
    assert res_pdf.status_code == 200
    assert int(res_pdf.headers["X-Doxweld-Count"]) >= 3
    with fitz.open(stream=res_pdf.content, filetype="pdf") as out:
        extracted = out[0].get_text()
    assert "Merhaba" in extracted
    assert "123" in extracted

    res_txt = client.post(
        "/api/pdf-advanced/ocr",
        files={"file": ("scan.pdf", src.read_bytes(), "application/pdf")},
        data={"language": "tr", "output_mode": "text", "dpi": "200"},
    )
    assert res_txt.status_code == 200
    text_out = res_txt.content.decode("utf-8")
    assert "Merhaba" in text_out
    assert "Sayfa 1" in text_out


@pytest.mark.skipif(sys.platform != "win32", reason="Windows OCR test")
def test_ocr_rotated_scanned_pdf(tmp_path: Path):
    if not pdf_ocr.detect_windows_ocr_languages():
        pytest.skip("No Windows OCR languages installed")
    src = _make_scanned_pdf(tmp_path / "scan_rot.pdf", "Doxweld Test 456", rotation=90)
    out = tmp_path / "scan_rot_ocr.pdf"
    _, word_count, _ = pdf_ocr.ocr_pdf(src, out, language="en", output_mode="searchable_pdf", dpi=200)
    assert word_count >= 2
    with fitz.open(out) as doc:
        extracted = doc[0].get_text()
    assert "456" in extracted


def test_ocr_rejects_encrypted_pdf(tmp_path: Path):
    plain = _make_pdf(tmp_path / "plain.pdf", ["Secret"])
    locked = tmp_path / "locked.pdf"
    with pikepdf.open(plain) as pdf:
        pdf.save(locked, encryption=pikepdf.Encryption(user="1234", owner="1234", R=6))
    client = TestClient(app)
    res = client.post(
        "/api/pdf-advanced/ocr",
        files={"file": ("locked.pdf", locked.read_bytes(), "application/pdf")},
    )
    assert res.status_code == 400
    assert "şifreli" in res.json()["detail"].lower()


def test_ocr_tesseract_fallback_when_windows_ocr_missing(tmp_path: Path):
    src = _make_scanned_pdf(tmp_path / "fallback.pdf", "Hello")
    out = tmp_path / "fallback.txt"
    mocked_results = [{"width": 100, "height": 50, "text": "Hello World", "words": [{"text": "Hello", "x": 1, "y": 1, "w": 20, "h": 10}, {"text": "World", "x": 25, "y": 1, "w": 20, "h": 10}]}]
    with (
        patch.object(pdf_ocr, "detect_windows_ocr_languages", return_value=()),
        patch.object(pdf_ocr, "_run_tesseract_batch", return_value=mocked_results),
    ):
        _, count, notice = pdf_ocr.ocr_pdf(src, out, language="en", output_mode="text", dpi=150)
    assert count == 2
    assert "Tesseract" in (notice or "")
    assert "Hello World" in out.read_text(encoding="utf-8")


def test_compare_pdfs_identical_and_changed_and_report(tmp_path: Path):
    a = _make_pdf(tmp_path / "a.pdf", ["Sözleşme Madde 1", "Tutar: 1000 TL"])
    a_copy = _make_pdf(tmp_path / "a_copy.pdf", ["Sözleşme Madde 1", "Tutar: 1000 TL"])
    b = _make_pdf(tmp_path / "b.pdf", ["Sözleşme Madde 1", "Tutar: 2500 TL", "Ek Madde"])
    client = TestClient(app)

    same = client.post(
        "/api/pdf-advanced/compare-preview",
        files={
            "file_a": ("a.pdf", a.read_bytes(), "application/pdf"),
            "file_b": ("a_copy.pdf", a_copy.read_bytes(), "application/pdf"),
        },
    )
    assert same.status_code == 200
    same_data = same.json()
    assert same_data["changed_pages"] == 0
    assert same_data["similarity_pct"] == 100.0

    diff = client.post(
        "/api/pdf-advanced/compare-preview",
        files={
            "file_a": ("a.pdf", a.read_bytes(), "application/pdf"),
            "file_b": ("b.pdf", b.read_bytes(), "application/pdf"),
        },
    )
    assert diff.status_code == 200
    diff_data = diff.json()
    assert diff_data["changed_pages"] == 1
    page_info = diff_data["pages"][0]
    assert page_info["image_diff"].startswith("data:image/jpeg;base64,")
    assert any("2500" in line for line in page_info["added_lines"])
    assert any("1000" in line for line in page_info["removed_lines"])

    report = client.post(
        "/api/pdf-advanced/compare-report",
        files={
            "file_a": ("a.pdf", a.read_bytes(), "application/pdf"),
            "file_b": ("b.pdf", b.read_bytes(), "application/pdf"),
        },
    )
    assert report.status_code == 200
    assert report.headers["X-Doxweld-Count"] == "1"
    with fitz.open(stream=report.content, filetype="pdf") as out:
        assert len(out) == 2


def test_annotate_and_acroform_fill_and_flatten(tmp_path: Path):
    src = tmp_path / "form.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=420, height=595)
        w_text = fitz.Widget()
        w_text.field_name = "full_name"
        w_text.field_label = "Ad Soyad"
        w_text.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        w_text.rect = fitz.Rect(50, 80, 260, 110)
        w_text.field_value = ""
        page.add_widget(w_text)

        w_chk = fitz.Widget()
        w_chk.field_name = "approved"
        w_chk.field_label = "Onay"
        w_chk.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX
        w_chk.rect = fitz.Rect(50, 130, 72, 152)
        w_chk.field_value = False
        page.add_widget(w_chk)
        doc.save(src)

    client = TestClient(app)
    fields_resp = client.post(
        "/api/pdf-advanced/form-fields",
        files={"file": ("form.pdf", src.read_bytes(), "application/pdf")},
    )
    assert fields_resp.status_code == 200
    fields = fields_resp.json()["fields"]
    names = {f["name"] for f in fields}
    assert {"full_name", "approved"} <= names

    annots = [
        {"type": "text", "page": 1, "x": 0.2, "y": 0.4, "text": "İncelendi", "font_size": 16, "color": "#1f5fbf"},
        {"type": "highlight", "page": 1, "x0": 0.1, "y0": 0.5, "x1": 0.6, "y1": 0.55, "color": "#facc15"},
        {"type": "rect", "page": 1, "x0": 0.1, "y0": 0.6, "x1": 0.5, "y1": 0.7, "color": "#dc2626", "stroke_width": 2},
    ]
    res = client.post(
        "/api/pdf-advanced/annotate",
        files={"file": ("form.pdf", src.read_bytes(), "application/pdf")},
        data={
            "annotations": json.dumps(annots),
            "form_values": json.dumps({"full_name": "Ahmet Yılmaz", "approved": True}),
            "flatten_forms": "false",
        },
    )
    assert res.status_code == 200
    assert int(res.headers["X-Doxweld-Count"]) == 5
    with fitz.open(stream=res.content, filetype="pdf") as out:
        page = out[0]
        assert "İncelendi" in page.get_text()
        w_map = {w.field_name: w.field_value for w in page.widgets()}
        assert w_map["full_name"] == "Ahmet Yılmaz"
        assert str(w_map["approved"]).lower() not in ("off", "false", "0", "")

    res_flat = client.post(
        "/api/pdf-advanced/annotate",
        files={"file": ("form.pdf", src.read_bytes(), "application/pdf")},
        data={
            "annotations": "[]",
            "form_values": json.dumps({"full_name": "Sabit Metin"}),
            "flatten_forms": "true",
        },
    )
    assert res_flat.status_code == 200
    with fitz.open(stream=res_flat.content, filetype="pdf") as out:
        assert not list(out[0].widgets() or [])


def test_batch_compress_partial_failure_and_limits(tmp_path: Path):
    f1 = _make_pdf(tmp_path / "one.pdf", ["File One"])
    f2 = _make_pdf(tmp_path / "two.pdf", ["File Two"])
    client = TestClient(app)

    ok_res = client.post(
        "/api/pdf-advanced/batch",
        files=[
            ("files", ("one.pdf", f1.read_bytes(), "application/pdf")),
            ("files", ("two.pdf", f2.read_bytes(), "application/pdf")),
        ],
        data={"operation": "watermark", "text": "TASLAK"},
    )
    assert ok_res.status_code == 200
    assert ok_res.headers["X-Doxweld-Count"] == "2"
    with zipfile.ZipFile(io.BytesIO(ok_res.content)) as zf:
        names = zf.namelist()
        assert len(names) == 2

    mixed_res = client.post(
        "/api/pdf-advanced/batch",
        files=[
            ("files", ("one.pdf", f1.read_bytes(), "application/pdf")),
            ("files", ("bad.pdf", b"x", "application/pdf")),
        ],
        data={"operation": "compress", "level": "medium"},
    )
    assert mixed_res.status_code == 200
    assert mixed_res.headers["X-Doxweld-Count"] == "1"
    assert "X-Doxweld-Notice" in mixed_res.headers
    with zipfile.ZipFile(io.BytesIO(mixed_res.content)) as zf:
        names = zf.namelist()
        assert "_rapor.txt" in names
        assert "bad.pdf" in zf.read("_rapor.txt").decode("utf-8")

    all_bad = client.post(
        "/api/pdf-advanced/batch",
        files=[("files", ("bad.pdf", b"x", "application/pdf"))],
        data={"operation": "compress"},
    )
    assert all_bad.status_code == 400

    too_many = [("files", (f"f{i}.pdf", b"%PDF-1.4", "application/pdf")) for i in range(51)]
    limit_res = client.post("/api/pdf-advanced/batch", files=too_many, data={"operation": "compress"})
    assert limit_res.status_code == 400


def test_desktop_launch_tool_and_verified_reveal(tmp_path: Path):
    sample = _make_pdf(tmp_path / "open.pdf", ["Launch"])
    desktop_router.register_launch_files([sample], tool_id="compress-pdf")
    client = TestClient(app)

    launch_res = client.get("/api/desktop/launch-files")
    assert launch_res.status_code == 200
    payload = launch_res.json()
    assert payload["tool_id"] == "compress-pdf"
    assert len(payload["files"]) == 1

    unverified = client.post("/api/desktop/reveal", json={"path": r"C:\Windows\win.ini"})
    assert unverified.status_code == 404

    desktop_router.register_saved_path(sample)
    mock_popen = MagicMock()
    with patch("backend.routers.desktop.subprocess.Popen", mock_popen):
        ok = client.post("/api/desktop/reveal", json={"path": str(sample)})
    assert ok.status_code == 200
    assert ok.json()["revealed"] is True
    if sys.platform == "win32":
        mock_popen.assert_called_once()


def test_batch_watermark_uses_default_45_degree_angle(tmp_path: Path):
    from backend.routers import pdf_advanced
    from backend.services import batch_processor

    f1 = _make_pdf(tmp_path / "wm.pdf", ["Hello"])
    captured = {}
    orig = batch_processor.run_batch_operation

    def spy(paths, work_dir, operation, options=None):
        captured["options"] = dict(options or {})
        return orig(paths, work_dir, operation, options)

    client = TestClient(app)
    with patch.object(pdf_advanced, "run_batch_operation", side_effect=spy):
        res = client.post(
            "/api/pdf-advanced/batch",
            files=[("files", ("wm.pdf", f1.read_bytes(), "application/pdf"))],
            data={"operation": "watermark", "text": "TASLAK"},
        )
    assert res.status_code == 200
    assert "angle" not in captured["options"]


def test_spec_does_not_exclude_unittest_for_ezdxf():
    spec_text = Path("Doxweld.spec").read_text(encoding="utf-8")
    assert '"unittest"' not in spec_text
