from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from backend.core.exceptions import ExternalToolMissingError
from backend.core.file_utils import (
    build_file_response,
    cleanup_dir,
    create_job_dir,
    ensure_extension,
    map_service_error,
    save_upload,
)
from backend.services.office_to_pdf import OFFICE_FORMATS, convert_office_to_pdf

router = APIRouter(prefix="/api/office-to-pdf", tags=["office-to-pdf"])


async def _handle_office_conversion(upload: UploadFile, format_key: str):
    spec = OFFICE_FORMATS[format_key]
    job_dir = create_job_dir()
    try:
        input_path = await save_upload(upload, job_dir)
        ensure_extension(input_path, spec["extensions"], spec["label"])
        out_dir = job_dir / "out"
        out_dir.mkdir(exist_ok=True)
        output_path, notice = await run_in_threadpool(convert_office_to_pdf, input_path, out_dir, spec["label"])
        headers = {"X-Doxweld-Notice": notice} if notice else None
        return build_file_response(
            output_path,
            f"{input_path.stem}.pdf",
            "application/pdf",
            job_dir,
            headers=headers,
        )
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
        raise map_service_error(exc, f"{spec['label']} hatası") from exc


@router.post("/word")
async def word_to_pdf_endpoint(file: UploadFile = File(...)):
    return await _handle_office_conversion(file, "word")


@router.post("/excel")
async def excel_to_pdf_endpoint(file: UploadFile = File(...)):
    return await _handle_office_conversion(file, "excel")


@router.post("/powerpoint")
async def powerpoint_to_pdf_endpoint(file: UploadFile = File(...)):
    return await _handle_office_conversion(file, "powerpoint")


@router.post("/openoffice")
async def openoffice_to_pdf_endpoint(file: UploadFile = File(...)):
    return await _handle_office_conversion(file, "openoffice")


@router.post("/publisher")
async def publisher_to_pdf_endpoint(file: UploadFile = File(...)):
    return await _handle_office_conversion(file, "publisher")


@router.post("/iwork")
async def iwork_to_pdf_endpoint(file: UploadFile = File(...)):
    return await _handle_office_conversion(file, "iwork")
