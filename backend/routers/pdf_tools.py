from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.exceptions import ExternalToolMissingError
from backend.core.file_utils import (
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    save_upload,
)
from backend.services.pdf_tools import (
    compress_pdf,
    convert_general,
    delete_pages,
    flatten_pdf,
    inspect_pdf,
    print_ready_pdf,
    repair_pdf,
    rotate_pdf,
)

router = APIRouter(prefix="/api/pdf-tools", tags=["pdf-tools"])


@router.post("/compress")
async def compress_endpoint(
    file: UploadFile = File(...),
    level: str = Form("medium"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Sıkıştır")
        output_path = job_dir / f"{input_path.stem}_sikistirilmis.pdf"
        _, notice = await run_in_threadpool(compress_pdf, input_path, output_path, level)
        headers = {"X-Doxweld-Notice": notice} if notice else None
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir, headers=headers)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Sıkıştırma hatası: {exc}") from exc


@router.post("/delete-pages")
async def delete_pages_endpoint(
    file: UploadFile = File(...),
    pages: str = Form(...),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Sayfa Sil")
        output_path = job_dir / f"{input_path.stem}_duzenlenmis.pdf"
        await run_in_threadpool(delete_pages, input_path, output_path, pages)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Sayfa silme hatası: {exc}") from exc


@router.post("/rotate")
async def rotate_endpoint(
    file: UploadFile = File(...),
    angle: int = Form(90),
    pages: str = Form("all"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Döndür")
        output_path = job_dir / f"{input_path.stem}_dondurulmus.pdf"
        await run_in_threadpool(rotate_pdf, input_path, output_path, angle, pages)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Döndürme hatası: {exc}") from exc


@router.post("/flatten")
async def flatten_endpoint(
    file: UploadFile = File(...),
    mode: str = Form("annotations"),
    dpi: int = Form(150),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Düzleştir")
        output_path = job_dir / f"{input_path.stem}_duzlestirilmis.pdf"
        await run_in_threadpool(flatten_pdf, input_path, output_path, mode, dpi)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Düzleştirme hatası: {exc}") from exc


@router.post("/repair")
async def repair_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Onar")
        output_path = job_dir / f"{input_path.stem}_onarilmis.pdf"
        _, notice = await run_in_threadpool(repair_pdf, input_path, output_path)
        headers = {"X-Doxweld-Notice": notice} if notice else None
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir, headers=headers)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Onarım hatası: {exc}") from exc


@router.post("/print-ready")
async def print_ready_endpoint(
    file: UploadFile = File(...),
    dpi: int = Form(300),
    color_space: str = Form("rgb"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "Yazdırmaya Hazır PDF")
        output_path = job_dir / f"{input_path.stem}_baskiya_hazir.pdf"
        _, notice = await run_in_threadpool(print_ready_pdf, input_path, output_path, dpi, color_space)
        headers = {"X-Doxweld-Notice": notice} if notice else None
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir, headers=headers)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Yazdırmaya hazırlama hatası: {exc}") from exc


@router.post("/inspect")
async def inspect_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF İncele")
        info = await run_in_threadpool(inspect_pdf, input_path)
        return info
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF inceleme hatası: {exc}") from exc
    finally:
        cleanup_dir(job_dir)


@router.post("/convert")
async def convert_general_endpoint(
    file: UploadFile = File(...),
    target_format: str = Form("pdf"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        out_dir = job_dir / "out"
        out_dir.mkdir(exist_ok=True)
        out_path, name, media_type, notice = await run_in_threadpool(
            convert_general,
            input_path,
            out_dir,
            target_format,
        )
        headers = {"X-Doxweld-Notice": notice} if notice else None
        return build_file_response(out_path, name, media_type, job_dir, headers=headers)
    except ExternalToolMissingError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Genel dönüştürme hatası: {exc}") from exc
