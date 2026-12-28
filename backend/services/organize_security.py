import re
from pathlib import Path
import pikepdf
import pymupdf as fitz
from backend.core.file_utils import (
    MAX_PDF_PROCESS_PAGES,
    ensure_not_encrypted,
    parse_split_ranges,
    turkish_fold,
    zip_files,
)

CATEGORY = "organize_security"


def merge_pdfs(input_paths: list[Path], output_path: Path) -> Path:
    if len(input_paths) < 2:
        raise ValueError("Birleştirme için en az 2 PDF dosyası yüklenmelidir.")
    merged = fitz.open()
    try:
        for path in input_paths:
            try:
                with fitz.open(path) as source:
                    ensure_not_encrypted(source, f"PDF Birleştir ({path.name})")
                    merged.insert_pdf(source)
            except ValueError:
                raise
            except Exception as exc:
                raise ValueError(f"PDF dosyası okunamadı veya bozuk ({path.name}): {exc}") from exc
        if len(merged) == 0:
            raise ValueError("Birleştirilecek PDF dosyalarında sayfa bulunamadı.")
        merged.save(output_path, garbage=3, deflate=True)
    finally:
        merged.close()
    return output_path


def split_pdf(
    input_path: Path,
    output_dir: Path,
    mode: str = "ranges",
    ranges: str = "",
) -> tuple[Path, str, str]:
    with fitz.open(input_path) as source:
        ensure_not_encrypted(source, "PDF Böl")
        total_pages = len(source)
        if total_pages == 0:
            raise ValueError("PDF dosyası boş.")
        stem = input_path.stem
        generated: list[Path] = []

        if mode == "every_page":
            if total_pages > MAX_PDF_PROCESS_PAGES:
                raise ValueError(f"Tek tek bölme en fazla {MAX_PDF_PROCESS_PAGES} sayfalık PDF destekler.")
            for index in range(total_pages):
                part_path = output_dir / f"{stem}_sayfa_{index + 1}.pdf"
                with fitz.open() as part_doc:
                    part_doc.insert_pdf(source, from_page=index, to_page=index)
                    part_doc.save(part_path, garbage=3, deflate=True)
                generated.append(part_path)
            zip_path = output_dir / f"{stem}_bolunmus.zip"
            zip_files(generated, zip_path)
            return zip_path, f"{stem}_bolunmus.zip", "application/zip"

        if mode != "ranges":
            raise ValueError("Geçersiz bölme modu. 'ranges' veya 'every_page' kullanın.")

        groups = parse_split_ranges(ranges, total_pages)
        for group_index, pages in enumerate(groups, start=1):
            label = (
                f"{pages[0] + 1}"
                if len(pages) == 1
                else f"{pages[0] + 1}-{pages[-1] + 1}"
            )
            part_path = output_dir / f"{stem}_parca_{group_index}_s{label}.pdf"
            with fitz.open() as part_doc:
                for page_index in pages:
                    part_doc.insert_pdf(source, from_page=page_index, to_page=page_index)
                part_doc.save(part_path, garbage=3, deflate=True)
            generated.append(part_path)

        if len(generated) == 1:
            return generated[0], generated[0].name, "application/pdf"

        zip_path = output_dir / f"{stem}_bolunmus.zip"
        zip_files(generated, zip_path)
        return zip_path, f"{stem}_bolunmus.zip", "application/zip"


def protect_pdf(
    input_path: Path,
    output_path: Path,
    user_password: str,
    owner_password: str | None = None,
    allow_print: bool = True,
    allow_copy: bool = False,
) -> Path:
    if not user_password:
        raise ValueError("Kullanıcı şifresi boş bırakılamaz.")
    effective_owner = owner_password if owner_password else user_password
    permissions = pikepdf.Permissions(
        print_lowres=allow_print,
        print_highres=allow_print,
        extract=allow_copy,
        modify_assembly=False,
        modify_annotation=False,
        modify_form=False,
        modify_other=False,
        accessibility=True,
    )
    encryption = pikepdf.Encryption(
        user=user_password,
        owner=effective_owner,
        R=6,
        allow=permissions,
    )
    try:
        with pikepdf.open(input_path) as pdf:
            pdf.save(output_path, encryption=encryption)
    except pikepdf.PasswordError as exc:
        raise ValueError("PDF zaten şifreli. Önce 'PDF kilidini aç' aracını kullanın.") from exc
    return output_path


def unlock_pdf(input_path: Path, output_path: Path, password: str) -> Path:
    try:
        with pikepdf.open(input_path, password=password) as pdf:
            pdf.save(output_path)
    except pikepdf.PasswordError as exc:
        raise ValueError("PDF şifresi hatalı veya dosya açılamıyor.") from exc
    return output_path


