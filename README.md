# Pathologic 2 简体中文完整汉化

> **翻译说明：本汉化文本由 `deepseek-v4.1-flash-1214` 模型翻译。**  
> 译文可能存在误译或表达不完美之处，欢迎通过 Issue 反馈。

Pathologic 2 的非官方简体中文本地化项目，覆盖 **UI、对话与事件文本（VM）、字幕和配套中文字体**。无需 BepInEx，支持双击安装、自动备份和一键回退。

> 本项目不包含游戏本体或原始游戏素材。请先拥有 Steam 正版 Pathologic 2。  
> 如果 Steam 更新后中文消失、语言列表被重置，重新运行安装器即可。

## 下载

- **推荐：** [GitHub Releases](https://github.com/xiongdo/Pathologic2Zh/releases/latest) → 下载 `Pathologic2Zh_Install.zip`
- 仓库内备份：`Pathologic2Zh_Localization/dist/Pathologic2Zh_Install.zip`
- 校验值见 [`SHA256SUMS.txt`](SHA256SUMS.txt)

## 安装（玩家）

1. 退出 Pathologic 2。在 Steam 库中右键游戏 → **管理 → 浏览本地文件**，打开游戏根目录。
2. 把 `Pathologic2Zh_Install.zip` 解压到游戏根目录。解压后应得到与 `Pathologic.exe` 同级的 `Pathologic2Zh_Install` 文件夹。
3. 打开该文件夹，双击 **`install.cmd`**。安装器会尝试自动定位 Steam 游戏目录；找不到时会提示输入路径。
4. 启动游戏，进入语言设置，将 **Text（文本）** 和 **Subtitles（字幕）** 选为 **简体中文**；**Voice（语音）** 保持 English 或 Russian。
5. 安装或验证过游戏文件后，重新双击 `install.cmd` 即可重新应用。

不需要安装 BepInEx。安装器不会修改存档、分辨率、按键或 `PlayerSettings.xml` 中的语言设置。更完整的安装、回退与 FAQ 见 [`Pathologic2Zh_Install/README.md`](Pathologic2Zh_Install/README.md)。

> 注意：本包包含自写的 `winhttp.dll` 启动加载器，部分杀毒软件/SmartScreen 可能误报。请核对下载来源与 SHA-256。它不能与使用 `winhttp.dll` 代理的 BepInEx / UnityDoorstop 加载器可靠共存；如之前装过其他汉化或 Mod，请先备份并通过 Steam 验证游戏文件完整性。

## 覆盖内容

| 内容 | 数量 |
|---|---:|
| UI | 694 条有效文本 |
| 对话 / 事件文本（VM） | 21,940 条有效文本 |
| 字幕 | 2,480 条有效字幕 |
| 中文字体 | 3,107 个字符（含 2,952 个汉字），5 张 2048×2048 SDF 图集 |

- 对话/VM 与字幕以**俄文原文**为主要翻译依据；UI 以英文为主、参考俄文。
- 统一术语表与文风规范，保留原作晦涩、仪式化的语气。
- 字幕含 `<empty>` 空字幕结构；VM 中的空值和 `???` 等占位按源文件保留。
- 没有中文语音；字幕与文本中文化，语音保持原版。

## 兼容性

- 开发与验收环境：Steam Windows 64 位版、Unity 2022.3。
- 仅针对 Steam 正版 Windows 版本制作；其他平台、商店版本或未来游戏更新未经验证。
- 如果游戏更新后加载器/语言文件被覆盖，重新运行 `install.cmd`；若仍然失效，请带截图与游戏版本反馈。
- 对话窗口正文使用的是旧版 UnityEngine.UI.Text；其字体来源与 TMP 字体包是两套系统。当前显示效果以实际游戏版本为准。

## 仓库结构

```text
Pathologic2Zh/
├─ Pathologic2Zh_Localization/   # 译文、术语表、提取/校验/打包工具与 QA 报告
│  ├─ translations/              # UI / VM / 字幕的译文工作文件
│  ├─ tools/                     # Python 提取、校验、生成和打包脚本
│  ├─ build/                     # 生成的简体中文文本
│  ├─ reports/                   # 构建、校验记录与历史日志
│  └─ dist/                      # 可安装 zip
├─ Pathologic2Zh_Loader/         # 自写 winhttp 代理加载器与 TMP fallback 插件源码
├─ Pathologic2Zh_Install/        # 安装器脚本、payload 与使用说明
├─ THIRD_PARTY_NOTICES.md        # Noto Sans SC / SIL OFL 1.1 许可信息
├─ SHA256SUMS.txt
└─ README.md
```

`Pathologic_Data/`、`Data/`、`TMPFont/` 是开发者本机为重建流程创建的游戏目录联接与 Unity 工程入口，**不在版本库中**。从游戏提取的原始中英文/俄文目录（`data/catalog_*.jsonl`、`context/`、`work/`）和安装备份同样不入库。

## 从源码重建（维护者）

仓库应放在游戏根目录下（例如 `<steam>/steamapps/common/Pathologic/Pathologic2Zh/`）。在仓库根目录创建本地目录联接，然后运行工具：

```powershell
New-Item -ItemType Junction -Path .\Pathologic_Data -Target ..\Pathologic_Data
New-Item -ItemType Junction -Path .\Data -Target ..\Data
New-Item -ItemType Junction -Path .\TMPFont -Target ..\TMPFont

python Pathologic2Zh_Localization\tools\extract_sources.py
python Pathologic2Zh_Localization\tools\validate_ui.py
python Pathologic2Zh_Localization\tools\validate_translation_set.py vm --missing 1
python Pathologic2Zh_Localization\tools\validate_translation_set.py subtitles --missing 1
python Pathologic2Zh_Localization\tools\build_final_texts.py
python Pathologic2Zh_Localization\tools\verify_final_texts.py
python Pathologic2Zh_Localization\tools\build_final_charset.py
```

字体重建：在本地 Unity 工程（`TMPFont`）中运行 `PathologicFontBuilder.BuildFinalFont`，字符集为 `Pathologic2Zh_Localization/data/characters/all_chars.txt`，输出为 `TMPFont/AssetBundles/pathologic2_zh_font`。该 Unity 工程及其库缓存较大，未纳入 Git；发布包中已包含构建完成的字体。

最后组装安装包（同时写入 `Pathologic2Zh_Install/` 和 `Pathologic2Zh_Localization/dist/`）：

```powershell
python Pathologic2Zh_Localization\tools\build_install_package.py --refresh
```

更详细的工具说明见 [`Pathologic2Zh_Localization/README.md`](Pathologic2Zh_Localization/README.md) 与 [`Pathologic2Zh_Install/README.md`](Pathologic2Zh_Install/README.md)。

## 许可与第三方

- 本项目为非官方玩家项目，与 Ice-Pick Lodge、Valve 及其他权利方无关；Pathologic 2 的名称、游戏内容与相关商标归其权利人所有。
- 本项目自写的加载器、工具脚本和译文由各自作者创作；除非另有说明，作者保留原创内容的权利。欢迎通过 Issue 反馈问题或建议。
- 字体资产由 **Noto Sans SC** 的 SDF 派生，依 **SIL Open Font License 1.1** 分发。完整版权与许可证文本见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

## English summary

Translation note: the localized text was translated by the **deepseek-v4.1-flash-1214** model.

An unofficial, community-made Simplified Chinese localization for Pathologic 2. It covers the UI, dialogue/VM text, subtitles, and a bundled Noto Sans SC SDF font. Download `Pathologic2Zh_Install.zip` from the Releases page, extract it into the game root, run `Pathologic2Zh_Install\install.cmd`, and set Text and Subtitles to Simplified Chinese in-game. No BepInEx is required; `restore.cmd` rolls back the latest installation. See the Chinese sections above for full details.
