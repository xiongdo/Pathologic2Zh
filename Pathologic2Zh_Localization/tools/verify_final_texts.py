#!/usr/bin/env python3
"""Verify the staged final Chinese files against the validated targets.

Checks key order, line counts and every restored source value. It also verifies
that all effective targets are present and that the staged files are encoded as
UTF-8 with BOM and CRLF, matching the game's localization source files.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
FINAL = PROJECT / "build" / "Final"
CATALOG = PROJECT / "data" / "catalog_all.jsonl"

VM_PROJECTS = [
    "PathologicSandbox",
    "MarbleNest",
    "PathologicHaruspexIntro",
    "PathologicPlagueIntro",
]
KEY_VALUE_RE = re.compile(r"^\{([^}]+)\} ?(.*)$")


def load_jsonl(path: Path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def read_targets(set_id: str):
    targets = {}
    for path in sorted((PROJECT / "translations" / set_id).glob("*.tsv")):
        for line_no, line in enumerate(
            path.read_text(encoding="utf-8-sig").splitlines(), 1
        ):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            target_id, target = line.split("\t", 1)
            targets[target_id] = (target, f"{path.name}:{line_no}")
    return targets


def restore_edges(source: str, target: str) -> str:
    leading = source[: len(source) - len(source.lstrip())]
    trailing = source[len(source.rstrip()) :]
    return leading + target.strip() + trailing


def check_encoding(path: Path) -> list[str]:
    data = path.read_bytes()
    problems = []
    if not data.startswith(b"\xef\xbb\xbf"):
        problems.append("missing UTF-8 BOM")
    if b"\r\n" not in data:
        problems.append("not CRLF terminated")
    if data.endswith(b"\n\n"):
        problems.append("extra trailing blank line")
    return problems


def main() -> int:
    records = {
        record["id"]: record
        for record in load_jsonl(CATALOG)
        if record["effective"]
    }
    errors: list[str] = []
    report = {"vm": {}, "subtitles": {}}

    vm_targets = read_targets("vm")
    for project in VM_PROJECTS:
        source_path = (
            ROOT / "Data" / "VirtualMachine" / project / "Localizations" / "English.txt"
        )
        out_path = FINAL / "VM" / project / "ChineseSimplified.txt"
        source_lines = source_path.read_text(encoding="utf-8-sig").splitlines()
        out_lines = out_path.read_text(encoding="utf-8-sig").splitlines()
        if len(source_lines) != len(out_lines):
            errors.append(
                f"{project}: line count {len(out_lines)} != {len(source_lines)}"
            )
        seen = set()
        for line_no, (src, out) in enumerate(zip(source_lines, out_lines), 1):
            src_key, src_value = src.split(" ", 1) if " " in src else (src, "")
            out_key, out_value = out.split(" ", 1) if " " in out else (out, "")
            if src_key != out_key:
                errors.append(
                    f"{project}:{line_no}: key {out_key} != {src_key}"
                )
                continue
            target_id = f"vm:{project}:{src_key}"
            if target_id in records:
                expected = restore_edges(
                    records[target_id].get("source") or "",
                    vm_targets[target_id][0],
                )
                seen.add(target_id)
            else:
                expected = src_value
            if out_value != expected:
                errors.append(
                    f"{project}:{line_no}: value mismatch for {src_key}"
                )
        expected_ids = {
            target_id
            for target_id in vm_targets
            if target_id.startswith(f"vm:{project}:")
        }
        if seen != expected_ids:
            errors.append(
                f"{project}: translated ids mismatch "
                f"missing={len(expected_ids - seen)} extra={len(seen - expected_ids)}"
            )
        errors.extend(f"{out_path}: {p}" for p in check_encoding(out_path))
        report["vm"][project] = {
            "lines": len(out_lines),
            "translated": len(seen),
            "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
        }

    subtitle_targets = read_targets("subtitles")
    source_path = (
        ROOT
        / "Pathologic_Data"
        / "StreamingAssets"
        / "Localizations"
        / "Subtitles_English.txt"
    )
    out_path = FINAL / "Subtitles" / "Subtitles_ChineseSimplified.txt"
    source_lines = source_path.read_text(encoding="utf-8-sig").splitlines()
    out_lines = out_path.read_text(encoding="utf-8-sig").splitlines()
    if len(source_lines) != len(out_lines):
        errors.append(
            f"subtitles: line count {len(out_lines)} != {len(source_lines)}"
        )
    seen = set()
    for line_no, (src, out) in enumerate(zip(source_lines, out_lines), 1):
        sm = KEY_VALUE_RE.match(src)
        om = KEY_VALUE_RE.match(out)
        if not sm or not om or sm.group(1) != om.group(1):
            errors.append(f"subtitles:{line_no}: key/format mismatch")
            continue
        key = sm.group(1)
        target_id = f"subtitles:{key}"
        if target_id in records:
            expected = restore_edges(
                records[target_id].get("source") or "",
                subtitle_targets[target_id][0],
            )
            seen.add(target_id)
        else:
            expected = sm.group(2)
        if om.group(2) != expected:
            errors.append(f"subtitles:{line_no}: value mismatch for {key}")
    if seen != set(subtitle_targets):
        errors.append(
            f"subtitles: translated ids mismatch "
            f"missing={len(set(subtitle_targets) - seen)} "
            f"extra={len(seen - set(subtitle_targets))}"
        )
    errors.extend(f"{out_path}: {p}" for p in check_encoding(out_path))
    report["subtitles"] = {
        "lines": len(out_lines),
        "translated": len(seen),
        "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
    }

    report["errors"] = errors
    (FINAL / "verify_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
