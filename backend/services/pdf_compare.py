import base64
import difflib
import io
import math
from pathlib import Path
import pymupdf as fitz
from PIL import Image, ImageChops
from backend.core.file_utils import (
    MAX_PIXMAP_PIXELS,
    ensure_not_encrypted,
    get_unicode_font_path,
)

MAX_COMPARE_PAGES = 50
MAX_PREVIEW_PAGES = 20
_MAX_DIFF_LINES = 40
_MAX_DIFF_CHARS = 30_000
_MAX_DIFF_SOURCE_LINES = 600


def _render_page_rgb(page: fitz.Page, dpi: int = 100) -> Image.Image:
    rect = page.rect
    scale = dpi / 72.0
    est_pixels = (rect.width * scale) * (rect.height * scale)
    if est_pixels > MAX_PIXMAP_PIXELS and est_pixels > 0:
        scale *= math.sqrt(MAX_PIXMAP_PIXELS / est_pixels)
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False)
    return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)


def _blank_canvas(width: int, height: int) -> Image.Image:
    return Image.new("RGB", (max(width, 1), max(height, 1)), (255, 255, 255))


def _fit_to_canvas(img: Image.Image, width: int, height: int) -> Image.Image:
    if img.size == (width, height):
        return img
    canvas = _blank_canvas(width, height)
    canvas.paste(img, (0, 0))
    return canvas


