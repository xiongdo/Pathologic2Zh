#!/usr/bin/env python3
"""Build final Chinese localization text files from validated target TSVs.

This script reads source localization files (read-only) and writes staged
Chinese files under Pathologic2Zh_Localization/build/Final. It preserves the
source key order, key formatting, UTF-8 BOM and CRLF line endings. For source
values that were not translatable (empty values, <empty> markers and developer
placeholders), the original value is retained. Leading/trailing whitespace for
translated values is restored from the primary source value, because target
TSVs store only the trimmed core translation.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import OrderedDict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
CATALOG_ALL = PROJECT / "data" / "catalog_all.jsonl"
TRANSLATIONS = PROJECT / "translations"
OUT_DIR = PROJECT / "build" / "Final"

LOCALIZATION_DIR = ROOT / "Pathologic_Data" / "StreamingAssets" / "Localizations"
VM_BASE = ROOT / "Data" / "VirtualMachine"
VM_PROJECTS = [
    "PathologicSandbox",
    "MarbleNest",
    "PathologicHaruspexIntro",
    "PathologicPlagueIntro",
]

KEY_VALUE_RE = re.compile(r"^\{([^}]+)\} ?(.*)$")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def read_targets(set_id: str) -> dict[str, tuple[str, str, int]]:
    targets: dict[str, tuple[str, str, int]] = {}
    for path in sorted((TRANSLATIONS / set_id).glob("*.tsv")):
        for line_no, line in enumerate(
            path.read_text(encoding="utf-8-sig").splitlines(), 1
        ):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if "\t" not in line:
                raise ValueError(f"{path.name}:{line_no}: missing tab separator")
            target_id, target = line.split("\t", 1)
            if target_id in targets:
                first = targets[target_id]
                raise ValueError(
                    f"{path.name}:{line_no}: duplicate id {target_id}; "
                    f"first in {first[1]}:{first[2]}"
                )
            targets[target_id] = (target, path.name, line_no)
    return targets


def edge_whitespace(text: str) -> tuple[str, str]:
    leading = text[: len(text) - len(text.lstrip())]
    trailing = text[len(text.rstrip()) :]
    return leading, trailing


def restore_edges(source: str, target: str) -> str:
    leading, trailing = edge_whitespace(source)
    return leading + target.strip() + trailing


def write_text_like_source(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = ("\r\n".join(lines) + "\r\n").encode("utf-8-sig")
    path.write_bytes(data)


def build_vm(
    records: dict[str, dict[str, Any]],
    targets: dict[str, tuple[str, str, int]],
) -> dict[str, Any]:
    report: dict[str, Any] = {}
    for project in VM_PROJECTS:
        source_path = VM_BASE / project / "Localizations" / "English.txt"
        lines = source_path.read_text(encoding="utf-8-sig").splitlines()
        out_lines: list[str] = []
        translated = 0
        retained = 0
        for line_no, line in enumerate(lines, 1):
            if " " in line:
                key, value = line.split(" ", 1)
            else:
                key, value = line, ""
            if not key.isdigit():
                raise ValueError(
                    f"{source_path.name}:{line_no}: invalid VM line {line!r}"
                )
            target_id = f"vm:{project}:{key}"
            if target_id in targets:
                record = records[target_id]
                final_value = restore_edges(
                    record.get("source") or "", targets[target_id][0]
                )
                translated += 1
            else:
                final_value = value
                retained += 1
            out_lines.append(key + " " + final_value)
        out_path = OUT_DIR / "VM" / project / "ChineseSimplified.txt"
        write_text_like_source(out_path, out_lines)
        report[project] = {
            "source": source_path.relative_to(ROOT).as_posix(),
            "output": out_path.relative_to(ROOT).as_posix(),
            "lines": len(out_lines),
            "translated": translated,
            "retained_source": retained,
            "bytes": out_path.stat().st_size,
            "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
        }
    return report


def build_subtitles(
    records: dict[str, dict[str, Any]],
    targets: dict[str, tuple[str, str, int]],
) -> dict[str, Any]:
    source_path = LOCALIZATION_DIR / "Subtitles_English.txt"
    lines = source_path.read_text(encoding="utf-8-sig").splitlines()
    out_lines: list[str] = []
    translated = 0
    retained = 0
    for line_no, line in enumerate(lines, 1):
        match = KEY_VALUE_RE.match(line)
        if not match:
            raise ValueError(
                f"{source_path.name}:{line_no}: invalid subtitle line {line!r}"
            )
        key, value = match.group(1), match.group(2)
        target_id = f"subtitles:{key}"
        if target_id in targets:
            record = records[target_id]
            final_value = restore_edges(
                record.get("source") or "", targets[target_id][0]
            )
            translated += 1
        else:
            final_value = value
            retained += 1
        out_lines.append("{" + key + "} " + final_value)
    out_path = OUT_DIR / "Subtitles" / "Subtitles_ChineseSimplified.txt"
    write_text_like_source(out_path, out_lines)
    return {
        "source": source_path.relative_to(ROOT).as_posix(),
        "output": out_path.relative_to(ROOT).as_posix(),
        "lines": len(out_lines),
        "translated": translated,
        "retained_source": retained,
        "bytes": out_path.stat().st_size,
        "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
    }


def main() -> int:
    all_records = load_jsonl(CATALOG_ALL)
    records = {record["id"]: record for record in all_records if record["effective"]}
    vm_targets = read_targets("vm")
    subtitle_targets = read_targets("subtitles")

    vm_report = build_vm(records, vm_targets)
    subtitle_report = build_subtitles(records, subtitle_targets)

    report = {
        "vm": vm_report,
        "subtitles": subtitle_report,
        "vm_targets": len(vm_targets),
        "subtitle_targets": len(subtitle_targets),
    }
    report_path = OUT_DIR / "build_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
