[CmdletBinding()]
param(
    [string]$GameRoot = "",
    [switch]$Force,
    [switch]$NoBackup
)

$ErrorActionPreference = "Stop"
$PackageRoot = $PSScriptRoot
$PayloadRoot = Join-Path $PackageRoot "payload"

function Fail([string]$Message) {
    throw $Message
}

function To-GamePath([string]$RelativePath) {
    return Join-Path $GameRoot ($RelativePath -replace "/", "\")
}

. (Join-Path $PackageRoot "game_root.ps1")

$GameRoot = Resolve-PathologicGameRoot -Requested $GameRoot -PackageRoot $PackageRoot
if ([string]::IsNullOrWhiteSpace($GameRoot)) {
    Fail "未能找到 Pathologic 2 游戏目录。请将 Pathologic2Zh_Install 放到游戏根目录，或使用 -GameRoot 指定。"
}
$GameRoot = [System.IO.Path]::GetFullPath($GameRoot)

if (-not (Test-Path -LiteralPath (Join-Path $GameRoot "Pathologic.exe") -PathType Leaf)) {
    Fail ("GameRoot 不是有效的 Pathologic 2 目录（缺少 Pathologic.exe）：" + $GameRoot)
}
if (-not (Test-Path -LiteralPath (Join-Path $GameRoot "Pathologic_Data") -PathType Container)) {
    Fail ("GameRoot 缺少 Pathologic_Data 目录：" + $GameRoot)
}
if (-not (Test-Path -LiteralPath $PayloadRoot -PathType Container)) {
    Fail ("安装包缺少 payload 目录：" + $PayloadRoot)
}

if (-not $Force) {
    $running = Get-Process -Name "Pathologic" -ErrorAction SilentlyContinue
    if ($running) {
        Fail "检测到 Pathologic 正在运行。请先退出游戏，再重新运行 install.cmd（或 apply.ps1）。"
    }
}

$payloadFiles = @(
    "winhttp.dll",
    "Pathologic_Data/Managed/Pathologic2Zh.Plugin.dll",
    "Pathologic_Data/Pathologic2Zh/zh_font.bundle",
    "Pathologic_Data/StreamingAssets/Localizations/ChineseSimplified.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Subtitles_ChineseSimplified.txt",
    "Data/VirtualMachine/PathologicSandbox/Localizations/ChineseSimplified.txt",
    "Data/VirtualMachine/MarbleNest/Localizations/ChineseSimplified.txt",
    "Data/VirtualMachine/PathologicHaruspexIntro/Localizations/ChineseSimplified.txt",
    "Data/VirtualMachine/PathologicPlagueIntro/Localizations/ChineseSimplified.txt"
)

foreach ($relative in $payloadFiles) {
    $source = Join-Path $PayloadRoot ($relative -replace "/", "\")
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        Fail ("安装包 payload 文件缺失：" + $relative)
    }
}

$managedFiles = @(
    "winhttp.dll",
    "winhttp_alt.dll",
    "Pathologic_Data/Managed/Pathologic2Zh.Plugin.dll",
    "Pathologic_Data/Pathologic2Zh/zh_font.bundle",
    "Pathologic_Data/StreamingAssets/Localizations/ChineseSimplified.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Subtitles_ChineseSimplified.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Data/Languages.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Data/Subtitles.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Data/All.txt",
    "Pathologic_Data/StreamingAssets/Localizations/English.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Russian.txt",
    "Pathologic_Data/StreamingAssets/Localizations/Portuguese.txt",
    "Data/VirtualMachine/PathologicSandbox/Localizations/ChineseSimplified.txt",
    "Data/VirtualMachine/MarbleNest/Localizations/ChineseSimplified.txt",
    "Data/VirtualMachine/PathologicHaruspexIntro/Localizations/ChineseSimplified.txt",
    "Data/VirtualMachine/PathologicPlagueIntro/Localizations/ChineseSimplified.txt"
)

$backupRoot = Join-Path $PackageRoot "backup"
$backupDir = $null
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

if (-not $NoBackup) {
    $backupDir = Join-Path $backupRoot $timestamp
    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
    $existing = New-Object System.Collections.Generic.List[string]
    $created = New-Object System.Collections.Generic.List[string]

    foreach ($relative in $managedFiles) {
        $gamePath = To-GamePath $relative
        if (Test-Path -LiteralPath $gamePath -PathType Leaf) {
            $backupPath = Join-Path $backupDir ($relative -replace "/", "\")
            $parent = Split-Path -Parent $backupPath
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
            Copy-Item -LiteralPath $gamePath -Destination $backupPath -Force
            $existing.Add($relative)
        }
        else {
            $created.Add($relative)
        }
    }

    $manifest = [ordered]@{
        timestamp = (Get-Date).ToString("o")
        package = "Pathologic2Zh"
        gameRoot = $GameRoot
        existing = $existing.ToArray()
        created = $created.ToArray()
    }
    $manifestPath = Join-Path $backupDir "backup_manifest.json"
    $manifestJson = $manifest | ConvertTo-Json -Depth 5
    [System.IO.File]::WriteAllText(
        $manifestPath,
        $manifestJson + [Environment]::NewLine,
        (New-Object System.Text.UTF8Encoding($false))
    )
    Write-Host ("已备份现有文件：" + $backupDir)
}

function Read-LocalizationText([string]$Path) {
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        $encoding = New-Object System.Text.UTF8Encoding($true)
        $text = $encoding.GetString($bytes, 3, $bytes.Length - 3)
    }
    elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) {
        $encoding = New-Object System.Text.UnicodeEncoding($false, $true)
        $text = [System.Text.Encoding]::Unicode.GetString($bytes, 2, $bytes.Length - 2)
    }
    elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) {
        $encoding = New-Object System.Text.UnicodeEncoding($true, $true)
        $text = [System.Text.Encoding]::BigEndianUnicode.GetString($bytes, 2, $bytes.Length - 2)
    }
    else {
        $encoding = New-Object System.Text.UTF8Encoding($false)
        $text = [System.Text.Encoding]::UTF8.GetString($bytes)
    }

    return [pscustomobject]@{
        Text = $text
        Encoding = $encoding
    }
}

