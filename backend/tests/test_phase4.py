import io
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
import pymupdf as fitz
import pytest
from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches as DocxInches, Pt as DocxPt, RGBColor
from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor as PptxRGBColor
from pptx.util import Inches as PptxInches, Pt as PptxPt
from backend.main import app

client = TestClient(app)

TURKISH_SAMPLE = "Türkçe Test: ğüşöçİĞÜŞÖÇ"


def _sample_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=300, height=300)
    page.insert_text((40, 80), "Office test PDF", fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


def _sample_png() -> bytes:
    img = Image.new("RGB", (100, 80), color=(90, 140, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        return "\n".join(page.get_text("text") for page in doc).replace("\xa0", " ")


def _sample_docx() -> bytes:
    doc = DocxDocument()
    doc.add_heading(TURKISH_SAMPLE, level=1)
    doc.add_paragraph("İkinci paragraf içeriği")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Başlık"
    table.cell(0, 1).text = "Değer"
    table.cell(1, 0).text = "Kalem"
    table.cell(1, 1).text = "42"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _sample_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rapor"
    ws.append(["Ürün", "Adet"])
    ws.append([TURKISH_SAMPLE, 15])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def _sample_pptx() -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = TURKISH_SAMPLE
    slide.placeholders[1].text = "Sunum madde içeriği"
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def _sample_odf(kind: str) -> bytes:
    if kind == "odt":
        body = (
            "<office:text>"
            f"<text:h text:outline-level='1'>{TURKISH_SAMPLE}</text:h>"
            "<text:p>ODT paragraf metni</text:p>"
            "</office:text>"
        )
    elif kind == "ods":
        body = (
            "<office:spreadsheet>"
            "<table:table table:name='Sayfa1'>"
            "<table:table-row>"
            "<table:table-cell><text:p>Alan</text:p></table:table-cell>"
            f"<table:table-cell><text:p>{TURKISH_SAMPLE}</text:p></table:table-cell>"
            "</table:table-row>"
            "</table:table>"
            "</office:spreadsheet>"
        )
    else:
        body = (
            "<office:presentation>"
            "<draw:page draw:name='Slayt1'>"
            f"<draw:frame><draw:text-box><text:p>{TURKISH_SAMPLE}</text:p></draw:text-box></draw:frame>"
            "</draw:page>"
            "</office:presentation>"
        )
    content_xml = (
        "<?xml version='1.0' encoding='UTF-8'?>"
        "<office:document-content "
        "xmlns:office='urn:oasis:names:tc:opendocument:xmlns:office:1.0' "
        "xmlns:text='urn:oasis:names:tc:opendocument:xmlns:text:1.0' "
        "xmlns:table='urn:oasis:names:tc:opendocument:xmlns:table:1.0' "
        "xmlns:draw='urn:oasis:names:tc:opendocument:xmlns:drawing:1.0'>"
        f"<office:body>{body}</office:body>"
        "</office:document-content>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("content.xml", content_xml.encode("utf-8"))
    return buf.getvalue()


OFFICE_CASES = [
    ("word", "sample.docx"),
    ("excel", "sheet.xlsx"),
    ("powerpoint", "deck.pptx"),
    ("openoffice", "doc.odt"),
    ("publisher", "flyer.pub"),
    ("iwork", "note.pages"),
]

BINARY_ONLY_CASES = [
    ("publisher", "flyer.pub"),
    ("iwork", "note.pages"),
    ("word", "legacy.doc"),
    ("excel", "legacy.xls"),
    ("powerpoint", "legacy.ppt"),
]


@pytest.mark.parametrize("endpoint,filename", BINARY_ONLY_CASES)
def test_office_to_pdf_missing_libreoffice_binary_only(endpoint: str, filename: str):
    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value=None),
        patch("backend.services.ms_office_com.can_use_ms_office", return_value=False),
    ):
        res = client.post(
            f"/api/office-to-pdf/{endpoint}",
            files={"file": (filename, b"dummy", "application/octet-stream")},
        )
    assert res.status_code == 503
    assert "LibreOffice" in res.json()["detail"]


@pytest.mark.parametrize("endpoint,filename", OFFICE_CASES)
def test_office_to_pdf_mocked_libreoffice(endpoint: str, filename: str):
    pdf_bytes = _sample_pdf()

    def fake_run(cmd, **kwargs):
        outdir = Path(cmd[cmd.index("--outdir") + 1])
        input_stem = Path(cmd[-1]).stem
        (outdir / f"{input_stem}.pdf").write_bytes(pdf_bytes)
        return MagicMock(returncode=0, stdout="", stderr="")

    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value="soffice"),
        patch("backend.services.office_to_pdf.subprocess.run", side_effect=fake_run),
    ):
        res = client.post(
            f"/api/office-to-pdf/{endpoint}",
            files={"file": (filename, b"dummy", "application/octet-stream")},
        )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/pdf")
    assert "x-doxweld-notice" not in {k.lower() for k in res.headers}


