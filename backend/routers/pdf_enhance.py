import base64
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from backend.core.file_utils import (
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    save_upload,
)
from backend.services.pdf_enhance import (
    add_page_numbers_pdf,
    add_watermark_pdf,
    clean_metadata_pdf,
    sign_pdf,
)

router = APIRouter(prefix="/api/pdf-enhance", tags=["pdf-enhance"])

_MAX_SIGNATURE_BYTES = 10 * 1024 * 1024


def _decode_data_url_image(data_url: str) -> bytes:
    raw = (data_url or "").strip()
    if not raw.startswith("data:image/") or "," not in raw:
        raise ValueError("Geçersiz imza görsel verisi.")
    payload = raw.split(",", 1)[1]
    try:
        decoded = base64.b64decode(payload, validate=True)
    except Exception as exc:
        raise ValueError("İmza verisi çözümlenemedi.") from exc
    if len(decoded) > _MAX_SIGNATURE_BYTES:
        raise ValueError("İmza görseli boyut sınırını (10 MB) aşıyor.")
    return decoded


@router.post("/sign")
async def sign_endpoint(
    file: UploadFile = File(...),
    signature: UploadFile | None = File(None),
    signature_data_url: str = Form(""),
    page: int = Form(1),
    x: float = Form(0.65),
    y: float = Form(0.78),
    width: float = Form(0.25),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF İmzala")
        sig_bytes = b""
        if signature is not None and signature.filename:
            sig_path = await save_upload(signature, job_dir, prefix="sig_")
            if sig_path.stat().st_size > _MAX_SIGNATURE_BYTES:
                raise ValueError("İmza görseli boyut sınırını (10 MB) aşıyor.")
            sig_bytes = sig_path.read_bytes()
        elif signature_data_url.strip():
            sig_bytes = _decode_data_url_image(signature_data_url)
        else:
            raise ValueError("Lütfen bir imza çizin veya imza görseli yükleyin.")

        output_path = job_dir / f"{input_path.stem}_imzali.pdf"
        sign_pdf(
            input_path,
            output_path,
            signature_bytes=sig_bytes,
            page_num=page,
            x=x,
            y=y,
            width_ratio=width,
        )
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"İmzalama hatası: {exc}") from exc


@router.post("/watermark")
async def watermark_endpoint(
    file: UploadFile = File(...),
    text: str = Form(...),
    position: str = Form("center"),
    opacity: float = Form(0.22),
    font_size: int = Form(48),
    angle: int = Form(45),
    color: str = Form("#64748b"),
    pages: str = Form("all"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "Filigran Ekle")
        output_path = job_dir / f"{input_path.stem}_filigranli.pdf"
        add_watermark_pdf(
            input_path,
            output_path,
            text=text,
            position=position,
            opacity=opacity,
            font_size=font_size,
            angle=angle,
            color=color,
            pages_spec=pages,
        )
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Filigran hatası: {exc}") from exc


@router.post("/page-numbers")
async def page_numbers_endpoint(
    file: UploadFile = File(...),
    position: str = Form("bottom-center"),
    format_template: str = Form("{n} / {total}"),
    start_number: int = Form(1),
    font_size: int = Form(10),
    margin: int = Form(24),
    color: str = Form("#334155"),
    pages: str = Form("all"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "Sayfa Numarası Ekle")
        output_path = job_dir / f"{input_path.stem}_numarali.pdf"
        add_page_numbers_pdf(
            input_path,
            output_path,
            position=position,
            format_template=format_template,
            start_number=start_number,
            font_size=font_size,
            margin=margin,
            color=color,
            pages_spec=pages,
        )
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Sayfa numarası hatası: {exc}") from exc


@router.post("/clean-metadata")
async def clean_metadata_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "Metadata Temizle")
        output_path = job_dir / f"{input_path.stem}_temiz.pdf"
        _, removed_count = clean_metadata_pdf(input_path, output_path)
        return build_file_response(
            output_path,
            output_path.name,
            "application/pdf",
            job_dir,
            headers={"X-Doxweld-Count": str(removed_count)},
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Metadata temizleme hatası: {exc}") from exc
