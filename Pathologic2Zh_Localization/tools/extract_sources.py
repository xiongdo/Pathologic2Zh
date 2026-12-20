#!/usr/bin/env python3
"""Extract Pathologic 2 source localizations into a normalized catalog.

This script only reads the game's localization files and writes work files under
Pathologic2Zh_Localization/. It never modifies the game files.

Output:
  data/catalog_all.jsonl       - every unique key (including empty rows)
  data/catalog_effective.jsonl - entries that have usable source text
  reports/source_report.json   - detailed machine-readable counts
  reports/source_report.md     - human-readable summary
  reports/duplicates.json      - duplicate-key occurrences

Source language policy:
  UI        : English primary (the Russian UI file contains stale duplicate
              keys and developer notes), Russian fallback for missing keys.
  VM        : Russian primary where usable, English fallback.
  Subtitles : Russian primary where usable, English fallback.

Values that are empty, the subtitle marker `<empty>`, exact `НУЖЕН ТЕКСТ`
placeholders, or recognized developer notes are not treated as usable text.
They remain in catalog_all.jsonl so that nothing is silently dropped.
"""

from __future__ import annotations

import codecs
import json
import re
from collections import Counter, OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "Pathologic2Zh_Localization"
DATA_DIR = OUT_ROOT / "data"
REPORT_DIR = OUT_ROOT / "reports"

LOCALIZATION_DIR = (
    ROOT / "Pathologic_Data" / "StreamingAssets" / "Localizations"
)
VM_BASE = ROOT / "Data" / "VirtualMachine"

VM_PROJECTS = [
    "PathologicSandbox",
    "MarbleNest",
    "PathologicHaruspexIntro",
    "PathologicPlagueIntro",
]

KEY_VALUE_RE = re.compile(r"^\{([^}]+)\} ?(.*)$")
TAG_RE = re.compile(r"<[^>]+>")
BRACE_RE = re.compile(r"\{[^{}]+\}")
CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")

PLACEHOLDER_EXACT = {
    "НУЖЕН ТЕКСТ",
    "TODO",
    "TBD",
    "FIXME",
    "PLACEHOLDER",
}

DEV_NOTE_PATTERNS = [
    re.compile(r"DELETE STATE", re.IGNORECASE),
    re.compile(r"SPLIT THIS STATE", re.IGNORECASE),
    re.compile(r"\(see redmine\)", re.IGNORECASE),
    re.compile(r"УБРАТЬ ЭТОТ СТЕЙТ", re.IGNORECASE),
    re.compile(r"ЗАМЕНИТЬ СТЕЙТ", re.IGNORECASE),
    re.compile(r"\(см\.\s*редмайн\)", re.IGNORECASE),
]

SOURCE_PREFERENCES = {
    "ui": ("en", "ru"),
    "vm": ("ru", "en"),
    "subtitles": ("ru", "en"),
}

SET_LABELS = {
    "ui": "UI",
    "vm": "VirtualMachine",
    "subtitles": "Subtitles",
}


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(codecs.BOM_UTF16_LE):
        return data[len(codecs.BOM_UTF16_LE):].decode("utf-16-le")
    if data.startswith(codecs.BOM_UTF16_BE):
        return data[len(codecs.BOM_UTF16_BE):].decode("utf-16-be")
    if data.startswith(codecs.BOM_UTF8):
        return data[len(codecs.BOM_UTF8):].decode("utf-8")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("utf-16-le")


def iter_lines(path: Path) -> Iterable[str]:
    text = read_text(path)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    yield from text.split("\n")


def parse_key_value_file(path: Path) -> dict[str, Any]:
    """Parse the UI / subtitle format: `{key} value`."""
    entries: OrderedDict[str, dict[str, Any]] = OrderedDict()
    duplicates: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    comments: list[dict[str, Any]] = []
    blanks = 0
    total_lines = 0

    for line_no, line in enumerate(iter_lines(path), 1):
        total_lines = line_no
        if not line.strip():
            blanks += 1
            continue
        if line.lstrip().startswith("//"):
            comments.append({"line": line_no, "text": line})
            continue
        match = KEY_VALUE_RE.match(line)
        if not match:
            invalid.append({"line": line_no, "text": line})
            continue
        key, value = match.group(1), match.group(2)
        record = {"value": value, "line": line_no}
        if key in entries:
            files = path.relative_to(ROOT).as_posix()
            duplicates.append(
                {
                    "file": files,
                    "key": key,
                    "first_line": entries[key]["line"],
                    "first_value": entries[key]["value"],
                    "duplicate_line": line_no,
                    "duplicate_value": value,
                }
            )
        else:
            entries[key] = record

    return {
        "entries": entries,
        "duplicates": duplicates,
        "invalid": invalid,
        "comments": comments,
        "blanks": blanks,
        "total_lines": total_lines,
    }


