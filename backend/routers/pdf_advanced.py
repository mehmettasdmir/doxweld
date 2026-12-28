import json
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.file_utils import (
    MAX_TOTAL_UPLOAD_BYTES,
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    map_service_error,
    save_upload,
)
from backend.services.batch_processor import (
    ALLOWED_OPERATIONS,
    MAX_BATCH_FILES,
    run_batch_operation,
)
from backend.services.pdf_annotate import annotate_and_fill_pdf, inspect_pdf_forms
from backend.services.pdf_compare import compare_pdfs_preview, compare_pdfs_report
from backend.services.pdf_ocr import ocr_pdf

router = APIRouter(prefix="/api/pdf-advanced", tags=["pdf-advanced"])


@router.post("/ocr")
async def ocr_endpoint(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    output_mode: str = Form("searchable_pdf"),
    dpi: int = Form(200),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "OCR PDF")
        mode = (output_mode or "searchable_pdf").strip().lower()
        if mode == "text":
            output_path = job_dir / f"{input_path.stem}_ocr.txt"
            media_type = "text/plain; charset=utf-8"
        else:
            output_path = job_dir / f"{input_path.stem}_ocr.pdf"
            media_type = "application/pdf"
        _, word_count, notice = await run_in_threadpool(ocr_pdf, input_path, output_path, language, mode, dpi)
        headers: dict[str, str] = {"X-Doxweld-Count": str(word_count)}
        if notice:
            headers["X-Doxweld-Notice"] = notice
        return build_file_response(output_path, output_path.name, media_type, job_dir, headers=headers)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except Exception as exc:
        cleanup_dir(job_dir)
        raise map_service_error(exc, "OCR hatası") from exc


@router.post("/compare-preview")
async def compare_preview_endpoint(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
):
    job_dir = create_job_dir()
    try:
        path_a = await save_upload(file_a, job_dir, prefix="a_")
        path_b = await save_upload(file_b, job_dir, prefix="b_")
        ensure_extension(path_a, {".pdf"}, "PDF Karşılaştır")
        ensure_extension(path_b, {".pdf"}, "PDF Karşılaştır")
        return await run_in_threadpool(compare_pdfs_preview, path_a, path_b)
    except HTTPException:
        raise
    except Exception as exc:
        raise map_service_error(exc, "PDF karşılaştırma hatası") from exc
    finally:
        cleanup_dir(job_dir)


@router.post("/compare-report")
async def compare_report_endpoint(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
):
    job_dir = create_job_dir()
    try:
        path_a = await save_upload(file_a, job_dir, prefix="a_")
        path_b = await save_upload(file_b, job_dir, prefix="b_")
        ensure_extension(path_a, {".pdf"}, "PDF Karşılaştır")
        ensure_extension(path_b, {".pdf"}, "PDF Karşılaştır")
        output_path = job_dir / f"{path_a.stem}_vs_{path_b.stem}_fark.pdf"
        _, changed_pages = await run_in_threadpool(compare_pdfs_report, path_a, path_b, output_path)
        return build_file_response(
            output_path,
            output_path.name,
            "application/pdf",
            job_dir,
            headers={"X-Doxweld-Count": str(changed_pages)},
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except Exception as exc:
        cleanup_dir(job_dir)
        raise map_service_error(exc, "Karşılaştırma raporu hatası") from exc


@router.post("/form-fields")
async def form_fields_endpoint(file: UploadFile = File(...)):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Metin & Form")
        return await run_in_threadpool(inspect_pdf_forms, input_path)
    except HTTPException:
        raise
    except Exception as exc:
        raise map_service_error(exc, "Form okuma hatası") from exc
    finally:
        cleanup_dir(job_dir)


@router.post("/annotate")
async def annotate_endpoint(
    file: UploadFile = File(...),
    annotations: str = Form("[]"),
    form_values: str = Form("{}"),
    flatten_forms: bool = Form(False),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Metin & Form")
        parsed_annots = json.loads(annotations) if annotations.strip() else []
        parsed_values = json.loads(form_values) if form_values.strip() else {}
        output_path = job_dir / f"{input_path.stem}_duzenlenmis.pdf"
        _, applied_count = await run_in_threadpool(
            annotate_and_fill_pdf,
            input_path,
            output_path,
            parsed_annots,
            parsed_values,
            flatten_forms,
        )
        return build_file_response(
            output_path,
            output_path.name,
            "application/pdf",
            job_dir,
            headers={"X-Doxweld-Count": str(applied_count)},
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except json.JSONDecodeError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail="Gönderilen JSON verisi geçersiz.") from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise map_service_error(exc, "PDF düzenleme hatası") from exc


@router.post("/batch")
async def batch_endpoint(
    files: list[UploadFile] = File(...),
    operation: str = Form("compress"),
    level: str = Form("medium"),
    text: str = Form(""),
    position: str = Form("center"),
    opacity: float = Form(0.22),
    font_size: int = Form(48),
    angle: int | None = Form(None),
    color: str = Form("#64748b"),
    user_password: str = Form(""),
    dpi: int = Form(150),
    quality: int = Form(85),
):
    job_dir = create_job_dir()
    try:
        op = (operation or "").strip().lower()
        if op not in ALLOWED_OPERATIONS:
            raise HTTPException(status_code=400, detail="Desteklenmeyen toplu işlem türü.")
        if op == "watermark" and not text.strip():
            raise HTTPException(status_code=400, detail="Filigran metni boş olamaz.")
        if op == "protect" and not user_password:
            raise HTTPException(status_code=400, detail="Açılış şifresi boş bırakılamaz.")
        if len(files) > MAX_BATCH_FILES:
            raise HTTPException(status_code=400, detail=f"Toplu işlemde en fazla {MAX_BATCH_FILES} dosya yüklenebilir.")
        saved: list = []
        total_bytes = 0
        for index, upload in enumerate(files):
            path = await save_upload(upload, job_dir, prefix=f"{index:03d}_")
            total_bytes += path.stat().st_size
            if total_bytes > MAX_TOTAL_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Toplam yükleme boyutu güvenlik sınırını aşıyor.")
            saved.append(path)

        work_dir = job_dir / "batch_out"
        work_dir.mkdir(exist_ok=True)
        options = {
            "level": level,
            "text": text,
            "position": position,
            "opacity": opacity,
            "font_size": font_size,
            "color": color,
            "user_password": user_password,
            "dpi": dpi,
            "quality": quality,
        }
        if angle is not None:
            options["angle"] = angle
        zip_path, succeeded, _, notice = await run_in_threadpool(
            run_batch_operation,
            saved,
            work_dir,
            op,
            options,
        )
        headers: dict[str, str] = {"X-Doxweld-Count": str(succeeded)}
        if notice:
            headers["X-Doxweld-Notice"] = notice
        return build_file_response(zip_path, "toplu_islem.zip", "application/zip", job_dir, headers=headers)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except Exception as exc:
        cleanup_dir(job_dir)
        raise map_service_error(exc, "Toplu işlem hatası") from exc
