#!/usr/bin/env python3
"""Create readable UI source batches for translation.

The batch files are for reading only. Translations are stored in
translations/ui/ui_NNN.tsv with two columns: id<TAB>Chinese target.
"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Pathologic2Zh_Localization"
CATALOG = PROJECT / "data" / "catalog_effective.jsonl"
WORK_DIR = PROJECT / "work" / "ui"
BATCH_SIZE = 50


def main() -> int:
    entries = [
        json.loads(line)
        for line in CATALOG.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    entries = [entry for entry in entries if entry["set"] == "ui"]
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    for old_file in WORK_DIR.glob("ui_*.tsv"):
        old_file.unlink()

    for index in range(0, len(entries), BATCH_SIZE):
        batch_number = index // BATCH_SIZE + 1
        batch = entries[index:index + BATCH_SIZE]
        path = WORK_DIR / f"ui_{batch_number:03d}.tsv"
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write("id\tsource\talt\n")
            for entry in batch:
                source_lang = entry["source_lang"]
                alt_lang = "ru" if source_lang == "en" else "en"
                alt = entry.get(alt_lang) or ""
                handle.write(
                    f"{entry['id']}\t{entry['source']}\t{alt}\n"
                )
        print(
            f"{path.name}: {len(batch)} entries "
            f"({batch[0]['id']} .. {batch[-1]['id']})"
        )
    print(f"{len(entries)} UI entries in {(len(entries) + BATCH_SIZE - 1) // BATCH_SIZE} batches")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
