#!/usr/bin/env python3
"""Create context-rich VirtualMachine translation batches.

The batch files are for reading only. Translations go to
translations/vm/<same-name>.tsv with two columns: id<TAB>Chinese.

Source batches include both English and Russian text and a resolved gameplay
context. Leading/trailing whitespace is shown through the `edges` column and
will be restored by the translation validator/builder; translations should
contain the core text only.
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
WORK_DIR = PROJECT_DIR / "work" / "vm"
TRANSLATIONS_DIR = PROJECT_DIR / "translations" / "vm"

MAX_ENTRIES = 50
MAX_CHARS = 20000

CATEGORY_ORDER = [
    "items",
    "mindmap",
    "dialogue",
    "references",
    "unreferenced",
    "other",
]

KIND_CATEGORY = {
    "parameter": "items",
    "mindmap_content": "mindmap",
    "mindmap_title": "mindmap",
    "speech": "dialogue",
    "reply": "dialogue",
    "reference": "references",
    "unreferenced": "unreferenced",
}

PARAMETER_ORDER = {
    "Title": 0,
    "Tooltip": 1,
    "Description": 2,
    "SpecialDescription": 3,
    "ObjectName": 4,
}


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


def entry_category(context: dict[str, Any]) -> str:
    return KIND_CATEGORY.get(context.get("primary", {}).get("kind"), "other")


def group_key(context: dict[str, Any]) -> str:
    return context.get("group_key") or context.get("id", "")


def group_display_from_contexts(
    category: str,
    group_key_value: str,
    contexts: list[dict[str, Any]],
) -> str:
    if category == "items":
        for context in contexts:
            primary = context["primary"]
            owner = clean_cell(primary.get("owner_name", ""))
            owner_type = clean_cell(primary.get("owner_type", ""))
            if owner or owner_type:
                return owner_type + ":" + owner
        return group_key_value
    if category == "dialogue":
        for context in contexts:
            primary = context["primary"]
            conversations = primary.get("conversations") or []
            if conversations:
                name = clean_cell(conversations[0].get("name", ""))
                if name:
                    return name
        return group_key_value
    if category == "mindmap":
        for context in contexts:
            primary = context["primary"]
            title = (
                clean_cell(primary.get("mindmap_title_en", ""))
                or clean_cell(primary.get("mindmap_title_ru", ""))
            )
            if title:
                return title
        return group_key_value
    if category == "unreferenced":
        for context in contexts:
            primary = context["primary"]
            parent_type = clean_cell(primary.get("parent_object_type", ""))
            parent_name = clean_cell(primary.get("parent_object_name", ""))
            if parent_type or parent_name:
                return parent_type + ":" + parent_name
        return group_key_value
    if category == "references":
        for context in contexts:
            primary = context["primary"]
            object_type = clean_cell(primary.get("object_type", ""))
            object_name = clean_cell(primary.get("object_name", ""))
            if object_type or object_name:
                return object_type + ":" + object_name
        return group_key_value
    return group_key_value


def numeric_order(value: str | None) -> tuple[int, str]:
    if value is None:
        return (10**9, "")
    text = str(value).strip()
    match = re.match(r"^(-?\d+)", text)
    if not match:
        return (10**9, text)
    return (int(match.group(1)), text)


def within_group_sort(
    category: str,
    entry: dict[str, Any],
    context: dict[str, Any],
    index: int,
) -> tuple:
    primary = context["primary"]
    if category == "items":
        parameter_name = primary.get("parameter_name", "")
        return (
            PARAMETER_ORDER.get(parameter_name, 99),
            parameter_name,
            index,
        )
    if category == "dialogue":
        kind = primary.get("kind")
        if kind == "speech":
            node_name = primary.get("object_name", "")
            return (
                node_name.casefold(),
                node_name,
                0,
                "",
                index,
            )
        node_name = primary.get("parent_speech_name", "")
        return (
            node_name.casefold(),
            node_name,
            1,
            numeric_order(primary.get("reply_order", "")),
            index,
        )
    if category == "mindmap":
        kind = primary.get("kind")
        map_first = 0 if kind == "mindmap_title" else 1
        node_name = primary.get("node_name", "")
        return (
            map_first,
            node_name.casefold(),
            node_name,
            numeric_order(primary.get("number", "")),
            index,
        )
    return (index,)


def build_entry(
    record: dict[str, Any],
    context: dict[str, Any],
    catalog_all_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    raw_en = record.get("en")
    raw_ru = record.get("ru")
    raw_primary = record.get("source")
    leading, trailing = edge_counts(raw_primary)

    context_primary = context["primary"]
    parent_en = ""
    parent_ru = ""
    parent_gid = context_primary.get("parent_speech_text_gid", "")
    if parent_gid:
        parent_id = (
            "vm:" + context["project"] + ":" + parent_gid
        )
        parent_record = catalog_all_by_id.get(parent_id)
        if parent_record:
            parent_en = display_value(parent_record.get("en"))
            parent_ru = display_value(parent_record.get("ru"))

    display_en = display_value(raw_en)
    display_ru = display_value(raw_ru)
    context_text = clean_cell(context.get("summary", ""))
    flags = ",".join(record.get("flags") or [])

    cost = (
        len(display_en)
        + len(display_ru)
        + len(context_text)
        + len(parent_en)
        + len(parent_ru)
    )
    return {
        "id": record["id"],
        "project": record["project"],
        "category": entry_category(context),
        "group_key": group_key(context),
        "primary_lang": record.get("source_lang") or "",
        "context": context_text,
        "en": display_en,
        "ru": display_ru,
        "flags": flags,
        "edges": f"L{leading}T{trailing}",
        "parent_en": parent_en,
        "parent_ru": parent_ru,
        "cost": cost,
        "context_record": context,
    }


def write_batch_file(
    path: Path,
    entries: list[dict[str, Any]],
) -> None:
    header = [
        "id",
        "project",
        "group",
        "primary_lang",
        "context",
        "en",
        "ru",
        "flags",
        "edges",
        "parent_en",
        "parent_ru",
    ]
    lines = ["\t".join(header)]
    for entry in entries:
        row = [
            entry["id"],
            entry["project"],
            entry["group"],
            entry["primary_lang"],
            entry["context"],
            entry["en"],
            entry["ru"],
            entry["flags"],
            entry["edges"],
            entry["parent_en"],
            entry["parent_ru"],
        ]
        lines.append("\t".join(clean_cell(value) for value in row))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    effective = load_jsonl(DATA_DIR / "catalog_effective.jsonl")
    all_records = load_jsonl(DATA_DIR / "catalog_all.jsonl")
    context_records = load_jsonl(CONTEXT_DIR / "vm_context.jsonl")

    context_by_id = {record["id"]: record for record in context_records}
    all_by_id = {record["id"]: record for record in all_records}
    vm_effective = [record for record in effective if record["set"] == "vm"]

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    TRANSLATIONS_DIR.mkdir(parents=True, exist_ok=True)

    # Only remove files generated by this script.
    for old_file in WORK_DIR.glob("vm_*.tsv"):
        old_file.unlink()

    groups: dict[tuple[str, str], dict[str, Any]] = {}
    missing_context: list[str] = []
    seen_ids: set[str] = set()

    for index, record in enumerate(vm_effective):
        context = context_by_id.get(record["id"])
        if context is None:
            missing_context.append(record["id"])
            continue
        entry = build_entry(record, context, all_by_id)
        key = (entry["category"], entry["group_key"])
        group = groups.setdefault(
            key,
            {
                "category": entry["category"],
                "group_key": entry["group_key"],
                "entries": [],
                "context_records": [],
            },
        )
        group["entries"].append((entry, index, context))
        group["context_records"].append(context)
        seen_ids.add(record["id"])

    if missing_context:
        raise RuntimeError(
            f"{len(missing_context)} effective VM entries have no context"
        )
    if len(seen_ids) != len(vm_effective):
        raise RuntimeError("VM batch input contains duplicate ids")

    # Resolve human-readable group names now that all entries are collected.
    group_list: list[dict[str, Any]] = []
    for (category, group_key_value), group in groups.items():
        display = group_display_from_contexts(
            category, group_key_value, group["context_records"]
        )
        group["group"] = clean_cell(display)
        group_list.append(group)

    group_list.sort(
        key=lambda g: (
            CATEGORY_ORDER.index(g["category"])
            if g["category"] in CATEGORY_ORDER
            else len(CATEGORY_ORDER),
            g["group"].casefold(),
            g["group_key"],
        )
    )

    for group in group_list:
        for entry, _, _ in group["entries"]:
            entry["group"] = group["group"]
        group["entries"].sort(
            key=lambda item: within_group_sort(
                group["category"], item[0], item[2], item[1]
            )
        )

    # Split each group into chunks that fit a batch.
    chunks_by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for group in group_list:
        category = group["category"]
        current: list[dict[str, Any]] = []
        current_cost = 0
        for entry, _, _ in group["entries"]:
            if current and (
                len(current) >= MAX_ENTRIES
                or current_cost + entry["cost"] > MAX_CHARS
            ):
                chunks_by_category[category].append(
                    {
                        "group": group["group"],
                        "group_key": group["group_key"],
                        "entries": current,
                        "cost": current_cost,
                    }
                )
                current = []
                current_cost = 0
            current.append(entry)
            current_cost += entry["cost"]
        if current:
            chunks_by_category[category].append(
                {
                    "group": group["group"],
                    "group_key": group["group_key"],
                    "entries": current,
                    "cost": current_cost,
                }
            )

    batches_manifest: list[dict[str, Any]] = []
    category_summary: dict[str, dict[str, int]] = {}

    for category in CATEGORY_ORDER:
        chunks = chunks_by_category.get(category, [])
        if not chunks:
            continue
        batches: list[dict[str, Any]] = []
        current_entries: list[dict[str, Any]] = []
        current_cost = 0
        for chunk in chunks:
            if current_entries and (
                len(current_entries) + len(chunk["entries"]) > MAX_ENTRIES
                or current_cost + chunk["cost"] > MAX_CHARS
            ):
                batches.append(
                    {
                        "entries": current_entries,
                        "cost": current_cost,
                        "group_count": 0,
                    }
                )
                current_entries = []
                current_cost = 0
            current_entries.extend(chunk["entries"])
            current_cost += chunk["cost"]
        if current_entries:
            batches.append(
                {
                    "entries": current_entries,
                    "cost": current_cost,
                    "group_count": 0,
                }
            )

        entry_count = 0
        for batch_index, batch in enumerate(batches, 1):
            file_name = f"vm_{category}_{batch_index:03d}.tsv"
            batch_entries = batch["entries"]
            entry_count += len(batch_entries)
            write_batch_file(WORK_DIR / file_name, batch_entries)
            project_counts = Counter(
                entry["project"] for entry in batch_entries
            )
            batches_manifest.append(
                {
                    "file": file_name,
                    "category": category,
                    "entries": len(batch_entries),
                    "estimatedChars": batch["cost"],
                    "projects": dict(project_counts),
                    "groups": sorted(
                        {
                            entry["group"]
                            for entry in batch_entries
                        }
                    ),
                }
            )
        category_summary[category] = {
            "entries": entry_count,
            "batches": len(batches),
        }

    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "max_entries": MAX_ENTRIES,
        "max_chars": MAX_CHARS,
        "total_entries": sum(
            value["entries"] for value in category_summary.values()
        ),
        "categories": category_summary,
        "batches": batches_manifest,
    }
    (WORK_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(
        "VM effective entries="
        + str(len(vm_effective))
        + " batches="
        + str(len(batches_manifest))
    )
    for category, summary in category_summary.items():
        print(
            f"  {category}: entries={summary['entries']} "
            f"batches={summary['batches']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
