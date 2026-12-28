import csv
import html
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
import pymupdf as fitz
from backend.core.file_utils import get_unicode_font_path, validate_zip_limits
from backend.services.office_docx_renderer import docx_to_pdf
from backend.services.office_pptx_renderer import pptx_to_pdf
from backend.services.office_xlsx_renderer import xlsx_to_pdf

FALLBACK_EXTENSIONS = {
    ".docx",
    ".dotx",
    ".txt",
    ".rtf",
    ".xlsx",
    ".xlsm",
    ".csv",
    ".pptx",
    ".ppsx",
    ".odt",
    ".ods",
    ".odp",
}

FALLBACK_NOTICE = (
    "Yerleşik çevrimdışı Python motoru kullanıldı (LibreOffice/MS Office bulunamadı). "
    "Karmaşık mizanpaj, grafik ve üst/alt bilgiler için MS Office veya LibreOffice önerilir."
)

_ODF_NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
}

_RTF_CMD_RE = re.compile(r"([a-zA-Z]+)(-?\d+)? ?")
_RTF_SKIP_DESTINATIONS = {
    "fonttbl",
    "colortbl",
    "stylesheet",
    "info",
    "pict",
    "object",
    "header",
    "footer",
    "listtable",
    "listoverridetable",
    "revtbl",
    "generator",
}


def can_use_python_fallback(ext: str) -> bool:
    return ext.lower() in FALLBACK_EXTENSIONS


def _decode_text_bytes(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def build_font_css(extra_dirs: list[Path] | None = None) -> tuple[str, fitz.Archive | None]:
    font_path = get_unicode_font_path()
    base_css = (
        "body { font-size: 10pt; line-height: 1.45; color: #18181b; margin: 0; }"
        "h1 { font-size: 18pt; margin: 10pt 0 6pt 0; color: #09090b; }"
        "h2 { font-size: 14pt; margin: 9pt 0 5pt 0; color: #18181b; }"
        "h3 { font-size: 12pt; margin: 8pt 0 4pt 0; color: #27272a; }"
        "h4 { font-size: 10.5pt; margin: 6pt 0 3pt 0; color: #27272a; }"
        "p { margin: 0 0 6pt 0; }"
        "ul, ol { margin: 2pt 0 6pt 18pt; padding: 0; }"
        "li { margin: 0 0 2.5pt 0; }"
        "img { max-width: 100%; height: auto; display: block; margin: 6pt 0; }"
        "pre { font-size: 9pt; white-space: pre-wrap; word-break: break-word; margin: 0; }"
        "table { width: 100%; border-collapse: collapse; margin: 8pt 0 10pt 0; font-size: 8.5pt; }"
        "th, td { border: 0.5pt solid #cbd5e1; padding: 3pt 5pt; text-align: left; vertical-align: top; word-break: break-word; }"
        "th { background-color: #f1f5f9; font-weight: bold; }"
        ".sheet-title { font-size: 13pt; font-weight: bold; margin: 8pt 0 4pt 0; color: #0f172a; }"
        ".slide-box { border: 0.75pt solid #cbd5e1; padding: 14pt; margin: 4pt 0; background-color: #ffffff; }"
        ".slide-meta { font-size: 8.5pt; color: #64748b; margin-bottom: 6pt; }"
        ".slide-title { font-size: 16pt; font-weight: bold; color: #0f172a; margin: 0 0 8pt 0; }"
        ".page-break { page-break-after: always; }"
    )
    archive: fitz.Archive | None = None
    font_css = ""
    if font_path:
        font_file = Path(font_path)
        archive = fitz.Archive()
        archive.add(str(font_file.parent))
        font_css = (
            f"@font-face {{ font-family: 'DoxweldSans'; src: url('{font_file.name}'); }}"
            "body, p, div, span, h1, h2, h3, h4, li, td, th, pre { font-family: 'DoxweldSans', sans-serif; }"
        )
    if extra_dirs:
        if archive is None:
            archive = fitz.Archive()
        for directory in extra_dirs:
            archive.add(str(directory))
    return font_css + base_css, archive


def render_html_to_pdf(
    body_html: str,
    output_path: Path,
    landscape: bool = False,
    extra_archive_dirs: list[Path] | None = None,
    extra_css: str = "",
) -> Path:
    user_css, archive = build_font_css(extra_dirs=extra_archive_dirs)
    doc_html = (
        "<html><head><meta charset='utf-8'></head><body>"
        f"{body_html or '<p></p>'}"
        "</body></html>"
    )
    mediabox = fitz.paper_rect("a4-l") if landscape else fitz.paper_rect("a4")
    where = mediabox + (32, 32, -32, -32)
    story = fitz.Story(html=doc_html, user_css=user_css + extra_css, archive=archive)
    writer = fitz.DocumentWriter(str(output_path))
    try:
        more = True
        pages = 0
        while more and pages < 2000:
            dev = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev)
            writer.end_page()
            pages += 1
    finally:
        writer.close()
    return output_path


