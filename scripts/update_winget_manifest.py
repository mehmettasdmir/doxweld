import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_BASE = ROOT / "winget" / "manifests" / "m" / "mehmettasdmir" / "Doxweld"
_SHA_RE = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(.+)$")


def read_installer_sha(checksums_path: Path, installer_name: str) -> str:
    for line in checksums_path.read_text(encoding="utf-8").splitlines():
        match = _SHA_RE.match(line.strip())
        if match and Path(match.group(2).strip()).name.lower() == installer_name.lower():
            return match.group(1).upper()
    raise ValueError(f"{installer_name} için SHA-256 bulunamadı: {checksums_path}")


def write_manifests(version: str, sha256: str, repo: str = "mehmettasdmir/doxweld") -> Path:
    ver = version.strip().lstrip("v")
    digest = sha256.strip().upper()
    if not re.fullmatch(r"[0-9A-F]{64}", digest):
        raise ValueError("Geçersiz SHA-256 değeri.")
    target_dir = MANIFEST_BASE / ver
    target_dir.mkdir(parents=True, exist_ok=True)
    installer_name = f"Doxweld-Setup-{ver}.exe"
    installer_url = f"https://github.com/{repo}/releases/download/v{ver}/{installer_name}"
    release_url = f"https://github.com/{repo}/releases/tag/v{ver}"

    (target_dir / "mehmettasdmir.Doxweld.yaml").write_text(
        (
            "PackageIdentifier: mehmettasdmir.Doxweld\n"
            f"PackageVersion: {ver}\n"
            "DefaultLocale: en-US\n"
            "ManifestType: version\n"
            "ManifestVersion: 1.9.0\n"
        ),
        encoding="utf-8",
    )
    (target_dir / "mehmettasdmir.Doxweld.installer.yaml").write_text(
        (
            "PackageIdentifier: mehmettasdmir.Doxweld\n"
            f"PackageVersion: {ver}\n"
            "InstallerType: inno\n"
            "Scope: user\n"
            "InstallModes:\n"
            "  - interactive\n"
            "  - silent\n"
            "  - silentWithProgress\n"
            "UpgradeBehavior: install\n"
            "FileExtensions:\n"
            "  - pdf\n"
            "Installers:\n"
            "  - Architecture: x64\n"
            f"    InstallerUrl: {installer_url}\n"
            f"    InstallerSha256: {digest}\n"
            "ManifestType: installer\n"
            "ManifestVersion: 1.9.0\n"
        ),
        encoding="utf-8",
    )
    (target_dir / "mehmettasdmir.Doxweld.locale.en-US.yaml").write_text(
        (
            "PackageIdentifier: mehmettasdmir.Doxweld\n"
            f"PackageVersion: {ver}\n"
            "PackageLocale: en-US\n"
            "Publisher: mehmettasdmir\n"
            f"PublisherUrl: https://github.com/{repo}\n"
            "PackageName: Doxweld\n"
            f"PackageUrl: https://github.com/{repo}\n"
            "License: AGPL-3.0\n"
            f"LicenseUrl: https://github.com/{repo}/blob/main/LICENSE\n"
            "ShortDescription: Offline, ad-free Windows desktop PDF studio with 40 tools.\n"
            "Description: Doxweld is a local-first Windows desktop PDF studio featuring 40 conversion, OCR, batch processing, comparison, annotation, organization, and security tools with no cloud uploads.\n"
            "Tags:\n"
            "  - pdf\n"
            "  - converter\n"
            "  - ocr\n"
            "  - merge\n"
            "  - split\n"
            "  - compress\n"
            "  - redact\n"
            "  - offline\n"
            f"ReleaseNotesUrl: {release_url}\n"
            "ManifestType: defaultLocale\n"
            "ManifestVersion: 1.9.0\n"
        ),
        encoding="utf-8",
    )
    (target_dir / "mehmettasdmir.Doxweld.locale.tr-TR.yaml").write_text(
        (
            "PackageIdentifier: mehmettasdmir.Doxweld\n"
            f"PackageVersion: {ver}\n"
            "PackageLocale: tr-TR\n"
            "Publisher: mehmettasdmir\n"
            f"PublisherUrl: https://github.com/{repo}\n"
            "PackageName: Doxweld\n"
            f"PackageUrl: https://github.com/{repo}\n"
            "License: AGPL-3.0\n"
            f"LicenseUrl: https://github.com/{repo}/blob/main/LICENSE\n"
            "ShortDescription: 40 araçlı, çevrimdışı ve reklamsız Windows masaüstü PDF stüdyosu.\n"
            "Description: Doxweld; belge dönüştürme, OCR, toplu işlem, karşılaştırma, metin/form doldurma, düzenleme ve güvenlik araçlarını tek uygulamada sunan çevrimdışı bir PDF stüdyosudur.\n"
            "Tags:\n"
            "  - pdf\n"
            "  - donusturucu\n"
            "  - ocr\n"
            "  - birlestir\n"
            "  - bol\n"
            "  - sikistir\n"
            "  - sansur\n"
            "  - cevrimdisi\n"
            f"ReleaseNotesUrl: {release_url}\n"
            "ManifestType: locale\n"
            "ManifestVersion: 1.9.0\n"
        ),
        encoding="utf-8",
    )
    return target_dir


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--checksums", default="dist/SHA256SUMS.txt")
    parser.add_argument("--sha256", default="")
    parser.add_argument("--repo", default="mehmettasdmir/doxweld")
    args = parser.parse_args()
    ver = args.version.strip().lstrip("v")
    digest = args.sha256.strip() or read_installer_sha(Path(args.checksums), f"Doxweld-Setup-{ver}.exe")
    out_dir = write_manifests(ver, digest, args.repo)
    print(f"Winget manifest updated: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
