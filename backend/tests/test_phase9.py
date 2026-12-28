import base64
import io
import json
from pathlib import Path
import pymupdf as fitz
from fastapi.testclient import TestClient
from PIL import Image
from backend.main import app
from backend.routers.desktop import register_launch_files

client = TestClient(app)


def _make_multipage_pdf(pages: list[str], metadata: dict | None = None, xml_meta: str = "") -> bytes:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page(width=400, height=600)
        page.insert_text((40, 80), text, fontsize=14)
    if metadata:
        doc.set_metadata(metadata)
    if xml_meta:
        doc.set_xml_metadata(xml_meta)
    data = doc.tobytes()
    doc.close()
    return data


def _make_encrypted_pdf() -> bytes:
    doc = fitz.open()
    doc.new_page(width=200, height=200)
    data = doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="secret")
    doc.close()
    return data


def _make_signature_png() -> bytes:
    img = Image.new("RGBA", (180, 60), (0, 0, 0, 0))
    for x in range(20, 160):
        y = 30 + (x % 9)
        img.putpixel((x, y), (15, 23, 42, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_preview_thumbnails_and_page():
    pdf = _make_multipage_pdf(["Page One", "Page Two", "Page Three"])
    res = client.post(
        "/api/pdf-preview/thumbnails",
        files={"file": ("multi.pdf", pdf, "application/pdf")},
        data={"start": "1", "limit": "2", "width": "180"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total_pages"] == 3
    assert len(body["items"]) == 2
    assert body["items"][0]["data_url"].startswith("data:image/jpeg;base64,")

    page_res = client.post(
        "/api/pdf-preview/page",
        files={"file": ("multi.pdf", pdf, "application/pdf")},
        data={"page": "2", "width": "600"},
    )
    assert page_res.status_code == 200
    assert page_res.json()["page"] == 2
    assert page_res.json()["data_url"].startswith("data:image/jpeg;base64,")

    enc_res = client.post(
        "/api/pdf-preview/thumbnails",
        files={"file": ("locked.pdf", _make_encrypted_pdf(), "application/pdf")},
    )
    assert enc_res.status_code == 400


def test_organize_pdf_reorder_rotate_and_delete():
    pdf = _make_multipage_pdf(["First", "Second", "Third"])
    plan = json.dumps([{"page": 3, "rotate": 90}, {"page": 1, "rotate": 0}])
    res = client.post(
        "/api/organize-security/organize",
        files={"file": ("multi.pdf", pdf, "application/pdf")},
        data={"plan": plan},
    )
    assert res.status_code == 200
    with fitz.open(stream=res.content, filetype="pdf") as out:
        assert len(out) == 2
        assert "Third" in out[0].get_text("text")
        assert out[0].rotation == 90
        assert "First" in out[1].get_text("text")
        assert out[1].rotation == 0


def test_sign_pdf_upload_and_data_url():
    pdf = _make_multipage_pdf(["Contract Page"])
    sig_png = _make_signature_png()

    res_upload = client.post(
        "/api/pdf-enhance/sign",
        files={
            "file": ("contract.pdf", pdf, "application/pdf"),
            "signature": ("sig.png", sig_png, "image/png"),
        },
        data={"page": "1", "x": "0.6", "y": "0.75", "width": "0.28"},
    )
    assert res_upload.status_code == 200
    with fitz.open(stream=res_upload.content, filetype="pdf") as out:
        assert len(out[0].get_images()) >= 1

    data_url = "data:image/png;base64," + base64.b64encode(sig_png).decode("ascii")
    res_drawn = client.post(
        "/api/pdf-enhance/sign",
        files={"file": ("contract.pdf", pdf, "application/pdf")},
        data={"signature_data_url": data_url, "page": "0", "x": "0.5", "y": "0.7", "width": "0.25"},
    )
    assert res_drawn.status_code == 200
    with fitz.open(stream=res_drawn.content, filetype="pdf") as out:
        assert len(out[0].get_images()) >= 1


def test_watermark_pdf_turkish_center_and_tile():
    pdf = _make_multipage_pdf(["Body text"])
    for pos in ("center", "tile", "top-right"):
        res = client.post(
            "/api/pdf-enhance/watermark",
            files={"file": ("doc.pdf", pdf, "application/pdf")},
            data={
                "text": "GİZLİ ğüşöçİĞÜŞÖÇ",
                "position": pos,
                "opacity": "0.25",
                "font_size": "32",
                "angle": "45",
                "color": "#dc2626",
                "pages": "all",
            },
        )
        assert res.status_code == 200
        with fitz.open(stream=res.content, filetype="pdf") as out:
            txt = out[0].get_text("text").replace("\xa0", " ")
            assert "ğüşöçİĞÜŞÖÇ" in txt


def test_page_numbers_pdf():
    pdf = _make_multipage_pdf(["One", "Two"])
    res = client.post(
        "/api/pdf-enhance/page-numbers",
        files={"file": ("doc.pdf", pdf, "application/pdf")},
        data={
            "position": "bottom-center",
            "format_template": "Sayfa {n} / {total}",
            "start_number": "1",
            "font_size": "10",
            "margin": "20",
            "color": "#334155",
            "pages": "all",
        },
    )
    assert res.status_code == 200
    with fitz.open(stream=res.content, filetype="pdf") as out:
        assert "Sayfa 1 / 2" in out[0].get_text("text").replace("\xa0", " ")
        assert "Sayfa 2 / 2" in out[1].get_text("text").replace("\xa0", " ")


def test_clean_metadata_and_inspect():
    xmp = (
        '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"/>'
        "</x:xmpmeta><?xpacket end=\"w\"?>"
    )
    pdf = _make_multipage_pdf(
        ["Confidential"],
        metadata={"title": "Gizli Rapor", "author": "Mehmet", "subject": "Test"},
        xml_meta=xmp,
    )
    insp = client.post(
        "/api/pdf-tools/inspect",
        files={"file": ("meta.pdf", pdf, "application/pdf")},
    )
    assert insp.status_code == 200
    insp_data = insp.json()
    assert insp_data["metadata"]["author"] == "Mehmet"
    assert insp_data["has_xmp"] is True

    cleaned = client.post(
        "/api/pdf-enhance/clean-metadata",
        files={"file": ("meta.pdf", pdf, "application/pdf")},
    )
    assert cleaned.status_code == 200
    assert int(cleaned.headers.get("X-Doxweld-Count", "0")) >= 3

    re_insp = client.post(
        "/api/pdf-tools/inspect",
        files={"file": ("clean.pdf", cleaned.content, "application/pdf")},
    )
    assert re_insp.status_code == 200
    re_data = re_insp.json()
    assert re_data["has_xmp"] is False
    assert "author" not in re_data["metadata"]


def test_desktop_launch_files_one_time_consume(tmp_path: Path):
    sample = tmp_path / "sagtik_test.pdf"
    sample.write_bytes(_make_multipage_pdf(["Launch Test"]))
    count = register_launch_files([sample])
    assert count == 1

    listed = client.get("/api/desktop/launch-files")
    assert listed.status_code == 200
    files = listed.json()["files"]
    assert len(files) == 1
    assert files[0]["name"] == "sagtik_test.pdf"
    token = files[0]["token"]

    empty = client.get("/api/desktop/launch-files")
    assert empty.json()["files"] == []

    fetched = client.get(f"/api/desktop/launch-file/{token}")
    assert fetched.status_code == 200
    assert fetched.content.startswith(b"%PDF-")

    replay = client.get(f"/api/desktop/launch-file/{token}")
    assert replay.status_code == 404
