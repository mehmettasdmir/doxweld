import html
import io
import re
import tempfile
from pathlib import Path
from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml.ns import qn
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from PIL import Image
from backend.core.file_utils import validate_zip_limits

_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_DRAWING_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_VML_NS = "urn:schemas-microsoft-com:vml"
_HEX_COLOR_RE = re.compile(r"^[0-9a-fA-F]{6}$")

_HIGHLIGHT_MAP = {
    WD_COLOR_INDEX.YELLOW: "#fef08a",
    WD_COLOR_INDEX.BRIGHT_GREEN: "#bbf7d0",
    WD_COLOR_INDEX.TURQUOISE: "#a5f3fc",
    WD_COLOR_INDEX.PINK: "#fbcfe8",
    WD_COLOR_INDEX.BLUE: "#bfdbfe",
    WD_COLOR_INDEX.RED: "#fecaca",
    WD_COLOR_INDEX.DARK_BLUE: "#93c5fd",
    WD_COLOR_INDEX.TEAL: "#99f6e4",
    WD_COLOR_INDEX.GREEN: "#86efac",
    WD_COLOR_INDEX.VIOLET: "#ddd6fe",
    WD_COLOR_INDEX.DARK_RED: "#fca5a5",
    WD_COLOR_INDEX.DARK_YELLOW: "#fde68a",
    WD_COLOR_INDEX.GRAY_50: "#d4d4d8",
    WD_COLOR_INDEX.GRAY_25: "#e4e4e7",
    WD_COLOR_INDEX.BLACK: "#18181b",
}

_ALIGN_MAP = {
    WD_ALIGN_PARAGRAPH.CENTER: "center",
    WD_ALIGN_PARAGRAPH.RIGHT: "right",
    WD_ALIGN_PARAGRAPH.JUSTIFY: "justify",
    WD_ALIGN_PARAGRAPH.DISTRIBUTE: "justify",
}

_ORDERED_NUM_FMTS = {"decimal", "lowerletter", "upperletter", "lowerroman", "upperroman", "decimalzero"}


def _save_embedded_image(doc: DocxDocument, rel_id: str, temp_dir: Path, counter: list[int], cache: dict[str, str]) -> str | None:
    if not rel_id:
        return None
    if rel_id in cache:
        return cache[rel_id]
    part = doc.part.related_parts.get(rel_id)
    if part is None:
        return None
    blob = getattr(part, "blob", None)
    if not blob:
        return None
    try:
        with Image.open(io.BytesIO(blob)) as img:
            img.load()
            if img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGBA" if "A" in img.mode or img.mode == "P" else "RGB")
            if img.width > 1600:
                ratio = 1600.0 / img.width
                new_size = (1600, max(1, int(img.height * ratio)))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            filename = f"docx_img_{counter[0]}.png"
            counter[0] += 1
            img.save(temp_dir / filename, format="PNG")
            cache[rel_id] = filename
            return filename
    except Exception:
        return None


def _extract_run_images(doc: DocxDocument, run_elem, temp_dir: Path, counter: list[int], cache: dict[str, str]) -> list[str]:
    tags: list[str] = []
    for elem in run_elem.iter():
        rel_id = None
        if elem.tag == f"{{{_DRAWING_NS}}}blip":
            rel_id = elem.attrib.get(f"{{{_REL_NS}}}embed")
        elif elem.tag == f"{{{_VML_NS}}}imagedata":
            rel_id = elem.attrib.get(f"{{{_REL_NS}}}id")
        if rel_id:
            filename = _save_embedded_image(doc, rel_id, temp_dir, counter, cache)
            if filename:
                tags.append(f"<img src='{filename}' alt='' />")
    return tags


def _run_style_css(run) -> str:
    styles: list[str] = []
    font = run.font
    if font is not None:
        try:
            if font.color is not None and font.color.rgb is not None:
                rgb = str(font.color.rgb)
                if _HEX_COLOR_RE.match(rgb):
                    styles.append(f"color:#{rgb}")
        except Exception:
            pass
        try:
            if font.size is not None and font.size.pt is not None:
                pt = max(7.0, min(36.0, float(font.size.pt)))
                styles.append(f"font-size:{pt:.1f}pt")
        except Exception:
            pass
        try:
            if font.highlight_color is not None:
                bg = _HIGHLIGHT_MAP.get(font.highlight_color)
                if bg:
                    styles.append(f"background-color:{bg}")
        except Exception:
            pass
    return ";".join(styles)


def _render_paragraph_content(
    doc: DocxDocument,
    paragraph: DocxParagraph,
    temp_dir: Path,
    counter: list[int],
    cache: dict[str, str],
) -> tuple[str, bool]:
    parts: list[str] = []
    has_image = False
    for run in paragraph.runs:
        img_tags = _extract_run_images(doc, run._element, temp_dir, counter, cache)
        if img_tags:
            has_image = True
            parts.extend(img_tags)
        raw_text = run.text or ""
        if not raw_text:
            continue
        text = html.escape(raw_text).replace("\n", "<br/>")
        if run.bold:
            text = f"<strong>{text}</strong>"
        if run.italic:
            text = f"<em>{text}</em>"
        if run.underline:
            text = f"<u>{text}</u>"
        try:
            if run.font.strike:
                text = f"<s>{text}</s>"
        except Exception:
            pass
        css = _run_style_css(run)
        if css:
            text = f"<span style='{css}'>{text}</span>"
        parts.append(text)
    if parts:
        return "".join(parts), has_image
    fallback_text = html.escape(paragraph.text or "").replace("\n", "<br/>")
    return fallback_text, False


