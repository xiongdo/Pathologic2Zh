#!/usr/bin/env python3
"""Write a target TSV from source-order translations read on stdin.

The source batch has one row per entry, in the desired order. This helper
avoids retyping long IDs: it pairs each source id with one translation line.

Example (stdin, one translation per line):
  python tools/write_targets_in_order.py vm vm_items_004 < translations.txt
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORK_DIR = ROOT / "Pathologic2Zh_Localization" / "work"
TRANSLATIONS_DIR = ROOT / "Pathologic2Zh_Localization" / "translations"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("set", choices=["vm", "subtitles"])
    parser.add_argument("batch", help="source batch file stem, e.g. vm_items_004")
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="allow empty translation lines (normally rejected)",
    )
    args = parser.parse_args()

    source_path = WORK_DIR / args.set / (args.batch + ".tsv")
    target_path = TRANSLATIONS_DIR / args.set / (args.batch + ".tsv")
    if not source_path.exists():
        print(f"ERROR: source batch not found: {source_path}", file=sys.stderr)
        return 1

    source_lines = source_path.read_text(encoding="utf-8-sig").splitlines()
    if not source_lines:
        print("ERROR: empty source batch", file=sys.stderr)
        return 1
    source_rows = source_lines[1:]
    source_ids = []
    for line in source_rows:
        if not line.strip():
            print("ERROR: source batch contains a blank row", file=sys.stderr)
            return 1
        source_ids.append(line.split("\t", 1)[0])

    translations = sys.stdin.read().replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while translations and translations[-1] == "":
        translations.pop()

    if not args.allow_empty and any(not t.strip() for t in translations):
        print("ERROR: empty translation line", file=sys.stderr)
        return 1
    if any("\t" in t for t in translations):
        print("ERROR: translation contains a tab", file=sys.stderr)
        return 1
    if len(translations) != len(source_ids):
        print(
            f"ERROR: translation count {len(translations)} != source rows "
            f"{len(source_ids)}",
            file=sys.stderr,
        )
        return 1

    target_lines = [
        source_id + "\t" + translation
        for source_id, translation in zip(source_ids, translations)
    ]
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(
        "\n".join(target_lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {target_path} ({len(target_lines)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
