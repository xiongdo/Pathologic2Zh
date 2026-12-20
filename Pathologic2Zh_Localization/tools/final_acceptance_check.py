#!/usr/bin/env python3
"""Run the end-to-end delivery checks and write final_acceptance.json."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
PACKAGE = ROOT / "Pathologic2Zh_Install"
ZIP = PROJECT / "dist" / "Pathologic2Zh_Install.zip"

# During development the repository normally sits one level below the game
# root. Support both that layout and the old game-root checkout layout.
_candidate_game_root = Path(
    os.environ.get("PATHOLOGIC2_GAME_ROOT", str(ROOT.parent))
)
GAME_ROOT = (
    _candidate_game_root
    if (_candidate_game_root / "Pathologic.exe").is_file()
    else ROOT
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_validator(args: list[str]) -> dict:
    command = [sys.executable, str(PROJECT / "tools" / "validate_translation_set.py")] + args
    completed = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    output = completed.stdout + completed.stderr
    result = {"args": args, "returncode": completed.returncode}
    for label in [
        "effective entries",
        "Targets supplied",
        "Valid entries",
        "Missing entries",
        "Errors",
        "Warnings",
    ]:
        match = re.search(rf"^{re.escape(label)}: (\d+)$", output, re.MULTILINE)
        if match:
            result[label.lower().replace(" ", "_")] = int(match.group(1))
    result["output_tail"] = "\n".join(output.splitlines()[-4:])
    return result


def run_ui_validator() -> dict:
    command = [sys.executable, str(PROJECT / "tools" / "validate_ui.py")]
    completed = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    output = completed.stdout + completed.stderr
    result = {"returncode": completed.returncode}
    for label in [
        "UI effective entries",
        "Translated entries supplied",
        "Valid entries",
        "Missing entries",
        "Errors",
        "Warnings",
    ]:
        match = re.search(rf"^{re.escape(label)}: (\d+)$", output, re.MULTILINE)
        if match:
            result[label.lower().replace(" ", "_")] = int(match.group(1))
    result["output_tail"] = "\n".join(output.splitlines()[-3:])
    return result


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"\xff\xfe"):
        return data[2:].decode("utf-16-le")
    if data.startswith(b"\xfe\xff"):
        return data[2:].decode("utf-16-be")
    return data.decode("utf-8-sig")


def main() -> int:
    checks: dict = {}
    errors: list[str] = []

    checks["ui"] = run_ui_validator()
    checks["vm"] = run_validator(["vm", "--missing", "1"])
    checks["subtitles"] = run_validator(["subtitles", "--missing", "1"])

    for name in ("ui", "vm", "subtitles"):
        result = checks[name]
        if result.get("returncode") != 0:
            errors.append(f"{name} validator returned {result.get('returncode')}")
        if result.get("errors", 0) != 0:
            errors.append(f"{name} has errors: {result.get('errors')}")
        if result.get("missing_entries", 0) != 0:
            errors.append(f"{name} has missing entries: {result.get('missing_entries')}")

    charset_path = PROJECT / "data" / "characters" / "all_chars.txt"
    charset = Path(charset_path).read_text(encoding="utf-8")
    checks["charset"] = {"characters": len(charset), "sha256": sha256(charset_path)}
    if len(charset) != 3107:
        errors.append(f"unexpected charset size: {len(charset)}")

    font_report = (ROOT / "TMPFont" / "Logs" / "final_font_build_report.txt").read_text(
        encoding="utf-8-sig"
    )
    checks["font_report"] = font_report.strip().splitlines()
    if "allCharactersAdded=True" not in font_report:
        errors.append("font build report does not show allCharactersAdded=True")
    if "missing=-" not in font_report:
        errors.append("font build report lists missing characters")
    if "atlases=5" not in font_report:
        errors.append("font build report does not show 5 atlases")

    manifest = json.loads((PACKAGE / "payload_manifest.json").read_text(encoding="utf-8"))
    installed_missing = []
    installed_mismatch = []
    for item in manifest["files"]:
        installed = GAME_ROOT / item["path"]
        if not installed.is_file():
            installed_missing.append(item["path"])
            continue
        if sha256(installed) != item["sha256"]:
            installed_mismatch.append(item["path"])
    checks["installed_files"] = {
        "count": len(manifest["files"]),
        "missing": installed_missing,
        "mismatch": installed_mismatch,
    }
    if installed_missing:
        errors.append("installed files missing: " + ", ".join(installed_missing))
    if installed_mismatch:
        errors.append("installed files mismatch: " + ", ".join(installed_mismatch))

    if not ZIP.is_file():
        errors.append("installer zip missing")
    else:
        with zipfile.ZipFile(ZIP) as archive:
            names = archive.namelist()
            checks["zip"] = {
                "size": ZIP.stat().st_size,
                "sha256": sha256(ZIP),
                "entries": len(names),
                "testzip": archive.testzip(),
            }
            if archive.testzip() is not None:
                errors.append("installer zip contains a corrupt entry")
            if any("backup" in name for name in names):
                errors.append("installer zip contains backup data")

    localization = GAME_ROOT / "Pathologic_Data" / "StreamingAssets" / "Localizations"
    language_checks = {}
    for name in ("Languages.txt", "Subtitles.txt", "All.txt"):
        path = localization / "Data" / name
        language_checks[name] = read_text(path).splitlines().count("ChineseSimplified")
    language_checks["Replicas.txt"] = (
        read_text(localization / "Data" / "Replicas.txt")
        .splitlines()
        .count("ChineseSimplified")
    )
    label_checks = {}
    for name in ("English.txt", "Russian.txt", "Portuguese.txt", "ChineseSimplified.txt"):
        text = read_text(localization / name)
        label_checks[name] = text.count(
            "{UI.Menu.Main.Settings.Language.ChineseSimplified}"
        )
    checks["language_lists"] = language_checks
    checks["language_labels"] = label_checks

    for name in ("Languages.txt", "Subtitles.txt", "All.txt"):
        if language_checks[name] != 1:
            errors.append(f"{name} does not contain exactly one ChineseSimplified entry")
    if language_checks["Replicas.txt"] != 0:
        errors.append("Replicas.txt should not list ChineseSimplified")
    for name, count in label_checks.items():
        if count != 1:
            errors.append(f"{name} language label count is {count}")

    original_settings = (
        ROOT / "Pathologic2Zh_Loader" / "backups" / "original-files" / "PlayerSettings.xml"
    )
    user_settings = (
        Path.home()
        / "AppData"
        / "LocalLow"
        / "Ice-Pick Lodge"
        / "Pathologic 2"
        / "Settings"
        / "PlayerSettings.xml"
    )
    # The user may legitimately change text/subtitle language after delivery,
    # so this is recorded rather than treated as an installation failure.
    checks["player_settings_currently_matches_original_backup"] = (
        user_settings.is_file()
        and original_settings.is_file()
        and sha256(user_settings) == sha256(original_settings)
    )

    csproj = (
        ROOT / "Pathologic2Zh_Loader" / "managed" / "font" / "Pathologic2Zh.Plugin.csproj"
    ).read_text(encoding="utf-8")
    checks["plugin_uses_bepinex"] = "BepInEx" in csproj
    if checks["plugin_uses_bepinex"]:
        errors.append("plugin project references BepInEx")

    checks["errors"] = errors
    report_path = PROJECT / "reports" / "final_acceptance.json"
    report_path.write_text(
        json.dumps(checks, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