def _paragraph_align_style(paragraph: DocxParagraph) -> str:
    align = _ALIGN_MAP.get(paragraph.alignment)
    return f"text-align:{align}" if align else ""


def _build_num_fmt_map(doc: DocxDocument) -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        numbering_part = doc.part.numbering_part
        root = numbering_part.element
    except Exception:
        return result
    abstract_fmts: dict[str, str] = {}
    for abstract in root.findall(qn("w:abstractNum")):
        abs_id = abstract.attrib.get(qn("w:abstractNumId"))
        if abs_id is None:
            continue
        for lvl in abstract.findall(qn("w:lvl")):
            if lvl.attrib.get(qn("w:ilvl")) == "0":
                fmt_elem = lvl.find(qn("w:numFmt"))
                if fmt_elem is not None:
                    abstract_fmts[abs_id] = (fmt_elem.attrib.get(qn("w:val")) or "").lower()
                break
    for num in root.findall(qn("w:num")):
        num_id = num.attrib.get(qn("w:numId"))
        abs_ref = num.find(qn("w:abstractNumId"))
        if num_id and abs_ref is not None:
            abs_id = abs_ref.attrib.get(qn("w:val"))
            if abs_id in abstract_fmts:
                result[num_id] = abstract_fmts[abs_id]
    return result


def _detect_list_info(paragraph: DocxParagraph, num_fmt_map: dict[str, str]) -> tuple[str | None, int]:
    p_pr = paragraph._p.find(qn("w:pPr"))
    if p_pr is not None:
        num_pr = p_pr.find(qn("w:numPr"))
        if num_pr is not None:
            ilvl_elem = num_pr.find(qn("w:ilvl"))
            num_id_elem = num_pr.find(qn("w:numId"))
            level = 0
            if ilvl_elem is not None:
                raw_lvl = ilvl_elem.attrib.get(qn("w:val"), "0")
                if raw_lvl.isdigit():
                    level = min(int(raw_lvl), 5)
            num_id = num_id_elem.attrib.get(qn("w:val")) if num_id_elem is not None else None
            if num_id and num_id != "0":
                fmt = num_fmt_map.get(num_id, "")
                tag = "ol" if fmt in _ORDERED_NUM_FMTS else "ul"
                return tag, level
    style_name = (paragraph.style.name or "").lower() if paragraph.style else ""
    if "list number" in style_name or "numbered" in style_name:
        return "ol", 0
    if "list bullet" in style_name or "bullet" in style_name:
        return "ul", 0
    return None, 0


def _cell_shading_hex(tc_elem) -> str | None:
    tc_pr = tc_elem.find(qn("w:tcPr"))
    if tc_pr is None:
        return None
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        return None
    fill = (shd.attrib.get(qn("w:fill")) or "").strip()
    if _HEX_COLOR_RE.match(fill) and fill.lower() != "auto":
        return f"#{fill}"
    return None


def _cell_grid_span(tc_elem) -> int:
    tc_pr = tc_elem.find(qn("w:tcPr"))
    if tc_pr is None:
        return 1
    span = tc_pr.find(qn("w:gridSpan"))
    if span is None:
        return 1
    raw = span.attrib.get(qn("w:val"), "1")
    return max(1, int(raw)) if raw.isdigit() else 1


def _cell_vmerge(tc_elem) -> str | None:
    tc_pr = tc_elem.find(qn("w:tcPr"))
    if tc_pr is None:
        return None
    vm = tc_pr.find(qn("w:vMerge"))
    if vm is None:
        return None
    val = (vm.attrib.get(qn("w:val")) or "continue").lower()
    return "restart" if val == "restart" else "continue"


def _cell_valign(tc_elem) -> str | None:
    tc_pr = tc_elem.find(qn("w:tcPr"))
    if tc_pr is None:
        return None
    va = tc_pr.find(qn("w:vAlign"))
    if va is None:
        return None
    val = (va.attrib.get(qn("w:val")) or "").lower()
    if val in ("top", "center", "bottom"):
        return "middle" if val == "center" else val
    return None


