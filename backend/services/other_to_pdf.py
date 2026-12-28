import io
import math
import re
import subprocess
from pathlib import Path
import pymupdf as fitz
from bs4 import BeautifulSoup
from PIL import Image, ImageOps
from backend.core.exceptions import ExternalToolMissingError
from backend.core.external_tools import SUBPROCESS_FLAGS, find_ghostscript
from backend.core.file_utils import MAX_PIXMAP_PIXELS, get_unicode_font_path, validate_zip_limits

CATEGORY = "other_to_pdf"

A4_RECT = fitz.paper_rect("a4")
LETTER_RECT = fitz.paper_rect("letter")


def _insert_unicode_text(
    page: fitz.Page,
    point: tuple[float, float] | fitz.Point,
    text: str,
    fontsize: float = 10,
    color: tuple[float, float, float] = (0.1, 0.1, 0.12),
) -> None:
    font_path = get_unicode_font_path()
    if font_path:
        page.insert_text(
            point,
            text,
            fontname="doxweld_unicode",
            fontfile=font_path,
            fontsize=fontsize,
            color=color,
        )
    else:
        page.insert_text(point, text, fontsize=fontsize, color=color)


_SAFE_DATA_IMAGE_RE = re.compile(
    r"^data:image/(png|jpeg|jpg|gif|webp|bmp);base64,[A-Za-z0-9+/=\s]+$",
    re.IGNORECASE,
)
_SAFE_FRAGMENT_RE = re.compile(r"^#[A-Za-z0-9_.:-]+$")
_SAFE_HREF_SCHEME_RE = re.compile(r"^(https?|mailto):", re.IGNORECASE)
_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_CSS_IMPORT_RE = re.compile(r"@import\s+(?:\"[^\"]*\"|'[^']*'|[^;])*;?", re.IGNORECASE)
_CSS_URL_RE = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE | re.DOTALL)
_SVG_URL_ATTRS = (
    "fill",
    "stroke",
    "clip-path",
    "mask",
    "filter",
    "marker-start",
    "marker-mid",
    "marker-end",
)
_URL_ATTRS = (
    "src",
    "srcset",
    "href",
    "xlink:href",
    "poster",
    "data",
    "background",
    "action",
    "formaction",
    "cite",
    "longdesc",
)


def _collapse_control_ws(value: str) -> str:
    return re.sub(r"[\x00-\x20\x7f]+", "", value or "")


def _is_safe_resource_url(raw_value: str) -> bool:
    stripped = (raw_value or "").strip()
    if not stripped:
        return False
    compact = _collapse_control_ws(stripped)
    if _SAFE_FRAGMENT_RE.match(compact):
        return True
    if _SAFE_DATA_IMAGE_RE.match(stripped):
        return True
    return False


_CSS_HEX_ESCAPE_RE = re.compile(r"\\([0-9a-fA-F]{1,6})\s?")
_CSS_LINE_CONT_RE = re.compile(r"\\\r?\n")
_CSS_IMAGE_SET_START_RE = re.compile(r"(?:-(?:webkit|moz)-)?image-set\(|cross-fade\(", re.IGNORECASE)


def _strip_css_image_set(css_text: str) -> str:
    if not css_text:
        return ""
    out: list[str] = []
    pos = 0
    length = len(css_text)
    while pos < length:
        match = _CSS_IMAGE_SET_START_RE.search(css_text, pos)
        if not match:
            out.append(css_text[pos:])
            break
        out.append(css_text[pos : match.start()])
        out.append("none")
        idx = match.end()
        depth = 1
        quote: str | None = None
        while idx < length and depth > 0:
            ch = css_text[idx]
            if quote:
                if ch == "\\":
                    idx += 2
                    continue
                if ch == quote:
                    quote = None
            else:
                if ch in ("'", '"'):
                    quote = ch
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
            idx += 1
        pos = idx
    return "".join(out)


def _decode_css_escape(match: re.Match) -> str:
    try:
        code = int(match.group(1), 16)
        if 0 < code <= 0x10FFFF:
            return chr(code)
    except ValueError:
        pass
    return ""


def _sanitize_css_urls(css_text: str) -> str:
    stripped_comments = _CSS_COMMENT_RE.sub("", css_text or "")
    joined = _CSS_LINE_CONT_RE.sub("", stripped_comments)
    decoded = _CSS_HEX_ESCAPE_RE.sub(_decode_css_escape, joined)
    decoded = re.sub(r"\\(.)", r"\1", decoded)
    cleaned = _CSS_IMPORT_RE.sub("", decoded)
    cleaned = _strip_css_image_set(cleaned)

    def replace_url(match: re.Match) -> str:
        inner = (match.group(2) or "").strip()
        if _is_safe_resource_url(inner):
            return match.group(0)
        return "none"

    sanitized = _CSS_URL_RE.sub(replace_url, cleaned)
    if re.search(r"@import", sanitized, re.IGNORECASE):
        sanitized = re.sub(r"@import[^;\n}]*;?", "", sanitized, flags=re.IGNORECASE)
    return sanitized