def parse_vm_file(path: Path) -> dict[str, Any]:
    """Parse the VM format: `numeric_id value`."""
    entries: OrderedDict[str, dict[str, Any]] = OrderedDict()
    duplicates: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    comments: list[dict[str, Any]] = []
    blanks = 0
    total_lines = 0

    for line_no, line in enumerate(iter_lines(path), 1):
        total_lines = line_no
        if not line.strip():
            blanks += 1
            continue
        if line.lstrip().startswith("//"):
            comments.append({"line": line_no, "text": line})
            continue
        if " " in line:
            key, value = line.split(" ", 1)
        else:
            key, value = line, ""
        if not key.isdigit():
            invalid.append({"line": line_no, "text": line})
            continue
        record = {"value": value, "line": line_no}
        if key in entries:
            files = path.relative_to(ROOT).as_posix()
            duplicates.append(
                {
                    "file": files,
                    "key": key,
                    "first_line": entries[key]["line"],
                    "first_value": entries[key]["value"],
                    "duplicate_line": line_no,
                    "duplicate_value": value,
                }
            )
        else:
            entries[key] = record

    return {
        "entries": entries,
        "duplicates": duplicates,
        "invalid": invalid,
        "comments": comments,
        "blanks": blanks,
        "total_lines": total_lines,
    }


def classify_value(value: str | None, set_id: str) -> str:
    if value is None:
        return "missing"
    stripped = value.strip()
    if not stripped:
        return "empty"
    if set_id == "subtitles" and stripped == "<empty>":
        return "empty_marker"
    if stripped.upper() in PLACEHOLDER_EXACT:
        return "placeholder"
    for pattern in DEV_NOTE_PATTERNS:
        if pattern.search(stripped):
            return "dev_note"
    note_text = re.sub(r"(?:\\n)+$", "", stripped).rstrip()
    if (
        set_id != "subtitles"
        and note_text.startswith("[")
        and note_text.endswith("]")
        and "your choice" in note_text.casefold()
    ):
        return "editor_note"
    return "usable"


CLASSIFICATION_FLAG = {
    "missing": "missing_key",
    "empty": "empty_value",
    "empty_marker": "empty_marker",
    "placeholder": "placeholder",
    "dev_note": "dev_note",
    "editor_note": "editor_note",
}


def union_keys(
    en_entries: OrderedDict[str, dict[str, Any]],
    ru_entries: OrderedDict[str, dict[str, Any]],
) -> list[str]:
    keys = list(en_entries.keys())
    keys.extend(k for k in ru_entries.keys() if k not in en_entries)
    return keys


def add_flag(flags: list[str], flag: str) -> None:
    if flag not in flags:
        flags.append(flag)


def choose_source(
    set_id: str,
    en_value: str | None,
    ru_value: str | None,
) -> tuple[str | None, str | None, str, str]:
    en_class = classify_value(en_value, set_id)
    ru_class = classify_value(ru_value, set_id)
    classes = {"en": en_class, "ru": ru_class}
    values = {"en": en_value, "ru": ru_value}
    for lang in SOURCE_PREFERENCES[set_id]:
        if classes[lang] == "usable":
            return lang, values[lang], en_class, ru_class
    return None, None, en_class, ru_class


def count_flags(flags: list[str]) -> Counter[str]:
    return Counter(flags)


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(
                json.dumps(record, ensure_ascii=False, separators=(",", ":"))
            )
            handle.write("\n")