def _find_case_insensitive_rects(page: fitz.Page, keyword: str) -> list[fitz.Rect]:
    rects = page.search_for(keyword)
    found = list(rects)
    target_folded = turkish_fold(keyword).strip()
    if target_folded:
        words = page.get_text("words")
        target_tokens = target_folded.split()
        if len(target_tokens) == 1:
            for word in words:
                if target_folded in turkish_fold(str(word[4])):
                    candidate = fitz.Rect(word[0], word[1], word[2], word[3])
                    if not any(existing.intersects(candidate) for existing in found):
                        found.append(candidate)
        else:
            count = len(target_tokens)
            for idx in range(len(words) - count + 1):
                window = words[idx : idx + count]
                phrase = " ".join(turkish_fold(str(w[4])) for w in window)
                if target_folded in phrase:
                    rect = fitz.Rect(window[0][0], window[0][1], window[0][2], window[0][3])
                    for w in window[1:]:
                        rect |= fitz.Rect(w[0], w[1], w[2], w[3])
                    if not any(existing.intersects(rect) for existing in found):
                        found.append(rect)
    return found


def _resolve_area_rect(page: fitz.Page, area: dict) -> fitz.Rect | None:
    try:
        x0 = float(area["x0"])
        y0 = float(area["y0"])
        x1 = float(area["x1"])
        y1 = float(area["y1"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Sansür alanı x0, y0, x1, y1 sayısal koordinatlarını içermelidir.") from exc
    if max(abs(x0), abs(y0), abs(x1), abs(y1)) <= 1.0:
        w = page.rect.width
        h = page.rect.height
        rect = fitz.Rect(x0 * w, y0 * h, x1 * w, y1 * h)
    else:
        rect = fitz.Rect(x0, y0, x1, y1)
    rect = rect.normalize()
    if (page.rotation or 0) % 360 != 0:
        rect = (rect * page.derotation_matrix).normalize()
    return rect


def _scrub_text_value(text: str, keywords: list[str], case_sensitive: bool) -> tuple[str, int]:
    hits = 0
    updated = text
    for kw in keywords:
        if case_sensitive:
            if kw in updated:
                hits += updated.count(kw)
                updated = updated.replace(kw, "")
        else:
            pattern = re.compile(re.escape(kw), re.IGNORECASE)
            new_text, count = pattern.subn("", updated)
            if count > 0:
                updated = new_text
                hits += count
            else:
                folded_kw = turkish_fold(kw)
                if folded_kw and folded_kw in turkish_fold(updated):
                    updated = ""
                    hits += 1
    return updated, hits


def _scrub_metadata_and_toc(doc: fitz.Document, keywords: list[str], case_sensitive: bool) -> int:
    if not keywords:
        return 0
    scrubbed = 0
    meta = dict(doc.metadata or {})
    meta_changed = False
    for key, value in meta.items():
        if isinstance(value, str) and value:
            new_value, hits = _scrub_text_value(value, keywords, case_sensitive)
            if hits > 0:
                meta[key] = new_value
                scrubbed += hits
                meta_changed = True
    if meta_changed:
        doc.set_metadata(meta)

    try:
        xmp = doc.get_xml_metadata()
        if xmp:
            _, xmp_hits = _scrub_text_value(xmp, keywords, case_sensitive)
            if xmp_hits > 0:
                doc.del_xml_metadata()
                scrubbed += xmp_hits
    except Exception:
        pass

    try:
        toc = doc.get_toc()
        if toc:
            toc_changed = False
            new_toc = []
            for entry in toc:
                if len(entry) >= 2 and isinstance(entry[1], str):
                    cleaned_title, hits = _scrub_text_value(entry[1], keywords, case_sensitive)
                    if hits > 0:
                        entry = [entry[0], cleaned_title or "[Sansürlendi]", *entry[2:]]
                        scrubbed += hits
                        toc_changed = True
                new_toc.append(entry)
            if toc_changed:
                doc.set_toc(new_toc)
    except Exception:
        pass
    return scrubbed


def redact_pdf(
    input_path: Path,
    output_path: Path,
    keywords: list[str] | None = None,
    areas: list[dict] | None = None,
    case_sensitive: bool = False,
) -> tuple[Path, int]:
    cleaned_keywords = [kw.strip() for kw in (keywords or []) if kw.strip()]
    area_list = areas or []
    if not cleaned_keywords and not area_list:
        raise ValueError("Sansürlenecek en az bir kelime veya alan belirtilmelidir.")

    validated_areas: list[tuple[int, dict]] = []
    for area in area_list:
        if not isinstance(area, dict):
            raise ValueError("Her sansür alanı bir JSON nesnesi ({page, x0, y0, x1, y1}) olmalıdır.")
        raw_page = area.get("page", 1)
        if raw_page is None or isinstance(raw_page, bool):
            raise ValueError("Sansür alanı 'page' değeri geçerli bir tam sayı olmalıdır.")
        try:
            page_num = int(raw_page)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Geçersiz sansür sayfa numarası: {raw_page}") from exc
        if page_num < 0:
            raise ValueError("Sansür sayfa numarası negatif olamaz.")
        validated_areas.append((page_num, area))

    redacted_count = 0
    with fitz.open(input_path) as doc:
        ensure_not_encrypted(doc, "PDF Sansürle")
        for page_index, page in enumerate(doc):
            page_hits = 0
            for keyword in cleaned_keywords:
                if case_sensitive:
                    flags = fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_PRESERVE_LIGATURES
                    matches = [
                        rect
                        for rect in page.search_for(keyword, flags=flags)
                        if keyword in page.get_text("text", clip=rect)
                    ]
                else:
                    matches = _find_case_insensitive_rects(page, keyword)
                for rect in matches:
                    page.add_redact_annot(rect, fill=(0, 0, 0))
                    page_hits += 1

            area_rects: list[fitz.Rect] = []
            for target_page, area in validated_areas:
                if target_page == 0 or target_page == page_index + 1:
                    rect = _resolve_area_rect(page, area)
                    if rect and not rect.is_empty:
                        page.add_redact_annot(rect, fill=(0, 0, 0))
                        area_rects.append(rect)
                        page_hits += 1

            if page_hits > 0:
                page.apply_redactions(
                    images=fitz.PDF_REDACT_IMAGE_PIXELS,
                    graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED,
                    text=fitz.PDF_REDACT_TEXT_REMOVE,
                )
                redacted_count += page_hits

            if area_rects:
                for annot in list(page.annots() or []):
                    if any(r.intersects(annot.rect) for r in area_rects):
                        page.delete_annot(annot)
                for widget in list(page.widgets() or []):
                    if any(r.intersects(widget.rect) for r in area_rects):
                        page.delete_widget(widget)
                for link in list(page.get_links() or []):
                    link_rect = link.get("from")
                    if link_rect and any(r.intersects(fitz.Rect(link_rect)) for r in area_rects):
                        page.delete_link(link)

            if cleaned_keywords:
                for annot in list(page.annots() or []):
                    info = annot.info or {}
                    content = str(info.get("content") or "")
                    title = str(info.get("title") or "")
                    _, h1 = _scrub_text_value(content, cleaned_keywords, case_sensitive)
                    _, h2 = _scrub_text_value(title, cleaned_keywords, case_sensitive)
                    if h1 > 0 or h2 > 0:
                        page.delete_annot(annot)
                        redacted_count += h1 + h2

                for widget in list(page.widgets() or []):
                    fval = str(widget.field_value or "")
                    _, wh = _scrub_text_value(fval, cleaned_keywords, case_sensitive)
                    if wh > 0:
                        page.delete_widget(widget)
                        redacted_count += wh

                for link in list(page.get_links() or []):
                    uri = str(link.get("uri") or "")
                    if uri:
                        _, lh = _scrub_text_value(uri, cleaned_keywords, case_sensitive)
                        if lh > 0:
                            page.delete_link(link)
                            redacted_count += lh

        if cleaned_keywords:
            for emb_name in list(doc.embfile_names() or []):
                _, eh = _scrub_text_value(str(emb_name), cleaned_keywords, case_sensitive)
                if eh > 0:
                    doc.embfile_del(emb_name)
                    redacted_count += eh

        redacted_count += _scrub_metadata_and_toc(doc, cleaned_keywords, case_sensitive)
        doc.save(output_path, garbage=4, deflate=True, clean=True)
    return output_path, redacted_count


def organize_pdf(input_path: Path, output_path: Path, plan: list[dict]) -> Path:
    if not isinstance(plan, list) or not plan:
        raise ValueError("Düzenleme planında en az bir sayfa bulunmalıdır.")
    if len(plan) > MAX_PDF_PROCESS_PAGES:
        raise ValueError(f"Düzenleme planı en fazla {MAX_PDF_PROCESS_PAGES} sayfa içerebilir.")
    with fitz.open(input_path) as src:
        ensure_not_encrypted(src, "Sayfaları Düzenle")
        total = len(src)
        validated: list[tuple[int, int]] = []
        for entry in plan:
            if not isinstance(entry, dict):
                raise ValueError("Her sayfa planı bir nesne olmalıdır.")
            page_num = entry.get("page")
            if isinstance(page_num, bool) or not isinstance(page_num, int) or page_num < 1 or page_num > total:
                raise ValueError(f"Geçersiz sayfa numarası (1-{total}): {page_num}")
            rotation = entry.get("rotate", 0)
            if isinstance(rotation, bool) or not isinstance(rotation, int) or rotation % 90 != 0:
                raise ValueError(f"Döndürme açısı 90'ın katı olmalıdır: {rotation}")
            validated.append((page_num - 1, rotation % 360))

        dst = fitz.open()
        try:
            for page_index, delta_rot in validated:
                dst.insert_pdf(src, from_page=page_index, to_page=page_index)
                if delta_rot:
                    page = dst[-1]
                    page.set_rotation((int(page.rotation or 0) + delta_rot) % 360)
            dst.save(output_path, garbage=4, deflate=True)
        finally:
            dst.close()
    return output_path
