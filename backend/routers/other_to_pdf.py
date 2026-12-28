from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.exceptions import ExternalToolMissingError
from backend.core.file_utils import (
    MAX_TOTAL_UPLOAD_BYTES,
    MAX_UPLOAD_FILES,
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    save_upload,
)
from backend.services.other_to_pdf import (
    autocad_to_pdf,
    dicom_to_pdf,
    ebook_to_pdf,
    eps_to_pdf,
    html_to_pdf,
    images_to_pdf,
)

router = APIRouter(prefix="/api/other-to-pdf", tags=["other-to-pdf"])

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif", ".gif"}


@router.post("/html")
async def html_endpoint(
    file: UploadFile | None = File(None),
    html_content: str = Form(""),
):
    job_dir = create_job_dir()
    try:
        stem = "html_belge"
        content = html_content
        if file is not None and file.filename:
            input_path = await save_upload(file, job_dir)
            ensure_extension(input_path, {".html", ".htm"}, "HTML'den PDF'ye")
            content = await run_in_threadpool(input_path.read_text, "utf-8", "ignore")
            stem = input_path.stem
        output_path = job_dir / f"{stem}.pdf"
        await run_in_threadpool(html_to_pdf, content, output_path)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"HTML dönüştürme hatası: {exc}") from exc


@router.post("/image")
async def image_endpoint(
    files: list[UploadFile] = File(...),
    page_size: str = Form("fit"),
):
    job_dir = create_job_dir()
    try:
        if len(files) > MAX_UPLOAD_FILES:
            raise HTTPException(status_code=400, detail=f"En fazla {MAX_UPLOAD_FILES} dosya yüklenebilir.")
        saved: list = []
        total_bytes = 0
        for index, upload in enumerate(files):
            path = await save_upload(upload, job_dir, prefix=f"{index:03d}_")
            ensure_extension(path, IMAGE_EXTENSIONS, "Görselden PDF'ye")
            total_bytes += path.stat().st_size
            if total_bytes > MAX_TOTAL_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Toplam yükleme boyutu güvenlik sınırını aşıyor.")
            saved.append(path)
        output_path = job_dir / "gorseller.pdf"
        await run_in_threadpool(images_to_pdf, saved, output_path, page_size)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Görsel dönüştürme hatası: {exc}") from exc


@router.post("/autocad")
async def autocad_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".dxf", ".dwg"}, "AutoCAD'den PDF'ye")
        output_path = job_dir / f"{input_path.stem}.pdf"
        await run_in_threadpool(autocad_to_pdf, input_path, output_path)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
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
        raise HTTPException(status_code=500, detail=f"AutoCAD dönüştürme hatası: {exc}") from exc


@router.post("/ebook")
async def ebook_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".epub"}, "eBooks'tan PDF'ye")
        output_path = job_dir / f"{input_path.stem}.pdf"
        await run_in_threadpool(ebook_to_pdf, input_path, output_path)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"eBook dönüştürme hatası: {exc}") from exc


@router.post("/dicom")
async def dicom_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".dcm", ".dicom"}, "DICOM'dan PDF'ye")
        output_path = job_dir / f"{input_path.stem}.pdf"
        await run_in_threadpool(dicom_to_pdf, input_path, output_path)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"DICOM dönüştürme hatası: {exc}") from exc


@router.post("/eps")
async def eps_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".eps", ".ps"}, "EPS'den PDF'ye")
        output_path = job_dir / f"{input_path.stem}.pdf"
        await run_in_threadpool(eps_to_pdf, input_path, output_path)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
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
        raise HTTPException(status_code=500, detail=f"EPS dönüştürme hatası: {exc}") from exc
