import subprocess
from pathlib import Path
from backend.core.exceptions import ExternalToolMissingError
from backend.core.external_tools import (
    SUBPROCESS_FLAGS,
    find_libreoffice,
    resolve_console_binary,
)

CATEGORY = "office_to_pdf"

OFFICE_FORMATS = {
    "word": {
        "label": "Word'den PDF'ye",
        "extensions": {".doc", ".docx", ".rtf", ".txt", ".dotx"},
    },
    "excel": {
        "label": "Excel'den PDF'ye",
        "extensions": {".xls", ".xlsx", ".xlsm", ".csv"},
    },
    "powerpoint": {
        "label": "PowerPoint'ten PDF'ye",
        "extensions": {".ppt", ".pptx", ".pps", ".ppsx"},
    },
    "openoffice": {
        "label": "OpenOffice'ten PDF'ye",
        "extensions": {".odt", ".ods", ".odp", ".odg", ".odf"},
    },
    "publisher": {
        "label": "Publisher'dan PDF'ye",
        "extensions": {".pub"},
    },
    "iwork": {
        "label": "iWork'ten PDF'ye",
        "extensions": {".pages", ".numbers", ".key"},
    },
}


def convert_with_libreoffice(input_path: Path, output_dir: Path, category_label: str) -> Path:
    lo_path = find_libreoffice()
    if not lo_path:
        raise ExternalToolMissingError(
            f"LibreOffice (soffice) kurulu değil. {category_label} dönüştürme işlemi için LibreOffice yüklenmelidir."
        )
    effective_binary = resolve_console_binary(lo_path)
    profile_dir = output_dir / "lo_profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    profile_uri = profile_dir.resolve().as_uri()
    completed = subprocess.run(
        [
            effective_binary,
            "--headless",
            "--nologo",
            "--nofirststartwizard",
            f"-env:UserInstallation={profile_uri}",
            "--convert-to",
            "pdf",
            "--outdir",
            str(output_dir),
            str(input_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
        creationflags=SUBPROCESS_FLAGS,
    )
    output_path = output_dir / f"{input_path.stem}.pdf"
    if completed.returncode != 0 or not output_path.is_file() or output_path.stat().st_size == 0:
        detail = (completed.stderr or completed.stdout or f"{category_label} dönüştürme başarısız.").strip()
        raise RuntimeError(detail)
    return output_path


def convert_office_to_pdf(
    input_path: Path,
    output_dir: Path,
    category_label: str,
) -> tuple[Path, str | None]:
    from backend.services.ms_office_com import can_use_ms_office, convert_with_ms_office
    from backend.services.office_fallback import (
        can_use_python_fallback,
        convert_office_with_python,
    )

    if find_libreoffice():
        return convert_with_libreoffice(input_path, output_dir, category_label), None

    ext = input_path.suffix.lower()
    output_path = output_dir / f"{input_path.stem}.pdf"

    if can_use_ms_office(ext):
        try:
            return convert_with_ms_office(input_path, output_path), None
        except (RuntimeError, OSError, subprocess.SubprocessError):
            if not can_use_python_fallback(ext):
                raise

    if can_use_python_fallback(ext):
        return convert_office_with_python(input_path, output_path)

    raise ExternalToolMissingError(
        f"LibreOffice (soffice) kurulu değil. {category_label} ({ext}) dönüştürme işlemi için "
        "LibreOffice (veya eski .doc/.xls/.ppt dosyaları için Microsoft Office) yüklenmelidir."
    )