def _render_rich_table(
    doc: DocxDocument,
    tbl_elem,
    temp_dir: Path,
    counter: list[int],
    cache: dict[str, str],
) -> str:
    rows_meta: list[list[dict]] = []
    for tr in tbl_elem.findall(qn("w:tr")):
        col_idx = 0
        row_items: list[dict] = []
        for tc in tr.findall(qn("w:tc")):
            colspan = _cell_grid_span(tc)
            vmerge = _cell_vmerge(tc)
            row_items.append(
                {
                    "tc": tc,
                    "col": col_idx,
                    "colspan": colspan,
                    "rowspan": 1,
                    "vmerge": vmerge,
                    "skip": False,
                }
            )
            col_idx += colspan
        rows_meta.append(row_items)

    if not rows_meta:
        return ""

    active_vmerge: dict[int, dict] = {}
    for row_items in rows_meta:
        current_cols: set[int] = set()
        for item in row_items:
            col = item["col"]
            current_cols.add(col)
            if item["vmerge"] == "continue" and col in active_vmerge:
                active_vmerge[col]["rowspan"] += 1
                item["skip"] = True
            elif item["vmerge"] == "restart":
                active_vmerge[col] = item
            else:
                active_vmerge.pop(col, None)
        for col in list(active_vmerge.keys()):
            if col not in current_cols:
                active_vmerge.pop(col, None)

    out = ["<table>"]
    for row_idx, row_items in enumerate(rows_meta):
        out.append("<tr>")
        tag = "th" if row_idx == 0 else "td"
        for item in row_items:
            if item["skip"]:
                continue
            tc = item["tc"]
            attrs: list[str] = []
            if item["colspan"] > 1:
                attrs.append(f"colspan='{item['colspan']}'")
            if item["rowspan"] > 1:
                attrs.append(f"rowspan='{item['rowspan']}'")
            styles: list[str] = []
            bg = _cell_shading_hex(tc)
            if bg:
                styles.append(f"background-color:{bg}")
            va = _cell_valign(tc)
            if va:
                styles.append(f"vertical-align:{va}")
            cell_parts: list[str] = []
            for child in tc.iterchildren():
                if child.tag == qn("w:p"):
                    para = DocxParagraph(child, doc)
                    content, has_img = _render_paragraph_content(doc, para, temp_dir, counter, cache)
                    if not content.strip() and not has_img:
                        continue
                    p_align = _paragraph_align_style(para)
                    p_style = f" style='margin:0 0 2pt 0;{p_align}'" if p_align else " style='margin:0 0 2pt 0'"
                    cell_parts.append(f"<p{p_style}>{content}</p>")
                elif child.tag == qn("w:tbl"):
                    cell_parts.append(_render_rich_table(doc, child, temp_dir, counter, cache))
            if styles:
                attrs.append(f"style='{';'.join(styles)}'")
            attr_str = f" {' '.join(attrs)}" if attrs else ""
            out.append(f"<{tag}{attr_str}>{''.join(cell_parts)}</{tag}>")
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def docx_to_pdf(input_path: Path, output_path: Path, render_html_fn) -> Path:
    validate_zip_limits(input_path)
    try:
        doc = DocxDocument(str(input_path))
    except Exception as exc:
        raise ValueError(f"DOCX dosyası okunamadı veya bozuk: {exc}") from exc

    num_fmt_map = _build_num_fmt_map(doc)
    blocks: list[str] = []
    open_list: str | None = None
    counter = [0]
    cache: dict[str, str] = {}

    def close_list() -> None:
        nonlocal open_list
        if open_list is not None:
            blocks.append(f"</{open_list}>")
            open_list = None

    with tempfile.TemporaryDirectory() as tmp:
        temp_dir = Path(tmp)
        body = doc.element.body
        for child in body.iterchildren():
            if child.tag == qn("w:p"):
                para = DocxParagraph(child, doc)
                content, has_img = _render_paragraph_content(doc, para, temp_dir, counter, cache)
                if not content.strip() and not has_img:
                    continue
                list_tag, list_level = _detect_list_info(para, num_fmt_map)
                align_css = _paragraph_align_style(para)
                if list_tag is not None:
                    if open_list != list_tag:
                        close_list()
                        blocks.append(f"<{list_tag}>")
                        open_list = list_tag
                    li_styles: list[str] = []
                    if list_level > 0:
                        li_styles.append(f"margin-left:{list_level * 14}pt")
                    if align_css:
                        li_styles.append(align_css)
                    li_attr = f" style='{';'.join(li_styles)}'" if li_styles else ""
                    blocks.append(f"<li{li_attr}>{content}</li>")
                    continue
                close_list()
                style_attr = f" style='{align_css}'" if align_css else ""
                style_name = (para.style.name or "").lower() if para.style else ""
                if "heading 1" in style_name or style_name == "title":
                    blocks.append(f"<h1{style_attr}>{content}</h1>")
                elif "heading 2" in style_name or style_name == "subtitle":
                    blocks.append(f"<h2{style_attr}>{content}</h2>")
                elif "heading 3" in style_name:
                    blocks.append(f"<h3{style_attr}>{content}</h3>")
                elif "heading 4" in style_name:
                    blocks.append(f"<h4{style_attr}>{content}</h4>")
                else:
                    blocks.append(f"<p{style_attr}>{content}</p>")
            elif child.tag == qn("w:tbl"):
                close_list()
                blocks.append(_render_rich_table(doc, child, temp_dir, counter, cache))
        close_list()
        extra_dirs = [temp_dir] if counter[0] > 0 else None
        return render_html_fn(
            "".join(blocks),
            output_path,
            landscape=False,
            extra_archive_dirs=extra_dirs,
        )
