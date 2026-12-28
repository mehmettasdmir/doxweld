from pathlib import Path
import pymupdf as fitz
from backend.core.file_utils import ensure_not_encrypted
from backend.services.pdf_enhance import _load_unicode_font, _parse_hex_rgb

MAX_ANNOTATIONS = 500
MAX_FORM_VALUES = 500


def _map_widget_type(widget) -> str | None:
    wtype = widget.field_type
    if wtype == fitz.PDF_WIDGET_TYPE_TEXT:
        return "text"
    if wtype == fitz.PDF_WIDGET_TYPE_CHECKBOX:
        return "checkbox"
    if wtype in (fitz.PDF_WIDGET_TYPE_COMBOBOX, fitz.PDF_WIDGET_TYPE_LISTBOX):
        return "choice"
    return None


def inspect_pdf_forms(input_path: Path) -> dict:
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Metin & Form")
        fields: list[dict] = []
        seen: set[str] = set()
        for page_idx, page in enumerate(doc):
            widgets = list(page.widgets() or [])
            for widget in widgets:
                mapped = _map_widget_type(widget)
                name = str(widget.field_name or "").strip()
                if not mapped or not name or name in seen:
                    continue
                seen.add(name)
                label = str(widget.field_label or name).strip() or name
                if mapped == "checkbox":
                    val: str | bool = bool(widget.field_value and str(widget.field_value).lower() not in ("off", "false", "0", ""))
                else:
                    val = str(widget.field_value or "")
                options = [str(opt) for opt in (widget.choice_values or [])] if mapped == "choice" else []
                fields.append(
                    {
                        "name": name,
                        "label": label,
                        "page": page_idx + 1,
                        "field_type": mapped,
                        "value": val,
                        "options": options,
                    }
                )
        return {"total_pages": len(doc), "fields": fields}


def _resolve_norm_rect(page: fitz.Page, x0: float, y0: float, x1: float, y1: float) -> fitz.Rect:
    rect = page.rect
    nx0 = max(0.0, min(float(x0), 1.0))
    ny0 = max(0.0, min(float(y0), 1.0))
    nx1 = max(0.0, min(float(x1), 1.0))
    ny1 = max(0.0, min(float(y1), 1.0))
    left, right = sorted((nx0, nx1))
    top, bottom = sorted((ny0, ny1))
    visual = fitz.Rect(
        rect.x0 + rect.width * left,
        rect.y0 + rect.height * top,
        rect.x0 + rect.width * right,
        rect.y0 + rect.height * bottom,
    )
    page_rot = int(page.rotation or 0) % 360
    if page_rot != 0:
        return (visual * page.derotation_matrix).normalize()
    return visual


def annotate_and_fill_pdf(
    input_path: Path,
    output_path: Path,
    annotations: list[dict] | None = None,
    form_values: dict | None = None,
    flatten_forms: bool = False,
) -> tuple[Path, int]:
    annots = annotations or []
    values = form_values or {}
    if not isinstance(annots, list):
        raise ValueError("Ek açıklamalar bir liste olmalıdır.")
    if not isinstance(values, dict):
        raise ValueError("Form değerleri bir nesne olmalıdır.")
    if len(annots) > MAX_ANNOTATIONS:
        raise ValueError(f"En fazla {MAX_ANNOTATIONS} ek açıklama eklenebilir.")
    if len(values) > MAX_FORM_VALUES:
        raise ValueError(f"En fazla {MAX_FORM_VALUES} form alanı güncellenebilir.")

    font = _load_unicode_font()
    applied = 0
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Metin & Form")
        total = len(doc)
        if total == 0:
            raise ValueError("Belgede hiç sayfa bulunamadı.")

        if values:
            for page in doc:
                for widget in list(page.widgets() or []):
                    name = str(widget.field_name or "").strip()
                    if not name or name not in values:
                        continue
                    mapped = _map_widget_type(widget)
                    if not mapped:
                        continue
                    raw_val = values[name]
                    if mapped == "checkbox":
                        widget.field_value = bool(raw_val)
                    else:
                        widget.field_value = str(raw_val if raw_val is not None else "")
                    widget.update()
                    applied += 1

        for item in annots:
            if not isinstance(item, dict):
                continue
            atype = str(item.get("type") or "").strip().lower()
            try:
                page_num = int(item.get("page") or 1)
            except (TypeError, ValueError):
                continue
            if page_num < 1 or page_num > total:
                continue
            page = doc[page_num - 1]
            rect = page.rect
            page_rot = int(page.rotation or 0) % 360
            rgb = _parse_hex_rgb(str(item.get("color") or "#1f5fbf"), (0.12, 0.37, 0.75))

            if atype == "text":
                text = str(item.get("text") or "").strip()
                if not text:
                    continue
                try:
                    raw_x = item.get("x")
                    raw_y = item.get("y")
                    raw_size = item.get("font_size")
                    nx = max(0.0, min(float(0.1 if raw_x is None else raw_x), 0.98))
                    ny = max(0.0, min(float(0.1 if raw_y is None else raw_y), 0.98))
                    font_size = max(8.0, min(float(14 if raw_size is None else raw_size), 72.0))
                except (TypeError, ValueError):
                    continue
                pt_v = fitz.Point(rect.x0 + rect.width * nx, rect.y0 + rect.height * ny + font_size * 0.85)
                pt_u = pt_v * page.derotation_matrix if page_rot != 0 else pt_v
                tw = fitz.TextWriter(rect, color=rgb)
                tw.append(pt_u, text, font=font, fontsize=font_size)
                if page_rot != 0:
                    tw.write_text(page, morph=(pt_u, fitz.Matrix(page_rot)), overlay=True)
                else:
                    tw.write_text(page, overlay=True)
                applied += 1
            elif atype == "highlight":
                try:
                    target = _resolve_norm_rect(
                        page,
                        item.get("x0", 0),
                        item.get("y0", 0),
                        item.get("x1", 0),
                        item.get("y1", 0),
                    )
                except (TypeError, ValueError):
                    continue
                if target.width < 2 or target.height < 2:
                    continue
                shape = page.new_shape()
                shape.draw_rect(target)
                shape.finish(color=None, fill=rgb, fill_opacity=0.35)
                shape.commit(overlay=True)
                applied += 1
            elif atype == "rect":
                try:
                    target = _resolve_norm_rect(
                        page,
                        item.get("x0", 0),
                        item.get("y0", 0),
                        item.get("x1", 0),
                        item.get("y1", 0),
                    )
                    raw_width = item.get("stroke_width")
                    stroke_w = max(1.0, min(float(2.0 if raw_width is None else raw_width), 8.0))
                except (TypeError, ValueError):
                    continue
                if target.width < 2 or target.height < 2:
                    continue
                shape = page.new_shape()
                shape.draw_rect(target)
                shape.finish(color=rgb, fill=None, width=stroke_w)
                shape.commit(overlay=True)
                applied += 1

        if flatten_forms:
            doc.bake(annots=False, widgets=True)

        doc.save(output_path, garbage=3, deflate=True)
    return output_path, applied
