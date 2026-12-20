#!/usr/bin/env python3
"""Resolve gameplay context for VirtualMachine GameStrings.

Reads the VM XML files for each project (Speech, Reply, Parameter, MindMap,
Talking, Character, etc.) and writes a context record for every localization
GameString id. Context includes speaker, conversation, reply target, item
field, or mind-map placement where available.

This script only reads game data and writes work files under
Pathologic2Zh_Localization/context and reports/.
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


TOOLS_DIR = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = ROOT / "Pathologic2Zh_Localization"

sys.path.insert(0, str(TOOLS_DIR))
from extract_sources import classify_value  # noqa: E402


VM_BASE = ROOT / "Data" / "VirtualMachine"
CATALOG_PATH = PROJECT_DIR / "data" / "catalog_all.jsonl"
CONTEXT_DIR = PROJECT_DIR / "context"
REPORT_DIR = PROJECT_DIR / "reports"

PROJECTS = [
    "PathologicSandbox",
    "MarbleNest",
    "PathologicHaruspexIntro",
    "PathologicPlagueIntro",
]

PLAYER_CHARACTER = {
    "PathologicSandbox": "Artemy Burakh",
    "MarbleNest": "Daniil Dankovsky",
    "PathologicHaruspexIntro": "Artemy Burakh",
    "PathologicPlagueIntro": "Artemy Burakh",
}

TYPE_FIELDS = {
    "Speech": {
        "Text", "AuthorGuid", "Owner", "Name", "Parent", "Initial",
    },
    "Reply": {
        "Text", "Name", "Parent", "OrderIndex", "OnlyOnce", "Default",
    },
    "Parameter": {
        "Name", "Value", "Parent", "OwnerComponent", "Type",
    },
    "Character": {"Name"},
    "Talking": {"Name", "Owner", "Parent", "GraphType"},
    "MindMap": {"Title", "Name", "Parent"},
    "MindMapNode": {"Name", "Parent", "LogicMapNodeType"},
    "MindMapNodeContent": {
        "ContentDescriptionText", "ContentType", "Number", "Name", "Parent",
    },
    "Item": {"Name"},
}

TYPE_LISTS = {
    "Talking": {"States"},
    "MindMap": {"Nodes"},
    "MindMapNode": {"NodeContent"},
}

KIND_PRIORITY = {
    "speech": 6,
    "reply": 5,
    "parameter": 4,
    "mindmap_content": 3,
    "mindmap_title": 2,
    "reference": 1,
    "unreferenced": 0,
}


def load_catalog() -> dict[str, list[dict[str, Any]]]:
    by_project: dict[str, list[dict[str, Any]]] = defaultdict(list)
    with CATALOG_PATH.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            if record["set"] == "vm":
                by_project[record["project"]].append(record)
    return by_project


def extract_direct_fields(
    top: ET.Element,
    wanted_fields: set[str],
    wanted_lists: set[str],
) -> tuple[dict[str, str], dict[str, list[str]]]:
    fields: dict[str, str] = {}
    lists: dict[str, list[str]] = {}
    for child in top:
        tag = child.tag
        if len(child) == 0:
            if child.text is not None and (tag == "Name" or tag in wanted_fields):
                fields[tag] = child.text.strip()
        elif tag in wanted_lists:
            values = [
                item.text.strip()
                for item in child.findall("Item")
                if item.text is not None
            ]
            if values:
                lists[tag] = values
    return fields, lists


def scan_project(
    project: str,
    target_ids: set[str],
) -> dict[str, Any]:
    project_dir = VM_BASE / project
    object_types: dict[str, str] = {}
    object_names: dict[str, str] = {}
    typed_fields: dict[str, dict[str, str]] = {}
    typed_lists: dict[str, dict[str, list[str]]] = {}
    raw_references: dict[str, list[dict[str, str]]] = defaultdict(list)
    file_reference_counts: Counter[str] = Counter()
    object_counts: Counter[str] = Counter()
    duplicate_object_ids = 0

    for path in sorted(project_dir.glob("*.xml")):
        if path.stem == "GameString":
            continue
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            print(f"WARN: cannot parse {path}: {exc}")
            continue

        file_type = path.stem
        wanted_fields = TYPE_FIELDS.get(file_type, {"Name"})
        wanted_lists = TYPE_LISTS.get(file_type, set())

        for top in root.findall("Item"):
            object_id = top.get("id")
            if not object_id:
                continue
            object_counts[file_type] += 1
            if object_id in object_types:
                duplicate_object_ids += 1
            object_types[object_id] = file_type

            fields, lists = extract_direct_fields(
                top, wanted_fields, wanted_lists
            )
            object_names[object_id] = fields.get("Name", "")
            if file_type in TYPE_FIELDS or file_type in TYPE_LISTS:
                typed_fields[object_id] = fields
                if lists:
                    typed_lists[object_id] = lists

            for element in top.iter():
                if len(element) == 0 and element.text is not None:
                    value = element.text.strip()
                    if value in target_ids:
                        raw_references[value].append(
                            {
                                "file": file_type,
                                "field": element.tag,
                                "object_id": object_id,
                            }
                        )
                        file_reference_counts[file_type] += 1
                for attr_name, attr_value in element.attrib.items():
                    if attr_value.strip() in target_ids:
                        raw_references[attr_value.strip()].append(
                            {
                                "file": file_type,
                                "field": "@" + attr_name,
                                "object_id": object_id,
                            }
                        )
                        file_reference_counts[file_type] += 1

    game_string_parents: dict[str, str] = {}
    game_string_root = ET.parse(project_dir / "GameString.xml").getroot()
    for top in game_string_root.findall("Item"):
        gid = top.get("id")
        if gid:
            game_string_parents[gid] = (top.findtext("Parent") or "").strip()

    return {
        "object_types": object_types,
        "object_names": object_names,
        "typed_fields": typed_fields,
        "typed_lists": typed_lists,
        "references": raw_references,
        "file_reference_counts": file_reference_counts,
        "object_counts": object_counts,
        "game_string_parents": game_string_parents,
        "duplicate_object_ids": duplicate_object_ids,
    }


def build_conversation_index(maps: dict[str, Any]) -> dict[str, list[str]]:
    index: dict[str, list[str]] = defaultdict(list)
    for object_id, object_type in maps["object_types"].items():
        if object_type != "Talking":
            continue
        for state_id in maps["typed_lists"].get(object_id, {}).get(
            "States", []
        ):
            index[state_id].append(object_id)
    return index


def conversation_contexts(
    speech_id: str,
    maps: dict[str, Any],
    talking_by_speech: dict[str, list[str]],
) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for talking_id in talking_by_speech.get(speech_id, []):
        if talking_id in seen:
            continue
        seen.add(talking_id)
        fields = maps["typed_fields"].get(talking_id, {})
        result.append(
            {
                "id": talking_id,
                "name": fields.get("Name", ""),
                "owner": maps["object_names"].get(
                    fields.get("Owner", ""), ""
                ),
                "owner_id": fields.get("Owner", ""),
                "graph_type": fields.get("GraphType", ""),
            }
        )
    return result


def speaker_for_speech(
    speech_id: str,
    maps: dict[str, Any],
) -> tuple[str, str]:
    fields = maps["typed_fields"].get(speech_id, {})
    speaker_id = fields.get("AuthorGuid") or fields.get("Owner") or ""
    speaker_name = maps["object_names"].get(speaker_id, "")
    return speaker_id, speaker_name


def make_speech_context(
    object_id: str,
    maps: dict[str, Any],
    talking_by_speech: dict[str, list[str]],
) -> dict[str, Any]:
    fields = maps["typed_fields"].get(object_id, {})
    speaker_id, speaker_name = speaker_for_speech(object_id, maps)
    return {
        "kind": "speech",
        "file": "Speech",
        "field": "Text",
        "object_id": object_id,
        "object_name": fields.get("Name", ""),
        "speaker_id": speaker_id,
        "speaker": speaker_name,
        "conversations": conversation_contexts(
            object_id, maps, talking_by_speech
        ),
    }


def make_reply_context(
    object_id: str,
    project: str,
    maps: dict[str, Any],
    talking_by_speech: dict[str, list[str]],
) -> dict[str, Any]:
    fields = maps["typed_fields"].get(object_id, {})
    parent_speech_id = fields.get("Parent", "")
    parent_fields = maps["typed_fields"].get(parent_speech_id, {})
    parent_speaker_id, parent_speaker = speaker_for_speech(
        parent_speech_id, maps
    )
    return {
        "kind": "reply",
        "file": "Reply",
        "field": "Text",
        "object_id": object_id,
        "object_name": fields.get("Name", ""),
        "speaker": PLAYER_CHARACTER[project],
        "reply_order": fields.get("OrderIndex", ""),
        "parent_speech_id": parent_speech_id,
        "parent_speech_name": parent_fields.get("Name", ""),
        "parent_speech_speaker_id": parent_speaker_id,
        "parent_speech_speaker": parent_speaker,
        "parent_speech_text_gid": parent_fields.get("Text", ""),
        "conversations": conversation_contexts(
            parent_speech_id, maps, talking_by_speech
        ),
    }


def make_parameter_context(
    object_id: str,
    maps: dict[str, Any],
) -> dict[str, Any]:
    fields = maps["typed_fields"].get(object_id, {})
    owner_id = fields.get("Parent", "")
    owner_type = maps["object_types"].get(owner_id, "")
    owner_name = maps["object_names"].get(owner_id, "")
    return {
        "kind": "parameter",
        "file": "Parameter",
        "field": "Value",
        "object_id": object_id,
        "parameter_name": fields.get("Name", ""),
        "parameter_type": fields.get("Type", ""),
        "owner_id": owner_id,
        "owner_type": owner_type,
        "owner_name": owner_name,
        "owner_component": fields.get("OwnerComponent", ""),
    }


def make_mindmap_content_context(
    object_id: str,
    maps: dict[str, Any],
    catalog_by_gid: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    fields = maps["typed_fields"].get(object_id, {})
    node_id = fields.get("Parent", "")
    node_fields = maps["typed_fields"].get(node_id, {})
    mindmap_id = node_fields.get("Parent", "")
    mindmap_fields = maps["typed_fields"].get(mindmap_id, {})
    title_gid = mindmap_fields.get("Title", "")
    title_record = catalog_by_gid.get(title_gid, {})
    return {
        "kind": "mindmap_content",
        "file": "MindMapNodeContent",
        "field": "ContentDescriptionText",
        "object_id": object_id,
        "content_type": fields.get("ContentType", ""),
        "number": fields.get("Number", ""),
        "node_id": node_id,
        "node_name": node_fields.get("Name", ""),
        "mindmap_id": mindmap_id,
        "mindmap_title_gid": title_gid,
        "mindmap_title_en": title_record.get("en") or "",
        "mindmap_title_ru": title_record.get("ru") or "",
    }


def make_mindmap_title_context(
    object_id: str,
    maps: dict[str, Any],
) -> dict[str, Any]:
    fields = maps["typed_fields"].get(object_id, {})
    return {
        "kind": "mindmap_title",
        "file": "MindMap",
        "field": "Title",
        "object_id": object_id,
        "mindmap_name": fields.get("Name", ""),
        "title_gid": fields.get("Title", ""),
    }


def make_reference_context(
    raw_ref: dict[str, str],
    maps: dict[str, Any],
) -> dict[str, Any]:
    object_id = raw_ref["object_id"]
    return {
        "kind": "reference",
        "file": raw_ref["file"],
        "field": raw_ref["field"],
        "object_id": object_id,
        "object_type": maps["object_types"].get(object_id, ""),
        "object_name": maps["object_names"].get(object_id, ""),
    }


def make_unreferenced_context(
    gid: str,
    maps: dict[str, Any],
) -> dict[str, Any]:
    parent_id = maps["game_string_parents"].get(gid, "")
    return {
        "kind": "unreferenced",
        "parent_object_id": parent_id,
        "parent_object_type": maps["object_types"].get(parent_id, ""),
        "parent_object_name": maps["object_names"].get(parent_id, ""),
    }


def context_group_key(context: dict[str, Any]) -> str:
    kind = context["kind"]
    if kind == "speech":
        conversations = context.get("conversations", [])
        if conversations:
            return "conversation:" + conversations[0]["id"]
        return "speech:" + context.get("object_id", "")
    if kind == "reply":
        conversations = context.get("conversations", [])
        if conversations:
            return "conversation:" + conversations[0]["id"]
        return "reply:" + context.get("object_id", "")
    if kind == "parameter":
        owner_type = context.get("owner_type", "")
        owner_id = context.get("owner_id", "")
        if owner_type:
            return "object:" + owner_type + ":" + owner_id
        return "parameter:" + context.get("object_id", "")
    if kind == "mindmap_content":
        return "mindmap:" + context.get("mindmap_id", "")
    if kind == "mindmap_title":
        return "mindmap:" + context.get("object_id", "")
    if kind == "reference":
        return (
            "reference:" + context.get("file", "") + ":"
            + context.get("object_id", "")
        )
    return "unreferenced:" + context.get("parent_object_id", "")


def summarize_context(context: dict[str, Any]) -> str:
    kind = context["kind"]
    if kind == "speech":
        conversations = context.get("conversations", [])
        scenes = " / ".join(
            c["name"] for c in conversations if c.get("name")
        ) or "?"
        return (
            "Speech | speaker=" + context.get("speaker", "")
            + " | scene=" + scenes
            + " | node=" + context.get("object_name", "")
        )
    if kind == "reply":
        conversations = context.get("conversations", [])
        scenes = " / ".join(
            c["name"] for c in conversations if c.get("name")
        ) or "?"
        return (
            "Reply | speaker=" + context.get("speaker", "")
            + " | replying_to=" + context.get("parent_speech_speaker", "")
            + " | scene=" + scenes
            + " | parent_node=" + context.get("parent_speech_name", "")
            + " | order=" + context.get("reply_order", "")
        )
    if kind == "parameter":
        return (
            "Parameter | owner=" + context.get("owner_type", "")
            + ":" + context.get("owner_name", "")
            + " | field=" + context.get("parameter_name", "")
        )
    if kind == "mindmap_content":
        map_name = (
            context.get("mindmap_title_en")
            or context.get("mindmap_title_ru")
            or context.get("mindmap_title_gid")
            or ""
        )
        return (
            "MindMapNodeContent | map=" + map_name
            + " | node=" + context.get("node_name", "")
            + " | type=" + context.get("content_type", "")
            + " | number=" + context.get("number", "")
        )
    if kind == "mindmap_title":
        return (
            "MindMap.Title | map_id=" + context.get("object_id", "")
            + " | name=" + context.get("mindmap_name", "")
        )
    if kind == "reference":
        return (
            "Reference | " + context.get("file", "") + "."
            + context.get("field", "")
            + " on " + context.get("object_type", "")
            + ":" + context.get("object_name", "")
        )
    return (
        "Unreferenced | parent="
        + context.get("parent_object_type", "")
        + ":" + context.get("parent_object_name", "")
    )


def build_context_for_gid(
    gid: str,
    project: str,
    maps: dict[str, Any],
    talking_by_speech: dict[str, list[str]],
    catalog_by_gid: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    contexts: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    for raw_ref in maps["references"].get(gid, []):
        file_type = raw_ref["file"]
        field = raw_ref["field"]
        object_id = raw_ref["object_id"]
        key = (file_type, field, object_id)
        if key in seen:
            continue
        seen.add(key)

        if file_type == "Speech" and field == "Text":
            context = make_speech_context(
                object_id, maps, talking_by_speech
            )
        elif file_type == "Reply" and field == "Text":
            context = make_reply_context(
                object_id, project, maps, talking_by_speech
            )
        elif file_type == "Parameter" and field == "Value":
            context = make_parameter_context(object_id, maps)
        elif (
            file_type == "MindMapNodeContent"
            and field == "ContentDescriptionText"
        ):
            context = make_mindmap_content_context(
                object_id, maps, catalog_by_gid
            )
        elif file_type == "MindMap" and field == "Title":
            context = make_mindmap_title_context(object_id, maps)
        else:
            context = make_reference_context(raw_ref, maps)
        contexts.append(context)

    if not contexts:
        contexts.append(make_unreferenced_context(gid, maps))

    contexts.sort(
        key=lambda c: KIND_PRIORITY.get(c["kind"], -1),
        reverse=True,
    )
    return contexts


def language_status(record: dict[str, Any]) -> str:
    en_class = classify_value(record.get("en"), "vm")
    ru_class = classify_value(record.get("ru"), "vm")
    en_ok = en_class == "usable"
    ru_ok = ru_class == "usable"
    if en_ok and ru_ok:
        return "both"
    if en_ok:
        return "en_only"
    if ru_ok:
        return "ru_only"
    return "unusable"


def build_reports(
    per_project_stats: dict[str, Any],
    samples: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    total = {
        "ids": 0,
        "effective": 0,
        "referenced": 0,
        "effective_referenced": 0,
        "primary_kind": Counter(),
    }
    for stats in per_project_stats.values():
        total["ids"] += stats["ids"]
        total["effective"] += stats["effective"]
        total["referenced"] += stats["referenced"]
        total["effective_referenced"] += stats["effective_referenced"]
        total["primary_kind"].update(stats["primary_kind"])
    total["primary_kind"] = dict(total["primary_kind"])
    return {
        "projects": per_project_stats,
        "totals": total,
        "samples": samples,
    }


def write_markdown_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# VirtualMachine 语境抽取报告")
    lines.append("")
    lines.append(
        "语境来自各 VM 项目的 XML 对象图（Speech、Reply、Parameter、"
        "MindMap、Talking 等）。脚本只读取游戏数据，不会修改游戏文件；"
        "所有输出都写入工作目录。"
    )
    lines.append(
        "Reply 的 `speaker` 是玩家角色，`parent_speech_speaker` 是对话对象；"
        "`Reply` 的 `speaker` 并不表示该台词由 NPC 说出。"
    )
    lines.append("")
    lines.append("## 总览")
    lines.append("")
    lines.append("| 计数 | 值 |")
    lines.append("|---|---:|")
    for key in ("ids", "effective", "referenced", "effective_referenced"):
        lines.append(f"| {key} | {report['totals'].get(key, 0)} |")
    lines.append("")
    lines.append("## 按项目")
    lines.append("")
    for project, stats in report["projects"].items():
        lines.append(f"### {project}")
        lines.append("")
        lines.append("| 计数 | 值 |")
        lines.append("|---|---:|")
        lines.append(f"| 唯一 GameString | {stats['ids']} |")
        lines.append(f"| 可翻译条目 | {stats['effective']} |")
        lines.append(f"| 有直接引用 | {stats['referenced']} |")
        lines.append(
            f"| 有效且有直接引用 | {stats['effective_referenced']} |"
        )
        lines.append(
            f"| 无可解析引用（含旧数据） | {stats['ids'] - stats['referenced']} |"
        )
        lines.append("")
        lines.append("| 语境类型（主语境） | 条目数 | 其中可翻译 |")
        lines.append("|---|---:|---:|")
        for kind, count in stats["primary_kind"].items():
            effective_count = stats["primary_kind_effective"].get(kind, 0)
            lines.append(f"| {kind} | {count} | {effective_count} |")
        lines.append("")
        lines.append("| 引用来源 | 引用次数 |")
        lines.append("|---|---:|")
        for file_name, count in stats["file_reference_counts"].items():
            lines.append(f"| {file_name} | {count} |")
        lines.append("")
        lines.append("### 源语言可用性（按主语境）")
        lines.append("")
        lines.append("| 主语境 | both | en_only | ru_only | unusable |")
        lines.append("|---|---:|---:|---:|---:|")
        for kind, counts in stats["language_status_by_kind"].items():
            lines.append(
                f"| {kind} | {counts.get('both', 0)} | "
                f"{counts.get('en_only', 0)} | {counts.get('ru_only', 0)} | "
                f"{counts.get('unusable', 0)} |"
            )
        lines.append("")
        if stats.get("top_speakers"):
            lines.append("### 高频说话者（Speech / Reply）")
            lines.append("")
            for speaker, count in stats["top_speakers"]:
                lines.append(f"- {speaker}: {count}")
            lines.append("")
        if stats.get("top_conversations"):
            lines.append("### 高频对话场景")
            lines.append("")
            for conversation, count in stats["top_conversations"]:
                lines.append(f"- {conversation}: {count}")
            lines.append("")
    lines.append("## 示例")
    lines.append("")
    for kind, sample in report["samples"].items():
        lines.append(f"### {kind}")
        lines.append("")
        lines.append(
            f"- id: `{sample.get('id', '')}`\n"
            f"- summary: {sample.get('summary', '')}\n"
            f"- en: {sample.get('en', '')}\n"
            f"- ru: {sample.get('ru', '')}"
        )
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    catalog_by_project = load_catalog()
    CONTEXT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    all_context_records: list[dict[str, Any]] = []
    per_project_stats: dict[str, Any] = {}
    samples: dict[str, dict[str, Any]] = {}

    for project in PROJECTS:
        records = catalog_by_project.get(project, [])
        catalog_by_gid = {record["key"]: record for record in records}
        target_ids = set(catalog_by_gid)
        print(f"{project}: {len(records)} GameStrings")

        maps = scan_project(project, target_ids)
        talking_by_speech = build_conversation_index(maps)
        print(
            f"  objects: {sum(maps['object_counts'].values())}; "
            f"references: {sum(maps['file_reference_counts'].values())}"
        )

        project_records: list[dict[str, Any]] = []
        primary_kind = Counter()
        primary_kind_effective = Counter()
        language_status_by_kind: dict[str, Counter[str]] = defaultdict(Counter)
        top_speakers: Counter[str] = Counter()
        top_conversations: Counter[str] = Counter()
        referenced_gids = set(maps["references"])
        effective_referenced = 0

        for record in records:
            gid = record["key"]
            contexts = build_context_for_gid(
                gid,
                project,
                maps,
                talking_by_speech,
                catalog_by_gid,
            )
            primary = contexts[0]
            kind = primary["kind"]
            primary_kind[kind] += 1
            if record["effective"]:
                primary_kind_effective[kind] += 1
                language_status_by_kind[kind][language_status(record)] += 1
                if gid in referenced_gids:
                    effective_referenced += 1

            if kind in ("speech", "reply") and primary.get("speaker"):
                top_speakers[primary["speaker"]] += 1
                for conversation in primary.get("conversations", []):
                    if conversation.get("name"):
                        top_conversations[conversation["name"]] += 1

            summary = summarize_context(primary)
            context_record = {
                "id": record["id"],
                "project": project,
                "key": gid,
                "effective": record["effective"],
                "source_lang": record.get("source_lang"),
                "contexts": contexts,
                "primary": primary,
                "reference_count": len(
                    maps["references"].get(gid, [])
                ),
                "group_key": context_group_key(primary),
                "summary": summary,
            }
            project_records.append(context_record)
            all_context_records.append(context_record)

            if kind not in samples:
                samples[kind] = {
                    "id": record["id"],
                    "summary": summary,
                    "en": record.get("en") or "",
                    "ru": record.get("ru") or "",
                }

        per_project_stats[project] = {
            "ids": len(records),
            "effective": sum(1 for r in records if r["effective"]),
            "referenced": len(referenced_gids),
            "effective_referenced": effective_referenced,
            "primary_kind": dict(primary_kind),
            "primary_kind_effective": dict(primary_kind_effective),
            "file_reference_counts": dict(maps["file_reference_counts"]),
            "object_counts": dict(maps["object_counts"]),
            "duplicate_object_ids": maps["duplicate_object_ids"],
            "language_status_by_kind": {
                kind: dict(counts)
                for kind, counts in language_status_by_kind.items()
            },
            "top_speakers": top_speakers.most_common(15),
            "top_conversations": top_conversations.most_common(15),
        }
        (CONTEXT_DIR / f"vm_{project}.jsonl").write_text(
            "".join(
                json.dumps(r, ensure_ascii=False, separators=(",", ":"))
                + "\n"
                for r in project_records
            ),
            encoding="utf-8",
            newline="\n",
        )

    combined_path = CONTEXT_DIR / "vm_context.jsonl"
    combined_path.write_text(
        "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":"))
            + "\n"
            for r in all_context_records
        ),
        encoding="utf-8",
        newline="\n",
    )
    report = build_reports(per_project_stats, samples)
    (REPORT_DIR / "vm_context_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (REPORT_DIR / "vm_context_report.md").write_text(
        write_markdown_report(report),
        encoding="utf-8",
        newline="\n",
    )

    print(f"Wrote {combined_path}")
    for project, stats in per_project_stats.items():
        print(
            f"  {project}: ids={stats['ids']} "
            f"effective={stats['effective']} "
            f"referenced={stats['referenced']} "
            f"effective_referenced={stats['effective_referenced']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