function Split-LocalizationLines([string]$Text) {
    $newline = "`n"
    if ($Text.Contains("`r`n")) {
        $newline = "`r`n"
    }
    elseif ($Text.Contains("`r")) {
        $newline = "`r"
    }

    $normalized = $Text -replace "`r`n", "`n"
    $normalized = $normalized -replace "`r", "`n"
    $hadTrailing = $normalized.EndsWith("`n")
    if ($hadTrailing) {
        $normalized = $normalized.Substring(0, $normalized.Length - 1)
    }

    $lines = New-Object System.Collections.Generic.List[string]
    if ($normalized.Length -gt 0) {
        foreach ($line in $normalized.Split("`n")) {
            $lines.Add($line)
        }
    }
    return [pscustomobject]@{
        Lines = $lines
        Newline = $newline
        HadTrailing = $hadTrailing
    }
}

function Write-LocalizationText([string]$Path, [string]$Text, [System.Text.Encoding]$Encoding) {
    [System.IO.File]::WriteAllText($Path, $Text, $Encoding)
}

function Ensure-ChineseLabel([string]$Path) {
    $data = Read-LocalizationText $Path
    $split = Split-LocalizationLines $data.Text
    $lines = $split.Lines
    $prefix = "{UI.Menu.Main.Settings.Language.ChineseSimplified}"

    foreach ($line in $lines) {
        if ($line.StartsWith($prefix)) {
            return $false
        }
    }

    $label = "{UI.Menu.Main.Settings.Language.ChineseSimplified} 简体中文"
    $insertAt = -1
    $portuguesePrefix = "{UI.Menu.Main.Settings.Language.Portuguese}"
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i].StartsWith($portuguesePrefix)) {
            $insertAt = $i
            break
        }
    }

    if ($insertAt -ge 0) {
        $lines.Insert($insertAt + 1, $label)
    }
    else {
        $lines.Add($label)
    }

    $text = ($lines.ToArray() -join $split.Newline)
    if ($split.HadTrailing) {
        $text += $split.Newline
    }
    Write-LocalizationText $Path $text $data.Encoding
    return $true
}

