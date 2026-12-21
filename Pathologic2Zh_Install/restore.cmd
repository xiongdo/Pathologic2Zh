@echo off
setlocal EnableExtensions
title Pathologic 2 Simplified Chinese Restore
chcp 65001 >nul 2>nul

set "PKG=%~dp0"
set "BAKROOT=%PKG%backup"
if not exist "%BAKROOT%" goto :no_backup

call "%~dp0game_root.cmd"
if errorlevel 1 goto :fail

tasklist /FI "IMAGENAME eq Pathologic.exe" /NH 2>nul | findstr /i /c:"Pathologic.exe" >nul
if not errorlevel 1 goto :game_running

set "BAK="
set "BAKNAME=%~1"
if not defined BAKNAME goto :find_latest
set "BAK=%BAKROOT%\%BAKNAME%"
if not exist "%BAK%\" goto :no_backup
goto :restore_start

:find_latest
for /f "delims=" %%D in ('dir /b /ad /o-d "%BAKROOT%" 2^>nul') do if not defined BAK call :consider_backup "%%D"
if defined BAK goto :restore_start
goto :no_backup

:restore_start
if not exist "%BAK%\" goto :no_backup
echo Restoring backup: %BAK%
set /a RESTORED=0
set /a REMOVED=0
for %%R in ("winhttp.dll" "winhttp_alt.dll" "Pathologic_Data\Managed\Pathologic2Zh.Plugin.dll" "Pathologic_Data\Pathologic2Zh\zh_font.bundle" "Pathologic_Data\StreamingAssets\Localizations\ChineseSimplified.txt" "Pathologic_Data\StreamingAssets\Localizations\Subtitles_ChineseSimplified.txt" "Pathologic_Data\StreamingAssets\Localizations\Data\Languages.txt" "Pathologic_Data\StreamingAssets\Localizations\Data\Subtitles.txt" "Pathologic_Data\StreamingAssets\Localizations\Data\All.txt" "Pathologic_Data\StreamingAssets\Localizations\English.txt" "Pathologic_Data\StreamingAssets\Localizations\Russian.txt" "Pathologic_Data\StreamingAssets\Localizations\Portuguese.txt" "Data\VirtualMachine\PathologicSandbox\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\MarbleNest\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicHaruspexIntro\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicPlagueIntro\Localizations\ChineseSimplified.txt") do (
    call :restore_file "%%~R"
    if errorlevel 1 goto :fail
)

echo.
echo Restore completed.
echo Restored existing files: %RESTORED%
echo Removed added files: %REMOVED%
echo.
echo If the game has been updated since this backup was made, run install.cmd again instead.
goto :success

:consider_backup
if not defined BAK if exist "%BAKROOT%\%~1\.complete" set "BAK=%BAKROOT%\%~1"
if not defined BAK if exist "%BAKROOT%\%~1\backup_manifest.json" set "BAK=%BAKROOT%\%~1"
exit /b 0

:restore_file
set "REL=%~1"
if exist "%BAK%\%REL%" goto :restore_copy_file
if not exist "%GAME%\%REL%" exit /b 0
del /f /q "%GAME%\%REL%" >nul
if errorlevel 1 goto :restore_delete_failed
set /a REMOVED+=1
exit /b 0
:restore_copy_file
call :ensure_parent "%GAME%\%REL%"
copy /y "%BAK%\%REL%" "%GAME%\%REL%" >nul
if errorlevel 1 goto :restore_copy_failed
fc /b "%BAK%\%REL%" "%GAME%\%REL%" >nul
if errorlevel 1 goto :restore_copy_failed
set /a RESTORED+=1
exit /b 0
:restore_copy_failed
echo Failed to restore: %REL%
exit /b 1
:restore_delete_failed
echo Failed to remove added file: %REL%
exit /b 1

:ensure_parent
for %%I in ("%~1") do set "PARENT=%%~dpI"
if not exist "%PARENT%" md "%PARENT%" >nul 2>nul
exit /b 0

:game_running
echo Pathologic 2 is running. Please exit the game, then run restore.cmd again.
goto :fail

:no_backup
echo No usable backup was found in: %BAKROOT%
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
exit /b 1

:fail
echo.
echo Restore failed. Please read the messages above.
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
exit /b 1

:success
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
exit /b 0
