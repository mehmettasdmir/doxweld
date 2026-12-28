# Doxweld

[Türkçe](README.md) | **English**

An offline, ad-free desktop PDF studio for Windows. Combines **40 PDF tools across 5 categories** in one application; **37 tools** work out of the box with no extra software installed.

![Doxweld Dark Studio](assets/screenshots/doxweld-dark.png)

![Doxweld Daylight Paper](assets/screenshots/doxweld-light.png)

## Features and Tools

| Category | Tools |
| :--- | :--- |
| **Office to PDF (6)** | Word, Excel, PowerPoint, OpenOffice, Publisher *(limited)*, iWork *(limited)* |
| **Other to PDF (6)** | HTML, Images, AutoCAD (DXF / DWG *(limited)*), eBooks (EPUB), DICOM, EPS |
| **Convert from PDF (7)** | Word, Excel, PowerPoint, JPG, PNG, Extract PDF Images (ZIP), PDF/A |
| **Organize & Security (10)** | Merge, Split, **Organize Pages** (drag-and-drop thumbnails), Protect (AES-256), Unlock, **Visual Redaction**, **Sign PDF** (draw / PNG), **Clean Metadata**, **Compare PDF** (visual & text diff report), **Text & Form Fill** |
| **PDF Tools (11)** | General Converter, Compress, Delete Pages, Rotate, Flatten, Repair, Print-Ready PDF, **Add Watermark**, **Add Page Numbers**, **OCR (Searchable PDF)**, **Batch Process** (ZIP) |

- **Dual Theme & Bilingual UI:** **Dark Studio** and **Daylight Paper** themes, **TR / EN** interface.
- **Smart File Flow & Chaining:** Drop a file once to filter compatible tools automatically; after processing, click **"Continue with this output"** to chain directly into the next tool or **"Show in Folder"** to reveal it in Windows Explorer.
- **Shortcuts & Windows Integration:** `Ctrl+K` search, `Ctrl+O` open file; optional PDF right-click menu in the installer (*Open with Doxweld*, *Compress PDF*, *Convert to Word*, *OCR*) (`HKCU`, no administrator rights required).

## Privacy and Security

- **Local processing:** Documents are never uploaded to external cloud servers; all conversions run locally on your PC.
- **HTML → PDF hardening:** Before rendering, `<script>`, `<iframe>`, `<object>`, `<embed>`, `<applet>`, `<link>`, `<base>`, and `<meta http-equiv="refresh">` tags; all `on*` event attributes (`onerror`, `onload`, `onclick`, etc.); external `http://` / `https://` / `//` / `file:///` URLs, local file paths, external SVG references (`<image>`, `<use>`, `<feImage>`); and CSS `@import` / external `url(...)` expressions are stripped. Only safe in-document `#id` fragments and inline `data:image/*;base64,...` images are kept.
- **True permanent redaction (Visual Redaction):** Highlighted text and drawn boxes are not merely covered with black rectangles. Using PyMuPDF `apply_redactions(images=PDF_REDACT_IMAGE_PIXELS, graphics=PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED, text=PDF_REDACT_TEXT_REMOVE)`, **underlying text, touching vector strokes, and overlapping image pixels are permanently destroyed**, and matching metadata/TOC entries are scrubbed.
- **Opt-in update checks:** Doxweld does not connect to the internet by default. It only queries GitHub Releases when you click *"Check for Updates"* (or enable startup checks yourself), and verifies downloaded installers against `SHA256SUMS.txt`.

## Installation (Windows x64)

