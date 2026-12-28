import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from backend.core.config import APP_VERSION

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "build"
DIST_DIR = ROOT / "dist"
ONEDIR_DIR = DIST_DIR / "Doxweld"
ONEDIR_EXE = ONEDIR_DIR / "Doxweld.exe"
ONEFILE_EXE = DIST_DIR / "Doxweld.exe"
ZIP_PATH = DIST_DIR / "Doxweld-Windows-x64.zip"
SETUP_EXE = DIST_DIR / f"Doxweld-Setup-{APP_VERSION}.exe"
SUMS_PATH = DIST_DIR / "SHA256SUMS.txt"
RELEASE_CONFIG_PATH = ROOT / "assets" / "release_config.json"
ISS_PATH = ROOT / "installer" / "Doxweld.iss"

LEGACY_FILES = [
    DIST_DIR / "OmniPDF",
    DIST_DIR / "OmniPDF.exe",
    DIST_DIR / "OmniPDF-Windows-x64.zip",
]


def run_step(command: list[str], cwd: Path = ROOT, env: dict[str, str] | None = None) -> None:
    completed = subprocess.run(command, cwd=str(cwd), env=env, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"Adım başarısız oldu: {' '.join(command)}")


def find_iscc() -> str | None:
    for candidate in ("ISCC", "iscc"):
        found = shutil.which(candidate)
        if found:
            return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ]
    if local_app:
        candidates.insert(0, Path(local_app) / "Programs" / "Inno Setup 6" / "ISCC.exe")
    for path in candidates:
        if path.is_file():
            return str(path)
    return None


def safe_remove(path: Path) -> None:
    try:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.exists():
            path.unlink()
    except OSError as exc:
        print(f"Could not remove ({path.name}): {exc}")


def build_zip(exe_path: Path, zip_path: Path) -> Path:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(exe_path, arcname=exe_path.name)
    return zip_path


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(262144)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def write_checksums(targets: list[Path], out_path: Path) -> None:
    lines: list[str] = []
    for target in targets:
        if target.is_file():
            lines.append(f"{sha256_file(target)}  {target.name}")
    if lines:
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_pyinstaller(bundle_mode: str) -> None:
    safe_remove(BUILD_DIR)
    env = dict(os.environ)
    env["DOXWELD_BUNDLE_MODE"] = bundle_mode
    run_step(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--clean",
            "--noconfirm",
            str(ROOT / "Doxweld.spec"),
        ],
        env=env,
    )
    safe_remove(BUILD_DIR)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    parser = argparse.ArgumentParser(description="Doxweld derleme ve paketleme aracı")
    parser.add_argument("--mode", choices=("onedir", "onefile", "all"), default="onedir")
    parser.add_argument("--repo", type=str, default="")
    parser.add_argument("--skip-installer", action="store_true")
    args = parser.parse_args()

    repo_slug = (
        args.repo.strip()
        or os.environ.get("DOXWELD_UPDATE_REPO", "").strip()
        or os.environ.get("GITHUB_REPOSITORY", "").strip()
    )
    wrote_release_config = False
    if repo_slug:
        RELEASE_CONFIG_PATH.write_text(
            json.dumps({"github_repo": repo_slug}, indent=2) + "\n",
            encoding="utf-8",
        )
        wrote_release_config = True

    try:
        run_step([sys.executable, str(ROOT / "scripts" / "generate_icon.py")])
        npm_bin = "npm.cmd" if sys.platform == "win32" else "npm"
        run_step([npm_bin, "--prefix", "frontend", "run", "build"])

        for legacy in LEGACY_FILES:
            safe_remove(legacy)

        checksum_targets: list[Path] = []

        if args.mode in ("onedir", "all"):
            safe_remove(ONEDIR_DIR)
            run_pyinstaller("onedir")
            if not ONEDIR_EXE.is_file():
                raise RuntimeError("Doxweld klasör derlemesi (dist/Doxweld/Doxweld.exe) oluşturulamadı.")
            print(f"Ready (onedir): {ONEDIR_EXE}")

            if not args.skip_installer and ISS_PATH.is_file():
                iscc = find_iscc()
                if iscc:
                    safe_remove(SETUP_EXE)
                    run_step([iscc, f"/DAppVersion={APP_VERSION}", str(ISS_PATH)])
                    if not SETUP_EXE.is_file():
                        raise RuntimeError(f"Kurulum dosyası oluşturulamadı: {SETUP_EXE}")
                    setup_mb = SETUP_EXE.stat().st_size / (1024 * 1024)
                    print(f"Ready (setup): {SETUP_EXE} ({setup_mb:.1f} MB)")
                    checksum_targets.append(SETUP_EXE)
                else:
                    print("Info: Inno Setup (ISCC.exe) not found, skipping .iss build.")

        if args.mode in ("onefile", "all"):
            safe_remove(ONEFILE_EXE)
            run_pyinstaller("onefile")
            if not ONEFILE_EXE.is_file():
                raise RuntimeError("Doxweld.exe oluşturulamadı.")
            archive_path = build_zip(ONEFILE_EXE, ZIP_PATH)
            exe_mb = ONEFILE_EXE.stat().st_size / (1024 * 1024)
            zip_mb = archive_path.stat().st_size / (1024 * 1024)
            print(f"Ready (onefile): {ONEFILE_EXE} ({exe_mb:.1f} MB)")
            print(f"ZIP: {archive_path} ({zip_mb:.1f} MB)")
            checksum_targets.append(archive_path)

        if checksum_targets:
            write_checksums(checksum_targets, SUMS_PATH)
            print(f"SHA256SUMS: {SUMS_PATH}")
        return 0
    finally:
        if wrote_release_config and RELEASE_CONFIG_PATH.exists():
            RELEASE_CONFIG_PATH.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