def _is_safe_anchor_href(raw_value: str) -> bool:
    compact = _collapse_control_ws(raw_value)
    if not compact:
        return False
    if compact.startswith("//"):
        return False
    if _SAFE_FRAGMENT_RE.match(compact):
        return True
    return bool(_SAFE_HREF_SCHEME_RE.match(compact))


def _sanitize_offline_html(raw: str) -> str:
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup.find_all(["script", "iframe", "object", "embed", "applet", "link", "base"]):
        tag.decompose()
    for meta in soup.find_all("meta"):
        http_equiv = str(meta.get("http-equiv") or "").strip().lower()
        if "refresh" in http_equiv:
            meta.decompose()
    for tag in soup.find_all(True):
        is_anchor = (tag.name or "").lower() == "a"
        for attr in list(tag.attrs.keys()):
            lower_attr = attr.lower()
            if lower_attr.startswith("on"):
                del tag[attr]
                continue
            if lower_attr in _SVG_URL_ATTRS:
                val = tag.get(attr)
                text_val = " ".join(val) if isinstance(val, list) else str(val or "")
                if "url(" in text_val.lower():
                    tag[attr] = _sanitize_css_urls(text_val)
                continue
            if lower_attr not in _URL_ATTRS:
                continue
            val = tag.get(attr)
            if not val:
                continue
            text_val = " ".join(val) if isinstance(val, list) else str(val)
            if is_anchor and lower_attr in ("href", "xlink:href"):
                if not _is_safe_anchor_href(text_val):
                    del tag[attr]
                continue
            if lower_attr == "srcset":
                parts = [p.strip().split(" ", 1)[0] for p in text_val.split(",") if p.strip()]
                if not parts or not all(_is_safe_resource_url(p) for p in parts):
                    del tag[attr]
            elif not _is_safe_resource_url(text_val):
                del tag[attr]
    for style_tag in soup.find_all("style"):
        css_text = style_tag.string or style_tag.get_text() or ""
        style_tag.string = _sanitize_css_urls(css_text)
    for styled in soup.find_all(style=True):
        inline = str(styled.get("style") or "")
        styled["style"] = _sanitize_css_urls(inline)
    return str(soup)


def html_to_pdf(html_content: str, output_path: Path) -> Path:
    content = (html_content or "").strip()
    if not content:
        raise ValueError("HTML içeriği boş olamaz.")
    content = _sanitize_offline_html(content)
    font_path = get_unicode_font_path()
    archive = None
    user_css = ""
    if font_path:
        font_file = Path(font_path)
        archive = fitz.Archive(str(font_file.parent))
        user_css = (
            f"@font-face {{ font-family: 'DoxweldSans'; src: url('{font_file.name}'); }}"
            "body, p, div, span, h1, h2, h3, h4, li, td, th { font-family: 'DoxweldSans', sans-serif; }"
        )
    wrapped = (
        content
        if "<html" in content.lower()
        else f"<html><head><meta charset='utf-8'></head><body>{content}</body></html>"
    )
    story = fitz.Story(html=wrapped, user_css=user_css, archive=archive)
    writer = fitz.DocumentWriter(str(output_path))
    try:
        mediabox = fitz.paper_rect("a4")
        where = mediabox + (36, 36, -36, -36)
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


