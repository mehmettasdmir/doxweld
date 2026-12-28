import csv
from functools import lru_cache
import io
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import pymupdf as fitz
from backend.core.external_tools import SUBPROCESS_FLAGS, _safe_which
from backend.core.file_utils import (
    MAX_PIXMAP_PIXELS,
    cleanup_dir,
    ensure_not_encrypted,
    get_unicode_font_path,
)

MAX_OCR_PAGES = 100
_OCR_TIMEOUT_SECONDS = 300

_WIN_LANG_LIST_SCRIPT = (
    "$ErrorActionPreference = 'Stop'\n"
    "$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]\n"
    "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n"
    "$langs = @([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag })\n"
    "$langs | ConvertTo-Json -Compress\n"
)

_WIN_OCR_BATCH_SCRIPT = (
    "$ErrorActionPreference = 'Stop'\n"
    "Add-Type -AssemblyName System.Runtime.WindowsRuntime\n"
    "$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]\n"
    "$null = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]\n"
    "$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]\n"
    "$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]\n"
    "function Await($op, $type) {\n"
    "  $t = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op))\n"
    "  try { $t.Wait(-1) | Out-Null; return $t.Result } catch { throw $t.Exception.InnerException }\n"
    "}\n"
    "$manifest = Get-Content -Raw -Encoding UTF8 $env:DOXWELD_OCR_MANIFEST | ConvertFrom-Json\n"
    "$langTag = [string]$manifest.lang\n"
    "$avail = @([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages)\n"
    "$engine = $null\n"
    "if ($langTag -and $langTag -ne 'auto') {\n"
    "  $target = $langTag.ToLowerInvariant()\n"
    "  $matched = $avail | Where-Object { $_.LanguageTag.ToLowerInvariant() -eq $target -or $_.LanguageTag.ToLowerInvariant().StartsWith($target + '-') } | Select-Object -First 1\n"
    "  if ($null -ne $matched) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($matched) }\n"
    "}\n"
    "if ($null -eq $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }\n"
    "if ($null -eq $engine -and $avail.Count -gt 0) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($avail[0]) }\n"
    "if ($null -eq $engine) { throw 'NO_WINDOWS_OCR_ENGINE' }\n"
    "$results = @()\n"
    "foreach ($imgPath in $manifest.images) {\n"
    "  $fs = [System.IO.File]::OpenRead([string]$imgPath)\n"
    "  try {\n"
    "    $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)\n"
    "    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])\n"
    "    $bmp = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])\n"
    "    $res = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])\n"
    "    $words = @()\n"
    "    foreach ($line in $res.Lines) {\n"
    "      foreach ($w in $line.Words) {\n"
    "        $r = $w.BoundingRect\n"
    "        $words += @{ text = [string]$w.Text; x = [double]$r.X; y = [double]$r.Y; w = [double]$r.Width; h = [double]$r.Height }\n"
    "      }\n"
    "    }\n"
    "    $results += @{ width = [int]$bmp.PixelWidth; height = [int]$bmp.PixelHeight; text = [string]$res.Text; lang = [string]$engine.RecognizerLanguage.LanguageTag; words = $words }\n"
    "  } finally {\n"
    "    $fs.Dispose()\n"
    "  }\n"
    "}\n"
    "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n"
    "ConvertTo-Json -InputObject @($results) -Compress -Depth 6\n"
)


def _system32_bin(name: str) -> str:
    candidate = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / name
    return str(candidate) if candidate.is_file() else name


def _powershell_bin() -> str:
    return _system32_bin(r"WindowsPowerShell\v1.0\powershell.exe")


def find_tesseract() -> str | None:
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return _safe_which("tesseract")


