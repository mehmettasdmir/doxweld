from pathlib import Path
import zipfile
from backend.core.file_utils import sanitize_error_text, sanitize_filename

MAX_BATCH_FILES = 50
ALLOWED_OPERATIONS = {
    "compress",
    "watermark",
    "protect",
    "rotate",
    "clean_metadata",
    "pdf_to_jpg",
    "pdf_to_word",
    "office_to_pdf",
}

_OFFICE_EXTENSIONS = {
    ".doc",
    ".docx",
    ".rtf",
    ".txt",
    ".dotx",
    ".xls",
    ".xlsx",
    ".xlsm",
    ".csv",
    ".ppt",
    ".pptx",
    ".pps",
    ".ppsx",
    ".odt",
    ".ods",
    ".odp",
    ".odg",
    ".odf",
    ".pub",
    ".pages",
    ".numbers",
    ".key",
}


def _dedupe_name(name: str, used: set[str]) -> str:
    safe = sanitize_filename(name)
    if safe.lower() not in used:
        used.add(safe.lower())
        return safe
    stem = Path(safe).stem
    suffix = Path(safe).suffix
    idx = 2
    while True:
        candidate = f"{stem}_{idx}{suffix}"
        if candidate.lower() not in used:
            used.add(candidate.lower())
            return candidate
        idx += 1


def _display_name(path: Path) -> str:
    parts = path.name.split("_", 1)
    if len(parts) == 2 and parts[0].isdigit() and len(parts[0]) == 3:
        return parts[1]
    return path.name


def run_batch_operation(
    input_paths: list[Path],
    work_dir: Path,
    operation: str,
    options: dict | None = None,
) -> tuple[Path, int, int, str | None]:
    op = (operation or "").strip().lower()
    if op not in ALLOWED_OPERATIONS:
        raise ValueError("Desteklenmeyen toplu işlem türü.")
    if not input_paths:
        raise ValueError("Toplu işlem için en az 1 dosya gereklidir.")
    if len(input_paths) > MAX_BATCH_FILES:
        raise ValueError(f"Toplu işlemde en fazla {MAX_BATCH_FILES} dosya işlenebilir.")

    opts = options or {}
    if op == "watermark" and not str(opts.get("text") or "").strip():
        raise ValueError("Filigran metni boş olamaz.")
    if op == "protect" and not str(opts.get("user_password") or ""):
        raise ValueError("Açılış şifresi boş bırakılamaz.")

    from backend.services.office_to_pdf import convert_office_to_pdf
    from backend.services.organize_security import protect_pdf
    from backend.services.pdf_enhance import add_watermark_pdf, clean_metadata_pdf
    from backend.services.pdf_to_other import pdf_to_images, pdf_to_word
    from backend.services.pdf_tools import compress_pdf, rotate_pdf

    used_names: set[str] = set()
    output_entries: list[tuple[Path, str]] = []
    succeeded_names: list[str] = []
    failures: list[tuple[str, str]] = []

    for index, src in enumerate(input_paths):
        label_name = _display_name(src)
        stem = Path(label_name).stem or f"dosya_{index + 1}"
        item_dir = work_dir / f"item_{index:03d}"
        item_dir.mkdir(parents=True, exist_ok=True)
        try:
            ext = src.suffix.lower()
            if op == "office_to_pdf":
                if ext not in _OFFICE_EXTENSIONS:
                    raise ValueError(f"Desteklenmeyen Office formatı: {ext or 'yok'}")
                out_path, _ = convert_office_to_pdf(src, item_dir, "Toplu Office Dönüştür")
                arc_name = _dedupe_name(f"{stem}.pdf", used_names)
                output_entries.append((out_path, arc_name))
            else:
                if ext != ".pdf":
                    raise ValueError("Bu toplu işlem yalnızca PDF dosyalarını destekler.")
                if op == "compress":
                    out_path = item_dir / f"{stem}_sikistirilmis.pdf"
                    compress_pdf(src, out_path, str(opts.get("level") or "medium"))
                    output_entries.append((out_path, _dedupe_name(out_path.name, used_names)))
                elif op == "watermark":
                    out_path = item_dir / f"{stem}_filigranli.pdf"
                    add_watermark_pdf(
                        src,
                        out_path,
                        str(opts.get("text") or ""),
                        str(opts.get("position") or "center"),
                        float(opts.get("opacity", 0.22)),
                        int(opts.get("font_size", 48)),
                        int(opts.get("angle", 45)),
                        str(opts.get("color") or "#64748b"),
                        "all",
                    )
                    output_entries.append((out_path, _dedupe_name(out_path.name, used_names)))
                elif op == "protect":
                    out_path = item_dir / f"{stem}_korumali.pdf"
                    protect_pdf(src, out_path, str(opts.get("user_password") or ""))
                    output_entries.append((out_path, _dedupe_name(out_path.name, used_names)))
                elif op == "rotate":
                    out_path = item_dir / f"{stem}_dondurulmus.pdf"
                    rotate_pdf(src, out_path, int(opts.get("angle", 90)), "all")
                    output_entries.append((out_path, _dedupe_name(out_path.name, used_names)))
                elif op == "clean_metadata":
                    out_path = item_dir / f"{stem}_temiz.pdf"
                    clean_metadata_pdf(src, out_path)
                    output_entries.append((out_path, _dedupe_name(out_path.name, used_names)))
                elif op == "pdf_to_jpg":
                    out_path, out_name, _ = pdf_to_images(
                        src,
                        item_dir,
                        "jpg",
                        int(opts.get("dpi", 150)),
                        int(opts.get("quality", 85)),
                    )
                    output_entries.append((out_path, _dedupe_name(f"{stem}{Path(out_name).suffix}", used_names)))
                elif op == "pdf_to_word":
                    out_path = item_dir / f"{stem}.docx"
                    pdf_to_word(src, out_path)
                    output_entries.append((out_path, _dedupe_name(out_path.name, used_names)))
            succeeded_names.append(label_name)
        except Exception as exc:
            failures.append((label_name, sanitize_error_text(str(exc))))

    if not succeeded_names:
        first_file, first_err = failures[0]
        raise ValueError(f"Hiçbir dosya işlenemedi. İlk hata ({first_file}): {first_err}")

    report_path: Path | None = None
    notice: str | None = None
    if failures:
        lines = ["Doxweld Toplu İşlem Raporu", f"Başarılı: {len(succeeded_names)}", f"Hatalı: {len(failures)}", ""]
        lines.append("Başarılı dosyalar:")
        lines.extend(f"- {name}" for name in succeeded_names)
        lines.append("")
        lines.append("İşlenemeyen dosyalar:")
        lines.extend(f"- {name}: {err}" for name, err in failures)
        report_path = work_dir / "_rapor.txt"
        report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        notice = f"{len(succeeded_names)} dosya işlendi, {len(failures)} dosya atlandı. Ayrıntılar _rapor.txt dosyasında."

    zip_path = work_dir / "toplu_islem.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path, arc_name in output_entries:
            archive.write(file_path, arcname=arc_name)
        if report_path is not None:
            archive.write(report_path, arcname="_rapor.txt")

    return zip_path, len(succeeded_names), len(failures), notice
