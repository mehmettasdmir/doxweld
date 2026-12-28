from functools import lru_cache
import io
import re
from pathlib import Path
import pymupdf as fitz
from PIL import Image
from backend.core.file_utils import (
    ensure_not_encrypted,
    get_unicode_font_path,
    parse_page_spec,
)

_HEX_COLOR_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
_METADATA_KEYS = (
    "title",
    "author",
    "subject",
    "keywords",
    "creator",
    "producer",
    "creationDate",
    "modDate",
)


@lru_cache(maxsize=1)
def _load_unicode_font() -> fitz.Font:
    font_path = get_unicode_font_path()
    if font_path:
        try:
            return fitz.Font(fontfile=font_path)
        except Exception:
            pass
    return fitz.Font("helv")


def _parse_hex_rgb(hex_color: str, fallback: tuple[float, float, float] = (0.39, 0.45, 0.55)) -> tuple[float, float, float]:
    match = _HEX_COLOR_RE.match((hex_color or "").strip())
    if not match:
        return fallback
    value = match.group(1)
    return (
        int(value[0:2], 16) / 255.0,
        int(value[2:4], 16) / 255.0,
        int(value[4:6], 16) / 255.0,
    )


def sign_pdf(
    input_path: Path,
    output_path: Path,
    signature_bytes: bytes,
    page_num: int = 1,
    x: float = 0.65,
    y: float = 0.78,
    width_ratio: float = 0.25,
) -> Path:
    if not signature_bytes:
        raise ValueError("İmza görseli boş olamaz.")
    try:
        with Image.open(io.BytesIO(signature_bytes)) as img:
            img.load()
            rgba = img.convert("RGBA")
            img_w, img_h = rgba.size
            if img_w <= 0 or img_h <= 0:
                raise ValueError("Geçersiz imza görseli boyutu.")
            buf = io.BytesIO()
            rgba.save(buf, format="PNG")
            png_bytes = buf.getvalue()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"İmza görseli okunamadı: {exc}") from exc

    ratio_x = max(0.0, min(float(x), 0.95))
    ratio_y = max(0.0, min(float(y), 0.95))
    ratio_w = max(0.05, min(float(width_ratio), 0.90))
    aspect = float(img_h) / max(float(img_w), 1.0)

    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF İmzala")
        total = len(doc)
        if total == 0:
            raise ValueError("Belgede hiç sayfa bulunamadı.")
        if page_num == 0:
            target_indices = list(range(total))
        elif 1 <= page_num <= total:
            target_indices = [page_num - 1]
        else:
            raise ValueError(f"Sayfa numarası sınır dışında (1-{total}): {page_num}")

        for idx in target_indices:
            page = doc[idx]
            rect = page.rect
            sig_w = rect.width * ratio_w
            sig_h = sig_w * aspect
            if sig_h > rect.height * 0.9:
                sig_h = rect.height * 0.9
                sig_w = sig_h / max(aspect, 0.01)
            x0 = rect.x0 + rect.width * ratio_x
            y0 = rect.y0 + rect.height * ratio_y
            if x0 + sig_w > rect.x1:
                x0 = max(rect.x0, rect.x1 - sig_w)
            if y0 + sig_h > rect.y1:
                y0 = max(rect.y0, rect.y1 - sig_h)
            target_rect = fitz.Rect(x0, y0, x0 + sig_w, y0 + sig_h)
            page_rot = int(page.rotation or 0) % 360
            if page_rot != 0:
                target_rect = (target_rect * page.derotation_matrix).normalize()
            page.insert_image(
                target_rect,
                stream=png_bytes,
                rotate=page_rot,
                keep_proportion=True,
                overlay=True,
            )

        doc.save(output_path, garbage=3, deflate=True)
    return output_path