### Installer Wizard (Recommended)
1. Download `Doxweld-Setup-1.0.5.exe` (`~52 MB`) from the [Releases page](https://github.com/mehmettasdmir/doxweld/releases/latest).
2. Choose English or Turkish setup language; optionally select **Ghostscript**, **LibreOffice**, or the **right-click menu** component.
3. The app installs to `%LOCALAPPDATA%\Programs\Doxweld` and opens when setup completes.

### Portable Version
1. Download `Doxweld-Windows-x64.zip` from the [Releases page](https://github.com/mehmettasdmir/doxweld/releases/latest).
2. This ZIP archive contains the **single standalone `Doxweld.exe`** produced by `build_app.py --mode onefile`; extract `Doxweld.exe` from the archive and run it directly (no installation required).

### Windows SmartScreen & SHA-256 Verification
Because builds do not yet have code signing, **Windows SmartScreen** may show a *"Windows protected your PC"* prompt on first launch. After verifying the file checksum, click **More info → Run anyway** to continue.

Verify your download against `SHA256SUMS.txt` in PowerShell:

```powershell
Get-FileHash .\Doxweld-Setup-1.0.5.exe -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

The SHA-256 hash printed by `Get-FileHash` **must match the exact value** listed for that filename in `SHA256SUMS.txt`; do not run the file if they differ.

### Optional System Tools & Limited Format Support
**37 of 40 tools** work directly with no extra installs.

- **Offline OCR:** Uses built-in **Windows OCR** language packs (`tr`, `en`) with **Tesseract OCR** as an automatic fallback when installed.

For Office conversions, the engine priority order is: **LibreOffice → MS Office COM → Built-in Python Engine**.

- **LibreOffice or Microsoft Office:** Legacy binary **`.doc`, `.xls`, `.ppt`** files can be converted using either LibreOffice or Microsoft Office if installed.
- **LibreOffice only:** Publisher (`.pub`), iWork (`.pages`, `.numbers`, `.key`), and AutoCAD `.dwg` files require LibreOffice.
  > **Limited support:** `.dwg`, Publisher (`.pub`), and iWork conversions depend on LibreOffice import filters and may lose layout fidelity on complex files. For AutoCAD drawings, prefer **`.dxf`** whenever possible.
- **Ghostscript:** Required for EPS → PDF, and used as the advanced engine for PDF/A, compression, repair, and CMYK print-ready profiles.

- **winget manifests:** Versioned manifests live under `winget/manifests/m/mehmettasdmir/Doxweld/` alongside the `scripts/update_winget_manifest.py` generator helper.

## Developer Setup

### Prerequisites
- Python 3.11+ (verified with 3.13)
- Node.js 20+
- Inno Setup 6 (optional, for building the Windows installer)

### Run from Source & Test
```powershell
git clone https://github.com/mehmettasdmir/doxweld.git
cd doxweld
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend install
npm.cmd --prefix frontend run build
backend\.venv\Scripts\python.exe start.py
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### Packaging
```powershell
backend\.venv\Scripts\python.exe -m pip install pyinstaller
backend\.venv\Scripts\python.exe build_app.py --mode onedir
backend\.venv\Scripts\python.exe build_app.py --mode onefile
backend\.venv\Scripts\python.exe build_app.py --mode all --repo mehmettasdmir/doxweld
```
- `--mode onedir`: Builds the fast-startup `dist\Doxweld\Doxweld.exe` folder (including `_internal\`), compiles `dist\Doxweld-Setup-1.0.5.exe` when Inno Setup is installed, and writes `dist\SHA256SUMS.txt`.
- `--mode onefile`: Builds the standalone single-file `dist\Doxweld.exe`, packages it into `dist\Doxweld-Windows-x64.zip`, and writes `dist\SHA256SUMS.txt`.
- `--mode all --repo mehmettasdmir/doxweld`: Builds both the installer (`onedir` + Inno Setup) and the standalone portable ZIP (`onefile`), writes combined `dist\SHA256SUMS.txt`, and embeds the update repository slug.

## Publishing a GitHub Release

Pushing a `v*` tag triggers GitHub Actions to run tests and publish the installer, portable ZIP, and `SHA256SUMS.txt` on the Releases page:

```powershell
git tag v1.0.5
git push origin main v1.0.5
```

## License

This project is licensed under the [GNU Affero General Public License v3.0 (AGPL-3.0)](LICENSE).
