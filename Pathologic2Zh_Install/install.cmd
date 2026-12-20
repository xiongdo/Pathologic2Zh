@echo off
setlocal
title Pathologic 2 Simplified Chinese Installer
chcp 65001 >nul

set "PKG=%~dp0"

where powershell.exe >nul 2>nul
if errorlevel 1 (
    echo Windows PowerShell was not found.
    echo This installer requires Windows PowerShell, which is included with Windows 10 and Windows 11.
    if not defined PATHOLOGIC2ZH_NO_PAUSE pause
    exit /b 1
)

echo.
echo Pathologic 2 Simplified Chinese Localization Installer
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PKG%apply.ps1" %*
set "RC=%ERRORLEVEL%"

echo.
if not "%RC%"=="0" (
    echo Installation failed. Please read the messages above.
) else (
    echo Installation completed.
)
echo.
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
endlocal & exit /b %RC%