def build_entries() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    all_records: list[dict[str, Any]] = []
    duplicate_records: list[dict[str, Any]] = []
    invalid_records: list[dict[str, Any]] = []
    comment_records: list[dict[str, Any]] = []
    per_group_stats: dict[str, Any] = {}
    global_hashes: dict[str, int] = {}

    def add_entry(
        *,
        set_id: str,
        group: str,
        project: str | None,
        key: str,
        en_record: dict[str, Any] | None,
        ru_record: dict[str, Any] | None,
        duplicate_keys: dict[str, set[str]],
    ) -> dict[str, Any]:
        en_value = en_record["value"] if en_record else None
        ru_value = ru_record["value"] if ru_record else None
        en_class = classify_value(en_value, set_id)
        ru_class = classify_value(ru_value, set_id)
        source_lang, source, en_class, ru_class = choose_source(
            set_id, en_value, ru_value
        )
        flags: list[str] = []
        if en_class != "usable":
            add_flag(flags, "en_" + CLASSIFICATION_FLAG[en_class])
        if ru_class != "usable":
            add_flag(flags, "ru_" + CLASSIFICATION_FLAG[ru_class])
        if en_record is None:
            add_flag(flags, "en_missing_key")
        if ru_record is None:
            add_flag(flags, "ru_missing_key")
        if "en" in duplicate_keys and key in duplicate_keys["en"]:
            add_flag(flags, "duplicate_key_en")
        if "ru" in duplicate_keys and key in duplicate_keys["ru"]:
            add_flag(flags, "duplicate_key_ru")

        if en_value is not None and CYRILLIC_RE.search(en_value):
            add_flag(flags, "en_cyrillic")
        if source is not None:
            if TAG_RE.search(source):
                add_flag(flags, "has_tags")
            if "\\n" in source:
                add_flag(flags, "has_newline_escape")
            if BRACE_RE.search(source):
                add_flag(flags, "has_brace_placeholder")
        if (
            en_value is not None
            and ru_value is not None
            and classify_value(en_value, set_id) == "usable"
            and classify_value(ru_value, set_id) == "usable"
            and TAG_RE.findall(en_value) != TAG_RE.findall(ru_value)
        ):
            add_flag(flags, "tag_mismatch")
        if source_lang is None:
            add_flag(flags, "untranslatable")

        identifier = f"{set_id}:{key}"
        if set_id == "vm":
            identifier = f"vm:{project}:{key}"

        return {
            "id": identifier,
            "set": set_id,
            "project": project,
            "key": key,
            "en": en_value,
            "ru": ru_value,
            "en_line": en_record["line"] if en_record else None,
            "ru_line": ru_record["line"] if ru_record else None,
            "source_lang": source_lang,
            "source": source,
            "effective": source_lang is not None,
            "flags": flags,
        }

    def add_group(
        set_id: str,
        group: str,
        project: str | None,
        en_parsed: dict[str, Any],
        ru_parsed: dict[str, Any],
    ) -> None:
        keys = union_keys(en_parsed["entries"], ru_parsed["entries"])
        duplicate_keys = {
            "en": {item["key"] for item in en_parsed["duplicates"]},
            "ru": {item["key"] for item in ru_parsed["duplicates"]},
        }
        group_records: list[dict[str, Any]] = []
        for key in keys:
            entry = add_entry(
                set_id=set_id,
                group=group,
                project=project,
                key=key,
                en_record=en_parsed["entries"].get(key),
                ru_record=ru_parsed["entries"].get(key),
                duplicate_keys=duplicate_keys,
            )
            group_records.append(entry)
            all_records.append(entry)
            identifier = entry["id"]
            global_hashes[identifier] = global_hashes.get(identifier, 0) + 1

        for item in en_parsed["duplicates"] + ru_parsed["duplicates"]:
            duplicate_records.append(item)
        for item in en_parsed["invalid"] + ru_parsed["invalid"]:
            invalid_records.append(item)
        for item in en_parsed["comments"] + ru_parsed["comments"]:
            comment_records.append({"set": set_id, "group": group, **item})

        group_stats = summarize_group(group_records)
        group_stats.update(
            {
                "en_file_lines": en_parsed["total_lines"],
                "ru_file_lines": ru_parsed["total_lines"],
                "en_invalid_lines": len(en_parsed["invalid"]),
                "ru_invalid_lines": len(ru_parsed["invalid"]),
                "en_duplicate_occurrences": len(en_parsed["duplicates"]),
                "ru_duplicate_occurrences": len(ru_parsed["duplicates"]),
                "en_comments": len(en_parsed["comments"]),
                "ru_comments": len(ru_parsed["comments"]),
                "en_blanks": en_parsed["blanks"],
                "ru_blanks": ru_parsed["blanks"],
            }
        )
        per_group_stats[group] = group_stats

    # UI
    en_ui = parse_key_value_file(LOCALIZATION_DIR / "English.txt")
    ru_ui = parse_key_value_file(LOCALIZATION_DIR / "Russian.txt")
    add_group("ui", "ui", None, en_ui, ru_ui)

    # VirtualMachine projects
    for project in VM_PROJECTS:
        base = VM_BASE / project / "Localizations"
        en_vm = parse_vm_file(base / "English.txt")
        ru_vm = parse_vm_file(base / "Russian.txt")
        add_group("vm", f"vm:{project}", project, en_vm, ru_vm)

    # Subtitles
    en_subs = parse_key_value_file(
        LOCALIZATION_DIR / "Subtitles_English.txt"
    )
    ru_subs = parse_key_value_file(
        LOCALIZATION_DIR / "Subtitles_Russian.txt"
    )
    add_group("subtitles", "subtitles", None, en_subs, ru_subs)

    # The number of duplicate IDs should be zero.
    duplicate_ids = {k: v for k, v in global_hashes.items() if v > 1}
    if duplicate_ids:
        raise RuntimeError(f"Duplicate catalog IDs: {duplicate_ids}")

    # Verify every VM project is represented and that totals are self-consistent.
    if len(per_group_stats) != 1 + len(VM_PROJECTS) + 1:
        raise RuntimeError("Unexpected number of catalog groups")

    summary = summarize_all(all_records, per_group_stats)
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_root": str(ROOT),
        "source_policy": {
            "ui": "English primary, Russian fallback",
            "vm": "Russian primary, English fallback",
            "subtitles": "Russian primary, English fallback",
        },
        "empty_value_rules": {
            "empty": "value is empty after stripping whitespace",
            "empty_marker": "subtitle value is exactly <empty>",
            "placeholder": "value is exactly НУЖЕН ТЕКСТ (or TODO/TBD/FIXME/PLACEHOLDER)",
            "dev_note": "recognized Russian developer note",
            "editor_note": "bracketed English note containing 'your choice'",
        },
        "summary": summary,
        "groups": per_group_stats,
        "duplicates": duplicate_records,
        "invalid_lines": invalid_records,
        "comment_lines": comment_records,
    }
    return all_records, report


