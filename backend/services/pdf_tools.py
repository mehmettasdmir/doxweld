import io
import shutil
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
    parse_page_spec,
)

CATEGORY = "pdf_tools"

COMPRESSION_PROFILES = {
    "low": {"gs_preset": "/screen", "gs_dpi": 72, "max_dim": 1000, "quality": 40},
    "medium": {"gs_preset": "/ebook", "gs_dpi": 120, "max_dim": 1600, "quality": 65},
    "high": {"gs_preset": "/printer", "gs_dpi": 180, "max_dim": 2200, "quality": 82},
}


def _run_ghostscript(gs_path: str, args: list[str], timeout: int = 120) -> None:
    completed = subprocess.run(
        [gs_path, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
        creationflags=SUBPROCESS_FLAGS,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "Ghostscript hatası").strip()
        raise RuntimeError(detail)


def compress_pdf(
    input_path: Path,
    output_path: Path,
    level: str = "medium",
) -> tuple[Path, str | None]:
    if level not in COMPRESSION_PROFILES:
        raise ValueError("Geçersiz sıkıştırma seviyesi. 'low', 'medium' veya 'high' kullanın.")
    profile = COMPRESSION_PROFILES[level]
    gs_path = find_ghostscript()
    input_size = input_path.stat().st_size

    if gs_path:
        with fitz.open(input_path) as check_doc:
            ensure_not_encrypted(check_doc, "PDF Sıkıştır")
        try:
            _run_ghostscript(
                gs_path,
                [
                    "-dSAFER",
                    "-sDEVICE=pdfwrite",
                    "-dCompatibilityLevel=1.4",
                    f"-dPDFSETTINGS={profile['gs_preset']}",
                    "-dDownsampleColorImages=true",
                    f"-dColorImageResolution={profile['gs_dpi']}",
                    "-dAutoFilterColorImages=false",
                    "-dColorImageFilter=/DCTEncode",
                    f"-dJPEGQ={profile['quality']}",
                    "-dNOPAUSE",
                    "-dQUIET",
                    "-dBATCH",
                    f"-sOutputFile={output_path}",
                    str(input_path),
                ],
            )
            if output_path.exists() and output_path.stat().st_size > 0:
                if output_path.stat().st_size >= input_size:
                    shutil.copy2(input_path, output_path)
                    return output_path, "Dosya zaten optimize olduğu için orijinal boyut korundu."
                return output_path, None
        except (OSError, subprocess.SubprocessError, RuntimeError, UnicodeDecodeError):
            pass

    seen_xrefs: set[int] = set()
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Sıkıştır")
        for page in doc:
            for image_info in page.get_images(full=True):
                xref = image_info[0]
                smask = image_info[1] if len(image_info) > 1 else 0
                if xref in seen_xrefs or smask:
                    continue
                seen_xrefs.add(xref)
                try:
                    extracted = doc.extract_image(xref)
                    raw_bytes = extracted.get("image")
                    if not raw_bytes:
                        continue
                    with Image.open(io.BytesIO(raw_bytes)) as img:
                        if img.mode in ("RGBA", "LA", "P"):
                            continue
                        converted = img.convert("RGB") if img.mode not in ("RGB", "L") else img
                        max_dim = profile["max_dim"]
                        if max(converted.size) > max_dim:
                            converted.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                        buf = io.BytesIO()
                        converted.save(buf, format="JPEG", quality=profile["quality"], optimize=True)
                        new_bytes = buf.getvalue()
                        if len(new_bytes) < len(raw_bytes):
                            page.replace_image(xref, stream=new_bytes)
                except Exception:
                    continue
        doc.save(output_path, garbage=4, deflate=True, clean=True)

    if output_path.stat().st_size >= input_size:
        shutil.copy2(input_path, output_path)
        return output_path, "Dosya zaten optimize olduğu için orijinal boyut korundu."

    notice = (
        None
        if gs_path
        else "Ghostscript kurulu olmadığı için yerleşik Python sıkıştırma motoru kullanıldı."
    )
    return output_path, notice


def delete_pages(input_path: Path, output_path: Path, pages_spec: str) -> Path:
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Sayfa Sil")
        total = len(doc)
        to_delete = parse_page_spec(pages_spec, total)
        if len(to_delete) >= total:
            raise ValueError("PDF dosyasındaki tüm sayfalar silinemez. En az bir sayfa kalmalıdır.")
        for page_index in reversed(to_delete):
            doc.delete_page(page_index)
        doc.save(output_path, garbage=4, deflate=True)
    return output_path


def rotate_pdf(
    input_path: Path,
    output_path: Path,
    angle: int,
    pages_spec: str = "all",
) -> Path:
    if angle % 90 != 0:
        raise ValueError("Döndürme açısı 90'ın katı olmalıdır (90, 180, 270).")
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Döndür")
        target_pages = parse_page_spec(pages_spec or "all", len(doc))
        for page_index in target_pages:
            page = doc[page_index]
            page.set_rotation((page.rotation + angle) % 360)
        doc.save(output_path, garbage=3, deflate=True)
    return output_path


def _rasterize_pdf(input_path: Path, output_path: Path, dpi: int, grayscale: bool = False) -> Path:
    safe_dpi = max(72, min(dpi, 400))
    colorspace = fitz.csGRAY if grayscale else fitz.csRGB
    with fitz.open(input_path) as source:
        ensure_not_encrypted(source, "PDF Düzleştir")
        if len(source) > MAX_PDF_PROCESS_PAGES:
            raise ValueError(f"En fazla {MAX_PDF_PROCESS_PAGES} sayfalık PDF işlenebilir.")
        with fitz.open() as rebuilt:
            for page in source:
                scale = safe_dpi / 72.0
                est_pixels = (page.rect.width * scale) * (page.rect.height * scale)
                if est_pixels > MAX_PIXMAP_PIXELS:
                    factor = (MAX_PIXMAP_PIXELS / est_pixels) ** 0.5
                    page_dpi = max(36, int(safe_dpi * factor))
                else:
                    page_dpi = safe_dpi
                pix = page.get_pixmap(dpi=page_dpi, colorspace=colorspace, alpha=False)
                new_page = rebuilt.new_page(width=page.rect.width, height=page.rect.height)
                new_page.insert_image(new_page.rect, stream=pix.tobytes("jpeg"))
            rebuilt.save(output_path, garbage=4, deflate=True)
    return output_path


def flatten_pdf(
    input_path: Path,
    output_path: Path,
    mode: str = "annotations",
    dpi: int = 150,
) -> Path:
    if mode == "raster":
        return _rasterize_pdf(input_path, output_path, dpi=dpi)
    if mode != "annotations":
        raise ValueError("Geçersiz düzleştirme modu. 'annotations' veya 'raster' kullanın.")
    try:
        with fitz.open(input_path) as doc:
            ensure_not_encrypted(doc, "PDF Düzleştir")
            if hasattr(doc, "bake"):
                doc.bake()
            doc.save(output_path, garbage=4, deflate=True, clean=True)
        return output_path
    except ValueError:
        raise
    except Exception:
        return _rasterize_pdf(input_path, output_path, dpi=dpi)


def repair_pdf(input_path: Path, output_path: Path) -> tuple[Path, str | None]:
    gs_path = find_ghostscript()
    if gs_path:
        try:
            _run_ghostscript(
                gs_path,
                [
                    "-dSAFER",
                    "-o",
                    str(output_path),
                    "-sDEVICE=pdfwrite",
                    "-dPDFSETTINGS=/default",
                    "-dNOPAUSE",
                    "-dQUIET",
                    "-dBATCH",
                    str(input_path),
                ],
            )
            if output_path.exists() and output_path.stat().st_size > 0:
                return output_path, None
        except (OSError, subprocess.SubprocessError, RuntimeError, UnicodeDecodeError):
            pass

    try:
        with pikepdf.open(input_path, attempt_recovery=True) as pdf:
            pdf.save(output_path, recompress_flate=True)
    except pikepdf.PasswordError as exc:
        raise ValueError("PDF Onar şifreli PDF dosyalarında kullanılamaz. Önce 'PDF kilidini aç' aracını kullanın.") from exc
    except Exception:
        with fitz.open(input_path) as doc:
            ensure_not_encrypted(doc, "PDF Onar")
            doc.save(output_path, garbage=4, deflate=True, clean=True)

    notice = (
        None
        if gs_path
        else "Ghostscript kurulu olmadığı için pikepdf/PyMuPDF onarım motoru kullanıldı."
    )
    return output_path, notice


def print_ready_pdf(
    input_path: Path,
    output_path: Path,
    dpi: int = 300,
    color_space: str = "rgb",
) -> tuple[Path, str | None]:
    normalized_cs = (color_space or "rgb").lower()
    if normalized_cs not in ("rgb", "cmyk", "gray"):
        raise ValueError("Geçersiz renk uzayı. 'rgb', 'cmyk' veya 'gray' kullanın.")
    safe_dpi = max(72, min(dpi, 600))

    gs_path = find_ghostscript()
    if gs_path:
        with fitz.open(input_path) as check_doc:
            ensure_not_encrypted(check_doc, "Yazdırmaya Hazır PDF")
        cs_map = {"rgb": "RGB", "cmyk": "CMYK", "gray": "Gray"}
        try:
            _run_ghostscript(
                gs_path,
                [
                    "-dSAFER",
                    "-sDEVICE=pdfwrite",
                    "-dCompatibilityLevel=1.4",
                    "-dPDFSETTINGS=/prepress",
                    "-dEmbedAllFonts=true",
                    "-dSubsetFonts=true",
                    f"-dColorImageResolution={safe_dpi}",
                    f"-dGrayImageResolution={safe_dpi}",
                    f"-dMonoImageResolution={safe_dpi}",
                    f"-sColorConversionStrategy={cs_map[normalized_cs]}",
                    "-dNOPAUSE",
                    "-dQUIET",
                    "-dBATCH",
                    f"-sOutputFile={output_path}",
                    str(input_path),
                ],
            )
            if output_path.exists() and output_path.stat().st_size > 0:
                return output_path, None
        except (OSError, subprocess.SubprocessError, RuntimeError, UnicodeDecodeError):
            pass

    if normalized_cs == "gray":
        _rasterize_pdf(input_path, output_path, dpi=safe_dpi, grayscale=True)
    else:
        with fitz.open(input_path) as doc:
            ensure_not_encrypted(doc, "Yazdırmaya Hazır PDF")
            if hasattr(doc, "bake"):
                doc.bake()
            try:
                doc.subset_fonts()
            except Exception:
                pass
            doc.save(output_path, garbage=4, deflate=True, clean=True)

    notice = (
        None
        if gs_path
        else (
            "Ghostscript kurulu olmadığı için CMYK dönüşümü yerine RGB kullanıldı."
            if normalized_cs == "cmyk"
            else "Ghostscript kurulu olmadığı için yerleşik PyMuPDF yazdırmaya hazırlama motoru kullanıldı."
        )
    )
    return output_path, notice


def inspect_pdf(input_path: Path) -> dict:
    size_bytes = input_path.stat().st_size
    try:
        with fitz.open(input_path) as doc:
            encrypted = bool(doc.is_encrypted or doc.needs_pass)
            if encrypted:
                return {
                    "filename": input_path.name,
                    "size_bytes": size_bytes,
                    "pages": None,
                    "encrypted": True,
                    "corrupt": False,
                    "title": "",
                    "metadata": {},
                    "has_xmp": False,
                }
            meta = doc.metadata or {}
            clean_meta = {
                str(k): str(v).strip()
                for k, v in meta.items()
                if str(v or "").strip()
            }
            return {
                "filename": input_path.name,
                "size_bytes": size_bytes,
                "pages": len(doc),
                "encrypted": False,
                "corrupt": False,
                "title": clean_meta.get("title", ""),
                "metadata": clean_meta,
                "has_xmp": bool(doc.get_xml_metadata()),
            }
    except Exception:
        return {
            "filename": input_path.name,
            "size_bytes": size_bytes,
            "pages": None,
            "encrypted": False,
            "corrupt": True,
            "title": "",
            "metadata": {},
            "has_xmp": False,
        }


def convert_general(
    input_path: Path,
    output_dir: Path,
    target_format: str = "pdf",
) -> tuple[Path, str, str, str | None]:
    from backend.services.office_to_pdf import OFFICE_FORMATS, convert_office_to_pdf
    from backend.services.other_to_pdf import (
        autocad_to_pdf,
        dicom_to_pdf,
        ebook_to_pdf,
        eps_to_pdf,
        html_to_pdf,
        images_to_pdf,
    )
    from backend.services.pdf_to_other import (
        pdf_to_excel,
        pdf_to_images,
        pdf_to_pdfa,
        pdf_to_powerpoint,
        pdf_to_word,
    )

    ext = input_path.suffix.lower()
    target = (target_format or "pdf").lower().strip().lstrip(".")
    stem = input_path.stem
    image_exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif", ".gif"}
    office_exts: set[str] = set()
    for spec in OFFICE_FORMATS.values():
        office_exts.update(spec["extensions"])

    if ext == ".pdf":
        if target == "pdf":
            out = output_dir / f"{stem}_donusturulmus.pdf"
            _, notice = repair_pdf(input_path, out)
            return out, out.name, "application/pdf", notice
        if target == "docx":
            out = output_dir / f"{stem}.docx"
            _, notice = pdf_to_word(input_path, out)
            return out, out.name, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", notice
        if target == "xlsx":
            out = output_dir / f"{stem}.xlsx"
            pdf_to_excel(input_path, out)
            return out, out.name, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", None
        if target == "pptx":
            out = output_dir / f"{stem}.pptx"
            pdf_to_powerpoint(input_path, out)
            return out, out.name, "application/vnd.openxmlformats-officedocument.presentationml.presentation", None
        if target in ("jpg", "jpeg", "png"):
            out_path, name, media_type = pdf_to_images(input_path, output_dir, image_format=target)
            return out_path, name, media_type, None
        if target == "pdfa":
            out = output_dir / f"{stem}_pdfa.pdf"
            _, notice = pdf_to_pdfa(input_path, out, conformance="2b")
            return out, out.name, "application/pdf", notice
        raise ValueError(f"PDF dosyasından '{target}' formatına dönüştürme desteklenmiyor.")

    if target != "pdf":
        raise ValueError(
            f"'{ext}' dosyasından doğrudan '{target}' formatına dönüştürme desteklenmiyor. Önce PDF'ye dönüştürün."
        )

    out = output_dir / f"{stem}.pdf"
    if ext in image_exts:
        images_to_pdf([input_path], out, page_size="fit")
        return out, out.name, "application/pdf", None
    if ext in (".html", ".htm"):
        html_to_pdf(input_path.read_text(encoding="utf-8", errors="ignore"), out)
        return out, out.name, "application/pdf", None
    if ext in (".dxf", ".dwg"):
        autocad_to_pdf(input_path, out)
        return out, out.name, "application/pdf", None
    if ext == ".epub":
        ebook_to_pdf(input_path, out)
        return out, out.name, "application/pdf", None
    if ext in (".dcm", ".dicom"):
        dicom_to_pdf(input_path, out)
        return out, out.name, "application/pdf", None
    if ext in (".eps", ".ps"):
        eps_to_pdf(input_path, out)
        return out, out.name, "application/pdf", None
    if ext in office_exts:
        lo_out, notice = convert_office_to_pdf(input_path, output_dir, "Genel PDF Dönüştürücü")
        return lo_out, lo_out.name, "application/pdf", notice
    raise ValueError(f"Desteklenmeyen kaynak dosya formatı: {ext or 'yok'}")
