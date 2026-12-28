import io
from pathlib import Path
import numpy as np
import pikepdf
import pymupdf as fitz
from fastapi.testclient import TestClient
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
from backend.core.file_utils import sanitize_filename
from backend.main import app
from backend.routers.desktop import register_save_target

client = TestClient(app)


def _make_pdf_bytes(text: str, metadata: dict | None = None) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=400, height=400)
    page.insert_text((40, 80), text, fontsize=14)
    if metadata:
        doc.set_metadata(metadata)
    data = doc.tobytes()
    doc.close()
    return data


def _encrypt_pdf(raw_bytes: bytes, password: str = "pw123") -> bytes:
    out = io.BytesIO()
    with pikepdf.open(io.BytesIO(raw_bytes)) as pdf:
        pdf.save(out, encryption=pikepdf.Encryption(user=password, owner=password, R=6))
    return out.getvalue()


def test_ping_endpoint():
    res = client.get("/api/ping")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_sanitize_filename_edge_cases():
    assert sanitize_filename("..") == "file"
    assert sanitize_filename(".") == "file"
    assert sanitize_filename("CON.pdf") == "_CON.pdf"
    assert sanitize_filename("foo.pdf.") == "foo.pdf"
    assert ";" not in sanitize_filename("a;b.pdf")


def test_redact_metadata_and_malformed_areas():
    src = _make_pdf_bytes(
        "Public text SECRETWORD end",
        metadata={"title": "SECRETWORD Report"},
    )
    res_bad = client.post(
        "/api/organize-security/redact",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"areas": '["invalid"]'},
    )
    assert res_bad.status_code == 400

    res_null_page = client.post(
        "/api/organize-security/redact",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"areas": '[{"page": null, "x0": 0, "y0": 0, "x1": 1, "y1": 1}]'},
    )
    assert res_null_page.status_code == 400

    res_ok = client.post(
        "/api/organize-security/redact",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"keywords": "SECRETWORD"},
    )
    assert res_ok.status_code == 200
    with fitz.open(stream=res_ok.content, filetype="pdf") as doc:
        assert "SECRETWORD" not in doc[0].get_text()
        assert "SECRETWORD" not in (doc.metadata.get("title") or "")


def test_encrypted_pdf_returns_400():
    locked = _encrypt_pdf(_make_pdf_bytes("Locked"))
    cases = [
        ("/api/pdf-tools/compress", {"level": "medium"}),
        ("/api/pdf-tools/delete-pages", {"pages": "1"}),
        ("/api/pdf-tools/rotate", {"angle": "90", "pages": "all"}),
        ("/api/organize-security/split", {"mode": "every_page"}),
        ("/api/organize-security/redact", {"keywords": "Locked"}),
        ("/api/pdf-to-other/word", {}),
        ("/api/pdf-to-other/excel", {}),
        ("/api/pdf-to-other/pdfa", {"conformance": "2b"}),
    ]
    for url, data in cases:
        res = client.post(
            url,
            files={"file": ("locked.pdf", locked, "application/pdf")},
            data=data,
        )
        assert res.status_code == 400, f"{url} returned {res.status_code}"


def test_xml_control_chars_in_word_and_excel():
    src = _make_pdf_bytes("Header\x0cValue\x00Clean")
    res_word = client.post(
        "/api/pdf-to-other/word",
        files={"file": ("ctrl.pdf", src, "application/pdf")},
    )
    assert res_word.status_code == 200
    res_excel = client.post(
        "/api/pdf-to-other/excel",
        files={"file": ("ctrl.pdf", src, "application/pdf")},
    )
    assert res_excel.status_code == 200


def test_dicom_turkish_unicode_preserved(tmp_path: Path):
    dcm_path = tmp_path / "tr.dcm"
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds = FileDataset(str(dcm_path), {}, file_meta=meta, preamble=b"\0" * 128)
    ds.PatientName = "Istanbul^Test"
    ds.PatientID = "42"
    ds.Modality = "CT"
    ds.StudyDate = "20261228"
    ds.SeriesDescription = "Aciklama"
    ds.Rows = 32
    ds.Columns = 32
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.PixelData = np.zeros((32, 32), dtype=np.uint8).tobytes()
    ds.save_as(str(dcm_path), enforce_file_format=True)

    res = client.post(
        "/api/other-to-pdf/dicom",
        files={"file": ("tr.dcm", dcm_path.read_bytes(), "application/dicom")},
    )
    assert res.status_code == 200
    with fitz.open(stream=res.content, filetype="pdf") as doc:
        text = doc[0].get_text()
    assert "Görüntü" in text
    assert "Açıklama" in text


