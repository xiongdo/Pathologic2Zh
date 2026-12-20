#!/usr/bin/env python3
"""Create context-rich subtitle translation batches.

Source batches live in work/subtitles/*.tsv; translations should mirror the
file names under translations/subtitles/*.tsv with id<TAB>Chinese rows.
Leading/trailing whitespace is restored by the validator/builder.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = ROOT / "Pathologic2Zh_Localization"
DATA_DIR = PROJECT_DIR / "data"
CONTEXT_DIR = PROJECT_DIR / "context"
WORK_DIR = PROJECT_DIR / "work" / "subtitles"
TRANSLATIONS_DIR = PROJECT_DIR / "translations" / "subtitles"

MAX_ENTRIES = 50
MAX_CHARS = 15000


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def clean_cell(value: Any) -> str:
    if value is None:
        return ""
    return (
        str(value)
        .replace("\t", " ")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def display_value(value: str | None) -> str:
    if value is None:
        return ""
    return clean_cell(value.strip())


def edge_counts(value: str | None) -> tuple[int, int]:
    if value is None:
        return 0, 0
    leading = len(value) - len(value.lstrip())
    trailing = len(value) - len(value.rstrip())
    return leading, trailing


def natural_key(value: str) -> tuple:
    return tuple(
        (1, int(token)) if token.isdigit() else (0, token.casefold())
        for token in re.split(r"(\d+)", value)
        if token
    )


def build_entry(
    record: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    raw_primary = record.get("source")
    leading, trailing = edge_counts(raw_primary)
    en = display_value(record.get("en"))
    ru = display_value(record.get("ru"))
    context_text = clean_cell(context.get("summary", ""))
    cost = len(en) + len(ru) + len(context_text)
    return {
        "id": record["id"],
        "group": context.get("group", ""),
        "speaker": context.get("speaker", ""),
        "voice_language": context.get("voice_language", ""),
        "line_id": context.get("line_id", ""),
        "primary_lang": record.get("source_lang") or "",
        "context": context_text,
        "en": en,
        "ru": ru,
        "flags": ",".join(record.get("flags") or []),
        "edges": f"L{leading}T{trailing}",
        "cost": cost,
    }


def write_batch_file(path: Path, entries: list[dict[str, Any]]) -> None:
    header = [
        "id",
        "group",
        "speaker",
        "voice",
        "line_id",
        "primary_lang",
        "context",
        "en",
        "ru",
        "flags",
        "edges",
    ]
    lines = ["\t".join(header)]
    for entry in entries:
        row = [
            entry["id"],
            entry["group"],
            entry["speaker"],
            entry["voice_language"],
            entry["line_id"],
            entry["primary_lang"],
            entry["context"],
            entry["en"],
            entry["ru"],
            entry["flags"],
            entry["edges"],
        ]
        lines.append("\t".join(clean_cell(value) for value in row))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    effective = load_jsonl(DATA_DIR / "catalog_effective.jsonl")
    contexts = load_jsonl(CONTEXT_DIR / "subtitle_context.jsonl")
    context_by_id = {context["id"]: context for context in contexts}
    subtitles = [record for record in effective if record["set"] == "subtitles"]

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    TRANSLATIONS_DIR.mkdir(parents=True, exist_ok=True)
    for old_file in WORK_DIR.glob("subtitles_*.tsv"):
        old_file.unlink()

    groups: dict[str, dict[str, Any]] = {}
    missing_context: list[str] = []
    for index, record in enumerate(subtitles):
        context = context_by_id.get(record["id"])
        if context is None:
            missing_context.append(record["id"])
            continue
        entry = build_entry(record, context)
        group = groups.setdefault(
            entry["group"],
            {
                "group": entry["group"],
                "speaker": entry["speaker"],
                "entries": [],
            },
        )
        group["entries"].append((entry, index))

    if missing_context:
        raise RuntimeError(
            f"{len(missing_context)} effective subtitle entries have no context"
        )

    group_list = sorted(
        groups.values(),
        key=lambda g: (g["speaker"].casefold(), g["group"]),
    )
    for group in group_list:
        group["entries"].sort(
            key=lambda item: (
                item[0]["voice_language"],
                natural_key(item[0]["line_id"]),
                item[1],
            )
        )

    # Split groups into chunks that can fit into a batch.
    chunks: list[dict[str, Any]] = []
    for group in group_list:
        current: list[dict[str, Any]] = []
        current_cost = 0
        for entry, _ in group["entries"]:
            if current and (
                len(current) >= MAX_ENTRIES
                or current_cost + entry["cost"] > MAX_CHARS
            ):
                chunks.append(
                    {
                        "group": group["group"],
                        "entries": current,
                        "cost": current_cost,
                    }
                )
                current = []
                current_cost = 0
            current.append(entry)
            current_cost += entry["cost"]
        if current:
            chunks.append(
                {
                    "group": group["group"],
                    "entries": current,
                    "cost": current_cost,
                }
            )

    batches: list[list[dict[str, Any]]] = []
    current_entries: list[dict[str, Any]] = []
    current_cost = 0
    for chunk in chunks:
        if current_entries and (
            len(current_entries) + len(chunk["entries"]) > MAX_ENTRIES
            or current_cost + chunk["cost"] > MAX_CHARS
        ):
            batches.append(current_entries)
            current_entries = []
            current_cost = 0
        current_entries.extend(chunk["entries"])
        current_cost += chunk["cost"]
    if current_entries:
        batches.append(current_entries)

    manifest_batches: list[dict[str, Any]] = []
    for batch_index, entries in enumerate(batches, 1):
        file_name = f"subtitles_{batch_index:03d}.tsv"
        write_batch_file(WORK_DIR / file_name, entries)
        manifest_batches.append(
            {
                "file": file_name,
                "entries": len(entries),
                "chars": sum(entry["cost"] for entry in entries),
                "voices": dict(
                    Counter(entry["voice_language"] for entry in entries)
                ),
                "groups": sorted({entry["group"] for entry in entries}),
            }
        )

    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "max_entries": MAX_ENTRIES,
        "max_chars": MAX_CHARS,
        "total_entries": len(subtitles),
        "batches": manifest_batches,
    }
    (WORK_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"Subtitle effective entries={len(subtitles)} "
        f"batches={len(manifest_batches)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
