# Pathologic 2 Simplified Chinese localization workspace

> Translation note: the localized text in this repository was produced by the
> `deepseek-v4.1-flash-1214` model.

This directory holds the text catalog, translation batches, terminology, and
validation/rebuild tools for the Chinese localization. It does not contain game
files and does not modify them in place.

This workspace is part of the `Pathologic2Zh` Git repository. The tools use the
repository root as `ROOT`. For a local rebuild, the game's `Pathologic_Data` and
`Data` folders and the Unity font project must be available as directory
junctions at the repository root:

```powershell
New-Item -ItemType Junction -Path .\Pathologic_Data -Target ..\Pathologic_Data
New-Item -ItemType Junction -Path .\Data -Target ..\Data
New-Item -ItemType Junction -Path .\TMPFont -Target ..\TMPFont
```

Those junctions, the extracted source catalogs, `context/`, `work/`, installer
backups and Unity caches are intentionally not committed to Git.

## Layout

- `tools/extract_sources.py` — reads the game's UI, VirtualMachine, and subtitle
  localization files and writes normalized JSONL catalogs.
- `data/catalog_all.jsonl` — every unique key, including empty rows and
  placeholders, with both English and Russian source text.
- `data/catalog_effective.jsonl` — only entries with usable source text.
- `reports/source_report.md` / `.json` — counts, source-language policy, and
  parsing details.
- `reports/duplicates.json` — duplicate keys found in the source files.
- `reports/placeholder_entries.json` — entries with placeholders or developer
  notes that need a decision.
- `reports/cyrillic_in_english.json` — English entries still containing Cyrillic.
- `data/catalog_all.jsonl`, `data/catalog_effective.jsonl`, `context/` and
  `work/` — local-only intermediate/raw source data; recreate them from the
  installed game with the extraction and batch-preparation scripts.

## Catalog field reference

| Field | Meaning |
|---|---|
| `id` | Stable identifier (`ui:<key>`, `vm:<project>:<id>`, `subtitles:<key>`) |
| `set` | `ui`, `vm`, or `subtitles` |
| `project` | VirtualMachine project name, or `null` |
| `key` | Original UI/subtitle key or VM numeric ID |
| `en` / `ru` | Raw source values as found in the files |
| `en_line` / `ru_line` | 1-based source line numbers |
| `source_lang`, `source` | Selected primary source text |
| `effective` | Whether the entry has usable source text to translate |
| `flags` | Parsing, fallback, placeholder, tag, and anomaly flags |

## Source policy

- UI: English primary; Russian fallback. The Russian UI file contains stale
  duplicate keys and developer notes.
- VirtualMachine: Russian primary; English fallback.
- Subtitles: Russian primary; English fallback. `<empty>` is treated as an
  empty subtitle marker, not as text to translate.

Both language values are retained for every key so the policy can be changed
without re-extracting.

## Regenerate

Run from the repository root after creating the local junctions:

```powershell
python Pathologic2Zh_Localization\tools\extract_sources.py
```

The script is read-only with respect to the game's files.

## Final build and install

The translation targets live in `translations/ui`, `translations/vm`, and
`translations/subtitles`. Final validation:

```powershell
python Pathologic2Zh_Localization\tools\validate_ui.py
python Pathologic2Zh_Localization\tools\validate_translation_set.py vm --missing 1
python Pathologic2Zh_Localization\tools\validate_translation_set.py subtitles --missing 1
```

Build the staged Chinese text files and the final character set:

```powershell
python Pathologic2Zh_Localization\tools\build_final_texts.py
python Pathologic2Zh_Localization\tools\verify_final_texts.py
python Pathologic2Zh_Localization\tools\build_final_charset.py
```

The final font bundle is built from
`data/characters/all_chars.txt` with `PathologicFontBuilder.BuildFinalFont` in
the local Unity project available through the `TMPFont` junction, and is staged at
`TMPFont/AssetBundles/pathologic2_zh_font`.

Assemble and zip the self-contained installer:

```powershell
python Pathologic2Zh_Localization\tools\build_install_package.py --refresh
```

This updates the package at repository-root `Pathologic2Zh_Install` and writes
`dist/Pathologic2Zh_Install.zip`. End users can double-click
`Pathologic2Zh_Install\install.cmd` to install or re-apply after a game update,
and `Pathologic2Zh_Install\restore.cmd` to restore the latest backup. The
PowerShell scripts `apply.ps1` and `restore.ps1` remain available for advanced
use. See the installer's own `README.md` for details.

Current delivery counts: UI 694/694, VirtualMachine 21,940/21,940, subtitles
2,480/2,480. Final font: 3,107 characters, 5 atlases, no missing glyphs.
