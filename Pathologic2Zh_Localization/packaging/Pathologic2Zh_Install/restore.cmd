@echo off
setlocal
title Pathologic 2 Chinese Localization Restore
chcp 65001 >nul

set "PKG=%~dp0"

where powershell.exe >nul 2>nul
if errorlevel 1 (
    echo Windows PowerShell was not found.
    echo This restore tool requires Windows PowerShell, which is included with Windows 10 and Windows 11.
    if not defined PATHOLOGIC2ZH_NO_PAUSE pause
    exit /b 1
)

echo.
echo Pathologic 2 Chinese Localization - Restore Last Backup
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PKG%restore.ps1" %*
set "RC=%ERRORLEVEL%"

echo.
if not "%RC%"=="0" (
    echo Restore failed. Please read the messages above.
) else (
    echo Restore completed.
)
echo.
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
endlocal & exit /b %RC%