@lru_cache(maxsize=1)
def detect_windows_ocr_languages() -> tuple[str, ...]:
    if sys.platform != "win32":
        return ()
    try:
        completed = subprocess.run(
            [_powershell_bin(), "-NoProfile", "-NonInteractive", "-Command", _WIN_LANG_LIST_SCRIPT],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
        if completed.returncode != 0 or not completed.stdout.strip():
            return ()
        parsed = json.loads(completed.stdout.strip())
        if isinstance(parsed, str):
            return (parsed,) if parsed else ()
        if isinstance(parsed, list):
            return tuple(str(item) for item in parsed if str(item).strip())
        return ()
    except Exception:
        return ()


def _run_windows_ocr_batch(image_paths: list[Path], language: str, work_dir: Path) -> list[dict]:
    if sys.platform != "win32":
        raise RuntimeError("Windows OCR yalnızca Windows üzerinde kullanılabilir.")
    manifest_path = work_dir / "ocr_manifest.json"
    manifest_path.write_text(
        json.dumps({"lang": language or "auto", "images": [str(p.resolve()) for p in image_paths]}, ensure_ascii=False),
        encoding="utf-8",
    )
    env = {**os.environ, "DOXWELD_OCR_MANIFEST": str(manifest_path.resolve())}
    proc = subprocess.Popen(
        [_powershell_bin(), "-NoProfile", "-NonInteractive", "-Command", _WIN_OCR_BATCH_SCRIPT],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        creationflags=SUBPROCESS_FLAGS,
    )
    try:
        stdout, stderr = proc.communicate(timeout=_OCR_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as exc:
        subprocess.run(
            [_system32_bin("taskkill.exe"), "/T", "/F", "/PID", str(proc.pid)],
            capture_output=True,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
        try:
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        raise RuntimeError("OCR işlemi zaman aşımına uğradı.") from exc
    if proc.returncode != 0:
        detail = (stderr or stdout or "").strip()
        raise RuntimeError(detail or "Windows OCR çalıştırılamadı.")
    raw = (stdout or "").strip()
    if not raw:
        return []
    parsed = json.loads(raw)
    if isinstance(parsed, dict):
        return [parsed]
    return parsed if isinstance(parsed, list) else []


def _map_tesseract_lang(language: str) -> str:
    tag = (language or "auto").strip().lower()
    if tag.startswith("tr"):
        return "tur"
    if tag.startswith("en"):
        return "eng"
    return "tur+eng"


def _run_tesseract_batch(image_paths: list[Path], language: str) -> list[dict]:
    tess_bin = find_tesseract()
    if not tess_bin:
        raise ValueError(
            "Sistemde kullanılabilir bir OCR motoru veya dil paketi bulunamadı. "
            "Windows Dil Ayarlarından Türkçe/İngilizce OCR paketini veya Tesseract OCR'ı kurun."
        )
    tess_lang = _map_tesseract_lang(language)
    results: list[dict] = []
    for img_path in image_paths:
        completed = subprocess.run(
            [tess_bin, str(img_path), "stdout", "-l", tess_lang, "tsv"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
        if completed.returncode != 0:
            raise ValueError("Tesseract OCR çalıştırılamadı veya seçili dil paketi eksik.")
        words: list[dict] = []
        tokens: list[str] = []
        reader = csv.DictReader(io.StringIO(completed.stdout), delimiter="\t")
        for row in reader:
            text = (row.get("text") or "").strip()
            if not text:
                continue
            try:
                conf = float(row.get("conf") or "-1")
                if conf < 0:
                    continue
                x = float(row.get("left") or 0)
                y = float(row.get("top") or 0)
                w = float(row.get("width") or 0)
                h = float(row.get("height") or 0)
            except ValueError:
                continue
            tokens.append(text)
            words.append({"text": text, "x": x, "y": y, "w": w, "h": h})
        results.append({"width": 0, "height": 0, "text": " ".join(tokens), "words": words})
    return results


def _load_ocr_font() -> fitz.Font:
    font_path = get_unicode_font_path()
    if font_path:
        try:
            return fitz.Font(fontfile=font_path)
        except Exception:
            pass
    return fitz.Font("helv")


def ocr_pdf(
    input_path: Path,
    output_path: Path,
    language: str = "auto",
    output_mode: str = "searchable_pdf",
    dpi: int = 200,
) -> tuple[Path, int, str | None]:
    mode = (output_mode or "searchable_pdf").strip().lower()
    if mode not in ("searchable_pdf", "text"):
        raise ValueError("Geçersiz OCR çıktı modu.")
    lang = (language or "auto").strip().lower()
    if lang not in ("auto", "tr", "en"):
        lang = "auto"
    safe_dpi = max(150, min(int(dpi), 300))

    ocr_dir = Path(tempfile.mkdtemp(prefix="ocr_", dir=str(output_path.parent)))
    try:
        with fitz.open(input_path) as doc:
            ensure_not_encrypted(doc, "OCR (Taranmış PDF)")
            total_pages = len(doc)
            if total_pages == 0:
                raise ValueError("Belgede hiç sayfa bulunamadı.")
            if total_pages > MAX_OCR_PAGES:
                raise ValueError(f"OCR işlemi tek seferde en fazla {MAX_OCR_PAGES} sayfa destekler.")

            image_paths: list[Path] = []
            page_dims: list[tuple[int, int]] = []
            for idx in range(total_pages):
                page = doc[idx]
                rect = page.rect
                scale = safe_dpi / 72.0
                est_pixels = (rect.width * scale) * (rect.height * scale)
                if est_pixels > MAX_PIXMAP_PIXELS and est_pixels > 0:
                    scale *= math.sqrt(MAX_PIXMAP_PIXELS / est_pixels)
                pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False)
                img_path = ocr_dir / f"page_{idx + 1:04d}.png"
                pix.save(str(img_path))
                image_paths.append(img_path)
                page_dims.append((pix.width, pix.height))

            notice: str | None = None
            engine_results: list[dict]
            if detect_windows_ocr_languages():
                try:
                    engine_results = _run_windows_ocr_batch(image_paths, lang, ocr_dir)
                    if lang != "auto" and engine_results:
                        used_lang = str(engine_results[0].get("lang") or "").lower()
                        if used_lang and used_lang != lang and not used_lang.startswith(f"{lang}-"):
                            notice = (
                                f"İstenen OCR dil paketi ({lang}) bulunamadı; "
                                f"yedek dil ({engine_results[0].get('lang')}) kullanıldı."
                            )
                except Exception:
                    if find_tesseract():
                        engine_results = _run_tesseract_batch(image_paths, lang)
                        notice = "Windows OCR kullanılamadığı için Tesseract motoru ile işlendi."
                    else:
                        raise ValueError("Windows OCR işlemi tamamlanamadı. Dil paketini kontrol edip tekrar deneyin.")
            else:
                engine_results = _run_tesseract_batch(image_paths, lang)
                notice = "Tesseract OCR motoru kullanıldı."

            total_words = 0
            if mode == "text":
                sections: list[str] = []
                for idx in range(total_pages):
                    res = engine_results[idx] if idx < len(engine_results) else {}
                    page_text = str(res.get("text") or "").strip()
                    words = res.get("words") or []
                    total_words += len(words)
                    sections.append(f"--- Sayfa {idx + 1} ---\n{page_text}".rstrip())
                output_path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
                return output_path, total_words, notice

            font = _load_ocr_font()
            for idx in range(total_pages):
                page = doc[idx]
                rect = page.rect
                res = engine_results[idx] if idx < len(engine_results) else {}
                words = res.get("words") or []
                img_w = float(res.get("width") or page_dims[idx][0] or 1)
                img_h = float(res.get("height") or page_dims[idx][1] or 1)
                sx = rect.width / max(img_w, 1.0)
                sy = rect.height / max(img_h, 1.0)
                page_rot = int(page.rotation or 0) % 360
                derot = page.derotation_matrix

                if page_rot == 0:
                    tw = fitz.TextWriter(rect)
                    wrote_any = False
                    for word in words:
                        token = str(word.get("text") or "").strip()
                        if not token:
                            continue
                        try:
                            wx = float(word.get("x") or 0) * sx + rect.x0
                            wy = float(word.get("y") or 0) * sy + rect.y0
                            ww = max(float(word.get("w") or 1) * sx, 1.0)
                            wh = max(float(word.get("h") or 1) * sy, 1.0)
                        except (TypeError, ValueError):
                            continue
                        fontsize = max(4.0, min(wh * 0.88, 96.0))
                        base_w = font.text_length(token, fontsize=fontsize)
                        if base_w > 0:
                            scaled_size = fontsize * (ww / base_w)
                            fontsize = max(4.0, min(scaled_size, wh * 1.15, 96.0))
                        tw.append((wx, wy + wh * 0.85), token, font=font, fontsize=fontsize)
                        wrote_any = True
                        total_words += 1
                    if wrote_any:
                        tw.write_text(page, render_mode=3, overlay=True)
                else:
                    pivot_v = fitz.Point((rect.x0 + rect.x1) / 2.0, (rect.y0 + rect.y1) / 2.0)
                    pivot_u = pivot_v * derot
                    tw = fitz.TextWriter(rect)
                    wrote_any = False
                    for word in words:
                        token = str(word.get("text") or "").strip()
                        if not token:
                            continue
                        try:
                            wx = float(word.get("x") or 0) * sx + rect.x0
                            wy = float(word.get("y") or 0) * sy + rect.y0
                            ww = max(float(word.get("w") or 1) * sx, 1.0)
                            wh = max(float(word.get("h") or 1) * sy, 1.0)
                        except (TypeError, ValueError):
                            continue
                        fontsize = max(4.0, min(wh * 0.88, 96.0))
                        base_w = font.text_length(token, fontsize=fontsize)
                        if base_w > 0:
                            scaled_size = fontsize * (ww / base_w)
                            fontsize = max(4.0, min(scaled_size, wh * 1.15, 96.0))
                        dx = wx - pivot_v.x
                        dy = (wy + wh * 0.85) - pivot_v.y
                        tw.append((pivot_u.x + dx, pivot_u.y + dy), token, font=font, fontsize=fontsize)
                        wrote_any = True
                        total_words += 1
                    if wrote_any:
                        tw.write_text(page, render_mode=3, morph=(pivot_u, fitz.Matrix(page_rot)), overlay=True)

            doc.save(output_path, garbage=3, deflate=True)
            return output_path, total_words, notice
    finally:
        cleanup_dir(ocr_dir)
