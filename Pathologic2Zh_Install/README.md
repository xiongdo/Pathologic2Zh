# Pathologic 2 简体中文本地化安装包

本目录是自包含的简体中文本地化安装包，不依赖 BepInEx，也不依赖任何第三方运行时。安装与还原入口全部是纯 Windows cmd 脚本，不调用 PowerShell。它只修改本地化文本、语言列表、字体 AssetBundle、自写的 `winhttp.dll` 启动加载器及配套插件；不修改分辨率、画面设置或 `PlayerSettings.xml` 中的用户语言设置。

## 内容

- `install.cmd`：完整安装/游戏更新后重新应用
- `restore.cmd`：回退到最近一次安装前状态，或恢复指定备份
- `game_root.cmd`：供 `install.cmd` / `restore.cmd` 共用的游戏目录定位逻辑
- `labels/`：用于追加到旧版 UI 语言标签文件的中文标签片段
- `payload/`：安装文件本体
  - UI：`Pathologic_Data/StreamingAssets/Localizations/ChineseSimplified.txt`
  - 字幕：`Pathologic_Data/StreamingAssets/Localizations/Subtitles_ChineseSimplified.txt`
  - 四个 VirtualMachine 项目的 `Localizations/ChineseSimplified.txt`
  - 最终字体：`Pathologic_Data/Pathologic2Zh/zh_font.bundle`
  - 自写加载器：根目录 `winhttp.dll`、`Pathologic_Data/Managed/Pathologic2Zh.Plugin.dll`
- `backup/`：每次应用前自动生成的备份；带 `.complete` 标记的备份才会被自动选作最新备份
- `THIRD_PARTY_NOTICES.txt`：Noto Sans SC 字体许可

`winhttp_alt.dll` 是自写 `winhttp.dll` 的转发目标。安装脚本会在游戏根目录缺少该文件时，从系统 `System32` 目录复制 WinHTTP；不会替换系统目录中的文件。

## 安装

1. 先正常退出 Pathologic 2。
2. 把 zip 解压到游戏根目录（与 `Pathologic.exe` 同级），打开
   `Pathologic2Zh_Install` 文件夹，双击 **`install.cmd`**。
3. 如果本目录不在游戏根目录旁边，脚本会通过 Steam 注册表和
   `libraryfolders.vdf` 自动查找游戏目录；仍找不到时会提示输入游戏根目录，
   可直接把游戏文件夹拖进窗口后回车。
4. 安装完成后，在游戏语言设置中将 **Text** 与 **Subtitles** 选择为
   **简体中文**。本安装包不会主动启动 Steam 或游戏。

也可以在命令行中指定游戏目录（适合排查问题）：

```cmd
install.cmd "E:\SteamLibrary\steamapps\common\Pathologic"
```

也可以先设置环境变量 `PATHOLOGIC2ZH_GAME_ROOT`，再运行 `install.cmd` 或 `restore.cmd`。

脚本会拒绝在游戏运行时覆盖文件。安装过程不会修改 `PlayerSettings.xml`，也不会改动你的分辨率、音量或存档设置。不需要管理员权限，也不需要修改 PowerShell 执行策略（本包不使用 PowerShell）。

## 游戏更新后重新应用

Steam 更新可能覆盖本地化文本、语言列表、加载器或字体。出现以下情况时，重新双击 `install.cmd` 即可：

- 游戏更新后中文消失或语言列表中没有“简体中文”；
- 验证游戏文件完整性后；
- 重新安装游戏后。

`install.cmd` 每次都会先备份当前文件，再合并语言列表（`Languages.txt`、`Subtitles.txt`、`All.txt`）并补充界面语言标签。它不会把中文加入 `Replicas.txt`，因此不会把没有中文配音的“语音”语言错误地列为可用。

## 回退

双击 `restore.cmd` 即可恢复最近一次安装前的文件。若要恢复指定的历史备份，可在命令行传入 `backup` 下的备份文件夹名：

```cmd
restore.cmd 20261220-120000
```

备份文件夹名可以在 `backup` 目录中查看。`restore.cmd` 会优先选择带 `.complete` 标记的完整备份；旧版安装脚本生成的备份也可以继续使用。

注意：如果游戏此后又发生了更新，回退到旧备份可能带回旧游戏文件。此时应优先重新运行 `install.cmd`。

## 校验

`install.cmd` 复制每个 payload 文件后会逐字节核对，并在备份、写入或校验失败时停止并报错。文本文件在打包前已通过：

- UI：694/694 条有效文本校验通过；
- VirtualMachine：21,940/21,940 条有效文本、26,310 行键结构校验通过；
- 字幕：2,480/2,480 条有效文本、3,411 行键结构校验通过；
- 最终用字：3,107 个字符进入最终字体，5 张 2048×2048 SDF 图集，无缺失字符。

字体使用 Noto Sans SC（SIL Open Font License 1.1），版权与完整许可证见
`THIRD_PARTY_NOTICES.txt`。本包不再包含测试字体或测试用语言文件。