def images_to_pdf(
    image_paths: list[Path],
    output_path: Path,
    page_size: str = "fit",
) -> Path:
    if not image_paths:
        raise ValueError("En az bir görsel dosyası yüklenmelidir.")
    normalized_size = (page_size or "fit").lower()
    doc = fitz.open()
    try:
        for img_path in image_paths:
            try:
                with Image.open(img_path) as raw_img:
                    if raw_img.width * raw_img.height > MAX_PIXMAP_PIXELS:
                        raise ValueError("Görsel çözünürlüğü güvenlik sınırını aşıyor.")
                    img = ImageOps.exif_transpose(raw_img)
                    if img.mode in ("RGBA", "LA", "P"):
                        bg = Image.new("RGB", img.size, (255, 255, 255))
                        rgba = img.convert("RGBA")
                        bg.paste(rgba, mask=rgba.split()[-1])
                        rgb = bg
                    elif img.mode != "RGB":
                        rgb = img.convert("RGB")
                    else:
                        rgb = img
                    buf = io.BytesIO()
                    rgb.save(buf, format="JPEG", quality=92)
                    img_bytes = buf.getvalue()
                    w, h = rgb.size
            except Image.DecompressionBombError as exc:
                raise ValueError("Görsel boyutu güvenlik sınırını aşıyor.") from exc

            if normalized_size == "a4":
                page = doc.new_page(width=A4_RECT.width, height=A4_RECT.height)
                target = _fit_rect(w, h, A4_RECT.width - 40, A4_RECT.height - 40, 20, 20)
            elif normalized_size == "letter":
                page = doc.new_page(width=LETTER_RECT.width, height=LETTER_RECT.height)
                target = _fit_rect(w, h, LETTER_RECT.width - 40, LETTER_RECT.height - 40, 20, 20)
            else:
                page = doc.new_page(width=float(w), height=float(h))
                target = page.rect
            page.insert_image(target, stream=img_bytes)
        doc.save(output_path, garbage=3, deflate=True)
    finally:
        doc.close()
    return output_path


def _fit_rect(
    img_w: float,
    img_h: float,
    box_w: float,
    box_h: float,
    offset_x: float,
    offset_y: float,
) -> fitz.Rect:
    scale = min(box_w / max(img_w, 1), box_h / max(img_h, 1))
    draw_w = img_w * scale
    draw_h = img_h * scale
    x0 = offset_x + (box_w - draw_w) / 2
    y0 = offset_y + (box_h - draw_h) / 2
    return fitz.Rect(x0, y0, x0 + draw_w, y0 + draw_h)


def _collect_dxf_primitives(msp) -> tuple[list[dict], list[tuple[float, float]]]:
    primitives: list[dict] = []
    points: list[tuple[float, float]] = []

    for entity in msp:
        kind = entity.dxftype()
        if kind == "LINE":
            s = (float(entity.dxf.start.x), float(entity.dxf.start.y))
            e = (float(entity.dxf.end.x), float(entity.dxf.end.y))
            primitives.append({"type": "line", "a": s, "b": e})
            points.extend([s, e])
        elif kind == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in entity.get_points("xy")]
            if len(pts) >= 2:
                primitives.append({"type": "poly", "pts": pts, "closed": bool(entity.closed)})
                points.extend(pts)
        elif kind == "POLYLINE":
            pts = [(float(v.dxf.location.x), float(v.dxf.location.y)) for v in entity.vertices]
            if len(pts) >= 2:
                primitives.append({"type": "poly", "pts": pts, "closed": bool(entity.is_closed)})
                points.extend(pts)
        elif kind == "CIRCLE":
            cx, cy = float(entity.dxf.center.x), float(entity.dxf.center.y)
            r = float(entity.dxf.radius)
            primitives.append({"type": "circle", "c": (cx, cy), "r": r})
            points.extend([(cx - r, cy - r), (cx + r, cy + r)])
        elif kind == "ARC":
            cx, cy = float(entity.dxf.center.x), float(entity.dxf.center.y)
            r = float(entity.dxf.radius)
            a0 = float(entity.dxf.start_angle)
            a1 = float(entity.dxf.end_angle)
            if a1 < a0:
                a1 += 360.0
            span = min(max(a1 - a0, 0.0), 360.0)
            steps = max(12, min(720, int(span / 5.0)))
            pts = [
                (
                    cx + r * math.cos(math.radians(a0 + span * i / steps)),
                    cy + r * math.sin(math.radians(a0 + span * i / steps)),
                )
                for i in range(steps + 1)
            ]
            primitives.append({"type": "poly", "pts": pts, "closed": False})
            points.extend(pts)
        elif kind in ("TEXT", "MTEXT"):
            pos = entity.dxf.insert
            txt = entity.dxf.text if kind == "TEXT" else entity.plain_text()
            height = float(getattr(entity.dxf, "height", getattr(entity.dxf, "char_height", 2.5)))
            p = (float(pos.x), float(pos.y))
            primitives.append({"type": "text", "pos": p, "text": txt, "height": height})
            points.append(p)
        elif kind in ("ELLIPSE", "SPLINE"):
            try:
                pts = [(float(p.x), float(p.y)) for p in entity.flattening(distance=0.5)]
                if len(pts) >= 2:
                    primitives.append({"type": "poly", "pts": pts, "closed": False})
                    points.extend(pts)
            except Exception:
                continue

    return primitives, points