def _image_to_data_url(img: Image.Image, max_width: int = 760) -> str:
    work = img
    if img.width > max_width:
        ratio = max_width / float(img.width)
        work = img.resize((max_width, max(1, int(img.height * ratio))), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    work.save(buf, format="JPEG", quality=78, optimize=True)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _compute_text_diff(text_a: str, text_b: str) -> tuple[float, list[str], list[str]]:
    norm_a = "\n".join(line.strip() for line in (text_a or "").splitlines() if line.strip())[:_MAX_DIFF_CHARS]
    norm_b = "\n".join(line.strip() for line in (text_b or "").splitlines() if line.strip())[:_MAX_DIFF_CHARS]
    if norm_a == norm_b:
        return 100.0, [], []
    similarity = difflib.SequenceMatcher(None, norm_a, norm_b).ratio() * 100.0
    lines_a = norm_a.splitlines()[:_MAX_DIFF_SOURCE_LINES]
    lines_b = norm_b.splitlines()[:_MAX_DIFF_SOURCE_LINES]
    added: list[str] = []
    removed: list[str] = []
    for line in difflib.ndiff(lines_a, lines_b):
        if line.startswith("+ ") and len(added) < _MAX_DIFF_LINES:
            added.append(line[2:])
        elif line.startswith("- ") and len(removed) < _MAX_DIFF_LINES:
            removed.append(line[2:])
    return round(similarity, 1), added, removed


def _strip_internal_prefix(name: str) -> str:
    if len(name) > 2 and name[0] in ("a", "b") and name[1] == "_":
        return name[2:]
    return name


def _compute_page_diff(
    img_a: Image.Image | None,
    img_b: Image.Image | None,
    text_a: str,
    text_b: str,
) -> tuple[Image.Image, Image.Image, Image.Image, float, float, list[str], list[str], bool]:
    width = max(img_a.width if img_a else 1, img_b.width if img_b else 1)
    height = max(img_a.height if img_a else 1, img_b.height if img_b else 1)
    norm_a = _fit_to_canvas(img_a, width, height) if img_a else _blank_canvas(width, height)
    norm_b = _fit_to_canvas(img_b, width, height) if img_b else _blank_canvas(width, height)

    diff_gray = ImageChops.difference(norm_a, norm_b).convert("L")
    mask = diff_gray.point(lambda p: 255 if p > 22 else 0)
    hist = mask.histogram()
    changed_pixels = hist[255] if len(hist) > 255 else 0
    total_pixels = max(width * height, 1)
    pixel_diff_pct = round((changed_pixels / total_pixels) * 100.0, 2)

    soft_base = Image.blend(norm_b, _blank_canvas(width, height), 0.35)
    red_layer = Image.new("RGB", (width, height), (220, 38, 38))
    diff_img = Image.composite(red_layer, soft_base, mask)

    text_sim, added, removed = _compute_text_diff(text_a, text_b)
    if img_a is None or img_b is None:
        changed = True
    else:
        changed = pixel_diff_pct > 0.05 or bool(added) or bool(removed)
    return norm_a, norm_b, diff_img, pixel_diff_pct, text_sim, added, removed, changed


def compare_pdfs_preview(path_a: Path, path_b: Path) -> dict:
    with fitz.open(path_a) as doc_a, fitz.open(path_b) as doc_b:
        ensure_not_encrypted(doc_a, "PDF Karşılaştır")
        ensure_not_encrypted(doc_b, "PDF Karşılaştır")
        pages_a = len(doc_a)
        pages_b = len(doc_b)
        total_pages = max(pages_a, pages_b)
        if total_pages == 0:
            raise ValueError("Karşılaştırılacak sayfa bulunamadı.")
        if total_pages > MAX_COMPARE_PAGES:
            raise ValueError(f"Karşılaştırma en fazla {MAX_COMPARE_PAGES} sayfa destekler.")

        preview_pages: list[dict] = []
        changed_pages = 0
        sim_values: list[float] = []
        for idx in range(total_pages):
            img_a = _render_page_rgb(doc_a[idx], dpi=90) if idx < pages_a else None
            img_b = _render_page_rgb(doc_b[idx], dpi=90) if idx < pages_b else None
            text_a = doc_a[idx].get_text() if idx < pages_a else ""
            text_b = doc_b[idx].get_text() if idx < pages_b else ""
            norm_a, norm_b, diff_img, pixel_diff_pct, text_sim, added, removed, changed = _compute_page_diff(
                img_a,
                img_b,
                text_a,
                text_b,
            )
            if changed:
                changed_pages += 1
            pixel_sim = round(max(0.0, min(100.0, 100.0 - pixel_diff_pct)), 1)
            page_sim = pixel_sim if (img_a is None or img_b is None) else (min(text_sim, pixel_sim) if (text_a.strip() or text_b.strip()) else pixel_sim)
            sim_values.append(page_sim)
            if idx < MAX_PREVIEW_PAGES:
                preview_pages.append(
                    {
                        "page": idx + 1,
                        "changed": changed,
                        "similarity_pct": page_sim,
                        "pixel_diff_pct": pixel_diff_pct,
                        "added_lines": added,
                        "removed_lines": removed,
                        "image_a": _image_to_data_url(norm_a),
                        "image_b": _image_to_data_url(norm_b),
                        "image_diff": _image_to_data_url(diff_img),
                    }
                )

        avg_sim = round(sum(sim_values) / max(len(sim_values), 1), 1)
        return {
            "pages_a": pages_a,
            "pages_b": pages_b,
            "total_pages": total_pages,
            "changed_pages": changed_pages,
            "identical_pages": total_pages - changed_pages,
            "similarity_pct": avg_sim,
            "truncated": total_pages > MAX_PREVIEW_PAGES,
            "pages": preview_pages,
        }


def _pil_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _load_report_font() -> fitz.Font:
    font_path = get_unicode_font_path()
    if font_path:
        try:
            return fitz.Font(fontfile=font_path)
        except Exception:
            pass
    return fitz.Font("helv")


def compare_pdfs_report(path_a: Path, path_b: Path, output_path: Path) -> tuple[Path, int]:
    font = _load_report_font()
    with fitz.open(path_a) as doc_a, fitz.open(path_b) as doc_b, fitz.open() as out:
        ensure_not_encrypted(doc_a, "PDF Karşılaştır")
        ensure_not_encrypted(doc_b, "PDF Karşılaştır")
        pages_a = len(doc_a)
        pages_b = len(doc_b)
        total_pages = max(pages_a, pages_b)
        if total_pages == 0:
            raise ValueError("Karşılaştırılacak sayfa bulunamadı.")
        if total_pages > MAX_COMPARE_PAGES:
            raise ValueError(f"Karşılaştırma raporu en fazla {MAX_COMPARE_PAGES} sayfa destekler.")

        summary_page = out.new_page(width=842, height=595)
        changed_pages = 0
        page_entries: list[tuple[int, Image.Image, Image.Image, Image.Image, float, list[str], list[str], bool]] = []
        for idx in range(total_pages):
            img_a = _render_page_rgb(doc_a[idx], dpi=110) if idx < pages_a else None
            img_b = _render_page_rgb(doc_b[idx], dpi=110) if idx < pages_b else None
            text_a = doc_a[idx].get_text() if idx < pages_a else ""
            text_b = doc_b[idx].get_text() if idx < pages_b else ""
            norm_a, norm_b, diff_img, pixel_diff_pct, _, added, removed, changed = _compute_page_diff(
                img_a,
                img_b,
                text_a,
                text_b,
            )
            if changed:
                changed_pages += 1
            page_entries.append((idx + 1, norm_a, norm_b, diff_img, pixel_diff_pct, added, removed, changed))

        tw = fitz.TextWriter(summary_page.rect)
        tw.append((42, 68), "Doxweld PDF Karşılaştırma Raporu", font=font, fontsize=22)
        tw.append((42, 108), f"Belge A: {_strip_internal_prefix(path_a.name)} ({pages_a} sayfa)", font=font, fontsize=12)
        tw.append((42, 130), f"Belge B: {_strip_internal_prefix(path_b.name)} ({pages_b} sayfa)", font=font, fontsize=12)
        tw.append((42, 162), f"Toplam Sayfa: {total_pages}   |   Değişen: {changed_pages}   |   Aynı: {total_pages - changed_pages}", font=font, fontsize=12)
        y = 204
        for pno, _, _, _, pixel_diff_pct, added, removed, changed in page_entries[:20]:
            state = f"Değişti (%{pixel_diff_pct}, +{len(added)} / -{len(removed)} satır)" if changed else "Aynı"
            tw.append((42, y), f"Sayfa {pno}: {state}", font=font, fontsize=10)
            y += 18
        if len(page_entries) > 20:
            tw.append((42, y + 6), f"... ve {len(page_entries) - 20} sayfa daha (tüm sayfalar aşağıdaki raporda yer alır).", font=font, fontsize=10)
        tw.write_text(summary_page)

        for pno, norm_a, norm_b, diff_img, pixel_diff_pct, added, removed, changed in page_entries:
            page = out.new_page(width=842, height=595)
            header = fitz.TextWriter(page.rect)
            status = f"Değişti (%{pixel_diff_pct})" if changed else "Değişiklik yok"
            header.append((28, 34), f"Sayfa {pno} / {total_pages} — {status}", font=font, fontsize=13)
            header.append((28, 56), "Belge A", font=font, fontsize=10)
            header.append((300, 56), "Belge B", font=font, fontsize=10)
            header.append((572, 56), "Görsel Fark", font=font, fontsize=10)
            header.write_text(page)

            box_w, box_h = 246, 370
            boxes = [
                (fitz.Rect(28, 66, 28 + box_w, 66 + box_h), norm_a),
                (fitz.Rect(300, 66, 300 + box_w, 66 + box_h), norm_b),
                (fitz.Rect(572, 66, 572 + box_w, 66 + box_h), diff_img),
            ]
            for rect, im in boxes:
                page.draw_rect(rect, color=(0.78, 0.8, 0.84), width=0.8)
                page.insert_image(rect, stream=_pil_to_png_bytes(im), keep_proportion=True)

            if added or removed:
                notes = fitz.TextWriter(page.rect)
                ny = 458
                for line in removed[:4]:
                    notes.append((28, ny), f"- {line[:115]}", font=font, fontsize=8.5)
                    ny += 13
                for line in added[:4]:
                    notes.append((28, ny), f"+ {line[:115]}", font=font, fontsize=8.5)
                    ny += 13
                notes.write_text(page, color=(0.15, 0.17, 0.2))

        out.save(output_path, garbage=3, deflate=True)
    return output_path, changed_pages
