import io
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch
import ezdxf
import pymupdf as fitz
import numpy as np
import pydicom
from ebooklib import epub
from fastapi.testclient import TestClient
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
from backend.main import app

client = TestClient(app)


def _make_sample_pdf(include_image: bool = False, pages: int = 1) -> bytes:
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page(width=400, height=400)
        page.insert_text((40, 60), f"Sample Heading Page {i + 1}", fontsize=14)
        page.insert_text((40, 100), "Col1    Col2    Col3", fontsize=10)
        page.insert_text((40, 120), "Val1    Val2    Val3", fontsize=10)
        if include_image:
            img = Image.new("RGB", (120, 120), color=(40, 140, 220))
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            page.insert_image(fitz.Rect(40, 160, 160, 280), stream=buf.getvalue())
    data = doc.tobytes()
    doc.close()
    return data


def _make_image_bytes(fmt: str = "PNG", color=(100, 180, 240)) -> bytes:
    img = Image.new("RGB", (200, 150), color=color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _make_dxf_bytes(tmp_path: Path) -> bytes:
    dxf_path = tmp_path / "sample.dxf"
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_line((0, 0), (100, 0))
    msp.add_line((100, 0), (100, 60))
    msp.add_circle((50, 30), radius=15)
    msp.add_text("Plan A", dxfattribs={"height": 5, "insert": (10, 10)})
    doc.saveas(str(dxf_path))
    return dxf_path.read_bytes()


def _make_epub_bytes(tmp_path: Path) -> bytes:
    epub_path = tmp_path / "sample.epub"
    book = epub.EpubBook()
    book.set_identifier("doxweld-test")
    book.set_title("Test Kitap")
    book.set_language("tr")
    chapter = epub.EpubHtml(title="Bolum 1", file_name="chap_01.xhtml", lang="tr")
    chapter.content = "<html><body><h1>Bolum 1</h1><p>Merhaba Doxweld test kitabi.</p></body></html>"
    book.add_item(chapter)
    book.toc = (chapter,)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav", chapter]
    epub.write_epub(str(epub_path), book)
    return epub_path.read_bytes()


def _make_dicom_bytes(tmp_path: Path) -> bytes:
    dcm_path = tmp_path / "sample.dcm"
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds = FileDataset(str(dcm_path), {}, file_meta=meta, preamble=b"\0" * 128)
    ds.PatientName = "Test^Patient"
    ds.PatientID = "12345"
    ds.Modality = "CT"
    ds.StudyDate = "20261227"
    ds.SeriesDescription = "Test Scan"
    ds.Rows = 64
    ds.Columns = 64
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    arr = np.linspace(0, 255, 64 * 64, dtype=np.uint8).reshape((64, 64))
    ds.PixelData = arr.tobytes()
    ds.save_as(str(dcm_path), enforce_file_format=True)
    return dcm_path.read_bytes()


def _pdf_page_count(data: bytes) -> int:
    with fitz.open(stream=data, filetype="pdf") as doc:
        return len(doc)


def test_html_to_pdf():
    res = client.post(
        "/api/other-to-pdf/html",
        data={"html_content": "<h1>Doxweld</h1><p>HTML test icerigi.</p>"},
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) >= 1


def test_images_to_pdf():
    res = client.post(
        "/api/other-to-pdf/image",
        files=[
            ("files", ("a.png", _make_image_bytes("PNG"), "image/png")),
            ("files", ("b.jpg", _make_image_bytes("JPEG"), "image/jpeg")),
        ],
        data={"page_size": "a4"},
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) == 2


def test_autocad_dxf_and_dwg_missing(tmp_path: Path):
    dxf_bytes = _make_dxf_bytes(tmp_path)
    res_dxf = client.post(
        "/api/other-to-pdf/autocad",
        files={"file": ("drawing.dxf", dxf_bytes, "application/dxf")},
    )
    assert res_dxf.status_code == 200
    assert _pdf_page_count(res_dxf.content) == 1

    with patch("backend.services.office_to_pdf.find_libreoffice", return_value=None):
        res_dwg = client.post(
            "/api/other-to-pdf/autocad",
            files={"file": ("drawing.dwg", b"dwg-dummy", "application/octet-stream")},
        )
    assert res_dwg.status_code == 503


def test_ebook_to_pdf(tmp_path: Path):
    epub_bytes = _make_epub_bytes(tmp_path)
    res = client.post(
        "/api/other-to-pdf/ebook",
        files={"file": ("book.epub", epub_bytes, "application/epub+zip")},
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) >= 1


def test_dicom_to_pdf(tmp_path: Path):
    dcm_bytes = _make_dicom_bytes(tmp_path)
    res = client.post(
        "/api/other-to-pdf/dicom",
        files={"file": ("scan.dcm", dcm_bytes, "application/dicom")},
    )
    assert res.status_code == 200
    assert _pdf_page_count(res.content) == 1


def test_eps_to_pdf_missing_and_mocked():
    with patch("backend.services.other_to_pdf.find_ghostscript", return_value=None):
        res_missing = client.post(
            "/api/other-to-pdf/eps",
            files={"file": ("art.eps", b"%!PS-Adobe-3.0 EPSF-3.0", "application/postscript")},
        )
    assert res_missing.status_code == 503

    sample_pdf = _make_sample_pdf()

    def fake_run(cmd, **kwargs):
        for arg in cmd:
            if arg.startswith("-sOutputFile="):
                Path(arg.split("=", 1)[1]).write_bytes(sample_pdf)
        return MagicMock(returncode=0, stdout="", stderr="")

    with (
        patch("backend.services.other_to_pdf.find_ghostscript", return_value="gs"),
        patch("backend.services.other_to_pdf.subprocess.run", side_effect=fake_run),
    ):
        res_ok = client.post(
            "/api/other-to-pdf/eps",
            files={"file": ("art.eps", b"%!PS-Adobe-3.0 EPSF-3.0", "application/postscript")},
        )
    assert res_ok.status_code == 200
    assert _pdf_page_count(res_ok.content) == 1


def test_pdf_to_word():
    src = _make_sample_pdf(include_image=True)
    res = client.post(
        "/api/pdf-to-other/word",
        files={"file": ("doc.pdf", src, "application/pdf")},
    )
    assert res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
        assert "word/document.xml" in zf.namelist()


def test_pdf_to_excel():
    src = _make_sample_pdf()
    res = client.post(
        "/api/pdf-to-other/excel",
        files={"file": ("table.pdf", src, "application/pdf")},
    )
    assert res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
        assert "xl/workbook.xml" in zf.namelist()


def test_pdf_to_powerpoint():
    src = _make_sample_pdf(pages=2)
    res = client.post(
        "/api/pdf-to-other/powerpoint",
        files={"file": ("slides.pdf", src, "application/pdf")},
        data={"dpi": "100"},
    )
    assert res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
        assert "ppt/presentation.xml" in zf.namelist()


def test_pdf_to_jpg_and_png():
    single = _make_sample_pdf(pages=1)
    multi = _make_sample_pdf(pages=2)

    res_jpg = client.post(
        "/api/pdf-to-other/jpg",
        files={"file": ("one.pdf", single, "application/pdf")},
    )
    assert res_jpg.status_code == 200
    assert res_jpg.headers["content-type"].startswith("image/jpeg")

    res_png_zip = client.post(
        "/api/pdf-to-other/png",
        files={"file": ("two.pdf", multi, "application/pdf")},
    )
    assert res_png_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res_png_zip.content)) as zf:
        assert len(zf.namelist()) == 2


