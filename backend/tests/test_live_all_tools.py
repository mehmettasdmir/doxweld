import io
import zipfile
from pathlib import Path
import docx
import ezdxf
import numpy as np
import openpyxl
import pikepdf
import pymupdf as fitz
import pytest
from ebooklib import epub
from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
from backend.core.external_tools import find_ghostscript, find_libreoffice
from backend.main import app
from backend.services.office_to_pdf import convert_with_libreoffice

client = TestClient(app)

REAL_EPS = (
    b"%!PS-Adobe-3.0 EPSF-3.0\n"
    b"%%BoundingBox: 0 0 200 120\n"
    b"newpath\n"
    b"20 20 moveto 180 20 lineto 180 100 lineto 20 100 lineto closepath\n"
    b"0.2 0.4 0.8 setrgbcolor fill\n"
    b"showpage\n"
)


def _make_docx_bytes(tmp_path: Path) -> bytes:
    path = tmp_path / "sample.docx"
    d = docx.Document()
    d.add_heading("Doxweld Canli Test", level=1)
    d.add_paragraph("Merhaba Istanbul ğüşöçİĞÜŞÖÇ")
    d.save(str(path))
    return path.read_bytes()


def _make_xlsx_bytes(tmp_path: Path) -> bytes:
    path = tmp_path / "sample.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rapor"
    ws.append(["Urun", "Adet", "Fiyat"])
    ws.append(["Kalem", 10, 250])
    wb.save(str(path))
    return path.read_bytes()


def _make_pptx_bytes(tmp_path: Path) -> bytes:
    path = tmp_path / "sample.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Doxweld Sunum"
    slide.placeholders[1].text = "Canli test icerigi"
    prs.save(str(path))
    return path.read_bytes()


def _make_dxf_bytes(tmp_path: Path) -> bytes:
    path = tmp_path / "plan.dxf"
    d = ezdxf.new("R2010")
    msp = d.modelspace()
    msp.add_line((0, 0), (120, 0))
    msp.add_circle((60, 40), radius=20)
    msp.add_text("İstanbul Şantiye Planı", dxfattribs={"height": 6, "insert": (10, 10)})
    d.saveas(str(path))
    return path.read_bytes()


def _make_epub_bytes(tmp_path: Path) -> bytes:
    path = tmp_path / "book.epub"
    book = epub.EpubBook()
    book.set_identifier("doxweld-live")
    book.set_title("Test")
    book.set_language("tr")
    chap = epub.EpubHtml(title="Bolum", file_name="c1.xhtml", lang="tr")
    chap.content = "<html><body><h1>Bölüm 1</h1><p>Türkçe test: ğüşöçİĞÜŞÖÇ</p></body></html>"
    book.add_item(chap)
    book.toc = (chap,)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav", chap]
    epub.write_epub(str(path), book)
    return path.read_bytes()


def _make_dicom_bytes(tmp_path: Path) -> bytes:
    path = tmp_path / "scan.dcm"
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
    ds.PatientName = "Istanbul^Test"
    ds.PatientID = "100"
    ds.Modality = "CT"
    ds.StudyDate = "20261228"
    ds.SeriesDescription = "Aciklama"
    ds.Rows = 64
    ds.Columns = 64
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.PixelData = np.linspace(0, 255, 64 * 64, dtype=np.uint8).reshape((64, 64)).tobytes()
    ds.save_as(str(path), enforce_file_format=True)
    return path.read_bytes()


def _make_image_bytes(fmt: str, size=(400, 300), color=(60, 120, 200)) -> bytes:
    img = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _make_rich_pdf(pages: int = 2) -> bytes:
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page(width=450, height=450)
        page.insert_text((40, 60), f"Heading Page {i + 1}", fontsize=14)
        page.insert_text((40, 95), "ColA    ColB    ColC", fontsize=10)
        page.insert_text((40, 115), "100     200     300", fontsize=10)
        arr = np.random.default_rng(i).integers(0, 255, (300, 300, 3), dtype=np.uint8)
        img = Image.fromarray(arr)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        page.insert_image(fitz.Rect(40, 140, 340, 440), stream=buf.getvalue())
    data = doc.tobytes()
    doc.close()
    return data


