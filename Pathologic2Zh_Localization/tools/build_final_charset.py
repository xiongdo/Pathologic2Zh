#!/usr/bin/env python3
"""Generate the final TMP character set from all delivered Chinese texts.

The output covers every character in the delivered UI, VirtualMachine and
subtitle values. Keys and markup are included only where they are part of the
displayed value; ASCII printable characters are always included so that input
prompts, Latin mottos, numbers and punctuation remain available.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
FINAL = PROJECT / "build" / "Final"
UI_PATH = PROJECT / "build" / "UI" / "ChineseSimplified.txt"
OUT_DIR = PROJECT / "data" / "characters"
OUT_PATH = OUT_DIR / "all_chars.txt"
REPORT_PATH = OUT_DIR / "all_chars_report.json"

KEY_VALUE_RE = re.compile(r"^\{([^}]+)\} ?(.*)$")


def add_text(chars: set[str], text: str) -> None:
    for ch in text:
        code = ord(ch)
        if code < 0x20 or code == 0x7F:
            continue
        if 0xD800 <= code <= 0xDFFF:
            continue
        chars.add(ch)


def read_ui(chars: set[str]) -> int:
    count = 0
    for line in UI_PATH.read_text(encoding="utf-8-sig").splitlines():
        match = KEY_VALUE_RE.match(line)
        if not match:
            continue
        add_text(chars, match.group(2))
        count += 1
    return count


def read_vm(chars: set[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in sorted((FINAL / "VM").glob("*/ChineseSimplified.txt")):
        count = 0
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if " " in line:
                _, value = line.split(" ", 1)
            else:
                value = ""
            add_text(chars, value)
            count += 1
        counts[path.parent.name] = count
    return counts


def read_subtitles(chars: set[str]) -> int:
    count = 0
    for line in (
        FINAL / "Subtitles" / "Subtitles_ChineseSimplified.txt"
    ).read_text(encoding="utf-8-sig").splitlines():
        match = KEY_VALUE_RE.match(line)
        if not match:
            continue
        add_text(chars, match.group(2))
        count += 1
    return count


def main() -> int:
    chars: set[str] = {chr(code) for code in range(32, 127)}
    ui_count = read_ui(chars)
    vm_counts = read_vm(chars)
    subtitle_count = read_subtitles(chars)

    text = "".join(sorted(chars, key=ord))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(text, encoding="utf-8", newline="\n")

    non_ascii = [ch for ch in text if ord(ch) > 127]
    categories: dict[str, int] = {}
    for ch in text:
        category = unicodedata.category(ch)
        categories[category] = categories.get(category, 0) + 1

    report = {
        "inputs": {
            "ui_values": ui_count,
            "vm_values": vm_counts,
            "subtitle_values": subtitle_count,
        },
        "characters": len(text),
        "ascii": len(text) - len(non_ascii),
        "non_ascii": len(non_ascii),
        "categories": dict(sorted(categories.items())),
        "output": str(OUT_PATH),
        "sha256": __import__("hashlib").sha256(
            OUT_PATH.read_bytes()
        ).hexdigest(),
    }
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