def _convert_dxf_to_pdf(input_path: Path, output_path: Path) -> Path:
    import ezdxf

    dxf_doc = ezdxf.readfile(str(input_path))
    msp = dxf_doc.modelspace()
    primitives, points = _collect_dxf_primitives(msp)

    if not points:
        doc = fitz.open()
        try:
            page = doc.new_page(width=A4_RECT.height, height=A4_RECT.width)
            _insert_unicode_text(page, (50, 80), f"DXF dosyası (boş çizim): {input_path.name}", fontsize=14)
            doc.save(output_path)
        finally:
            doc.close()
        return output_path

    min_x = min(p[0] for p in points)
    max_x = max(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_y = max(p[1] for p in points)
    span_x = max(max_x - min_x, 1e-6)
    span_y = max(max_y - min_y, 1e-6)

    page_w, page_h = (A4_RECT.height, A4_RECT.width) if span_x >= span_y else (A4_RECT.width, A4_RECT.height)
    margin = 36.0
    scale = min((page_w - 2 * margin) / span_x, (page_h - 2 * margin) / span_y)
    ox = (page_w - span_x * scale) / 2.0
    oy = (page_h - span_y * scale) / 2.0

    def tx(pt: tuple[float, float]) -> fitz.Point:
        px = ox + (pt[0] - min_x) * scale
        py = page_h - (oy + (pt[1] - min_y) * scale)
        return fitz.Point(px, py)

    doc = fitz.open()
    try:
        page = doc.new_page(width=page_w, height=page_h)
        shape = page.new_shape()
        stroke = (0.08, 0.08, 0.1)

        for prim in primitives:
            ptype = prim["type"]
            if ptype == "line":
                shape.draw_line(tx(prim["a"]), tx(prim["b"]))
                shape.finish(color=stroke, width=0.8)
            elif ptype == "poly":
                pts = [tx(p) for p in prim["pts"]]
                if prim["closed"]:
                    pts.append(pts[0])
                shape.draw_polyline(pts)
                shape.finish(color=stroke, width=0.8)
            elif ptype == "circle":
                center = tx(prim["c"])
                shape.draw_circle(center, max(prim["r"] * scale, 0.5))
                shape.finish(color=stroke, width=0.8)
            elif ptype == "text":
                font_size = max(6.0, min(prim["height"] * scale, 24.0))
                _insert_unicode_text(page, tx(prim["pos"]), prim["text"], fontsize=font_size, color=stroke)

        shape.commit()
        doc.save(output_path, garbage=3, deflate=True)
    finally:
        doc.close()
    return output_path


def autocad_to_pdf(input_path: Path, output_path: Path) -> Path:
    from backend.services.office_to_pdf import convert_with_libreoffice

    suffix = input_path.suffix.lower()
    if suffix == ".dxf":
        return _convert_dxf_to_pdf(input_path, output_path)
    if suffix == ".dwg":
        converted = convert_with_libreoffice(input_path, output_path.parent, "AutoCAD DWG")
        if converted != output_path:
            converted.replace(output_path)
        return output_path
    raise ValueError("AutoCAD dönüştürme için yalnızca .dxf veya .dwg dosyaları desteklenir.")


def ebook_to_pdf(input_path: Path, output_path: Path) -> Path:
    from ebooklib import ITEM_DOCUMENT, epub

    validate_zip_limits(input_path)
    book = epub.read_epub(str(input_path))
    chapters: list[str] = []
    for item_id, _ in book.spine:
        item = book.get_item_with_id(item_id)
        if item and item.get_type() == ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_content(), "html.parser")
            body = soup.body
            html_fragment = body.decode_contents() if body else soup.get_text()
            if html_fragment.strip():
                chapters.append(f"<section style='page-break-after: always;'>{html_fragment}</section>")
    if not chapters:
        for item in book.get_items_of_type(ITEM_DOCUMENT):
            soup = BeautifulSoup(item.get_content(), "html.parser")
            body = soup.body
            html_fragment = body.decode_contents() if body else soup.get_text()
            if html_fragment.strip():
                chapters.append(f"<section>{html_fragment}</section>")
    if not chapters:
        raise ValueError("EPUB dosyasında okunabilir içerik bulunamadı.")
    combined_html = (
        "<html><head><meta charset='utf-8'>"
        "<style>body{font-family:sans-serif;font-size:11pt;line-height:1.45;color:#111;}"
        "img{max-width:100%;height:auto;}h1,h2,h3{margin-top:0.8em;}</style>"
        f"</head><body>{''.join(chapters)}</body></html>"
    )
    return html_to_pdf(combined_html, output_path)


