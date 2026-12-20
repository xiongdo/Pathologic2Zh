#!/usr/bin/env python3
"""Derive speaker/voice/line context from subtitle localization keys.

Subtitle keys encode a voice language, a character/group and a line id, e.g.:
  Subtitles.English.Characters_Aglaya_All.Eng_Aglaya_01

This script parses those keys for all subtitle entries and writes context
records under Pathologic2Zh_Localization/context/.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = ROOT / "Pathologic2Zh_Localization"
CATALOG_PATH = PROJECT_DIR / "data" / "catalog_all.jsonl"
CONTEXT_DIR = PROJECT_DIR / "context"
REPORT_DIR = PROJECT_DIR / "reports"


def parse_key(key: str) -> dict[str, str]:
    parts = key.split(".")
    voice = parts[1] if len(parts) > 1 else ""
    group = parts[2] if len(parts) > 2 else ""
    line_id = ".".join(parts[3:]) if len(parts) > 3 else ""

    speaker = group
    if group.startswith("Characters_"):
        speaker = group[len("Characters_"):]
        for suffix in ("_All", "_MarbleNest"):
            if speaker.endswith(suffix):
                speaker = speaker[:-len(suffix)]
                break
    speaker = speaker.replace("_", " ").strip()

    return {
        "voice_language": voice,
        "group": group,
        "speaker": speaker,
        "line_id": line_id,
    }


def main() -> int:
    records = [
        json.loads(line)
        for line in CATALOG_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    subtitles = [r for r in records if r["set"] == "subtitles"]
    CONTEXT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    context_records: list[dict] = []
    voice_counts = Counter()
    group_counts = Counter()
    speaker_counts = Counter()
    effective_counts = Counter()

    for record in subtitles:
        parsed = parse_key(record["key"])
        summary = (
            "Subtitle | speaker=" + parsed["speaker"]
            + " | voice=" + parsed["voice_language"]
            + " | group=" + parsed["group"]
            + " | line=" + parsed["line_id"]
        )
        context_records.append(
            {
                "id": record["id"],
                "key": record["key"],
                "effective": record["effective"],
                "source_lang": record.get("source_lang"),
                **parsed,
                "summary": summary,
            }
        )
        voice_counts[parsed["voice_language"]] += 1
        group_counts[parsed["group"]] += 1
        speaker_counts[parsed["speaker"]] += 1
        if record["effective"]:
            effective_counts["effective"] += 1

    out_path = CONTEXT_DIR / "subtitle_context.jsonl"
    out_path.write_text(
        "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in context_records
        ),
        encoding="utf-8",
        newline="\n",
    )

    report = {
        "total": len(subtitles),
        "effective": effective_counts["effective"],
        "voices": dict(voice_counts),
        "group_count": len(group_counts),
        "speaker_count": len(speaker_counts),
        "top_speakers": speaker_counts.most_common(30),
        "groups": [
            {"group": group, "entries": count}
            for group, count in group_counts.most_common()
        ],
    }
    (REPORT_DIR / "subtitle_context_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    lines = [
        "# 字幕语境抽取报告",
        "",
        f"- 字幕条目：{report['total']}",
        f"- 可翻译条目：{report['effective']}",
        f"- 声音语言：{report['voices']}",
        f"- 场景/角色组数量：{report['group_count']}",
        f"- 说话者数量：{report['speaker_count']}",
        "",
        "## 条目最多的组",
        "",
        "| 组 | 条目数 |",
        "|---|---:|",
    ]
    for group, count in group_counts.most_common(40):
        lines.append(f"| {group} | {count} |")
    lines.append("")
    (REPORT_DIR / "subtitle_context_report.md").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(f"Wrote {out_path}")
    print(
        f"subtitles={len(subtitles)} effective={report['effective']} "
        f"voices={report['voices']} groups={len(group_counts)} "
        f"speakers={len(speaker_counts)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