function Ensure-LanguageListEntry([string]$Path, [string]$Entry) {
    $data = Read-LocalizationText $Path
    $split = Split-LocalizationLines $data.Text
    $lines = $split.Lines
    foreach ($line in $lines) {
        if ($line.Trim() -eq $Entry) {
            return $false
        }
    }

    $lines.Add($Entry)
    $text = ($lines.ToArray() -join $split.Newline)
    if ($split.HadTrailing) {
        $text += $split.Newline
    }
    Write-LocalizationText $Path $text $data.Encoding
    return $true
}

Write-Host "复制中文文本、字体与自写加载器..."
foreach ($relative in $payloadFiles) {
    $source = Join-Path $PayloadRoot ($relative -replace "/", "\")
    $destination = To-GamePath $relative
    $parent = Split-Path -Parent $destination
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $destination -Force
}

$winhttpAlt = To-GamePath "winhttp_alt.dll"
if (-not (Test-Path -LiteralPath $winhttpAlt -PathType Leaf) -or (Get-Item -LiteralPath $winhttpAlt).Length -eq 0) {
    $systemWinhttp = Join-Path $env:WINDIR "System32\winhttp.dll"
    if (-not (Test-Path -LiteralPath $systemWinhttp -PathType Leaf)) {
        Fail ("缺少 winhttp_alt.dll，且无法从系统目录取得 WinHTTP：" + $systemWinhttp)
    }
    Copy-Item -LiteralPath $systemWinhttp -Destination $winhttpAlt -Force
    Write-Host "已从系统目录补齐 winhttp_alt.dll（WinHTTP 转发目标）。"
}

$uiDirectory = To-GamePath "Pathologic_Data/StreamingAssets/Localizations"
Write-Host "合并中文语言选项..."
if (Ensure-LanguageListEntry (Join-Path $uiDirectory "Data\Languages.txt") "ChineseSimplified") {
    Write-Host "  Data\Languages.txt：已加入 ChineseSimplified"
}
if (Ensure-LanguageListEntry (Join-Path $uiDirectory "Data\Subtitles.txt") "ChineseSimplified") {
    Write-Host "  Data\Subtitles.txt：已加入 ChineseSimplified"
}
if (Ensure-LanguageListEntry (Join-Path $uiDirectory "Data\All.txt") "ChineseSimplified") {
    Write-Host "  Data\All.txt：已加入 ChineseSimplified"
}
foreach ($name in @("English.txt", "Russian.txt", "Portuguese.txt")) {
    $path = Join-Path $uiDirectory $name
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        if (Ensure-ChineseLabel $path) {
            Write-Host ("  " + $name + "：已加入简体中文语言标签")
        }
    }
}

Write-Host "校验已安装文件..."
$installedReport = @()
foreach ($relative in $payloadFiles) {
    $destination = To-GamePath $relative
    $source = Join-Path $PayloadRoot ($relative -replace "/", "\")
    $sourceHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    $destinationHash = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    if ($sourceHash -ne $destinationHash) {
        Fail ("文件校验失败：" + $relative)
    }
    $installedReport += [pscustomobject]@{
        path = $relative
        sha256 = $destinationHash
        bytes = (Get-Item -LiteralPath $destination).Length
    }
}

$report = [ordered]@{
    timestamp = (Get-Date).ToString("o")
    gameRoot = $GameRoot
    backup = $backupDir
    files = $installedReport
}
$reportPath = Join-Path $PackageRoot ("last_apply_report.json")
[System.IO.File]::WriteAllText(
    $reportPath,
    ($report | ConvertTo-Json -Depth 6) + [Environment]::NewLine,
    (New-Object System.Text.UTF8Encoding($false))
)

Write-Host "安装完成。"
Write-Host ("游戏根目录：" + $GameRoot)
Write-Host "未修改分辨率、画面或其他用户设置；未修改 PlayerSettings.xml。"
Write-Host "请在游戏语言设置中将 Text 与 Subtitles 选择为 简体中文。"
Write-Host ("安装报告：" + $reportPath)
