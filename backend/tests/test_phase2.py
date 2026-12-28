import io
import zipfile
import pymupdf as fitz
import pikepdf
from fastapi.testclient import TestClient
from PIL import Image
from backend.main import app

client = TestClient(app)


def _make_pdf_bytes(texts: list[str], include_image: bool = False, include_annot: bool = False) -> bytes:
    doc = fitz.open()
    for text in texts:
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 80), text, fontsize=14)
        if include_image:
            img = Image.new("RGB", (600, 600), color=(220, 80, 40))
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            page.insert_image(fitz.Rect(40, 120, 300, 380), stream=buf.getvalue())
        if include_annot:
            page.add_text_annot((100, 100), "Test annotation")
    data = doc.tobytes()
    doc.close()
    return data


def _pdf_page_count(data: bytes) -> int:
    with fitz.open(stream=data, filetype="pdf") as doc:
        return len(doc)


def test_merge_pdfs():
    p1 = _make_pdf_bytes(["One", "Two"])
    p2 = _make_pdf_bytes(["Three"])
    res = client.post(
        "/api/organize-security/merge",
        files=[
            ("files", ("a.pdf", p1, "application/pdf")),
            ("files", ("b.pdf", p2, "application/pdf")),
        ],
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) == 3


def test_split_pdf_ranges_single_and_every_page():
    src = _make_pdf_bytes(["P1", "P2", "P3"])
    res_single = client.post(
        "/api/organize-security/split",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"mode": "ranges", "ranges": "1-2"},
    )
    assert res_single.status_code == 200
    assert res_single.headers["content-type"].startswith("application/pdf")
    assert _pdf_page_count(res_single.content) == 2

    res_zip = client.post(
        "/api/organize-security/split",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"mode": "every_page"},
    )
    assert res_zip.status_code == 200
    assert res_zip.headers["content-type"].startswith("application/zip")
    with zipfile.ZipFile(io.BytesIO(res_zip.content)) as zf:
        assert len(zf.namelist()) == 3


def test_protect_and_unlock_pdf():
    src = _make_pdf_bytes(["Secret document"])
    protect_res = client.post(
        "/api/organize-security/protect",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"user_password": "secret123", "allow_print": "true", "allow_copy": "false"},
    )
    assert protect_res.status_code == 200
    locked_bytes = protect_res.content

    with pikepdf.open(io.BytesIO(locked_bytes), password="secret123") as pdf:
        assert len(pdf.pages) == 1

    bad_unlock = client.post(
        "/api/organize-security/unlock",
        files={"file": ("locked.pdf", locked_bytes, "application/pdf")},
        data={"password": "wrong"},
    )
    assert bad_unlock.status_code == 400

    good_unlock = client.post(
        "/api/organize-security/unlock",
        files={"file": ("locked.pdf", locked_bytes, "application/pdf")},
        data={"password": "secret123"},
    )
    assert good_unlock.status_code == 200
    with pikepdf.open(io.BytesIO(good_unlock.content)) as pdf:
        assert len(pdf.pages) == 1


def test_redact_pdf_removes_text():
    src = _make_pdf_bytes(["Public line CONFIDENTIAL_TOKEN end"])
    res = client.post(
        "/api/organize-security/redact",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"keywords": "CONFIDENTIAL_TOKEN"},
    )
    assert res.status_code == 200
    with fitz.open(stream=res.content, filetype="pdf") as doc:
        extracted = doc[0].get_text()
    assert "CONFIDENTIAL_TOKEN" not in extracted
    assert "Public" in extracted


def test_compress_pdf_levels():
    src = _make_pdf_bytes(["Image page"], include_image=True)
    for level in ("low", "medium", "high"):
        res = client.post(
            "/api/pdf-tools/compress",
            files={"file": ("img.pdf", src, "application/pdf")},
            data={"level": level},
        )
        assert res.status_code == 200
        assert _pdf_page_count(res.content) == 1


def test_delete_pages():
    src = _make_pdf_bytes(["A", "B", "C"])
    res = client.post(
        "/api/pdf-tools/delete-pages",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"pages": "2"},
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) == 2

    res_all = client.post(
        "/api/pdf-tools/delete-pages",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"pages": "1-3"},
    )
    assert res_all.status_code == 400


def test_rotate_pdf():
    src = _make_pdf_bytes(["Rotate me", "Stay"])
    res = client.post(
        "/api/pdf-tools/rotate",
        files={"file": ("doc.pdf", src, "application/pdf")},
        data={"angle": "90", "pages": "1"},
    )
    assert res.status_code == 200
    with fitz.open(stream=res.content, filetype="pdf") as doc:
        assert doc[0].rotation == 90
        assert doc[1].rotation == 0


def test_flatten_pdf_modes():
    src = _make_pdf_bytes(["Flat"], include_annot=True)
    for mode in ("annotations", "raster"):
        res = client.post(
            "/api/pdf-tools/flatten",
            files={"file": ("doc.pdf", src, "application/pdf")},
            data={"mode": mode, "dpi": "100"},
        )
        assert res.status_code == 200
        assert _pdf_page_count(res.content) == 1


def test_repair_pdf():
    src = _make_pdf_bytes(["Repairable"])
    damaged = src + b"\n%%broken_trailing"
    res = client.post(
        "/api/pdf-tools/repair",
        files={"file": ("damaged.pdf", damaged, "application/pdf")},
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) == 1


def test_print_ready_pdf():
    src = _make_pdf_bytes(["Print me"])
    for cs in ("rgb", "gray"):
        res = client.post(
            "/api/pdf-tools/print-ready",
            files={"file": ("doc.pdf", src, "application/pdf")},
            data={"dpi": "150", "color_space": cs},
        )
        assert res.status_code == 200
        assert _pdf_page_count(res.content) == 1
