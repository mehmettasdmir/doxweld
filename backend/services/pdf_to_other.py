import io
import re
import subprocess
from pathlib import Path
import pikepdf
import pymupdf as fitz
from PIL import Image
from backend.core.external_tools import SUBPROCESS_FLAGS, find_ghostscript
from backend.core.file_utils import (
    MAX_PDF_PROCESS_PAGES,
    MAX_PIXMAP_PIXELS,
    ensure_not_encrypted,
    strip_xml_control_chars,
    zip_files,
)

CATEGORY = "pdf_to_other"


def _pdf_to_word_fallback(input_path: Path, output_path: Path) -> Path:
    from docx import Document as WordDocument
    from docx.shared import Inches

    word_doc = WordDocument()
    with fitz.open(input_path) as pdf_doc:
        ensure_not_encrypted(pdf_doc, "PDF'den Word'e")
        for page_index, page in enumerate(pdf_doc):
            if page_index > 0:
                word_doc.add_page_break()
            blocks = page.get_text("blocks")
            blocks.sort(key=lambda b: (round(b[1], 1), round(b[0], 1)))
            for block in blocks:
                if block[6] == 0:
                    text = strip_xml_control_chars(str(block[4])).strip()
                    if text:
                        word_doc.add_paragraph(text)
            for image_info in page.get_images(full=True):
                try:
                    extracted = pdf_doc.extract_image(image_info[0])
                    raw = extracted.get("image")
                    if raw:
                        word_doc.add_picture(io.BytesIO(raw), width=Inches(4.5))
                except Exception:
                    continue
    word_doc.save(str(output_path))
    return output_path


def pdf_to_word(input_path: Path, output_path: Path) -> tuple[Path, str | None]:
    try:
        from pdf2docx import Converter
    except ImportError:
        Converter = None
    if Converter is not None:
        with fitz.open(input_path) as check_doc:
            ensure_not_encrypted(check_doc, "PDF'den Word'e")
        converter = Converter(str(input_path))
        try:
            converter.convert(str(output_path))
        finally:
            converter.close()
        if output_path.exists() and output_path.stat().st_size > 0:
            return output_path, None
    _pdf_to_word_fallback(input_path, output_path)
    return output_path, "Metin ve görsel tabanlı PyMuPDF + python-docx dönüştürme motoru kullanıldı."


def pdf_to_excel(input_path: Path, output_path: Path) -> Path:
    import openpyxl
    import pdfplumber

    workbook = openpyxl.Workbook()
    default_sheet = workbook.active
    sheet_created = False

    with fitz.open(input_path) as check_doc:
        ensure_not_encrypted(check_doc, "PDF'den Excel'e")

    with pdfplumber.open(str(input_path)) as pdf:
        for page_index, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables() or []
            if tables:
                for table_index, table in enumerate(tables, start=1):
                    title = f"Sayfa{page_index}_T{table_index}"[:31]
                    sheet = workbook.create_sheet(title=title)
                    sheet_created = True
                    for row in table:
                        sheet.append(
                            [
                                strip_xml_control_chars(cell).strip()
                                if isinstance(cell, str)
                                else (cell if cell is not None else "")
                                for cell in row
                            ]
                        )
            else:
                text = strip_xml_control_chars(page.extract_text() or "")
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                if lines:
                    title = f"Sayfa{page_index}"[:31]
                    sheet = workbook.create_sheet(title=title)
                    sheet_created = True
                    for line in lines:
                        cells = [part.strip() for part in re.split(r"\t+|\s{2,}", line) if part.strip()]
                        sheet.append(cells if cells else [line])

    if sheet_created and default_sheet is not None:
        workbook.remove(default_sheet)
    elif default_sheet is not None:
        default_sheet.title = "Sayfa1"
        default_sheet.append(["PDF içerisinde çıkarılabilir tablo veya metin bulunamadı."])

    workbook.save(str(output_path))
    return output_path


