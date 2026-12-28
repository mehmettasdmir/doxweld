import datetime
import html
import re
from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter
from backend.core.file_utils import validate_zip_limits

_MAX_ROWS = 2000
_MAX_COLS = 50
_MAX_SHEETS = 50
_HEX_RE = re.compile(r"^[0-9a-fA-F]{6}$")


def _extract_color_hex(color_obj) -> str | None:
    if color_obj is None:
        return None
    if getattr(color_obj, "type", None) != "rgb":
        return None
    raw = str(getattr(color_obj, "rgb", "") or "").strip()
    if len(raw) == 8:
        if raw[:2] == "00":
            return None
        raw = raw[2:]
    if _HEX_RE.match(raw):
        return f"#{raw}"
    return None


def _format_cell_value(value) -> tuple[str, bool]:
    if value is None:
        return "", False
    if isinstance(value, bool):
        return ("DOĞRU" if value else "YANLIŞ"), False
    if isinstance(value, datetime.datetime):
        if value.hour == 0 and value.minute == 0 and value.second == 0:
            return value.strftime("%Y-%m-%d"), False
        return value.strftime("%Y-%m-%d %H:%M"), False
    if isinstance(value, datetime.date):
        return value.strftime("%Y-%m-%d"), False
    if isinstance(value, int):
        return str(value), True
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value)), True
        return f"{round(value, 6):g}", True
    return str(value), False


def _render_sheet_html(ws, sheet_name: str) -> tuple[str, int]:
    max_r = min(ws.max_row or 0, _MAX_ROWS)
    max_c = min(ws.max_column or 0, _MAX_COLS)
    if max_r == 0 or max_c == 0:
        return "", 0

    merged_spans: dict[tuple[int, int], tuple[int, int]] = {}
    covered: set[tuple[int, int]] = set()
    active_r = 0
    active_c = 0

    for merged_range in ws.merged_cells.ranges:
        r1 = max(1, merged_range.min_row)
        c1 = max(1, merged_range.min_col)
        r2 = min(max_r, merged_range.max_row)
        c2 = min(max_c, merged_range.max_col)
        if r1 > r2 or c1 > c2:
            continue
        merged_spans[(r1, c1)] = (r2 - r1 + 1, c2 - c1 + 1)
        active_r = max(active_r, r2)
        active_c = max(active_c, c2)
        for rr in range(r1, r2 + 1):
            for cc in range(c1, c2 + 1):
                if rr != r1 or cc != c1:
                    covered.add((rr, cc))

    grid_cache: dict[tuple[int, int], tuple[str, bool, object]] = {}
    col_est: list[float] = [6.0] * (max_c + 1)

    for r in range(1, max_r + 1):
        for c in range(1, max_c + 1):
            cell = ws.cell(row=r, column=c)
            text, is_num = _format_cell_value(cell.value)
            if text:
                active_r = max(active_r, r)
                active_c = max(active_c, c)
                line_len = max((len(part) for part in text.splitlines()), default=len(text))
                if (r, c) not in merged_spans:
                    col_est[c] = max(col_est[c], min(42.0, float(line_len) + 2.0))
            grid_cache[(r, c)] = (text, is_num, cell)

    if active_r == 0 or active_c == 0:
        return "", 0

    raw_widths: list[float] = []
    for c in range(1, active_c + 1):
        dim = ws.column_dimensions.get(get_column_letter(c))
        width = getattr(dim, "width", None) if dim is not None else None
        if isinstance(width, (int, float)) and width > 0:
            raw_widths.append(max(6.0, min(42.0, float(width))))
        else:
            raw_widths.append(col_est[c])

    total_w = sum(raw_widths) or float(active_c)
    colgroup = [
        "<colgroup>",
        *(f"<col style='width:{(w / total_w) * 100.0:.2f}%' />" for w in raw_widths),
        "</colgroup>",
    ]

    parts: list[str] = [
        f"<div class='sheet-title'>{html.escape(sheet_name)}</div>",
        "<table style='table-layout:fixed;width:100%'>",
        "".join(colgroup),
    ]

    for r in range(1, active_r + 1):
        parts.append("<tr>")
        for c in range(1, active_c + 1):
            if (r, c) in covered:
                continue
            text, is_num, cell = grid_cache.get((r, c), ("", False, None))
            attrs: list[str] = []
            span = merged_spans.get((r, c))
            if span is not None:
                rowspan, colspan = span
                if rowspan > 1:
                    attrs.append(f"rowspan='{rowspan}'")
                if colspan > 1:
                    attrs.append(f"colspan='{colspan}'")

            styles: list[str] = []
            if cell is not None:
                fill = getattr(cell, "fill", None)
                if fill is not None and getattr(fill, "fill_type", None) == "solid":
                    bg = _extract_color_hex(getattr(fill, "fgColor", None))
                    if bg:
                        styles.append(f"background-color:{bg}")
                font = getattr(cell, "font", None)
                if font is not None:
                    fg = _extract_color_hex(getattr(font, "color", None))
                    if fg:
                        styles.append(f"color:{fg}")
                    if getattr(font, "bold", False):
                        styles.append("font-weight:bold")
                    if getattr(font, "italic", False):
                        styles.append("font-style:italic")
                alignment = getattr(cell, "alignment", None)
                horiz = getattr(alignment, "horizontal", None) if alignment is not None else None
                if horiz in ("left", "center", "right", "justify"):
                    styles.append(f"text-align:{horiz}")
                elif is_num:
                    styles.append("text-align:right")
            elif is_num:
                styles.append("text-align:right")

            if styles:
                attrs.append(f"style='{';'.join(styles)}'")
            attr_str = f" {' '.join(attrs)}" if attrs else ""
            safe_text = html.escape(text).replace("\n", "<br/>")
            parts.append(f"<td{attr_str}>{safe_text}</td>")
        parts.append("</tr>")
    parts.append("</table>")
    return "".join(parts), active_c


def xlsx_to_pdf(input_path: Path, output_path: Path, render_html_fn) -> Path:
    validate_zip_limits(input_path)
    try:
        wb = openpyxl.load_workbook(str(input_path), data_only=True, read_only=False)
    except Exception as exc:
        raise ValueError(f"Excel dosyası okunamadı veya bozuk: {exc}") from exc

    sections: list[str] = []
    global_max_cols = 0
    try:
        sheet_names = list(wb.sheetnames)[:_MAX_SHEETS]
        for name in sheet_names:
            ws = wb[name]
            sheet_html, max_cols = _render_sheet_html(ws, name)
            if not sheet_html:
                continue
            global_max_cols = max(global_max_cols, max_cols)
            sections.append(sheet_html)
    finally:
        wb.close()

    wrapped: list[str] = []
    for idx, section in enumerate(sections):
        cls = " class='page-break'" if idx < len(sections) - 1 else ""
        wrapped.append(f"<div{cls}>{section}</div>")

    return render_html_fn("".join(wrapped), output_path, landscape=global_max_cols > 6)