def _render_table_html(rows: list[list[str]], header_first: bool = True) -> str:
    if not rows:
        return ""
    lines = ["<table>"]
    for row_idx, row in enumerate(rows):
        tag = "th" if header_first and row_idx == 0 else "td"
        cells = "".join(f"<{tag}>{html.escape(str(cell))}</{tag}>" for cell in row)
        lines.append(f"<tr>{cells}</tr>")
    lines.append("</table>")
    return "".join(lines)


def _txt_to_pdf(input_path: Path, output_path: Path) -> Path:
    text = _decode_text_bytes(input_path.read_bytes())
    return render_html_to_pdf(f"<pre>{html.escape(text)}</pre>", output_path, landscape=False)


def _extract_rtf_text(rtf: str) -> str:
    out: list[str] = []
    stack: list[tuple[int, bool]] = []
    uc_skip = 1
    skip = False
    i = 0
    length = len(rtf)
    ignorable = False

    while i < length:
        ch = rtf[i]
        if ch == "{":
            stack.append((uc_skip, skip))
            ignorable = False
            i += 1
        elif ch == "}":
            if stack:
                uc_skip, skip = stack.pop()
            ignorable = False
            i += 1
        elif ch == "\\":
            i += 1
            if i >= length:
                break
            nxt = rtf[i]
            if nxt in ("\\", "{", "}"):
                if not skip:
                    out.append(nxt)
                i += 1
            elif nxt == "*":
                ignorable = True
                i += 1
            elif nxt == "'":
                hex_part = rtf[i + 1 : i + 3]
                if len(hex_part) == 2 and all(c in "0123456789abcdefABCDEF" for c in hex_part):
                    if not skip:
                        out.append(bytes.fromhex(hex_part).decode("cp1254", errors="replace"))
                    i += 3
                else:
                    i += 1
            elif nxt == "\n" or nxt == "\r":
                if not skip:
                    out.append("\n")
                i += 1
            else:
                match = _RTF_CMD_RE.match(rtf, i)
                if match:
                    word = match.group(1).lower()
                    param = match.group(2)
                    i = match.end()
                    if ignorable or word in _RTF_SKIP_DESTINATIONS:
                        skip = True
                        ignorable = False
                    elif word == "uc" and param is not None:
                        try:
                            uc_skip = max(0, int(param))
                        except ValueError:
                            pass
                    elif word == "u" and param is not None:
                        if not skip:
                            code = int(param)
                            if code < 0:
                                code += 65536
                            out.append(chr(code))
                        i += uc_skip
                    elif word in ("par", "line", "page"):
                        if not skip:
                            out.append("\n")
                    elif word == "tab":
                        if not skip:
                            out.append("    ")
                    else:
                        ignorable = False
                else:
                    i += 1
        elif ch in ("\r", "\n"):
            i += 1
        else:
            if not skip:
                out.append(ch)
            i += 1
    return "".join(out)