def pdf_to_powerpoint(input_path: Path, output_path: Path, dpi: int = 150) -> Path:
    from pptx import Presentation
    from pptx.util import Inches as PptInches

    safe_dpi = max(72, min(dpi, 300))
    prs = Presentation()
    blank_layout = prs.slide_layouts[6]

    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF'den PowerPoint'e")
        if len(doc) == 0:
            raise ValueError("PDF dosyası boş.")
        if len(doc) > MAX_PDF_PROCESS_PAGES:
            raise ValueError(f"En fazla {MAX_PDF_PROCESS_PAGES} sayfalık PDF işlenebilir.")
        first_rect = doc[0].rect
        width_in = max(first_rect.width / 72.0, 1.0)
        height_in = max(first_rect.height / 72.0, 1.0)
        if width_in > 13.333:
            scale = 13.333 / width_in
            width_in *= scale
            height_in *= scale
        prs.slide_width = PptInches(width_in)
        prs.slide_height = PptInches(height_in)

        for page in doc:
            scale_factor = safe_dpi / 72.0
            est_pixels = (page.rect.width * scale_factor) * (page.rect.height * scale_factor)
            page_dpi = max(36, int(safe_dpi * ((MAX_PIXMAP_PIXELS / est_pixels) ** 0.5))) if est_pixels > MAX_PIXMAP_PIXELS else safe_dpi
            pix = page.get_pixmap(dpi=page_dpi, alpha=False)
            slide = prs.slides.add_slide(blank_layout)
            slide.shapes.add_picture(
                io.BytesIO(pix.tobytes("png")),
                PptInches(0),
                PptInches(0),
                width=prs.slide_width,
                height=prs.slide_height,
            )
            page_text = strip_xml_control_chars(page.get_text("text")).strip()
            if page_text:
                slide.notes_slide.notes_text_frame.text = page_text[:4000]

    prs.save(str(output_path))
    return output_path


def pdf_to_images(
    input_path: Path,
    output_dir: Path,
    image_format: str = "jpg",
    dpi: int = 150,
    quality: int = 85,
) -> tuple[Path, str, str]:
    fmt = image_format.lower().strip()
    if fmt == "jpeg":
        fmt = "jpg"
    if fmt not in ("jpg", "png"):
        raise ValueError("Desteklenmeyen görsel formatı. 'jpg' veya 'png' kullanın.")
    safe_dpi = max(72, min(dpi, 400))
    safe_quality = max(20, min(quality, 100))
    stem = input_path.stem
    generated: list[Path] = []

    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, f"PDF'den {fmt.upper()}'ye")
        if len(doc) == 0:
            raise ValueError("PDF dosyası boş.")
        if len(doc) > MAX_PDF_PROCESS_PAGES:
            raise ValueError(f"En fazla {MAX_PDF_PROCESS_PAGES} sayfalık PDF işlenebilir.")
        for index, page in enumerate(doc, start=1):
            scale_factor = safe_dpi / 72.0
            est_pixels = (page.rect.width * scale_factor) * (page.rect.height * scale_factor)
            page_dpi = max(36, int(safe_dpi * ((MAX_PIXMAP_PIXELS / est_pixels) ** 0.5))) if est_pixels > MAX_PIXMAP_PIXELS else safe_dpi
            pix = page.get_pixmap(dpi=page_dpi, alpha=False)
            out_file = output_dir / f"{stem}_sayfa_{index}.{fmt}"
            if fmt == "jpg":
                with Image.frombytes("RGB", [pix.width, pix.height], pix.samples) as img:
                    img.save(out_file, format="JPEG", quality=safe_quality, optimize=True)
            else:
                pix.save(str(out_file))
            generated.append(out_file)

    if len(generated) == 1:
        media_type = "image/jpeg" if fmt == "jpg" else "image/png"
        return generated[0], generated[0].name, media_type

    zip_path = output_dir / f"{stem}_{fmt}.zip"
    zip_files(generated, zip_path)
    return zip_path, zip_path.name, "application/zip"


def extract_pdf_images(input_path: Path, output_dir: Path) -> Path:
    extracted_files: list[Path] = []
    seen_xrefs: set[int] = set()
    stem = input_path.stem

    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Görüntülerini Çıkarın")
        counter = 1
        for page_index, page in enumerate(doc, start=1):
            for info in page.get_images(full=True):
                xref = info[0]
                if xref in seen_xrefs:
                    continue
                seen_xrefs.add(xref)
                image_data = doc.extract_image(xref)
                raw = image_data.get("image")
                ext = image_data.get("ext", "png")
                if not raw:
                    continue
                out_file = output_dir / f"{stem}_s{page_index}_gorsel_{counter}.{ext}"
                out_file.write_bytes(raw)
                extracted_files.append(out_file)
                counter += 1

    if not extracted_files:
        raise ValueError("PDF dosyasında çıkarılabilir gömülü görsel bulunamadı.")

    zip_path = output_dir / f"{stem}_gorseller.zip"
    zip_files(extracted_files, zip_path)
    return zip_path