def dicom_to_pdf(input_path: Path, output_path: Path) -> Path:
    import numpy as np
    import pydicom

    try:
        dataset = pydicom.dcmread(str(input_path))
        if not hasattr(dataset, "PixelData"):
            raise ValueError("DICOM dosyasında görüntü verisi (PixelData) bulunamadı.")
        rows = int(getattr(dataset, "Rows", 0) or 0)
        cols = int(getattr(dataset, "Columns", 0) or 0)
        frames = int(getattr(dataset, "NumberOfFrames", 1) or 1)
        samples = int(getattr(dataset, "SamplesPerPixel", 1) or 1)
        if rows > 0 and cols > 0 and (rows * cols * max(frames, 1) * max(samples, 1)) > MAX_PIXMAP_PIXELS:
            raise ValueError("DICOM görüntü çözünürlüğü güvenlik sınırını aşıyor.")
        pixels = dataset.pixel_array.astype(np.float32)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"DICOM görüntüsü okunamadı veya desteklenmeyen sıkıştırma kullanıyor: {exc}") from exc

    try:
        if pixels.ndim == 4:
            pixels = pixels[0]
        if pixels.ndim == 3 and pixels.shape[-1] in (3, 4):
            p_min = float(np.min(pixels))
            p_max = float(np.max(pixels))
            if p_max > 255.0 or p_min < 0.0:
                if p_max > p_min:
                    normalized = ((pixels - p_min) / (p_max - p_min) * 255.0).astype(np.uint8)
                else:
                    normalized = np.zeros_like(pixels, dtype=np.uint8)
            else:
                normalized = pixels.astype(np.uint8)
            pil_img = Image.fromarray(normalized).convert("RGB")
        else:
            if pixels.ndim == 3:
                pixels = pixels[0]
            if pixels.ndim != 2:
                raise ValueError("Desteklenmeyen DICOM piksel dizisi boyutu.")
            p_min = float(np.min(pixels))
            p_max = float(np.max(pixels))
            if p_max > p_min:
                scaled = ((pixels - p_min) / (p_max - p_min) * 255.0).astype(np.uint8)
            else:
                scaled = np.zeros_like(pixels, dtype=np.uint8)
            pil_img = Image.fromarray(scaled, mode="L").convert("RGB")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"DICOM görüntüsü PDF için dönüştürülemedi: {exc}") from exc

    img_buf = io.BytesIO()
    pil_img.save(img_buf, format="PNG")
    img_bytes = img_buf.getvalue()

    metadata_fields = [
        ("Dosya", input_path.name),
        ("Hasta", str(getattr(dataset, "PatientName", "-"))),
        ("Hasta ID", str(getattr(dataset, "PatientID", "-"))),
        ("Modalite", str(getattr(dataset, "Modality", "-"))),
        ("Tarih", str(getattr(dataset, "StudyDate", "-"))),
        ("Açıklama", str(getattr(dataset, "SeriesDescription", "-"))),
    ]

    doc = fitz.open()
    try:
        page = doc.new_page(width=A4_RECT.width, height=A4_RECT.height)
        _insert_unicode_text(page, (36, 46), "DICOM Görüntü Raporu", fontsize=16, color=(0.1, 0.1, 0.12))
        y = 72
        for label, value in metadata_fields:
            _insert_unicode_text(page, (36, y), f"{label}: {value}", fontsize=10, color=(0.25, 0.25, 0.28))
            y += 16
        target = _fit_rect(
            pil_img.width,
            pil_img.height,
            A4_RECT.width - 72,
            A4_RECT.height - y - 56,
            36,
            y + 20,
        )
        page.insert_image(target, stream=img_bytes)
        doc.save(output_path, garbage=3, deflate=True)
    finally:
        doc.close()
    return output_path


def eps_to_pdf(input_path: Path, output_path: Path) -> Path:
    gs_path = find_ghostscript()
    if not gs_path:
        raise ExternalToolMissingError(
            "Ghostscript (gs) kurulu değil. EPS'den PDF'ye dönüştürme işlemi için Ghostscript yüklenmelidir."
        )
    completed = subprocess.run(
        [
            gs_path,
            "-dSAFER",
            "-dBATCH",
            "-dNOPAUSE",
            "-dEPSCrop",
            "-sDEVICE=pdfwrite",
            f"-sOutputFile={output_path}",
            str(input_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
        creationflags=SUBPROCESS_FLAGS,
    )
    if completed.returncode != 0 or not output_path.is_file() or output_path.stat().st_size == 0:
        detail = (completed.stderr or completed.stdout or "EPS dönüştürme başarısız.").strip()
        raise RuntimeError(detail)
    return output_path
