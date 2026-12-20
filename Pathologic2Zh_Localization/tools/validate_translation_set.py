#!/usr/bin/env python3
"""Validate VM or subtitle translation TSVs.

Usage:
  python validate_translation_set.py vm --allow-incomplete
  python validate_translation_set.py subtitles --allow-incomplete

Target files live in translations/<set>/*.tsv and contain rows:
  <catalog id><TAB><Chinese core text>

Leading/trailing source whitespace is not written in target files. The builder
will restore the original source's exact leading/trailing whitespace. Tags,
brace placeholders and literal backslash-n markers must match the chosen
source.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = ROOT / "Pathologic2Zh_Localization"
DATA_DIR = PROJECT_DIR / "data"
TRANSLATIONS_DIR = PROJECT_DIR / "translations"

TAG_RE = re.compile(r"<[^>]+>")
BRACE_RE = re.compile(r"\{[^{}]+\}")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def read_targets(set_id: str) -> tuple[dict[str, tuple[str, str, int]], list[str]]:
    directory = TRANSLATIONS_DIR / set_id
    targets: dict[str, tuple[str, str, int]] = {}
    errors: list[str] = []
    if not directory.exists():
        return targets, errors

    for path in sorted(directory.glob("*.tsv")):
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        for line_no, line in enumerate(lines, 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if "\t" not in line:
                errors.append(f"{path.name}:{line_no}: missing tab separator")
                continue
            target_id, target = line.split("\t", 1)
            if target_id == "id" and line_no == 1:
                errors.append(
                    f"{path.name}:{line_no}: target file must not include a header"
                )
                continue
            if target_id != target_id.strip():
                errors.append(
                    f"{path.name}:{line_no}: id has surrounding whitespace"
                )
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


def validate_core(
    source: str,
    target: str,
    check_braces: bool,
) -> list[str]:
    problems: list[str] = []
    source_core = source.strip()
    target_core = target.strip()

    if "\t" in target:
        problems.append("target contains a tab")
    if CONTROL_RE.search(target):
        problems.append("target contains a control character")
    if not target_core:
        problems.append("target is empty after trimming edge whitespace")

    source_tags = TAG_RE.findall(source_core)
    target_tags = TAG_RE.findall(target_core)
    if source_tags != target_tags:
        problems.append(
            "tag sequence differs: source=" + repr(source_tags)
            + " target=" + repr(target_tags)
        )

    if check_braces:
        source_braces = BRACE_RE.findall(source_core)
        target_braces = BRACE_RE.findall(target_core)
        if source_braces != target_braces:
            problems.append(
                "brace sequence differs: source=" + repr(source_braces)
                + " target=" + repr(target_braces)
            )

    if source_core.count("\\n") != target_core.count("\\n"):
        problems.append(
            "literal \\n count differs: source="
            + str(source_core.count("\\n"))
            + " target=" + str(target_core.count("\\n"))
        )

    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("set", choices=["vm", "subtitles"])
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="allow missing entries; still validates every supplied translation",
    )
    parser.add_argument(
        "--missing",
        type=int,
        default=20,
        help="number of missing ids to display",
    )
    args = parser.parse_args()

    records = [
        record
        for record in load_jsonl(DATA_DIR / "catalog_effective.jsonl")
        if record["set"] == args.set
    ]
    by_id = {record["id"]: record for record in records}

    targets, errors = read_targets(args.set)
    missing = [record_id for record_id in by_id if record_id not in targets]
    warnings: list[str] = []
    valid_count = 0

    for target_id, (target, file_name, line_no) in targets.items():
        if target_id not in by_id:
            errors.append(
                f"{file_name}:{line_no}: unknown or non-effective id {target_id}"
            )
            continue
        record = by_id[target_id]
        problems = validate_core(
            record.get("source") or "",
            target,
            check_braces=(args.set == "vm"),
        )
        for problem in problems:
            errors.append(
                f"{file_name}:{line_no}: {target_id}: {problem}"
            )
        if not problems:
            valid_count += 1
        if target.strip() == (record.get("source") or "").strip():
            warnings.append(f"{target_id}: target core is identical to source")

    print(f"{args.set} effective entries: {len(by_id)}")
    print(f"Targets supplied: {len(targets)}")
    print(f"Valid entries: {valid_count}")
    print(f"Missing entries: {len(missing)}")
    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    for error in errors[:50]:
        print("ERROR:", error)
    if len(errors) > 50:
        print(f"... and {len(errors) - 50} more errors")
    for warning in warnings[:10]:
        print("WARNING:", warning)
    if len(warnings) > 10:
        print(f"... and {len(warnings) - 10} more warnings")

    if missing:
        print(f"First {min(args.missing, len(missing))} missing ids:")
        for record_id in missing[:args.missing]:
            print(" ", record_id)

    if missing and not args.allow_incomplete:
        return 1
    if errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
