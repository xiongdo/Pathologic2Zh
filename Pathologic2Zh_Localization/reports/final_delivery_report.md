# Pathologic 2 简体中文本地化：最终交付报告

生成时间：2026-12-20（Asia/Shanghai）

## 1. 文本完成情况

| 类别 | 有效条目/批 | 结构行数 | 校验结果 |
|---|---:|---:|---|
| UI | 694 / 694 | 694 | 0 missing，0 errors，5 条“与源文相同”的预期警告 |
| VirtualMachine | 21,940 / 21,940 | 26,310 | 0 missing，0 errors，28 warnings |
| 字幕 | 2,480 / 2,480 | 3,411 | 0 missing，0 errors，0 warnings |
| 合计 | 25,114 条有效文本 | 30,415 行（含空占位与结构键） | — |

说明：

- VM 的 28 条警告中，27 条来自刻意保留的 `???` 占位，1 条为保留的拉丁语格言。
- VM 的 4,370 条非有效条目为游戏原有的空值/占位符，未臆造内容，按源文件结构保留；字幕的 931 条 `<empty>` 空字幕键同样保留。
- UI 的 5 条警告为原本就与英文相同的短词或通用缩写（SSAO、SSR、XboxLive、格式占位和“简体中文”语言名本身）。

## 2. 最终写回文件

- UI：`Pathologic_Data/StreamingAssets/Localizations/ChineseSimplified.txt`
- 字幕：`Pathologic_Data/StreamingAssets/Localizations/Subtitles_ChineseSimplified.txt`
- VM：
  - `Data/VirtualMachine/PathologicSandbox/Localizations/ChineseSimplified.txt`
  - `Data/VirtualMachine/MarbleNest/Localizations/ChineseSimplified.txt`
  - `Data/VirtualMachine/PathologicHaruspexIntro/Localizations/ChineseSimplified.txt`
  - `Data/VirtualMachine/PathologicPlagueIntro/Localizations/ChineseSimplified.txt`

这些文件均由 `tools/build_final_texts.py` 从校验后的译文生成，并通过
`tools/verify_final_texts.py` 对 26,310 个 VM 键和 3,411 个字幕键逐行核对：

- 键顺序与英文源文件一致；
- 所有有效译文均已写入；
- 源文的头尾空白按主源恢复；
- 文件为 UTF-8 BOM + CRLF（与游戏源文件一致）；
- 校验报告：`build/Final/verify_report.json`。

## 3. 语言选项

已安装并确认：

- `Data/Languages.txt` 含 `ChineseSimplified`（文本语言列表）。
- `Data/Subtitles.txt` 含 `ChineseSimplified`（字幕语言列表）。
- `Data/All.txt` 含 `ChineseSimplified`。
- `English.txt`、`Russian.txt`、`Portuguese.txt` 的 UI 语言标签中均有
  `{UI.Menu.Main.Settings.Language.ChineseSimplified} 简体中文`。
- `Data/Replicas.txt` 未加入中文：没有中文语音包，不将中文错误列为可用语音。
- 交付时用户设置 `PlayerSettings.xml` 与原始备份逐字节一致，未修改语言、分辨率或其他设置。此后用户已在游戏内将 Text 与 Subtitles 设置为 `ChineseSimplified`（语音保持 English），这属于用户主动选择，不是安装脚本写入。

## 4. 字体

- 字符集：`data/characters/all_chars.txt`，共 3,107 个字符（含空格）。
- 构建方式：`PathologicFontBuilder.BuildFinalFont`（Unity 2022.3.40f1）。
- 输出：`Pathologic_Data/Pathologic2Zh/zh_font.bundle`
- 大小：6,697,754 字节。
- SHA-256：`ca69b2e8725b6d3012dbd64dfca36bb5b7e16d87bd6a065098eb1bec10c7ba4c`
- 资产内容：3,107 个字符、3,107 个字形、5 张 2048×2048 Alpha8 SDF 图集，静态模式，无缺失字符。
- 已在 Unity 中重新加载最终 bundle 并遍历字符集验证：`missingCount=0`、`hasSpace=True`、5 张图集纹理均非空。
- 构建报告：`TMPFont/Logs/final_font_build_report.txt`

## 5. 自写启动加载器