def test_office_to_pdf_python_fallback_all_modern_formats():
    cases = [
        ("/api/office-to-pdf/word", "sample.docx", _sample_docx()),
        ("/api/office-to-pdf/word", "note.txt", TURKISH_SAMPLE.encode("utf-8")),
        (
            "/api/office-to-pdf/word",
            "note.rtf",
            r"{\rtf1\ansi\deff0 {\fonttbl {\f0 Arial;}} \f0 Turkce RTF test \par Ikinci satir}".encode("utf-8"),
        ),
        ("/api/office-to-pdf/excel", "sheet.xlsx", _sample_xlsx()),
        ("/api/office-to-pdf/excel", "data.csv", f"Ad;Not\n{TURKISH_SAMPLE};99".encode("utf-8")),
        ("/api/office-to-pdf/powerpoint", "deck.pptx", _sample_pptx()),
        ("/api/office-to-pdf/openoffice", "doc.odt", _sample_odf("odt")),
        ("/api/office-to-pdf/openoffice", "calc.ods", _sample_odf("ods")),
        ("/api/office-to-pdf/openoffice", "slide.odp", _sample_odf("odp")),
    ]

    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value=None),
        patch("backend.services.ms_office_com.can_use_ms_office", return_value=False),
    ):
        for endpoint, filename, content in cases:
            res = client.post(
                endpoint,
                files={"file": (filename, content, "application/octet-stream")},
            )
            assert res.status_code == 200, f"{filename} failed: {res.text}"
            assert res.headers["content-type"].startswith("application/pdf")
            assert "x-doxweld-notice" in {k.lower() for k in res.headers}
            text = _extract_pdf_text(res.content)
            assert len(text.strip()) > 5, f"{filename} produced empty PDF text"
            if filename.endswith(".rtf"):
                assert "Turkce RTF test" in text
            else:
                assert "ğüşöçİĞÜŞÖÇ" in text, f"{filename} missing Turkish chars in: {text}"

        general_res = client.post(
            "/api/pdf-tools/convert",
            files={"file": ("gen.docx", _sample_docx(), "application/octet-stream")},
            data={"target_format": "pdf"},
        )
        assert general_res.status_code == 200
        assert "x-doxweld-notice" in {k.lower() for k in general_res.headers}


def test_office_to_pdf_mocked_ms_office_com():
    pdf_bytes = _sample_pdf()

    def fake_com(input_path: Path, output_path: Path) -> Path:
        output_path.write_bytes(pdf_bytes)
        return output_path

    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value=None),
        patch("backend.services.ms_office_com.can_use_ms_office", return_value=True),
        patch("backend.services.ms_office_com.convert_with_ms_office", side_effect=fake_com),
    ):
        res = client.post(
            "/api/office-to-pdf/word",
            files={"file": ("legacy.doc", b"dummy", "application/octet-stream")},
        )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/pdf")
    assert "x-doxweld-notice" not in {k.lower() for k in res.headers}


def test_office_to_pdf_corrupt_docx_fallback_400():
    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value=None),
        patch("backend.services.ms_office_com.can_use_ms_office", return_value=False),
    ):
        res = client.post(
            "/api/office-to-pdf/word",
            files={"file": ("bad.docx", b"not-a-valid-docx", "application/octet-stream")},
        )
    assert res.status_code == 400


def test_office_invalid_extension():
    res = client.post(
        "/api/office-to-pdf/word",
        files={"file": ("wrong.xyz", b"dummy", "application/octet-stream")},
    )
    assert res.status_code == 400


def test_general_converter_matrix():
    png_res = client.post(
        "/api/pdf-tools/convert",
        files={"file": ("pic.png", _sample_png(), "image/png")},
        data={"target_format": "pdf"},
    )
    assert png_res.status_code == 200
    assert png_res.headers["content-type"].startswith("application/pdf")

    html_res = client.post(
        "/api/pdf-tools/convert",
        files={"file": ("page.html", b"<h1>Hi</h1>", "text/html")},
        data={"target_format": "pdf"},
    )
    assert html_res.status_code == 200

    pdf_bytes = _sample_pdf()
    docx_res = client.post(
        "/api/pdf-tools/convert",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"target_format": "docx"},
    )
    assert docx_res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(docx_res.content)) as zf:
        assert "word/document.xml" in zf.namelist()

    img_res = client.post(
        "/api/pdf-tools/convert",
        files={"file": ("doc.pdf", pdf_bytes, "application/pdf")},
        data={"target_format": "png"},
    )
    assert img_res.status_code == 200
    assert img_res.headers["content-type"].startswith("image/png")

    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value=None),
        patch("backend.services.ms_office_com.can_use_ms_office", return_value=False),
    ):
        lo_missing = client.post(
            "/api/pdf-tools/convert",
            files={"file": ("doc.pub", b"dummy", "application/octet-stream")},
            data={"target_format": "pdf"},
        )
    assert lo_missing.status_code == 503

    def fake_run(cmd, **kwargs):
        outdir = Path(cmd[cmd.index("--outdir") + 1])
        input_stem = Path(cmd[-1]).stem
        (outdir / f"{input_stem}.pdf").write_bytes(pdf_bytes)
        return MagicMock(returncode=0, stdout="", stderr="")

    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value="soffice"),
        patch("backend.services.office_to_pdf.subprocess.run", side_effect=fake_run),
    ):
        lo_ok = client.post(
            "/api/pdf-tools/convert",
            files={"file": ("doc.docx", b"dummy", "application/octet-stream")},
            data={"target_format": "pdf"},
        )
    assert lo_ok.status_code == 200