def _find_srgb_icc(gs_path: str) -> Path | None:
    gs_root = Path(gs_path).parent.parent
    candidates = [
        gs_root / "iccprofiles" / "srgb.icc",
        Path(r"C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icm"),
        Path("/usr/share/color/icc/colord/sRGB.icc"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _write_pdfa_def(output_dir: Path, icc_path: Path, title: str) -> Path:
    ps_icc = str(icc_path).replace("\\", "/")
    safe_title = title.replace("(", "").replace(")", "").replace("\\", "")
    def_path = output_dir / "PDFA_def.ps"
    content = (
        f"/ICCProfile ({ps_icc}) def\n"
        "[/_objdef {icc_PDFA} /type /stream /OBJ pdfmark\n"
        "[{icc_PDFA} <</N 3>> /PUT pdfmark\n"
        "[{icc_PDFA} ICCProfile (r) file /PUT pdfmark\n"
        "[/_objdef {OutputIntent_PDFA} /type /dict /OBJ pdfmark\n"
        "[{OutputIntent_PDFA} <<\n"
        "  /Type /OutputIntent\n"
        "  /S /GTS_PDFA1\n"
        "  /DestOutputProfile {icc_PDFA}\n"
        "  /OutputConditionIdentifier (sRGB)\n"
        "  /Info (sRGB IEC61966-2.1)\n"
        "  /RegistryName (http://www.color.org)\n"
        ">> /PUT pdfmark\n"
        "[{Catalog} <</OutputIntents [ {OutputIntent_PDFA} ]>> /PUT pdfmark\n"
        f"[ /Title ({safe_title}) /DOCINFO pdfmark\n"
    )
    def_path.write_text(content, encoding="utf-8")
    return def_path


def pdf_to_pdfa(
    input_path: Path,
    output_path: Path,
    conformance: str = "2b",
) -> tuple[Path, str | None]:
    normalized = (conformance or "2b").lower().strip()
    part_map = {"1b": ("1", "B"), "2b": ("2", "B"), "3b": ("3", "B")}
    if normalized not in part_map:
        raise ValueError("Geçersiz PDF/A standardı. '1b', '2b' veya '3b' kullanın.")
    part_num, conf_letter = part_map[normalized]

    gs_path = find_ghostscript()
    gs_reverted_notice: str | None = None
    if gs_path:
        with fitz.open(input_path) as check_doc:
            ensure_not_encrypted(check_doc, "PDF'den PDF/A'ya")
        try:
            icc_path = _find_srgb_icc(gs_path)
            cmd = [
                gs_path,
                "-dSAFER",
                f"-dPDFA={part_num}",
                "-dBATCH",
                "-dNOPAUSE",
                "-dNOOUTERSAVE",
                "-sColorConversionStrategy=RGB",
                "-sProcessColorModel=DeviceRGB",
                "-sDEVICE=pdfwrite",
                "-dPDFACompatibilityPolicy=1",
                f"-sOutputFile={output_path}",
            ]
            if icc_path is not None:
                pdfa_def = _write_pdfa_def(output_path.parent, icc_path, input_path.stem)
                cmd.append(f"--permit-file-read={icc_path}")
                cmd.append(str(pdfa_def))
            cmd.append(str(input_path))
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
                creationflags=SUBPROCESS_FLAGS,
            )
            combined_log = f"{completed.stdout or ''}\n{completed.stderr or ''}".lower()
            reverted = "reverting to normal output" in combined_log or "cannot guarantee creating a conformant pdf/a" in combined_log
            if completed.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                if not reverted and icc_path is not None:
                    return output_path, None
                gs_reverted_notice = (
                    f"Ghostscript tam ICC OutputIntent profili olmadan PDF/A-{part_num}{conf_letter} "
                    "garantisi veremediği için üst veriyle uyumlu PDF üretildi."
                )
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
            pass

    source_for_meta = output_path if gs_reverted_notice and output_path.exists() else input_path
    temp_out = output_path.with_suffix(".pdfa.tmp")
    try:
        with pikepdf.open(source_for_meta) as pdf:
            with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
                meta["pdfaid:part"] = part_num
                meta["pdfaid:conformance"] = conf_letter
                meta["dc:title"] = input_path.stem
            pdf.save(temp_out, linearize=False, recompress_flate=True)
    except pikepdf.PasswordError as exc:
        raise ValueError("PDF'den PDF/A'ya şifreli PDF dosyalarında kullanılamaz. Önce 'PDF kilidini aç' aracını kullanın.") from exc
    temp_out.replace(output_path)

    return (
        output_path,
        gs_reverted_notice
        or f"Ghostscript kurulu olmadığı için pikepdf ile PDF/A-{part_num}{conf_letter} üst verisi eklendi (tam ISO doğrulaması için Ghostscript önerilir).",
    )
