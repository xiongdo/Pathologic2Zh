# Pathologic 2 简体中文本地化安装包

本目录是自包含的简体中文本地化安装包，不依赖 BepInEx，也不依赖任何第三方运行时。它只修改本地化文本、语言列表、字体 AssetBundle，以及自写的 `winhttp.dll` 启动加载器与配套插件；不修改分辨率、画面设置或 `PlayerSettings.xml` 中的用户语言设置。

## 内容

- `payload/`：安装文件本体
  - UI：`Pathologic_Data/StreamingAssets/Localizations/ChineseSimplified.txt`
  - 字幕：`Pathologic_Data/StreamingAssets/Localizations/Subtitles_ChineseSimplified.txt`
  - 四个 VirtualMachine 项目的 `Localizations/ChineseSimplified.txt`
  - 最终 TMP 字体：`Pathologic_Data/Pathologic2Zh/zh_font.bundle`
  - 自写加载器：根目录 `winhttp.dll`、`Pathologic_Data/Managed/Pathologic2Zh.Plugin.dll`
- `apply.ps1`：安装或游戏更新后重新应用
- `restore.ps1`：回退到最近一次安装前状态
- `install.cmd`：双击即可安装（自动定位 Steam 游戏目录；找不到时会提示输入）
- `restore.cmd`：双击即可回退最后一次安装
- `game_root.ps1`：供安装/回退脚本共用的游戏目录定位逻辑
- `backup/`：每次应用前自动生成的备份与清单
- `last_apply_report.json`：最近一次应用的文件校验报告

`winhttp_alt.dll` 是自写 `winhttp.dll` 的转发目标。安装脚本会在游戏根目录缺少该文件时，从系统 `System32` 目录复制 WinHTTP；不会替换系统目录中的文件。

## 安装

1. 先正常退出 Pathologic 2。
2. 把 zip 解压到游戏根目录（与 `Pathologic.exe` 同级），打开
   `Pathologic2Zh_Install` 文件夹，双击 **`install.cmd`**。
3. 如果本目录不在游戏根目录旁边，`install.cmd` 会尝试通过 Steam 注册表和
   `libraryfolders.vdf` 自动查找；仍找不到时会提示输入游戏根目录，可直接把
   游戏文件夹拖进窗口后回车。
4. 安装完成后按提示启动游戏，在语言设置中将 **Text** 与 **Subtitles**
   选择为 **简体中文**。本安装包不会主动启动 Steam 或游戏。

也可以在命令行中使用 PowerShell 方式（适合排查问题）：

```powershell
powershell -ExecutionPolicy Bypass -File .\apply.ps1
```

如果本目录不在游戏根目录内，可显式指定：

```powershell
powershell -ExecutionPolicy Bypass -File .\apply.ps1 -GameRoot "E:\SteamLibrary\steamapps\common\Pathologic"
```

脚本会拒绝在游戏运行时覆盖文件。安装过程不会修改 `PlayerSettings.xml`，也不会改动用户的分辨率、音量或存档设置。

`install.cmd` 和 `restore.cmd` 只是双击入口，内部调用 Windows 自带的
PowerShell；用户不需要手动打开 PowerShell，也不需要自己修改执行策略。

## 游戏更新后重新应用

Steam 更新可能覆盖本地化文本、语言列表、加载器或字体。出现以下情况时，重新运行 `install.cmd` 或 `apply.ps1` 即可：

- 游戏更新后中文消失或语言列表中没有“简体中文”；
- 验证游戏文件完整性后；
- 重新安装游戏后。

`apply.ps1` 每次都会先备份当前文件，再合并语言列表（`Languages.txt`、`Subtitles.txt`、`All.txt`）和界面语言标签。它不会把中文加入 `Replicas.txt`，因此不会把没有中文配音的“语音”语言错误地列为可用。

## 回退

双击 `restore.cmd` 即可恢复最近一次备份。也可以在命令行运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\restore.ps1
```

默认恢复最近一次备份。若要恢复指定备份：

```powershell
powershell -ExecutionPolicy Bypass -File .\restore.ps1 -BackupName 20261220-120000
```

注意：如果游戏此后又发生了更新，回退到旧备份可能带回旧游戏文件。此时应优先重新运行 `apply.ps1`。

## 校验

`apply.ps1` 复制后会核对每个 payload 文件的 SHA-256，并把结果写入 `last_apply_report.json`。文本文件在打包前已通过：

- UI：694/694 条有效文本校验通过；
- VirtualMachine：21,940/21,940 条有效文本、26,310 行键结构校验通过；
- 字幕：2,480/2,480 条有效文本、3,411 行键结构校验通过；
- 最终用字：3,107 个字符进入最终字体，5 张 2048×2048 SDF 图集，无缺失字符。

字体使用 Noto Sans SC（SIL Open Font License 1.1），版权与完整许可证见
`THIRD_PARTY_NOTICES.txt`。本包不再包含测试字体或测试用语言文件。
