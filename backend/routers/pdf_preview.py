from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.file_utils import (
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    save_upload,
)
from backend.services.pdf_preview import render_pdf_page, render_pdf_thumbnails

router = APIRouter(prefix="/api/pdf-preview", tags=["pdf-preview"])


@router.post("/thumbnails")
async def thumbnails_endpoint(
    file: UploadFile = File(...),
    start: int = Form(1),
    limit: int = Form(36),
    width: int = Form(200),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Önizleme")
        return await run_in_threadpool(render_pdf_thumbnails, input_path, start, limit, width)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Önizleme hatası: {exc}") from exc
    finally:
        cleanup_dir(job_dir)


@router.post("/page")
async def page_preview_endpoint(
    file: UploadFile = File(...),
    page: int = Form(1),
    width: int = Form(900),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Sayfa Önizleme")
        return await run_in_threadpool(render_pdf_page, input_path, page, width)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Sayfa önizleme hatası: {exc}") from exc
    finally:
        cleanup_dir(job_dir)
