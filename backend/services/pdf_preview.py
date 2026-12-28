import base64
from pathlib import Path
import pymupdf as fitz
from backend.core.file_utils import ensure_not_encrypted


def _render_page_jpeg_data_url(page: fitz.Page, target_width: int, quality: int) -> str:
    rect = page.rect
    scale = float(target_width) / max(float(rect.width), 1.0)
    scale = max(0.1, min(scale, 2.5))
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    jpg_bytes = pix.tobytes("jpeg", jpg_quality=quality)
    encoded = base64.b64encode(jpg_bytes).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def render_pdf_thumbnails(
    input_path: Path,
    start: int = 1,
    limit: int = 36,
    width: int = 200,
) -> dict:
    clamped_width = max(80, min(int(width), 360))
    clamped_limit = max(1, min(int(limit), 60))
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF önizleme")
        total = len(doc)
        if total == 0:
            return {"total_pages": 0, "start": 1, "items": []}
        clamped_start = max(1, min(int(start), total))
        end_index = min(total, clamped_start - 1 + clamped_limit)
        items: list[dict] = []
        for idx in range(clamped_start - 1, end_index):
            page = doc[idx]
            rect = page.rect
            items.append(
                {
                    "page": idx + 1,
                    "width": round(float(rect.width), 2),
                    "height": round(float(rect.height), 2),
                    "rotation": int(page.rotation or 0),
                    "data_url": _render_page_jpeg_data_url(page, clamped_width, 72),
                }
            )
    return {"total_pages": total, "start": clamped_start, "items": items}


def render_pdf_page(
    input_path: Path,
    page: int = 1,
    width: int = 900,
) -> dict:
    clamped_width = max(200, min(int(width), 1400))
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF önizleme")
        total = len(doc)
        if total == 0:
            raise ValueError("Belgede hiç sayfa bulunamadı.")
        page_num = int(page)
        if page_num < 1 or page_num > total:
            raise ValueError(f"Sayfa numarası sınır dışında (1-{total}): {page_num}")
        pdf_page = doc[page_num - 1]
        rect = pdf_page.rect
        return {
            "page": page_num,
            "total_pages": total,
            "width": round(float(rect.width), 2),
            "height": round(float(rect.height), 2),
            "rotation": int(pdf_page.rotation or 0),
            "data_url": _render_page_jpeg_data_url(pdf_page, clamped_width, 82),
        }
