from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.file_utils import (
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    save_upload,
)
from backend.services.pdf_to_other import (
    extract_pdf_images,
    pdf_to_excel,
    pdf_to_images,
    pdf_to_pdfa,
    pdf_to_powerpoint,
    pdf_to_word,
)

router = APIRouter(prefix="/api/pdf-to-other", tags=["pdf-to-other"])


@router.post("/word")
async def word_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF'den Word'e")
        output_path = job_dir / f"{input_path.stem}.docx"
        _, notice = await run_in_threadpool(pdf_to_word, input_path, output_path)
        headers = {"X-Doxweld-Notice": notice} if notice else None
        return build_file_response(
            output_path,
            output_path.name,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            job_dir,
            headers=headers,
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Word dönüştürme hatası: {exc}") from exc


@router.post("/excel")
async def excel_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF'den Excel'e")
        output_path = job_dir / f"{input_path.stem}.xlsx"
        await run_in_threadpool(pdf_to_excel, input_path, output_path)
        return build_file_response(
            output_path,
            output_path.name,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            job_dir,
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Excel dönüştürme hatası: {exc}") from exc


@router.post("/powerpoint")
async def powerpoint_endpoint(
    file: UploadFile = File(...),
    dpi: int = Form(150),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF'den PowerPoint'e")
        output_path = job_dir / f"{input_path.stem}.pptx"
        await run_in_threadpool(pdf_to_powerpoint, input_path, output_path, dpi)
        return build_file_response(
            output_path,
            output_path.name,
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            job_dir,
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"PowerPoint dönüştürme hatası: {exc}") from exc


@router.post("/jpg")
async def jpg_endpoint(
    file: UploadFile = File(...),
    dpi: int = Form(150),
    quality: int = Form(85),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF'den JPG'ye")
        out_dir = job_dir / "out"
        out_dir.mkdir(exist_ok=True)
        out_path, name, media_type = await run_in_threadpool(pdf_to_images, input_path, out_dir, "jpg", dpi, quality)
        return build_file_response(out_path, name, media_type, job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"JPG dönüştürme hatası: {exc}") from exc


@router.post("/png")
async def png_endpoint(
    file: UploadFile = File(...),
    dpi: int = Form(150),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF'den PNG'ye")
        out_dir = job_dir / "out"
        out_dir.mkdir(exist_ok=True)
        out_path, name, media_type = await run_in_threadpool(pdf_to_images, input_path, out_dir, "png", dpi)
        return build_file_response(out_path, name, media_type, job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"PNG dönüştürme hatası: {exc}") from exc


@router.post("/extract-images")
async def extract_images_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Görüntülerini Çıkarın")
        out_dir = job_dir / "out"
        out_dir.mkdir(exist_ok=True)
        zip_path = await run_in_threadpool(extract_pdf_images, input_path, out_dir)
        return build_file_response(zip_path, zip_path.name, "application/zip", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Görüntü çıkarma hatası: {exc}") from exc


@router.post("/pdfa")
async def pdfa_endpoint(
    file: UploadFile = File(...),
    conformance: str = Form("2b"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF'den PDF/A'ya")
        output_path = job_dir / f"{input_path.stem}_pdfa.pdf"
        _, notice = await run_in_threadpool(pdf_to_pdfa, input_path, output_path, conformance)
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
        raise HTTPException(status_code=500, detail=f"PDF/A dönüştürme hatası: {exc}") from exc
