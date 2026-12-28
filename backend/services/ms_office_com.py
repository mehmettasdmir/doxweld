import os
import subprocess
import sys
from pathlib import Path
from backend.core.external_tools import SUBPROCESS_FLAGS, detect_ms_office

COM_APP_BY_EXT: dict[str, str] = {
    ".doc": "word",
    ".docx": "word",
    ".rtf": "word",
    ".txt": "word",
    ".dotx": "word",
    ".odt": "word",
    ".xls": "excel",
    ".xlsx": "excel",
    ".xlsm": "excel",
    ".csv": "excel",
    ".ods": "excel",
    ".ppt": "powerpoint",
    ".pptx": "powerpoint",
    ".pps": "powerpoint",
    ".ppsx": "powerpoint",
    ".odp": "powerpoint",
}

_WORD_SCRIPT = (
    "$ErrorActionPreference = 'Stop'\n"
    "$src = $env:DOXWELD_SRC\n"
    "$dst = $env:DOXWELD_DST\n"
    "$app = $null\n"
    "$doc = $null\n"
    "try {\n"
    "  $app = New-Object -ComObject Word.Application\n"
    "  $app.Visible = $false\n"
    "  $app.DisplayAlerts = 0\n"
    "  $app.AutomationSecurity = 3\n"
    "  $app.Options.UpdateLinksAtOpen = $false\n"
    "  $app.Options.UpdateFieldsAtPrint = $false\n"
    "  $doc = $app.Documents.Open($src, $false, $true)\n"
    "  $doc.ExportAsFixedFormat($dst, 17)\n"
    "} finally {\n"
    "  if ($null -ne $doc) { try { $doc.Close($false) } catch {}; try { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($doc) | Out-Null } catch {} }\n"
    "  if ($null -ne $app) { try { $app.Quit() } catch {}; try { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($app) | Out-Null } catch {} }\n"
    "}\n"
)

_EXCEL_SCRIPT = (
    "$ErrorActionPreference = 'Stop'\n"
    "$src = $env:DOXWELD_SRC\n"
    "$dst = $env:DOXWELD_DST\n"
    "$app = $null\n"
    "$wb = $null\n"
    "try {\n"
    "  $app = New-Object -ComObject Excel.Application\n"
    "  $app.Visible = $false\n"
    "  $app.DisplayAlerts = $false\n"
    "  $app.AutomationSecurity = 3\n"
    "  $wb = $app.Workbooks.Open($src, 0, $true)\n"
    "  $wb.ExportAsFixedFormat(0, $dst)\n"
    "} finally {\n"
    "  if ($null -ne $wb) { try { $wb.Close($false) } catch {}; try { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($wb) | Out-Null } catch {} }\n"
    "  if ($null -ne $app) { try { $app.Quit() } catch {}; try { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($app) | Out-Null } catch {} }\n"
    "}\n"
)

_POWERPOINT_SCRIPT = (
    "$ErrorActionPreference = 'Stop'\n"
    "$src = $env:DOXWELD_SRC\n"
    "$dst = $env:DOXWELD_DST\n"
    "$app = $null\n"
    "$pres = $null\n"
    "try {\n"
    "  $app = New-Object -ComObject PowerPoint.Application\n"
    "  $app.AutomationSecurity = 3\n"
    "  $pres = $app.Presentations.Open($src, -1, 0, 0)\n"
    "  $pres.SaveAs($dst, 32)\n"
    "} finally {\n"
    "  if ($null -ne $pres) { try { $pres.Close() } catch {}; try { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pres) | Out-Null } catch {} }\n"
    "  if ($null -ne $app) { try { $app.Quit() } catch {}; try { [System.Runtime.Interopservices.Marshal]::ReleaseComObject($app) | Out-Null } catch {} }\n"
    "}\n"
)

_SCRIPTS = {
    "word": _WORD_SCRIPT,
    "excel": _EXCEL_SCRIPT,
    "powerpoint": _POWERPOINT_SCRIPT,
}


def can_use_ms_office(ext: str) -> bool:
    if sys.platform != "win32":
        return False
    app_key = COM_APP_BY_EXT.get(ext.lower())
    if not app_key:
        return False
    return bool(detect_ms_office().get(app_key, False))


def convert_with_ms_office(input_path: Path, output_path: Path) -> Path:
    if sys.platform != "win32":
        raise RuntimeError("MS Office COM yalnızca Windows üzerinde desteklenir.")
    app_key = COM_APP_BY_EXT.get(input_path.suffix.lower())
    if not app_key or app_key not in _SCRIPTS:
        raise RuntimeError(f"MS Office COM bu formatı desteklemiyor: {input_path.suffix}")
    env = {
        **os.environ,
        "DOXWELD_SRC": str(input_path.resolve()),
        "DOXWELD_DST": str(output_path.resolve()),
    }
    ps_bin = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    powershell = str(ps_bin) if ps_bin.is_file() else "powershell.exe"
    proc = subprocess.Popen(
        [
            powershell,
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            _SCRIPTS[app_key],
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        creationflags=SUBPROCESS_FLAGS,
    )
    try:
        stdout, stderr = proc.communicate(timeout=90)
    except subprocess.TimeoutExpired as exc:
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
            capture_output=True,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
        proc.communicate()
        raise RuntimeError("MS Office PDF dönüşümü zaman aşımına uğradı.") from exc
    if proc.returncode != 0 or not output_path.is_file() or output_path.stat().st_size == 0:
        detail = (stderr or stdout or "MS Office PDF dönüşümü başarısız.").strip()
        raise RuntimeError(detail)
    return output_path