def _rtf_to_pdf(input_path: Path, output_path: Path) -> Path:
    raw = _decode_text_bytes(input_path.read_bytes())
    if not raw.lstrip().startswith("{\\rtf"):
        raise ValueError("Geçerli bir RTF dosyası değil.")
    extracted = _extract_rtf_text(raw)
    paragraphs = [f"<p>{html.escape(line)}</p>" for line in extracted.splitlines() if line.strip()]
    return render_html_to_pdf("".join(paragraphs), output_path, landscape=False)


def _trim_sheet_rows(rows: list[list[str]]) -> tuple[list[list[str]], int]:
    cleaned: list[list[str]] = []
    max_cols = 0
    for row in rows:
        end = len(row)
        while end > 0 and row[end - 1] == "":
            end -= 1
        trimmed = row[:end]
        if trimmed:
            cleaned.append(trimmed)
            if len(trimmed) > max_cols:
                max_cols = len(trimmed)
    normalized = [r + [""] * (max_cols - len(r)) for r in cleaned]
    return normalized, max_cols


def _csv_to_pdf(input_path: Path, output_path: Path) -> Path:
    raw = _decode_text_bytes(input_path.read_bytes())
    sample = raw[:4096]
    delimiter = ","
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        if sample.count(";") > sample.count(","):
            delimiter = ";"
    reader = csv.reader(io.StringIO(raw), delimiter=delimiter)
    rows, max_cols = _trim_sheet_rows([list(row) for row in reader])
    return render_html_to_pdf(
        _render_table_html(rows, header_first=True),
        output_path,
        landscape=max_cols > 6,
    )


def _load_odf_content(input_path: Path) -> ET.Element:
    validate_zip_limits(input_path)
    try:
        with zipfile.ZipFile(input_path, "r") as zf:
            xml_bytes = zf.read("content.xml")
    except Exception as exc:
        raise ValueError(f"OpenDocument dosyası okunamadı veya bozuk: {exc}") from exc
    try:
        return ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"OpenDocument XML içeriği bozuk: {exc}") from exc


def _xml_text(elem: ET.Element) -> str:
    return "".join(elem.itertext()).strip()


def _extract_odf_table(table_elem: ET.Element) -> tuple[list[list[str]], int]:
    rows: list[list[str]] = []
    for row_elem in table_elem.findall("table:table-row", _ODF_NS):
        row_cells: list[str] = []
        for cell in row_elem:
            tag = cell.tag
            if not (tag.endswith("table-cell") or tag.endswith("covered-table-cell")):
                continue
            repeat = cell.attrib.get(f"{{{_ODF_NS['table']}}}number-columns-repeated", "1")
            try:
                count = min(int(repeat), 50)
            except ValueError:
                count = 1
            text = _xml_text(cell)
            for _ in range(count):
                row_cells.append(text)
        rows.append(row_cells)
    return _trim_sheet_rows(rows)


def _odt_to_pdf(input_path: Path, output_path: Path) -> Path:
    root = _load_odf_content(input_path)
    body = root.find(".//office:text", _ODF_NS)
    if body is None:
        raise ValueError("ODT belgesinde metin içeriği bulunamadı.")
    blocks: list[str] = []
    for elem in body:
        if elem.tag == f"{{{_ODF_NS['text']}}}h":
            txt = _xml_text(elem)
            if txt:
                level = elem.attrib.get(f"{{{_ODF_NS['text']}}}outline-level", "1")
                h_tag = f"h{min(max(int(level) if level.isdigit() else 1, 1), 4)}"
                blocks.append(f"<{h_tag}>{html.escape(txt)}</{h_tag}>")
        elif elem.tag == f"{{{_ODF_NS['text']}}}p":
            txt = _xml_text(elem)
            if txt:
                blocks.append(f"<p>{html.escape(txt)}</p>")
        elif elem.tag == f"{{{_ODF_NS['table']}}}table":
            rows, _ = _extract_odf_table(elem)
            if rows:
                blocks.append(_render_table_html(rows, header_first=True))
    return render_html_to_pdf("".join(blocks), output_path, landscape=False)