def test_extract_pdf_images():
    src = _make_sample_pdf(include_image=True)
    res = client.post(
        "/api/pdf-to-other/extract-images",
        files={"file": ("img.pdf", src, "application/pdf")},
    )
    assert res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
        assert len(zf.namelist()) == 1


def test_pdf_to_pdfa_fallback_and_mocked():
    src = _make_sample_pdf()
    with patch("backend.services.pdf_to_other.find_ghostscript", return_value=None):
        res_fb = client.post(
            "/api/pdf-to-other/pdfa",
            files={"file": ("doc.pdf", src, "application/pdf")},
            data={"conformance": "2b"},
        )
    assert res_fb.status_code == 200
    assert _pdf_page_count(res_fb.content) == 1
    assert "x-doxweld-notice" in {k.lower() for k in res_fb.headers}

    def fake_gs(cmd, **kwargs):
        for arg in cmd:
            if arg.startswith("-sOutputFile="):
                Path(arg.split("=", 1)[1]).write_bytes(src)
        return MagicMock(returncode=0, stdout="", stderr="")

    with (
        patch("backend.services.pdf_to_other.find_ghostscript", return_value="gs"),
        patch("backend.services.pdf_to_other.subprocess.run", side_effect=fake_gs),
    ):
        res_gs = client.post(
            "/api/pdf-to-other/pdfa",
            files={"file": ("doc.pdf", src, "application/pdf")},
            data={"conformance": "3b"},
        )
    assert res_gs.status_code == 200
    assert _pdf_page_count(res_gs.content) == 1
