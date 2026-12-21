#!/usr/bin/env python3
"""Assemble the self-contained Pathologic2Zh installer package and zip it."""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
import argparse
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
PACKAGE_SRC = PROJECT / "packaging" / "Pathologic2Zh_Install"
PACKAGE_DIR = ROOT / "Pathologic2Zh_Install"
DIST_DIR = PROJECT / "dist"
ZIP_PATH = DIST_DIR / "Pathologic2Zh_Install.zip"

COPY_FILES = {
    "winhttp.dll": ROOT / "Pathologic2Zh_Loader" / "build" / "winhttp.dll",
    "Pathologic_Data/Managed/Pathologic2Zh.Plugin.dll": (
        ROOT
        / "Pathologic2Zh_Loader"
        / "managed"
        / "font"
        / "bin"
        / "Release"
        / "netstandard2.1"
        / "Pathologic2Zh.Plugin.dll"
    ),
    "Pathologic_Data/Pathologic2Zh/zh_font.bundle": (
        ROOT / "TMPFont" / "AssetBundles" / "pathologic2_zh_font"
    ),
    "Pathologic_Data/StreamingAssets/Localizations/ChineseSimplified.txt": (
        PROJECT / "build" / "UI" / "ChineseSimplified.txt"
    ),
    "Pathologic_Data/StreamingAssets/Localizations/Subtitles_ChineseSimplified.txt": (
        PROJECT / "build" / "Final" / "Subtitles" / "Subtitles_ChineseSimplified.txt"
    ),
    "Data/VirtualMachine/PathologicSandbox/Localizations/ChineseSimplified.txt": (
        PROJECT
        / "build"
        / "Final"
        / "VM"
        / "PathologicSandbox"
        / "ChineseSimplified.txt"
    ),
    "Data/VirtualMachine/MarbleNest/Localizations/ChineseSimplified.txt": (
        PROJECT
        / "build"
        / "Final"
        / "VM"
        / "MarbleNest"
        / "ChineseSimplified.txt"
    ),
    "Data/VirtualMachine/PathologicHaruspexIntro/Localizations/ChineseSimplified.txt": (
        PROJECT
        / "build"
        / "Final"
        / "VM"
        / "PathologicHaruspexIntro"
        / "ChineseSimplified.txt"
    ),
    "Data/VirtualMachine/PathologicPlagueIntro/Localizations/ChineseSimplified.txt": (
        PROJECT
        / "build"
        / "Final"
        / "VM"
        / "PathologicPlagueIntro"
        / "ChineseSimplified.txt"
    ),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="refresh payload/scripts in an existing package, preserving backups",
    )
    args = parser.parse_args()

    if PACKAGE_DIR.exists():
        if not args.refresh:
            raise SystemExit(
                f"Refusing to overwrite existing package directory: {PACKAGE_DIR}"
            )
        for source in PACKAGE_SRC.rglob("*"):
            if not source.is_file():
                continue
            destination = PACKAGE_DIR / source.relative_to(PACKAGE_SRC)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
        # Remove files that were replaced by the pure-cmd installer.
        for obsolete in ("apply.ps1", "restore.ps1", "game_root.ps1"):
            obsolete_path = PACKAGE_DIR / obsolete
            if obsolete_path.exists():
                obsolete_path.unlink()
        payload_existing = PACKAGE_DIR / "payload"
        if payload_existing.exists():
            shutil.rmtree(payload_existing)
    else:
        shutil.copytree(PACKAGE_SRC, PACKAGE_DIR)
    payload = PACKAGE_DIR / "payload"
    payload.mkdir(parents=True, exist_ok=True)

    manifest = []
    for relative, source in COPY_FILES.items():
        if not source.is_file():
            raise SystemExit(f"Missing package input: {source}")
        destination = payload / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        manifest.append(
            {
                "path": relative,
                "bytes": destination.stat().st_size,
                "sha256": sha256(destination),
                "source": source.relative_to(ROOT).as_posix(),
            }
        )

    payload_manifest = {
        "package": "Pathologic2Zh",
        "version": "1.0",
        "built_at": datetime.now().isoformat(timespec="seconds"),
        "files": manifest,
    }
    (PACKAGE_DIR / "payload_manifest.json").write_text(
        json.dumps(payload_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    with zipfile.ZipFile(
        ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in sorted(PACKAGE_DIR.rglob("*")):
            if not path.is_file():
                continue
            relative_parts = path.relative_to(PACKAGE_DIR).parts
            if "backup" in relative_parts or path.name == "last_apply_report.json":
                continue
            arcname = str(Path("Pathologic2Zh_Install") / path.relative_to(PACKAGE_DIR))
            archive.write(path, arcname)

    print(f"Package directory: {PACKAGE_DIR}")
    print(f"Zip: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")
    print(f"Payload files: {len(manifest)}")
    for item in manifest:
        print(f"  {item['path']}  {item['bytes']}  {item['sha256'][:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