- 根目录 `winhttp.dll`（自写代理，162,816 字节，SHA-256 `ddde7443770c4f0488dafd4f2405b8e6cca02b6989783e426c561da74bc95610`）。
- 根目录 `winhttp_alt.dll`（系统 WinHTTP 转发目标，1,224,624 字节）。
- `Pathologic_Data/Managed/Pathologic2Zh.Plugin.dll`（9,728 字节，SHA-256 `3f42fdbc7a5543a615fa0260ed6ab6f4642dd0c3b4d92ea26c1f59d6389b7aa5`）。
- 插件项目只引用 UnityEngine、Unity.TextMeshPro，不引用 BepInEx 或第三方运行时。
- 运行时日志：已归档到 `Pathologic2Zh_Localization/reports/runtime_logs/`（`pathologic2zh_loader.log`、`pathologic2zh_loader_native.log`）；此前正常运行记录显示代理挂钩成功、托管入口完成、字体作为 fallback 接入。游戏下一次运行时会在根目录重新生成新的日志。

## 6. 安装包与可恢复安装

- 解包目录：`Pathologic2Zh_Install/`
- 压缩包：`Pathologic2Zh_Localization/dist/Pathologic2Zh_Install.zip`
  - 大小：6,847,136 字节
  - SHA-256：`55f1ad63c5c60892f33ab46035667bab789088ca10cc1bd10eaf2fee067775b3`
- 面向普通用户的双击入口：`Pathologic2Zh_Install\install.cmd`（安装/更新后重装）与 `Pathologic2Zh_Install\restore.cmd`（回退）
- 脚本实现：纯 Windows cmd（`install.cmd`、`restore.cmd`、`game_root.cmd`），不调用
  PowerShell；中文 UI 标签通过 `labels/` 中的 UTF-8 / UTF-16LE 文本片段写入原文件，
  保持原编码与换行类型。
- 每次应用前自动备份到 `Pathologic2Zh_Install/backup/<备份文件夹名>/`，完整备份带
  `.complete` 标记；`restore.cmd` 只自动选择完整备份。

2026-12-21 的纯 cmd 版本在隔离目录中完成以下测试：

1. 全新安装：复制 9 个 payload 文件并逐字节校验，补齐 `winhttp_alt.dll`，
   合并 `Languages.txt` / `Subtitles.txt`，为英语、葡萄牙语（UTF-8）和俄语
   （UTF-16LE）UI 文件追加“简体中文”标签。
2. 重复安装：不会重复添加语言列表条目或 UI 标签，文件大小保持不变。
3. 回退：最新完整备份可恢复本地化状态；指定首次安装前的备份可还原 6 个原始
   文件并移除 10 个新增文件，文件与基线逐字节一致。
4. 游戏路径包含空格与括号时安装通过。
5. 游戏目录自动定位通过 Steam 注册表 / `libraryfolders.vdf` 验证。

## 7. 最终状态与验收

- Steam 未由本次流程启动；游戏未由自动化流程启动。
- 分辨率、用户语言、`PlayerSettings.xml` 等用户设置未修改。
- 中文实机验收由用户在正常 Steam 环境中启动游戏完成：请在语言设置中将
  **Text** 与 **Subtitles** 选为 **简体中文**，语音保持原有可用语言。

本地化文本、字体、加载器、回写和可重装安装包均已交付；实机显示效果与本地化质量由用户最终确认。

## 8. 仓库迁移与第三方许可

- 汉化工作区、加载器源码与安装器已整理到游戏根目录下的 Git 仓库
  `Pathologic2Zh/`，并发布到 GitHub：<https://github.com/xiongdo/Pathologic2Zh>。
- `TMPFont/` Unity 工程留在游戏根目录（仓库通过本地目录联接访问），
  `PathologicFontBuilder.cs` 中的字符集路径已同步更新为
  `<gameRoot>/Pathologic2Zh/Pathologic2Zh_Localization/data/characters`。
  Unity 工程、从游戏提取的原始文本与工作批次、安装备份、早期调研源码未纳入仓库。
- 历史运行日志与 UI 测试截图位于
  `Pathologic2Zh_Localization/reports/runtime_logs/` 与
  `Pathologic2Zh_Localization/reports/screenshots/`。
- 2026-12-20：安装包新增 `THIRD_PARTY_NOTICES.txt`（Noto Sans SC，SIL OFL 1.1）。
  payload 的 9 个文件未变；重新生成的压缩包与 `final_acceptance_check.py` 的结果已通过。
- 2026-12-21：安装/回退入口改为纯 cmd（移除 PowerShell 脚本），并更新压缩包与校验值。
