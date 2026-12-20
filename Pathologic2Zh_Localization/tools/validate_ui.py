#!/usr/bin/env python3
"""Validate UI translation files and optionally build the staged UI locale file.

Translation files live in translations/ui/*.tsv. Each non-comment line must be:
    <catalog id><TAB><Chinese target>
"""

from __future__ import annotations

import argparse
import codecs
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
CATALOG_EFFECTIVE = PROJECT / "data" / "catalog_effective.jsonl"
CATALOG_ALL = PROJECT / "data" / "catalog_all.jsonl"
TRANSLATIONS_DIR = PROJECT / "translations" / "ui"
STAGED_UI = PROJECT / "build" / "UI" / "ChineseSimplified.txt"

TAG_TOKEN_RE = re.compile(r"<hotkey>.*?</hotkey>|<[^>]+>")
BRACE_TOKEN_RE = re.compile(r"\{[^{}]+\}")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def read_targets() -> tuple[dict[str, tuple[str, str, int]], list[str]]:
    targets: dict[str, tuple[str, str, int]] = {}
    errors: list[str] = []
    if not TRANSLATIONS_DIR.exists():
        return targets, errors
    for path in sorted(TRANSLATIONS_DIR.glob("*.tsv")):
        text = path.read_text(encoding="utf-8-sig")
        for line_no, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            if line.lstrip().startswith("#"):
                continue
            if "\t" not in line:
                errors.append(f"{path.name}:{line_no}: missing tab separator")
                continue
            target_id, target = line.split("\t", 1)
            if target_id != target_id.strip():
                errors.append(f"{path.name}:{line_no}: id has surrounding whitespace")
                continue
            if target_id in targets:
                first = targets[target_id]
                errors.append(
                    f"{path.name}:{line_no}: duplicate id {target_id} "
                    f"(first in {first[1]}:{first[2]})"
                )
                continue
            targets[target_id] = (target, path.name, line_no)
    return targets, errors


def edge_whitespace(text: str) -> tuple[str, str]:
    leading = re.match(r"^\s*", text).group(0)
    trailing = re.search(r"\s*$", text).group(0)
    return leading, trailing


def validate_text(entry: dict[str, Any], target: str) -> list[str]:
    problems: list[str] = []
    source = entry["source"]
    if source is None:
        return ["source is empty"]

    if "\t" in target:
        problems.append("target contains a tab")
    if CONTROL_RE.search(target):
        problems.append("target contains a control character")
    if not target.strip():
        problems.append("target is empty")

    if edge_whitespace(source) != edge_whitespace(target):
        problems.append("leading/trailing whitespace differs from source")

    source_tags = TAG_TOKEN_RE.findall(source)
    target_tags = TAG_TOKEN_RE.findall(target)
    if source_tags != target_tags:
        problems.append(
            "tag sequence differs: source="
            + repr(source_tags)
            + " target="
            + repr(target_tags)
        )

    source_braces = BRACE_TOKEN_RE.findall(source)
    target_braces = BRACE_TOKEN_RE.findall(target)
    if source_braces != target_braces:
        problems.append(
            "brace placeholder sequence differs: source="
            + repr(source_braces)
            + " target="
            + repr(target_braces)
        )

    if source.count("\\n") != target.count("\\n"):
        problems.append(
            "literal \\n count differs: "
            f"source={source.count(chr(92) + 'n')} "
            f"target={target.count(chr(92) + 'n')}"
        )

    return problems


def write_staged_ui(targets: dict[str, tuple[str, str, int]]) -> int:
    all_entries = load_jsonl(CATALOG_ALL)
    ui_entries = [entry for entry in all_entries if entry["set"] == "ui"]
    lines: list[str] = []
    for entry in ui_entries:
        value = targets.get(entry["id"])
        if value is None:
            continue
        lines.append(f"{{{entry['key']}}} {value[0]}")

    STAGED_UI.parent.mkdir(parents=True, exist_ok=True)
    content = "\r\n".join(lines) + "\r\n"
    STAGED_UI.write_bytes(codecs.BOM_UTF8 + content.encode("utf-8"))
    return len(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="allow missing entries; still validates every supplied translation",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="write the staged UI ChineseSimplified.txt when complete and valid",
    )
    args = parser.parse_args()

    effective = load_jsonl(CATALOG_EFFECTIVE)
    ui_entries = [entry for entry in effective if entry["set"] == "ui"]
    ui_by_id = {entry["id"]: entry for entry in ui_entries}

    all_entries = load_jsonl(CATALOG_ALL)
    all_ui_ids = {entry["id"] for entry in all_entries if entry["set"] == "ui"}

    targets, errors = read_targets()
    warnings: list[str] = []
    valid_ids = 0

    for target_id, (target, file_name, line_no) in targets.items():
        if target_id not in all_ui_ids:
            errors.append(f"{file_name}:{line_no}: unknown id {target_id}")
            continue
        if target_id not in ui_by_id:
            errors.append(
                f"{file_name}:{line_no}: {target_id} is not a translatable UI entry"
            )
            continue
        valid_ids += 1
        entry = ui_by_id[target_id]
        problems = validate_text(entry, target)
        for problem in problems:
            errors.append(f"{file_name}:{line_no}: {target_id}: {problem}")
        if target == entry["source"]:
            warnings.append(f"{target_id}: target is identical to source")

    missing = [entry_id for entry_id in ui_by_id if entry_id not in targets]

    print(f"UI effective entries: {len(ui_by_id)}")
    print(f"Translated entries supplied: {len(targets)}")
    print(f"Valid entries: {valid_ids}")
    print(f"Missing entries: {len(missing)}")
    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    for error in errors[:50]:
        print("ERROR:", error)
    if len(errors) > 50:
        print(f"... and {len(errors) - 50} more errors")
    for warning in warnings[:20]:
        print("WARNING:", warning)
    if len(warnings) > 20:
        print(f"... and {len(warnings) - 20} more warnings")

    if missing and not args.allow_incomplete:
        print("Missing IDs:")
        for entry_id in missing[:50]:
            print(" ", entry_id)
        if len(missing) > 50:
            print(f" ... and {len(missing) - 50} more")
        return 1

    if errors:
        return 1

    if args.build:
        if missing:
            print("Cannot build: translations are incomplete")
            return 1
        count = write_staged_ui(targets)
        print(f"Wrote staged UI file with {count} entries: {STAGED_UI}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
