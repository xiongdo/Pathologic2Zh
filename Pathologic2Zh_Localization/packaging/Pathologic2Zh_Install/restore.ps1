[CmdletBinding()]
param(
    [string]$GameRoot = "",
    [string]$BackupName = ""
)

$ErrorActionPreference = "Stop"
$PackageRoot = $PSScriptRoot
$backupRoot = Join-Path $PackageRoot "backup"

function Fail([string]$Message) {
    throw $Message
}

. (Join-Path $PackageRoot "game_root.ps1")

$GameRoot = Resolve-PathologicGameRoot -Requested $GameRoot -PackageRoot $PackageRoot
if ([string]::IsNullOrWhiteSpace($GameRoot)) {
    Fail "未能找到 Pathologic 2 游戏目录。请将 Pathologic2Zh_Install 放到游戏根目录，或使用 -GameRoot 指定。"
}
$GameRoot = [System.IO.Path]::GetFullPath($GameRoot)

if (-not (Test-Path -LiteralPath $backupRoot -PathType Container)) {
    Fail ("未找到安装备份目录：" + $backupRoot)
}

if ([string]::IsNullOrWhiteSpace($BackupName)) {
    $latest = Get-ChildItem -LiteralPath $backupRoot -Directory |
        Sort-Object -Property Name -Descending |
        Select-Object -First 1
    if ($null -eq $latest) {
        Fail ("备份目录为空：" + $backupRoot)
    }
    $backupDir = $latest.FullName
}
else {
    $backupDir = Join-Path $backupRoot $BackupName
}

if (-not (Test-Path -LiteralPath $backupDir -PathType Container)) {
    Fail ("备份不存在：" + $backupDir)
}

$manifestPath = Join-Path $backupDir "backup_manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    Fail ("备份清单不存在：" + $manifestPath)
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$existing = @($manifest.existing)
$created = @($manifest.created)

Write-Host ("正在恢复备份：" + $backupDir)

foreach ($relative in $existing) {
    $backupPath = Join-Path $backupDir ($relative -replace "/", "\")
    $destination = Join-Path $GameRoot ($relative -replace "/", "\")
    if (-not (Test-Path -LiteralPath $backupPath -PathType Leaf)) {
        Fail ("备份文件缺失：" + $relative)
    }
    $parent = Split-Path -Parent $destination
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
    Copy-Item -LiteralPath $backupPath -Destination $destination -Force
}

foreach ($relative in $created) {
    $destination = Join-Path $GameRoot ($relative -replace "/", "\")
    if (Test-Path -LiteralPath $destination -PathType Leaf) {
        Remove-Item -LiteralPath $destination -Force
    }
}

Write-Host ("已恢复 " + $existing.Count + " 个原有文件，移除 " + $created.Count + " 个新增文件。")
Write-Host "注意：若游戏在这之后发生更新，请重新运行 install.cmd（或 apply.ps1），而不是使用本脚本回退到旧版本文件。"