def summarize_group(records: list[dict[str, Any]]) -> dict[str, Any]:
    flags = Counter()
    for record in records:
        flags.update(record["flags"])
    source_langs = Counter(
        record["source_lang"]
        for record in records
        if record["source_lang"] is not None
    )
    return {
        "unique_keys": len(records),
        "effective": sum(1 for record in records if record["effective"]),
        "translatable": sum(1 for record in records if record["effective"]),
        "source_lang": dict(source_langs),
        "en_usable": sum(1 for record in records if is_lang_usable(record, "en")),
        "ru_usable": sum(1 for record in records if is_lang_usable(record, "ru")),
        "flags": dict(sorted(flags.items())),
    }


def is_lang_usable(record: dict[str, Any], lang: str) -> bool:
    if record.get(lang) is None:
        return False
    blocked = {
        lang + "_empty_value",
        lang + "_empty_marker",
        lang + "_placeholder",
        lang + "_dev_note",
        lang + "_editor_note",
    }
    return not any(flag in blocked for flag in record["flags"])


def summarize_all(
    records: list[dict[str, Any]], groups: dict[str, Any]
) -> dict[str, Any]:
    total = {
        "unique_keys": len(records),
        "effective": sum(1 for record in records if record["effective"]),
        "source_lang": dict(
            Counter(
                record["source_lang"]
                for record in records
                if record["source_lang"] is not None
            )
        ),
        "by_set": {},
    }
    for set_id in ("ui", "vm", "subtitles"):
        subset = [record for record in records if record["set"] == set_id]
        total["by_set"][set_id] = {
            "unique_keys": len(subset),
            "effective": sum(1 for record in subset if record["effective"]),
        }
    return total


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    lines: list[str] = []
    lines.append("# Pathologic 2 中文汉化：源文本抽取报告")
    lines.append("")
    lines.append(
        f"- 生成时间：{report['generated_at']}"
    )
    lines.append(f"- 工作区：`{report['source_root']}`")
    lines.append(
        "- 目标：读取现有本地化文本，生成统一 key 目录与译文工作底稿；"
        "不修改游戏文件。"
    )
    lines.append("")
    lines.append("## 源语言策略")
    lines.append("")
    lines.append(
        "- UI：英文优先，俄文补齐。俄文 UI 中有重复 key 和开发残留注释，"
        "因此不把俄文作为界面主源。"
    )
    lines.append("- 四个 VirtualMachine 项目：俄文优先，英文回退。")
    lines.append(
        "- 字幕：俄文优先，英文回退；`<empty>` 作为空字幕标记处理。"
    )
    lines.append("")
    lines.append("## 总览")
    lines.append("")
    lines.append("| 类别 | 唯一 key 数 | 可翻译/有效条目 |")
    lines.append("|---|---:|---:|")
    for set_id in ("ui", "vm", "subtitles"):
        info = report["summary"]["by_set"][set_id]
        lines.append(
            f"| {SET_LABELS[set_id]} | {info['unique_keys']} | {info['effective']} |"
        )
    lines.append(
        f"| **合计** | **{report['summary']['unique_keys']}** | "
        f"**{report['summary']['effective']}** |"
    )
    lines.append("")
    lines.append("## 分组统计")
    lines.append("")
    lines.append(
        "| 分组 | 唯一 key | 有效 | 主源=EN | 主源=RU | "
        "仅占位/空/不可用 |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|")
    for group, stats in report["groups"].items():
        src = stats["source_lang"]
        unusable = stats["unique_keys"] - stats["effective"]
        lines.append(
            f"| {group} | {stats['unique_keys']} | {stats['effective']} | "
            f"{src.get('en', 0)} | {src.get('ru', 0)} | {unusable} |"
        )
    lines.append("")
    lines.append("## 源文件异常")
    lines.append("")
    lines.append(
        f"- 重复 key 记录：{len(report['duplicates'])} 条"
        "（俄文 UI 的重复 key 会保留到 reports/duplicates.json）"
    )
    lines.append(f"- 无法解析的行：{len(report['invalid_lines'])} 条")
    lines.append(f"- 被跳过的注释行：{len(report['comment_lines'])} 条")
    lines.append("")
    lines.append("## 需要人工确认的占位/异常")
    lines.append("")
    lines.append(
        "占位符完整列表见 reports/placeholder_entries.json；"
        "英文源文本中仍含西里尔字母的条目见 reports/cyrillic_in_english.json。"
    )
    lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    records, report = build_entries()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    effective_records = [record for record in records if record["effective"]]
    write_jsonl(DATA_DIR / "catalog_all.jsonl", records)
    write_jsonl(DATA_DIR / "catalog_effective.jsonl", effective_records)
    write_jsonl(
        REPORT_DIR / "placeholder_entries.json",
        [
            record
            for record in records
            if any(
                flag in {
                    "en_placeholder",
                    "ru_placeholder",
                    "en_editor_note",
                    "ru_editor_note",
                    "en_dev_note",
                    "ru_dev_note",
                }
                for flag in record["flags"]
            )
        ],
    )
    write_jsonl(
        REPORT_DIR / "cyrillic_in_english.json",
        [record for record in records if "en_cyrillic" in record["flags"]],
    )
    (REPORT_DIR / "duplicates.json").write_text(
        json.dumps(report["duplicates"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (REPORT_DIR / "source_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_markdown_report(report, REPORT_DIR / "source_report.md")

    print(
        "OK: unique keys={} effective={} (UI {} / VM {} / Subtitles {})".format(
            len(records),
            len(effective_records),
            report["summary"]["by_set"]["ui"]["effective"],
            report["summary"]["by_set"]["vm"]["effective"],
            report["summary"]["by_set"]["subtitles"]["effective"],
        )
    )
    print(f"Wrote {DATA_DIR / 'catalog_all.jsonl'}")
    print(f"Wrote {DATA_DIR / 'catalog_effective.jsonl'}")
    print(f"Wrote {REPORT_DIR / 'source_report.md'}")
    for group, stats in report["groups"].items():
        print(
            f"  {group}: keys={stats['unique_keys']} "
            f"effective={stats['effective']} "
            f"source={stats['source_lang']} "
            f"unusable={stats['unique_keys'] - stats['effective']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