def _ods_to_pdf(input_path: Path, output_path: Path) -> Path:
    root = _load_odf_content(input_path)
    tables = root.findall(".//office:spreadsheet/table:table", _ODF_NS)
    if not tables:
        raise ValueError("ODS dosyasında tablo bulunamadı.")
    sections: list[str] = []
    max_cols = 0
    for idx, table_elem in enumerate(tables):
        name = table_elem.attrib.get(f"{{{_ODF_NS['table']}}}name", f"Sayfa {idx + 1}")
        rows, cols = _extract_odf_table(table_elem)
        if not rows:
            continue
        max_cols = max(max_cols, cols)
        break_cls = " class='page-break'" if idx < len(tables) - 1 else ""
        sections.append(
            f"<div{break_cls}><div class='sheet-title'>{html.escape(name)}</div>"
            f"{_render_table_html(rows, header_first=True)}</div>"
        )
    return render_html_to_pdf("".join(sections), output_path, landscape=max_cols > 6)


def _collect_odp_slide_parts(node: ET.Element, parts: list[str]) -> None:
    p_tag = f"{{{_ODF_NS['text']}}}p"
    table_tag = f"{{{_ODF_NS['table']}}}table"
    for child in node:
        if child.tag == table_tag:
            rows, _ = _extract_odf_table(child)
            if rows:
                parts.append(_render_table_html(rows, header_first=True))
            continue
        if child.tag == p_tag:
            txt = _xml_text(child)
            if txt:
                parts.append(f"<p>{html.escape(txt)}</p>")
            continue
        _collect_odp_slide_parts(child, parts)


def _odp_to_pdf(input_path: Path, output_path: Path) -> Path:
    root = _load_odf_content(input_path)
    pages = root.findall(".//office:presentation/draw:page", _ODF_NS)
    if not pages:
        raise ValueError("ODP sunumunda slayt bulunamadı.")
    blocks: list[str] = []
    total = len(pages)
    for idx, page_elem in enumerate(pages, start=1):
        name = page_elem.attrib.get(f"{{{_ODF_NS['draw']}}}name", f"Slayt {idx}")
        parts: list[str] = [
            f"<div class='slide-meta'>{html.escape(name)} ({idx} / {total})</div>"
        ]
        _collect_odp_slide_parts(page_elem, parts)
        break_cls = " page-break" if idx < total else ""
        blocks.append(f"<div class='slide-box{break_cls}'>{''.join(parts)}</div>")
    return render_html_to_pdf("".join(blocks), output_path, landscape=True)


def _docx_handler(input_path: Path, output_path: Path) -> Path:
    return docx_to_pdf(input_path, output_path, render_html_to_pdf)


def _xlsx_handler(input_path: Path, output_path: Path) -> Path:
    return xlsx_to_pdf(input_path, output_path, render_html_to_pdf)


def _pptx_handler(input_path: Path, output_path: Path) -> Path:
    return pptx_to_pdf(input_path, output_path, build_font_css)


_HANDLERS = {
    ".docx": _docx_handler,
    ".dotx": _docx_handler,
    ".txt": _txt_to_pdf,
    ".rtf": _rtf_to_pdf,
    ".xlsx": _xlsx_handler,
    ".xlsm": _xlsx_handler,
    ".csv": _csv_to_pdf,
    ".pptx": _pptx_handler,
    ".ppsx": _pptx_handler,
    ".odt": _odt_to_pdf,
    ".ods": _ods_to_pdf,
    ".odp": _odp_to_pdf,
}


def convert_office_with_python(input_path: Path, output_path: Path) -> tuple[Path, str]:
    handler = _HANDLERS.get(input_path.suffix.lower())
    if not handler:
        raise ValueError(f"Yerleşik Python motoru bu formatı desteklemiyor: {input_path.suffix}")
    handler(input_path, output_path)
    return output_path, FALLBACK_NOTICE
