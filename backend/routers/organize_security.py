import json
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.file_utils import (
    MAX_TOTAL_UPLOAD_BYTES,
    MAX_UPLOAD_FILES,
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    save_upload,
)
from backend.services.organize_security import (
    merge_pdfs,
    organize_pdf,
    protect_pdf,
    redact_pdf,
    split_pdf,
    unlock_pdf,
)

router = APIRouter(prefix="/api/organize-security", tags=["organize-security"])


@router.post("/merge")
async def merge_endpoint(files: list[UploadFile] = File(...)):
    job_dir = create_job_dir()
    try:
        if len(files) > MAX_UPLOAD_FILES:
            raise HTTPException(status_code=400, detail=f"En fazla {MAX_UPLOAD_FILES} dosya yüklenebilir.")
        saved: list = []
        total_bytes = 0
        for index, upload in enumerate(files):
            path = await save_upload(upload, job_dir, prefix=f"{index:03d}_")
            ensure_extension(path, {".pdf"}, "PDF Birleştir")
            total_bytes += path.stat().st_size
            if total_bytes > MAX_TOTAL_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Toplam yükleme boyutu güvenlik sınırını aşıyor.")
            saved.append(path)
        output_path = job_dir / "birlesik.pdf"
        await run_in_threadpool(merge_pdfs, saved, output_path)
        return build_file_response(output_path, "birlesik.pdf", "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Birleştirme hatası: {exc}") from exc


@router.post("/split")
async def split_endpoint(
    file: UploadFile = File(...),
    mode: str = Form("ranges"),
    ranges: str = Form("1"),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Böl")
        output_dir = job_dir / "out"
        output_dir.mkdir(exist_ok=True)
        out_path, download_name, media_type = await run_in_threadpool(split_pdf, input_path, output_dir, mode, ranges)
        return build_file_response(out_path, download_name, media_type, job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Bölme hatası: {exc}") from exc


@router.post("/protect")
async def protect_endpoint(
    file: UploadFile = File(...),
    user_password: str = Form(...),
    owner_password: str = Form(""),
    allow_print: bool = Form(True),
    allow_copy: bool = Form(False),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Koru")
        output_path = job_dir / f"{input_path.stem}_korumali.pdf"
        await run_in_threadpool(
            protect_pdf,
            input_path,
            output_path,
            user_password,
            owner_password or None,
            allow_print,
            allow_copy,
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
        raise HTTPException(status_code=500, detail=f"Şifreleme hatası: {exc}") from exc


@router.post("/unlock")
async def unlock_endpoint(
    file: UploadFile = File(...),
    password: str = Form(...),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Kilidini Aç")
        output_path = job_dir / f"{input_path.stem}_kilitsiz.pdf"
        await run_in_threadpool(unlock_pdf, input_path, output_path, password)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Kilit açma hatası: {exc}") from exc


@router.post("/redact")
async def redact_endpoint(
    file: UploadFile = File(...),
    keywords: str = Form(""),
    areas: str = Form(""),
    case_sensitive: bool = Form(False),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "PDF Sansürle")
        keyword_list = [item.strip() for item in keywords.replace("\n", ",").split(",") if item.strip()]
        area_list: list[dict] = []
        if areas.strip():
            parsed = json.loads(areas)
            if not isinstance(parsed, list):
                raise ValueError("Alan verisi bir JSON dizisi olmalıdır.")
            area_list = parsed
        output_path = job_dir / f"{input_path.stem}_sansurlu.pdf"
        _, redacted_count = await run_in_threadpool(
            redact_pdf,
            input_path,
            output_path,
            keyword_list,
            area_list,
            case_sensitive,
        )
        return build_file_response(
            output_path,
            output_path.name,
            "application/pdf",
            job_dir,
            headers={"X-Doxweld-Count": str(redacted_count)},
        )
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except json.JSONDecodeError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail="Sansür alanları geçerli JSON formatında değil.") from exc
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Sansürleme hatası: {exc}") from exc


@router.post("/organize")
async def organize_endpoint(
    file: UploadFile = File(...),
    plan: str = Form(...),
):
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(file, job_dir)
        ensure_extension(input_path, {".pdf"}, "Sayfaları Düzenle")
        parsed = json.loads(plan)
        if not isinstance(parsed, list):
            raise ValueError("Sayfa düzenleme planı bir JSON dizisi olmalıdır.")
        output_path = job_dir / f"{input_path.stem}_duzenlenmis.pdf"
        await run_in_threadpool(organize_pdf, input_path, output_path, parsed)
        return build_file_response(output_path, output_path.name, "application/pdf", job_dir)
    except HTTPException:
        cleanup_dir(job_dir)
        raise
    except json.JSONDecodeError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail="Sayfa planı geçerli JSON formatında değil.") from exc
    except ValueError as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cleanup_dir(job_dir)
        raise HTTPException(status_code=500, detail=f"Sayfa düzenleme hatası: {exc}") from exc
