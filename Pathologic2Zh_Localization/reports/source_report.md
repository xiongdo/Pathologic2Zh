# Pathologic 2 中文汉化：源文本抽取报告

- 生成时间：2026-12-20T02:35:40
- 工作区：`E:\SteamLibrary\steamapps\common\Pathologic`
- 目标：读取现有本地化文本，生成统一 key 目录与译文工作底稿；不修改游戏文件。

## 源语言策略

- UI：英文优先，俄文补齐。俄文 UI 中有重复 key 和开发残留注释，因此不把俄文作为界面主源。
- 四个 VirtualMachine 项目：俄文优先，英文回退。
- 字幕：俄文优先，英文回退；`<empty>` 作为空字幕标记处理。

## 总览

| 类别 | 唯一 key 数 | 可翻译/有效条目 |
|---|---:|---:|
| UI | 697 | 694 |
| VirtualMachine | 26310 | 21940 |
| Subtitles | 3411 | 2480 |
| **合计** | **30418** | **25114** |

## 分组统计

| 分组 | 唯一 key | 有效 | 主源=EN | 主源=RU | 仅占位/空/不可用 |
|---|---:|---:|---:|---:|---:|
| ui | 697 | 694 | 690 | 4 | 3 |
| vm:PathologicSandbox | 21017 | 18964 | 231 | 18733 | 2053 |
| vm:MarbleNest | 4217 | 2445 | 0 | 2445 | 1772 |
| vm:PathologicHaruspexIntro | 535 | 280 | 0 | 280 | 255 |
| vm:PathologicPlagueIntro | 541 | 251 | 0 | 251 | 290 |
| subtitles | 3411 | 2480 | 7 | 2473 | 931 |

## 源文件异常

- 重复 key 记录：5 条（俄文 UI 的重复 key 会保留到 reports/duplicates.json）
- 无法解析的行：0 条
- 被跳过的注释行：8 条

## 需要人工确认的占位/异常

占位符完整列表见 reports/placeholder_entries.json；英文源文本中仍含西里尔字母的条目见 reports/cyrillic_in_english.json。

