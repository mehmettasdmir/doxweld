import html
import io
import re
from pathlib import Path
import pymupdf as fitz
from PIL import Image
from pptx import Presentation
from pptx.enum.dml import MSO_COLOR_TYPE, MSO_FILL
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from backend.core.file_utils import validate_zip_limits

_EMU_PER_PT = 12700.0
_MAX_GROUP_DEPTH = 20
_HEX_RE = re.compile(r"^[0-9a-fA-F]{6}$")
_ALIGN_MAP = {
    PP_ALIGN.CENTER: "center",
    PP_ALIGN.RIGHT: "right",
    PP_ALIGN.JUSTIFY: "justify",
    PP_ALIGN.DISTRIBUTE: "justify",
}
_DRAWING_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _rgb_tuple_from_color(color_obj) -> tuple[float, float, float] | None:
    try:
        if color_obj is None or color_obj.type != MSO_COLOR_TYPE.RGB:
            return None
        rgb = color_obj.rgb
        if rgb is None:
            return None
        return (rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    except Exception:
        return None


def _rgb_hex_from_color(color_obj) -> str | None:
    try:
        if color_obj is None or color_obj.type != MSO_COLOR_TYPE.RGB:
            return None
        hex_str = str(color_obj.rgb or "").strip()
        if _HEX_RE.match(hex_str):
            return f"#{hex_str}"
    except Exception:
        return None
    return None


def _normalize_image_bytes(blob: bytes) -> bytes | None:
    try:
        with Image.open(io.BytesIO(blob)) as img:
            img.load()
            if img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGBA" if "A" in img.mode or img.mode == "P" else "RGB")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue()
    except Exception:
        return None


def _shape_has_bullet(paragraph) -> bool:
    if (paragraph.level or 0) > 0:
        return True
    p_elem = getattr(paragraph, "_p", None)
    if p_elem is None:
        return False
    p_pr = p_elem.find(f"{{{_DRAWING_NS}}}pPr")
    if p_pr is None:
        return False
    return p_pr.find(f"{{{_DRAWING_NS}}}buChar") is not None


def _render_text_frame_html(text_frame) -> str:
    blocks: list[str] = []
    for paragraph in text_frame.paragraphs:
        align = _ALIGN_MAP.get(paragraph.alignment)
        styles: list[str] = ["margin:0 0 3pt 0", "line-height:1.25"]
        if align:
            styles.append(f"text-align:{align}")
        level = max(0, min(paragraph.level or 0, 5))
        if level > 0:
            styles.append(f"margin-left:{level * 12}pt")
        runs_html: list[str] = []
        for run in paragraph.runs:
            raw = run.text or ""
            if not raw:
                continue
            escaped = html.escape(raw).replace("\n", "<br/>")
            run_styles: list[str] = []
            font = run.font
            if font is not None:
                try:
                    if font.size is not None and font.size.pt is not None:
                        pt = max(6.0, min(72.0, float(font.size.pt)))
                        run_styles.append(f"font-size:{pt:.1f}pt")
                except Exception:
                    pass
                hex_color = _rgb_hex_from_color(getattr(font, "color", None))
                if hex_color:
                    run_styles.append(f"color:{hex_color}")
                if font.bold:
                    escaped = f"<strong>{escaped}</strong>"
                if font.italic:
                    escaped = f"<em>{escaped}</em>"
                if font.underline:
                    escaped = f"<u>{escaped}</u>"
            if run_styles:
                escaped = f"<span style='{';'.join(run_styles)}'>{escaped}</span>"
            runs_html.append(escaped)
        content = "".join(runs_html) if runs_html else html.escape(paragraph.text or "").replace("\n", "<br/>")
        if not content.strip():
            continue
        if _shape_has_bullet(paragraph):
            content = f"• {content}"
        blocks.append(f"<p style='{';'.join(styles)}'>{content}</p>")
    return "".join(blocks)


def _render_slide_table_html(table) -> str:
    rows_html: list[str] = ["<table style='width:100%;border-collapse:collapse;font-size:8.5pt'>"]
    for row_idx, row in enumerate(table.rows):
        rows_html.append("<tr>")
        tag = "th" if row_idx == 0 else "td"
        for cell in row.cells:
            styles: list[str] = ["border:0.5pt solid #cbd5e1", "padding:2pt 4pt", "vertical-align:top"]
            try:
                if cell.fill.type == MSO_FILL.SOLID:
                    bg = _rgb_hex_from_color(cell.fill.fore_color)
                    if bg:
                        styles.append(f"background-color:{bg}")
            except Exception:
                pass
            inner = _render_text_frame_html(cell.text_frame) if cell.text_frame else html.escape(cell.text or "")
            rows_html.append(f"<{tag} style='{';'.join(styles)}'>{inner}</{tag}>")
        rows_html.append("</tr>")
    rows_html.append("</table>")
    return "".join(rows_html)


def _map_rect(
    shape,
    transform: tuple[float, float, float, float],
    page_w: float,
    page_h: float,
) -> fitz.Rect | None:
    tx, ty, sx, sy = transform
    try:
        left = float(shape.left or 0)
        top = float(shape.top or 0)
        width = float(shape.width or 0)
        height = float(shape.height or 0)
    except Exception:
        return None
    if width <= 0 or height <= 0:
        return None
    x0 = (tx + left * sx) / _EMU_PER_PT
    y0 = (ty + top * sy) / _EMU_PER_PT
    x1 = x0 + (width * sx) / _EMU_PER_PT
    y1 = y0 + (height * sy) / _EMU_PER_PT
    x0 = max(0.0, min(page_w, x0))
    y0 = max(0.0, min(page_h, y0))
    x1 = max(0.0, min(page_w, x1))
    y1 = max(0.0, min(page_h, y1))
    if x1 - x0 < 1.0 or y1 - y0 < 1.0:
        return None
    return fitz.Rect(x0, y0, x1, y1)


def _group_child_transform(group_shape, parent_transform: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    ptx, pty, psx, psy = parent_transform
    gx = float(group_shape.left or 0)
    gy = float(group_shape.top or 0)
    gw = float(group_shape.width or 0)
    gh = float(group_shape.height or 0)
    sp = group_shape._element
    xfrm = sp.find(f".//{{{_DRAWING_NS}}}xfrm")
    if xfrm is not None:
        ch_off = xfrm.find(f"{{{_DRAWING_NS}}}chOff")
        ch_ext = xfrm.find(f"{{{_DRAWING_NS}}}chExt")
        if ch_off is not None and ch_ext is not None:
            try:
                cx = float(ch_off.attrib.get("x", 0))
                cy = float(ch_off.attrib.get("y", 0))
                cw = float(ch_ext.attrib.get("cx", 0))
                ch = float(ch_ext.attrib.get("cy", 0))
                if cw > 0 and ch > 0 and gw > 0 and gh > 0:
                    sx = psx * (gw / cw)
                    sy = psy * (gh / ch)
                    tx = ptx + gx * psx - cx * sx
                    ty = pty + gy * psy - cy * sy
                    return (tx, ty, sx, sy)
            except ValueError:
                pass
    return (ptx + gx * psx, pty + gy * psy, psx, psy)


def _render_shape(
    page: fitz.Page,
    shape,
    transform: tuple[float, float, float, float],
    page_w: float,
    page_h: float,
    font_css: str,
    archive: fitz.Archive | None,
    depth: int = 0,
) -> None:
    if depth > _MAX_GROUP_DEPTH:
        return
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        child_tf = _group_child_transform(shape, transform)
        for child in shape.shapes:
            _render_shape(page, child, child_tf, page_w, page_h, font_css, archive, depth=depth + 1)
        return

    rect = _map_rect(shape, transform, page_w, page_h)
    if rect is None:
        return

    is_picture = shape.shape_type == MSO_SHAPE_TYPE.PICTURE
    if is_picture:
        try:
            blob = shape.image.blob
            png_bytes = _normalize_image_bytes(blob)
            if png_bytes:
                page.insert_image(rect, stream=png_bytes, keep_proportion=True)
        except Exception:
            pass
        return

    if shape.has_table:
        table_html = _render_slide_table_html(shape.table)
        page.insert_htmlbox(rect, table_html, css=font_css, archive=archive, scale_low=0)
        return

    fill_rgb = None
    line_rgb = None
    try:
        if shape.fill.type == MSO_FILL.SOLID:
            fill_rgb = _rgb_tuple_from_color(shape.fill.fore_color)
    except Exception:
        pass
    try:
        if shape.line.fill.type == MSO_FILL.SOLID:
            line_rgb = _rgb_tuple_from_color(shape.line.color)
    except Exception:
        pass
    if fill_rgb is not None or line_rgb is not None:
        page.draw_rect(rect, color=line_rgb, fill=fill_rgb, width=0.75)

    if shape.has_text_frame:
        body_html = _render_text_frame_html(shape.text_frame)
        if body_html:
            pad_rect = fitz.Rect(rect.x0 + 2, rect.y0 + 1, max(rect.x0 + 3, rect.x1 - 2), max(rect.y0 + 2, rect.y1 - 1))
            page.insert_htmlbox(pad_rect, body_html, css=font_css, archive=archive, scale_low=0)


def pptx_to_pdf(input_path: Path, output_path: Path, font_css_fn) -> Path:
    validate_zip_limits(input_path)
    try:
        prs = Presentation(str(input_path))
    except Exception as exc:
        raise ValueError(f"PowerPoint dosyası okunamadı veya bozuk: {exc}") from exc

    page_w = float(prs.slide_width or 9144000) / _EMU_PER_PT
    page_h = float(prs.slide_height or 6858000) / _EMU_PER_PT
    font_css, archive = font_css_fn()

    pdf_doc = fitz.open()
    try:
        if len(prs.slides) == 0:
            pdf_doc.new_page(width=page_w, height=page_h)
        for slide in prs.slides:
            page = pdf_doc.new_page(width=page_w, height=page_h)
            bg_rgb = None
            try:
                if slide.background.fill.type == MSO_FILL.SOLID:
                    bg_rgb = _rgb_tuple_from_color(slide.background.fill.fore_color)
            except Exception:
                pass
            if bg_rgb is not None:
                page.draw_rect(fitz.Rect(0, 0, page_w, page_h), color=None, fill=bg_rgb)
            identity = (0.0, 0.0, 1.0, 1.0)
            for shape in slide.shapes:
                _render_shape(page, shape, identity, page_w, page_h, font_css, archive)
        pdf_doc.save(str(output_path), deflate=True, garbage=3)
    finally:
        pdf_doc.close()

    return output_path