@pytest.mark.skipif(not find_libreoffice(), reason="LibreOffice not installed")
def test_live_office_conversions(tmp_path: Path):
    res_word = client.post(
        "/api/office-to-pdf/word",
        files={"file": ("sample.docx", _make_docx_bytes(tmp_path), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert res_word.status_code == 200
    with fitz.open(stream=res_word.content, filetype="pdf") as d:
        assert "Merhaba" in d[0].get_text()

    res_excel = client.post(
        "/api/office-to-pdf/excel",
        files={"file": ("sample.xlsx", _make_xlsx_bytes(tmp_path), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert res_excel.status_code == 200
    with fitz.open(stream=res_excel.content, filetype="pdf") as d:
        assert "Kalem" in d[0].get_text()

    res_ppt = client.post(
        "/api/office-to-pdf/powerpoint",
        files={"file": ("sample.pptx", _make_pptx_bytes(tmp_path), "application/vnd.openxmlformats-officedocument.presentationml.presentation")},
    )
    assert res_ppt.status_code == 200
    with fitz.open(stream=res_ppt.content, filetype="pdf") as d:
        assert len(d) >= 1

    odt_out = tmp_path / "odt_src"
    odt_out.mkdir()
    docx_file = tmp_path / "sample.docx"
    import subprocess
    from backend.core.external_tools import SUBPROCESS_FLAGS, resolve_console_binary
    lo_bin = resolve_console_binary(find_libreoffice())
    profile_uri = (odt_out / "lo_p").resolve().as_uri()
    (odt_out / "lo_p").mkdir()
    subprocess.run(
        [lo_bin, "--headless", "--nologo", f"-env:UserInstallation={profile_uri}", "--convert-to", "odt", "--outdir", str(odt_out), str(docx_file)],
        check=True,
        capture_output=True,
        creationflags=SUBPROCESS_FLAGS,
    )
    odt_file = odt_out / "sample.odt"
    assert odt_file.is_file()
    res_odt = client.post(
        "/api/office-to-pdf/openoffice",
        files={"file": ("sample.odt", odt_file.read_bytes(), "application/vnd.oasis.opendocument.text")},
    )
    assert res_odt.status_code == 200
    with fitz.open(stream=res_odt.content, filetype="pdf") as d:
        assert len(d) >= 1


def test_live_other_to_pdf_turkish_and_eps(tmp_path: Path):
    res_html = client.post(
        "/api/other-to-pdf/html",
        data={"html_content": "<h1>İstanbul Raporu</h1><p>Türkçe: ğüşöçİĞÜŞÖÇ</p>"},
    )
    assert res_html.status_code == 200
    with fitz.open(stream=res_html.content, filetype="pdf") as d:
        text = d[0].get_text()
        assert "İstanbul" in text
        assert "ğüşöç" in text

    res_img = client.post(
        "/api/other-to-pdf/image",
        files=[
            ("files", ("a.png", _make_image_bytes("PNG"), "image/png")),
            ("files", ("b.jpg", _make_image_bytes("JPEG"), "image/jpeg")),
        ],
        data={"page_size": "a4"},
    )
    assert res_img.status_code == 200
    with fitz.open(stream=res_img.content, filetype="pdf") as d:
        assert len(d) == 2

    res_dxf = client.post(
        "/api/other-to-pdf/autocad",
        files={"file": ("plan.dxf", _make_dxf_bytes(tmp_path), "application/dxf")},
    )
    assert res_dxf.status_code == 200
    with fitz.open(stream=res_dxf.content, filetype="pdf") as d:
        assert "İstanbul" in d[0].get_text()

    res_epub = client.post(
        "/api/other-to-pdf/ebook",
        files={"file": ("book.epub", _make_epub_bytes(tmp_path), "application/epub+zip")},
    )
    assert res_epub.status_code == 200
    with fitz.open(stream=res_epub.content, filetype="pdf") as d:
        full_text = "\n".join(page.get_text() for page in d)
        assert "ğüşöç" in full_text

    res_dcm = client.post(
        "/api/other-to-pdf/dicom",
        files={"file": ("scan.dcm", _make_dicom_bytes(tmp_path), "application/dicom")},
    )
    assert res_dcm.status_code == 200
    with fitz.open(stream=res_dcm.content, filetype="pdf") as d:
        assert "Açıklama" in d[0].get_text()

    if find_ghostscript():
        res_eps = client.post(
            "/api/other-to-pdf/eps",
            files={"file": ("vector.eps", REAL_EPS, "application/postscript")},
        )
        assert res_eps.status_code == 200
        with fitz.open(stream=res_eps.content, filetype="pdf") as d:
            assert len(d) == 1


@pytest.mark.skipif(not find_ghostscript(), reason="Ghostscript not installed")
def test_live_ghostscript_pdfa_and_print_ready():
    src = _make_rich_pdf(pages=1)
    for conf in ("1b", "2b", "3b"):
        res = client.post(
            "/api/pdf-to-other/pdfa",
            files={"file": ("doc.pdf", src, "application/pdf")},
            data={"conformance": conf},
        )
        assert res.status_code == 200
        assert "x-doxweld-notice" not in {k.lower() for k in res.headers}
        with pikepdf.open(io.BytesIO(res.content)) as pdf:
            assert "/OutputIntents" in pdf.Root

    for cs in ("rgb", "cmyk", "gray"):
        res_pr = client.post(
            "/api/pdf-tools/print-ready",
            files={"file": ("doc.pdf", src, "application/pdf")},
            data={"dpi": "150", "color_space": cs},
        )
        assert res_pr.status_code == 200
        assert "x-doxweld-notice" not in {k.lower() for k in res_pr.headers}


def test_live_pdf_to_other_and_compress_and_inspect():
    src = _make_rich_pdf(pages=2)
    single = _make_rich_pdf(pages=1)

    res_inspect = client.post(
        "/api/pdf-tools/inspect",
        files={"file": ("rich.pdf", src, "application/pdf")},
    )
    assert res_inspect.status_code == 200
    info = res_inspect.json()
    assert info["pages"] == 2
    assert info["encrypted"] is False

    res_word = client.post("/api/pdf-to-other/word", files={"file": ("rich.pdf", single, "application/pdf")})
    assert res_word.status_code == 200
    wd = docx.Document(io.BytesIO(res_word.content))
    assert any("Heading Page 1" in p.text for p in wd.paragraphs)

    res_excel = client.post("/api/pdf-to-other/excel", files={"file": ("rich.pdf", single, "application/pdf")})
    assert res_excel.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res_excel.content))
    assert wb.sheetnames

    res_ppt = client.post("/api/pdf-to-other/powerpoint", files={"file": ("rich.pdf", src, "application/pdf")})
    assert res_ppt.status_code == 200
    prs = Presentation(io.BytesIO(res_ppt.content))
    assert len(prs.slides) == 2

    res_jpg = client.post("/api/pdf-to-other/jpg", files={"file": ("rich.pdf", single, "application/pdf")})
    assert res_jpg.status_code == 200
    with Image.open(io.BytesIO(res_jpg.content)) as im:
        assert im.format == "JPEG"

    res_png_zip = client.post("/api/pdf-to-other/png", files={"file": ("rich.pdf", src, "application/pdf")})
    assert res_png_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res_png_zip.content)) as zf:
        assert len(zf.namelist()) == 2

    res_ext = client.post("/api/pdf-to-other/extract-images", files={"file": ("rich.pdf", src, "application/pdf")})
    assert res_ext.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res_ext.content)) as zf:
        assert len(zf.namelist()) >= 1

    res_low = client.post(
        "/api/pdf-tools/compress",
        files={"file": ("rich.pdf", src, "application/pdf")},
        data={"level": "low"},
    )
    assert res_low.status_code == 200
    assert len(res_low.content) < len(src)