def test_desktop_token_save_and_replay_rejected(tmp_path: Path):
    target = tmp_path / "saved.pdf"
    token = register_save_target(target)
    res_ok = client.post(
        f"/api/desktop/save/{token}",
        content=b"%PDF-1.4 test",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert res_ok.status_code == 200
    assert target.read_bytes() == b"%PDF-1.4 test"

    res_replay = client.post(
        f"/api/desktop/save/{token}",
        content=b"overwrite",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert res_replay.status_code == 404


def test_html_to_pdf_blocks_external_requests_and_scripts(tmp_path: Path):
    import http.server
    import threading
    from backend.services.other_to_pdf import html_to_pdf

    hits: list[str] = []

    class RecordingHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"blocked")

        def log_message(self, format, *args):
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RecordingHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        raw_html = (
            "<html><head>"
            f"<link rel='stylesheet' href='http://127.0.0.1:{port}/style.css'>"
            f"<style>@import url('http://127.0.0.1:{port}/imp.css'); body {{ background: url('http://127.0.0.1:{port}/bg.png'); }}</style>"
            f"<script>fetch('http://127.0.0.1:{port}/beacon'); var x='SECRET_SCRIPT';</script>"
            "</head><body>"
            "<h1>Guvenli HTML</h1>"
            f"<img src='http://127.0.0.1:{port}/pixel.png' alt='ext'>"
            f"<iframe src='http://127.0.0.1:{port}/frame'></iframe>"
            "</body></html>"
        )
        out_pdf = tmp_path / "offline.pdf"
        html_to_pdf(raw_html, out_pdf)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert hits == []
    with fitz.open(out_pdf) as doc:
        text = doc[0].get_text("text").replace("\xa0", " ")
    assert "Guvenli HTML" in text
    assert "SECRET_SCRIPT" not in text


def test_html_to_pdf_strips_file_uri_meta_refresh_svg_and_event_handlers(tmp_path: Path):
    import base64
    from PIL import Image
    from backend.services.other_to_pdf import _sanitize_offline_html, html_to_pdf

    img = Image.new("RGB", (8, 8), (20, 120, 220))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    safe_png_data = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    raw_html = (
        "<html><head>"
        "<base href='file:///C:/Windows/'>"
        "<link rel='stylesheet' href='local.css'>"
        "<link rel='stylesheet' href='file:///C:/Windows/win.ini'>"
        "<meta http-equiv='Refresh' content='0;url=http://127.0.0.1:9999/redir'>"
        "<style>"
        "@import 'local.css';"
        "body { background: url('file:///C:/Windows/bg.png'); }"
        ".rel { background: url(secret.png); }"
        "</style>"
        "</head><body onload='evilLoad()'>"
        "<h1 onclick='evilClick()'>Temiz Baslik</h1>"
        "<img src='file:///C:/Windows/win.ini' onerror='alert(1)' alt='bad1'>"
        "<img src='../secret.png' srcset='file:///C:/a.png 1x' alt='bad2'>"
        f"<img src='{safe_png_data}' onerror='evil()' alt='ok'>"
        "<div style=\"background-image: url('file:///C:/secret.bmp')\">Kutu</div>"
        "<svg><image href='file:///C:/secret.png'/><use xlink:href='http://127.0.0.1:9999/x.svg#a'/>"
        "<feImage href='https://example.com/a.png'/><use href='#local-shape'/></svg>"
        "<a href='javascript:alert(1)'>BadJS</a>"
        "<a href='file:///C:/secret.txt'>BadFile</a>"
        "<a href='https://example.com'>SafeLink</a>"
        "</body></html>"
    )
    sanitized = _sanitize_offline_html(raw_html)
    lower = sanitized.lower()

    assert "<base" not in lower
    assert "<link" not in lower
    assert "http-equiv" not in lower
    assert "file://" not in lower
    assert "onerror" not in lower
    assert "onload" not in lower
    assert "onclick" not in lower
    assert "@import" not in lower
    assert "javascript:" not in lower
    assert "secret.png" not in lower
    assert "secret.bmp" not in lower
    assert "example.com/a.png" not in lower
    assert "127.0.0.1:9999" not in lower
    assert "srcset" not in lower
    assert "href=\"#local-shape\"" in lower
    assert "data:image/png;base64," in lower
    assert "https://example.com" in lower

    out_pdf = tmp_path / "sanitized.pdf"
    html_to_pdf(raw_html, out_pdf)
    assert out_pdf.is_file()
    with fitz.open(out_pdf) as doc:
        text = doc[0].get_text("text").replace("\xa0", " ")
        assert "Temiz Baslik" in text
        assert "Kutu" in text
        assert "SafeLink" in text
        assert len(doc[0].get_images()) >= 1


def test_area_redaction_permanently_deletes_text_and_image_pixels(tmp_path: Path):
    import json
    from PIL import Image

    img = Image.new("RGB", (120, 120), (220, 30, 30))
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    src = fitz.open()
    page = src.new_page(width=400, height=400)
    page.insert_image(fitz.Rect(40, 40, 160, 160), stream=img_buf.getvalue())
    page.insert_text((45, 220), "SECRET_TC_12345", fontsize=14)
    page.insert_text((45, 340), "VISIBLE_TEXT", fontsize=14)
    raw_pdf = src.tobytes()
    src.close()

    areas = json.dumps([{"page": 1, "x0": 0.05, "y0": 0.05, "x1": 0.55, "y1": 0.65}])
    res = client.post(
        "/api/organize-security/redact",
        files={"file": ("secret.pdf", raw_pdf, "application/pdf")},
        data={"areas": areas},
    )
    assert res.status_code == 200
    assert int(res.headers.get("X-Doxweld-Count", "0")) >= 1

    with fitz.open(stream=res.content, filetype="pdf") as out:
        out_page = out[0]
        extracted = out_page.get_text("text")
        assert "SECRET_TC_12345" not in extracted
        assert "VISIBLE_TEXT" in extracted
        raw_stream = b"".join(out.xref_stream(xref) or b"" for xref in out_page.get_contents())
        assert b"SECRET_TC_12345" not in raw_stream
        pix = out_page.get_pixmap(clip=fitz.Rect(60, 60, 120, 120), alpha=False)
        r, g, b = pix.pixel(10, 10)
        assert max(r, g, b) < 20
