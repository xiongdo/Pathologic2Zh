function Test-PathologicGameRoot([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) {
        return $false
    }
    return Test-Path -LiteralPath (Join-Path $Path "Pathologic.exe") -PathType Leaf
}

function Find-PathologicGameRoot {
    $candidates = New-Object System.Collections.Generic.List[string]
    $steamPath = $null

    foreach ($registryPath in @(
        "HKCU:\Software\Valve\Steam",
        "HKLM:\SOFTWARE\WOW6432Node\Valve\Steam",
        "HKLM:\SOFTWARE\Valve\Steam"
    )) {
        try {
            $property = Get-ItemProperty -Path $registryPath -ErrorAction Stop
            if ($property.SteamPath) {
                $steamPath = [string]$property.SteamPath
                break
            }
        }
        catch {
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($steamPath)) {
        $candidates.Add((Join-Path $steamPath "steamapps\common\Pathologic"))
        $libraryFile = Join-Path $steamPath "steamapps\libraryfolders.vdf"
        if (Test-Path -LiteralPath $libraryFile -PathType Leaf) {
            $content = Get-Content -LiteralPath $libraryFile -Raw -ErrorAction SilentlyContinue
            if ($content) {
                $foundPathEntry = $false
                foreach ($match in [regex]::Matches($content, '"path"\s+"([^"]+)"')) {
                    $foundPathEntry = $true
                    $library = $match.Groups[1].Value -replace '\\\\', '\'
                    $candidates.Add((Join-Path $library "steamapps\common\Pathologic"))
                }
                if (-not $foundPathEntry) {
                    foreach ($match in [regex]::Matches($content, '"\d+"\s+"([A-Za-z]:[^"]+)"')) {
                        $library = $match.Groups[1].Value -replace '\\\\', '\'
                        $candidates.Add((Join-Path $library "steamapps\common\Pathologic"))
                    }
                }
            }
        }
    }

    $candidates.Add("C:\Program Files (x86)\Steam\steamapps\common\Pathologic")
    $candidates.Add("C:\Program Files\Steam\steamapps\common\Pathologic")

    foreach ($candidate in $candidates) {
        try {
            $full = [System.IO.Path]::GetFullPath($candidate)
        }
        catch {
            continue
        }
        if (Test-PathologicGameRoot $full) {
            return $full
        }
    }

    return $null
}

function Resolve-PathologicGameRoot([string]$Requested, [string]$PackageRoot) {
    if (-not [string]::IsNullOrWhiteSpace($Requested)) {
        return [System.IO.Path]::GetFullPath($Requested)
    }

    $parent = Split-Path -Parent $PackageRoot
    if (Test-PathologicGameRoot $parent) {
        return [System.IO.Path]::GetFullPath($parent)
    }

    $detected = Find-PathologicGameRoot
    if ($detected) {
        Write-Host ("已自动检测到游戏根目录：" + $detected)
        return $detected
    }

    Write-Host "未能自动定位 Pathologic 2 游戏目录。"
    $entered = Read-Host "请输入游戏根目录（包含 Pathologic.exe）："
    if (-not [string]::IsNullOrWhiteSpace($entered)) {
        $entered = $entered.Trim().Trim('"')
        if (Test-Path -LiteralPath $entered -PathType Container) {
            return [System.IO.Path]::GetFullPath($entered)
        }
    }

    return $null
}