def add_watermark_pdf(
    input_path: Path,
    output_path: Path,
    text: str,
    position: str = "center",
    opacity: float = 0.22,
    font_size: int = 48,
    angle: int = 45,
    color: str = "#64748b",
    pages_spec: str = "all",
) -> Path:
    label = (text or "").strip()
    if not label:
        raise ValueError("Filigran metni boş olamaz.")

    safe_opacity = max(0.05, min(float(opacity), 1.0))
    safe_size = max(10, min(int(font_size), 140))
    safe_angle = max(-90, min(int(angle), 90))
    rgb = _parse_hex_rgb(color, (0.39, 0.45, 0.55))
    pos = (position or "center").strip().lower()
    font = _load_unicode_font()

    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "Filigran Ekle")
        indices = parse_page_spec(pages_spec or "all", len(doc))
        text_width = font.text_length(label, fontsize=safe_size)

        for idx in indices:
            page = doc[idx]
            rect = page.rect
            page_rot = int(page.rotation or 0) % 360
            derot = page.derotation_matrix
            tw = fitz.TextWriter(rect, opacity=safe_opacity, color=rgb)
            if pos == "tile":
                tile_size = max(10, min(safe_size, 42))
                tile_width = font.text_length(label, fontsize=tile_size)
                pivot_v = fitz.Point((rect.x0 + rect.x1) / 2.0, (rect.y0 + rect.y1) / 2.0)
                pivot_u = pivot_v * derot if page_rot != 0 else pivot_v
                for row in range(3):
                    for col in range(3):
                        cx = rect.x0 + rect.width * ((col + 0.5) / 3.0)
                        cy = rect.y0 + rect.height * ((row + 0.5) / 3.0)
                        dx = cx - tile_width / 2.0 - pivot_v.x
                        dy = cy + tile_size * 0.35 - pivot_v.y
                        tw.append((pivot_u.x + dx, pivot_u.y + dy), label, font=font, fontsize=tile_size)
                tw.write_text(page, morph=(pivot_u, fitz.Matrix(safe_angle + page_rot)), overlay=True)
            elif pos in ("top-left", "top-right", "bottom-left", "bottom-right"):
                margin = 28.0
                if "left" in pos:
                    px = rect.x0 + margin
                else:
                    px = max(rect.x0 + margin, rect.x1 - margin - text_width)
                if "top" in pos:
                    py = rect.y0 + margin + safe_size * 0.85
                else:
                    py = rect.y1 - margin
                pt_u = fitz.Point(px, py) * derot if page_rot != 0 else fitz.Point(px, py)
                tw.append(pt_u, label, font=font, fontsize=safe_size)
                if page_rot != 0:
                    tw.write_text(page, morph=(pt_u, fitz.Matrix(page_rot)), overlay=True)
                else:
                    tw.write_text(page, overlay=True)
            else:
                cx = (rect.x0 + rect.x1) / 2.0
                cy = (rect.y0 + rect.y1) / 2.0
                pivot_v = fitz.Point(cx, cy)
                pivot_u = pivot_v * derot if page_rot != 0 else pivot_v
                tw.append(
                    (pivot_u.x - text_width / 2.0, pivot_u.y + safe_size * 0.35),
                    label,
                    font=font,
                    fontsize=safe_size,
                )
                tw.write_text(page, morph=(pivot_u, fitz.Matrix(safe_angle + page_rot)), overlay=True)

        doc.save(output_path, garbage=3, deflate=True)
    return output_path


def add_page_numbers_pdf(
    input_path: Path,
    output_path: Path,
    position: str = "bottom-center",
    format_template: str = "{n} / {total}",
    start_number: int = 1,
    font_size: int = 10,
    margin: int = 24,
    color: str = "#334155",
    pages_spec: str = "all",
) -> Path:
    start_num = int(start_number)
    if start_num < 1:
        raise ValueError("Başlangıç sayfa numarası en az 1 olmalıdır.")

    safe_size = max(6, min(int(font_size), 32))
    safe_margin = max(10, min(int(margin), 96))
    rgb = _parse_hex_rgb(color, (0.2, 0.25, 0.33))
    pos = (position or "bottom-center").strip().lower()
    template = (format_template or "{n} / {total}").strip() or "{n} / {total}"
    font = _load_unicode_font()

    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "Sayfa Numarası Ekle")
        total = len(doc)
        indices = parse_page_spec(pages_spec or "all", total)
        display_total = start_num + total - 1

        for idx in indices:
            page = doc[idx]
            rect = page.rect
            display_n = start_num + idx
            label = template.replace("{n}", str(display_n)).replace("{total}", str(display_total))
            text_width = font.text_length(label, fontsize=safe_size)

            if pos.endswith("left"):
                px = rect.x0 + safe_margin
            elif pos.endswith("right"):
                px = max(rect.x0 + safe_margin, rect.x1 - safe_margin - text_width)
            else:
                px = (rect.x0 + rect.x1 - text_width) / 2.0

            if pos.startswith("top"):
                py = rect.y0 + safe_margin + safe_size * 0.85
            else:
                py = rect.y1 - safe_margin

            page_rot = int(page.rotation or 0) % 360
            pt_u = fitz.Point(px, py) * page.derotation_matrix if page_rot != 0 else fitz.Point(px, py)
            tw = fitz.TextWriter(rect, color=rgb)
            tw.append(pt_u, label, font=font, fontsize=safe_size)
            if page_rot != 0:
                tw.write_text(page, morph=(pt_u, fitz.Matrix(page_rot)), overlay=True)
            else:
                tw.write_text(page, overlay=True)

        doc.save(output_path, garbage=3, deflate=True)
    return output_path


def clean_metadata_pdf(input_path: Path, output_path: Path) -> tuple[Path, int]:
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "Metadata Temizle")
        meta = doc.metadata or {}
        removed_count = sum(1 for key in _METADATA_KEYS if str(meta.get(key) or "").strip())
        if doc.get_xml_metadata():
            removed_count += 1
        doc.set_metadata({})
        doc.del_xml_metadata()
        doc.save(output_path, garbage=4, deflate=True, clean=True)
    return output_path, removed_count