def _sample_rich_docx() -> bytes:
    doc = DocxDocument()
    title = doc.add_heading(TURKISH_SAMPLE, level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph()
    run = p.add_run("Renkli kalın metin")
    run.bold = True
    run.font.color.rgb = RGBColor(0xDC, 0x26, 0x26)
    run.font.size = DocxPt(13)
    img_run = doc.add_paragraph().add_run()
    img_run.add_picture(io.BytesIO(_sample_png()), width=DocxInches(1.2))
    doc.add_paragraph("Madde bir ğüşöç", style="List Bullet")
    doc.add_paragraph("Madde iki İĞÜŞÖÇ", style="List Bullet")
    tbl = doc.add_table(rows=2, cols=2)
    hdr = tbl.cell(0, 0)
    hdr.text = "Başlık A"
    hdr._tc.get_or_add_tcPr().append(parse_xml(f"<w:shd {nsdecls('w')} w:fill='DBEAFE'/>"))
    tbl.cell(0, 1).text = "Başlık B"
    tbl.cell(1, 0).text = "Hücre 1"
    tbl.cell(1, 1).text = "Hücre 2"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _sample_rich_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Özet"
    ws.merge_cells("A1:B1")
    ws["A1"] = TURKISH_SAMPLE
    ws["A1"].fill = PatternFill(fill_type="solid", fgColor="1D4ED8")
    ws["A1"].font = Font(color="FFFFFF", bold=True)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["A2"] = "Kalem"
    ws["B2"] = "Tutar"
    ws["A3"] = "Yazılım Lisansı"
    ws["B3"] = 1250.5
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 16
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def _sample_rich_pptx() -> bytes:
    prs = Presentation()
    prs.slide_width = PptxInches(13.333)
    prs.slide_height = PptxInches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    tb = slide.shapes.add_textbox(PptxInches(0.6), PptxInches(0.4), PptxInches(6.5), PptxInches(1.2))
    p = tb.text_frame.paragraphs[0]
    run = p.add_run()
    run.text = TURKISH_SAMPLE
    run.font.bold = True
    run.font.size = PptxPt(24)
    run.font.color.rgb = PptxRGBColor(0x0F, 0x17, 0x2A)
    slide.shapes.add_picture(io.BytesIO(_sample_png()), PptxInches(7.5), PptxInches(0.6), width=PptxInches(3.2))
    table_shape = slide.shapes.add_table(2, 2, PptxInches(0.6), PptxInches(2.4), PptxInches(6.0), PptxInches(1.5))
    table_shape.table.cell(0, 0).text = "Alan"
    table_shape.table.cell(0, 1).text = "Sonuç"
    table_shape.table.cell(1, 0).text = "Durum"
    table_shape.table.cell(1, 1).text = "Başarılı"
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_rich_office_python_fallback_docx_xlsx_pptx():
    with (
        patch("backend.services.office_to_pdf.find_libreoffice", return_value=None),
        patch("backend.services.ms_office_com.can_use_ms_office", return_value=False),
    ):
        docx_res = client.post(
            "/api/office-to-pdf/word",
            files={"file": ("rich.docx", _sample_rich_docx(), "application/octet-stream")},
        )
        assert docx_res.status_code == 200
        with fitz.open(stream=docx_res.content, filetype="pdf") as doc:
            assert len(doc) >= 1
            assert len(doc[0].get_images()) >= 1
            txt = doc[0].get_text("text").replace("\xa0", " ")
            assert "ğüşöçİĞÜŞÖÇ" in txt
            assert "Madde bir" in txt

        xlsx_res = client.post(
            "/api/office-to-pdf/excel",
            files={"file": ("rich.xlsx", _sample_rich_xlsx(), "application/octet-stream")},
        )
        assert xlsx_res.status_code == 200
        with fitz.open(stream=xlsx_res.content, filetype="pdf") as doc:
            assert len(doc) >= 1
            txt = doc[0].get_text("text").replace("\xa0", " ")
            assert "ğüşöçİĞÜŞÖÇ" in txt
            assert "1250.5" in txt

        pptx_res = client.post(
            "/api/office-to-pdf/powerpoint",
            files={"file": ("rich.pptx", _sample_rich_pptx(), "application/octet-stream")},
        )
        assert pptx_res.status_code == 200
        with fitz.open(stream=pptx_res.content, filetype="pdf") as doc:
            assert len(doc) == 1
            rect = doc[0].rect
            assert rect.width > rect.height
            assert abs((rect.width / rect.height) - (16.0 / 9.0)) < 0.05
            assert len(doc[0].get_images()) >= 1
            txt = doc[0].get_text("text").replace("\xa0", " ")
            assert "ğüşöçİĞÜŞÖÇ" in txt
            assert "Başarılı" in txt
