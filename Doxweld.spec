import os
from pathlib import Path

bundle_mode = os.environ.get("DOXWELD_BUNDLE_MODE", "onedir").strip().lower()


def _keep_data(entry):
    name = str(entry[0]).replace("\\", "/").lower()
    blocked = (
        "pymupdf/layout",
        "pymupdf/mupdf-devel",
        "pywebview-android.jar",
    )
    if name.endswith(".onnx") or any(token in name for token in blocked):
        return False
    return True


def _keep_binary(entry):
    name = str(entry[0]).replace("\\", "/").lower()
    blocked = (
        "pil/_avif",
        "pypdfium2",
        "onnxruntime",
        "lxml/objectify",
    )
    return not any(token in name for token in blocked)


extra_datas = [
    ("frontend/dist", "frontend/dist"),
    ("assets/doxweld.ico", "assets"),
]
if Path("assets/release_config.json").is_file():
    extra_datas.append(("assets/release_config.json", "assets"))

a = Analysis(
    ["start.py"],
    pathex=[],
    binaries=[],
    datas=extra_datas,
    hiddenimports=[
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.http.httptools_impl",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "backend.main",
        "backend.routers.health",
        "backend.routers.desktop",
        "backend.routers.updater",
        "backend.routers.office_to_pdf",
        "backend.routers.other_to_pdf",
        "backend.routers.pdf_to_other",
        "backend.routers.organize_security",
        "backend.routers.pdf_tools",
        "backend.routers.pdf_preview",
        "backend.routers.pdf_enhance",
        "backend.routers.pdf_advanced",
        "backend.services.pdf_preview",
        "backend.services.pdf_enhance",
        "backend.services.pdf_ocr",
        "backend.services.pdf_compare",
        "backend.services.pdf_annotate",
        "backend.services.batch_processor",
        "backend.services.updater",
        "backend.services.ms_office_com",
        "backend.services.office_fallback",
        "backend.services.office_docx_renderer",
        "backend.services.office_xlsx_renderer",
        "backend.services.office_pptx_renderer",
        "clr",
        "webview.platforms.edgechromium",
        "webview.platforms.winforms",
        "pdfplumber",
        "openpyxl",
        "pptx",
        "docx",
        "pydicom",
        "ezdxf",
        "ebooklib",
        "bs4",
        "pikepdf",
        "pymupdf",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "tkinter",
        "matplotlib",
        "scipy",
        "playwright",
        "onnxruntime",
        "pymupdf.layout",
        "pypdfium2",
        "pypdfium2_raw",
        "pydoc",
        "doctest",
        "test",
        "pygments",
        "networkx",
        "xlsxwriter",
        "lxml.objectify",
        "websockets",
        "wsproto",
        "httpx",
        "httpcore",
        "lib2to3",
        "distutils",
        "setuptools",
        "pkg_resources",
        "pip",
        "wheel",
        "IPython",
        "jupyter",
        "PIL.ImageTk",
        "PIL.ImageQt",
        "numpy.testing",
        "numpy.f2py",
        "xmlrpc",
        "pdb",
        "bdb",
        "profile",
        "cProfile",
        "trace",
        "turtle",
    ],
    noarchive=False,
    optimize=2,
)

a.datas = [entry for entry in a.datas if _keep_data(entry)]
a.binaries = [entry for entry in a.binaries if _keep_binary(entry)]

pyz = PYZ(a.pure)

if bundle_mode == "onefile":
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="Doxweld",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon="assets/doxweld.ico",
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="Doxweld",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon="assets/doxweld.ico",
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="Doxweld",
    )
