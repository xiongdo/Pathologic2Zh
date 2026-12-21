@echo off
setlocal EnableExtensions
title Pathologic 2 Simplified Chinese Installer
chcp 65001 >nul 2>nul

set "PKG=%~dp0"
set "PAYLOAD=%PKG%payload"
set "LABELS=%PKG%labels"
if not exist "%PAYLOAD%\winhttp.dll" goto :bad_payload
if not exist "%LABELS%\zh_ui_utf8.txt" goto :bad_payload

call "%~dp0game_root.cmd" "%~1"
if errorlevel 1 goto :fail

tasklist /FI "IMAGENAME eq Pathologic.exe" /NH 2>nul | findstr /i /c:"Pathologic.exe" >nul
if not errorlevel 1 goto :game_running

echo.
echo Checking installer payload...
set "PAYLOAD_OK=1"
for %%R in ("winhttp.dll" "Pathologic_Data\Managed\Pathologic2Zh.Plugin.dll" "Pathologic_Data\Pathologic2Zh\zh_font.bundle" "Pathologic_Data\StreamingAssets\Localizations\ChineseSimplified.txt" "Pathologic_Data\StreamingAssets\Localizations\Subtitles_ChineseSimplified.txt" "Data\VirtualMachine\PathologicSandbox\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\MarbleNest\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicHaruspexIntro\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicPlagueIntro\Localizations\ChineseSimplified.txt") do if not exist "%PAYLOAD%\%%~R" call :bad_payload_file "%%~R"
if not "%PAYLOAD_OK%"=="1" goto :bad_payload

rem Pick a new backup folder name. wmic is optional; the random fallback works on all supported Windows versions.
set "STAMP="
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do if not defined STAMP set "STAMP=%%I"
if defined STAMP set "STAMP=%STAMP:~0,8%-%STAMP:~8,6%"
if not defined STAMP set "STAMP=backup-%RANDOM%-%RANDOM%"
set "BAKROOT=%PKG%backup"
if not exist "%BAKROOT%" md "%BAKROOT%" >nul 2>nul
if not exist "%BAKROOT%" goto :fail_no_backup_room
set "BAKNAME=%STAMP%"
if exist "%BAKROOT%\%BAKNAME%" set "BAKNAME=%STAMP%-%RANDOM%"
set "BAK=%BAKROOT%\%BAKNAME%"
md "%BAK%" >nul 2>nul
if not exist "%BAK%" goto :fail_no_backup_room

echo Backing up current files...
for %%R in ("winhttp.dll" "winhttp_alt.dll" "Pathologic_Data\Managed\Pathologic2Zh.Plugin.dll" "Pathologic_Data\Pathologic2Zh\zh_font.bundle" "Pathologic_Data\StreamingAssets\Localizations\ChineseSimplified.txt" "Pathologic_Data\StreamingAssets\Localizations\Subtitles_ChineseSimplified.txt" "Pathologic_Data\StreamingAssets\Localizations\Data\Languages.txt" "Pathologic_Data\StreamingAssets\Localizations\Data\Subtitles.txt" "Pathologic_Data\StreamingAssets\Localizations\Data\All.txt" "Pathologic_Data\StreamingAssets\Localizations\English.txt" "Pathologic_Data\StreamingAssets\Localizations\Russian.txt" "Pathologic_Data\StreamingAssets\Localizations\Portuguese.txt" "Data\VirtualMachine\PathologicSandbox\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\MarbleNest\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicHaruspexIntro\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicPlagueIntro\Localizations\ChineseSimplified.txt") do (
    call :backup_file "%%~R"
    if errorlevel 1 goto :fail
)
> "%BAK%\.complete" echo complete

echo Installing Chinese text, font and WinHTTP loader...
for %%R in ("winhttp.dll" "Pathologic_Data\Managed\Pathologic2Zh.Plugin.dll" "Pathologic_Data\Pathologic2Zh\zh_font.bundle" "Pathologic_Data\StreamingAssets\Localizations\ChineseSimplified.txt" "Pathologic_Data\StreamingAssets\Localizations\Subtitles_ChineseSimplified.txt" "Data\VirtualMachine\PathologicSandbox\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\MarbleNest\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicHaruspexIntro\Localizations\ChineseSimplified.txt" "Data\VirtualMachine\PathologicPlagueIntro\Localizations\ChineseSimplified.txt") do (
    call :install_file "%%~R"
    if errorlevel 1 goto :fail
)

set "ALT=%GAME%\winhttp_alt.dll"
if not exist "%ALT%" goto :copy_alt
for %%F in ("%ALT%") do if %%~zF==0 goto :copy_alt
goto :alt_ready
:copy_alt
if not exist "%SystemRoot%\System32\winhttp.dll" goto :fail_no_system_winhttp
copy /y "%SystemRoot%\System32\winhttp.dll" "%ALT%" >nul
if errorlevel 1 goto :fail
echo Copied winhttp_alt.dll from the system WinHTTP library.
:alt_ready

set "LOCALIZATION=%GAME%\Pathologic_Data\StreamingAssets\Localizations"
echo Updating language lists and labels...
call :ensure_list_entry "%LOCALIZATION%\Data\Languages.txt" "ChineseSimplified"
if errorlevel 1 goto :fail
call :ensure_list_entry "%LOCALIZATION%\Data\Subtitles.txt" "ChineseSimplified"
if errorlevel 1 goto :fail
call :ensure_list_entry "%LOCALIZATION%\Data\All.txt" "ChineseSimplified"
if errorlevel 1 goto :fail
call :ensure_utf8_label "%LOCALIZATION%\English.txt"
if errorlevel 1 goto :fail
call :ensure_utf8_label "%LOCALIZATION%\Portuguese.txt"
if errorlevel 1 goto :fail
call :ensure_utf16le_label "%LOCALIZATION%\Russian.txt"
if errorlevel 1 goto :fail

echo.
echo Installation completed.
echo Game folder: %GAME%
echo Backup folder: %BAK%
echo.
echo In the game language settings, set Text and Subtitles to Simplified Chinese.
echo Your saves, resolution and other user settings were not changed.
goto :success

:backup_file
set "REL=%~1"
if not exist "%GAME%\%REL%" exit /b 0
call :ensure_parent "%BAK%\%REL%"
copy /y "%GAME%\%REL%" "%BAK%\%REL%" >nul
if errorlevel 1 goto :backup_failed
exit /b 0
:backup_failed
echo Failed to back up: %REL%
exit /b 1

:install_file
set "REL=%~1"
call :ensure_parent "%GAME%\%REL%"
copy /y "%PAYLOAD%\%REL%" "%GAME%\%REL%" >nul
if errorlevel 1 goto :install_failed
fc /b "%PAYLOAD%\%REL%" "%GAME%\%REL%" >nul
if errorlevel 1 goto :install_failed
exit /b 0
:install_failed
echo Failed to install or verify: %REL%
exit /b 1

:ensure_parent
for %%I in ("%~1") do set "PARENT=%%~dpI"
if not exist "%PARENT%" md "%PARENT%" >nul 2>nul
exit /b 0

:ensure_list_entry
set "LISTFILE=%~1"
set "ENTRY=%~2"
if not exist "%LISTFILE%" echo Missing localization list: %LISTFILE%
if not exist "%LISTFILE%" exit /b 1
set "LISTPROBE=%TEMP%\Pathologic2Zh_list_%RANDOM%_%RANDOM%.tmp"
copy /y "%LISTFILE%" "%LISTPROBE%" >nul
>>"%LISTPROBE%" echo.
findstr /i /x /c:"%ENTRY%" "%LISTPROBE%" >nul
if not errorlevel 1 goto :list_already_present
del /q "%LISTPROBE%" >nul 2>nul
call :has_trailing_eol "%LISTFILE%"
if "%HAS_EOL%"=="0" echo.>>"%LISTFILE%"
>>"%LISTFILE%" echo %ENTRY%
if errorlevel 1 goto :list_write_failed
echo   %~nx1: added %ENTRY%
exit /b 0
:list_already_present
del /q "%LISTPROBE%" >nul 2>nul
exit /b 0
:list_write_failed
echo Failed to update: %LISTFILE%
exit /b 1

:ensure_utf8_label
set "LABELFILE=%~1"
if not exist "%LABELFILE%" exit /b 1
findstr /i /c:"{UI.Menu.Main.Settings.Language.ChineseSimplified}" "%LABELFILE%" >nul
if not errorlevel 1 exit /b 0
call :has_trailing_eol "%LABELFILE%"
set "SNIPPET=%LABELS%\zh_ui_utf8.txt"
if "%HAS_EOL%"=="0" set "SNIPPET=%LABELS%\zh_ui_utf8_crlf.txt"
set "LABELTMP=%TEMP%\Pathologic2Zh_lbl_%RANDOM%_%RANDOM%.tmp"
copy /b "%LABELFILE%" + "%SNIPPET%" "%LABELTMP%" >nul
if errorlevel 1 goto :label_write_failed
move /y "%LABELTMP%" "%LABELFILE%" >nul
if errorlevel 1 goto :label_write_failed
echo   %~nx1: added Simplified Chinese language label
exit /b 0

:ensure_utf16le_label
set "LABELFILE=%~1"
if not exist "%LABELFILE%" exit /b 1
set "PROBE=%TEMP%\Pathologic2Zh_probe_%RANDOM%_%RANDOM%.tmp"
type "%LABELFILE%" > "%PROBE%"
findstr /i /c:"{UI.Menu.Main.Settings.Language.ChineseSimplified}" "%PROBE%" >nul
if not errorlevel 1 goto :utf16_label_present
call :has_trailing_eol "%PROBE%"
set "SNIPPET=%LABELS%\zh_ui_utf16le.txt"
if "%HAS_EOL%"=="0" set "SNIPPET=%LABELS%\zh_ui_utf16le_lf.txt"
del /q "%PROBE%" >nul 2>nul
set "LABELTMP=%TEMP%\Pathologic2Zh_lbl_%RANDOM%_%RANDOM%.tmp"
copy /b "%LABELFILE%" + "%SNIPPET%" "%LABELTMP%" >nul
if errorlevel 1 goto :label_write_failed
move /y "%LABELTMP%" "%LABELFILE%" >nul
if errorlevel 1 goto :label_write_failed
echo   %~nx1: added Simplified Chinese language label
exit /b 0
:utf16_label_present
del /q "%PROBE%" >nul 2>nul
exit /b 0

:label_write_failed
if defined PROBE del /q "%PROBE%" >nul 2>nul
if defined LABELTMP del /q "%LABELTMP%" >nul 2>nul
echo Failed to update the language label: %LABELFILE%
exit /b 1

:has_trailing_eol
set "EOFTMP=%TEMP%\Pathologic2Zh_eol_%RANDOM%_%RANDOM%.tmp"
set "HAS_EOL=0"
copy /y "%~1" "%EOFTMP%" >nul 2>nul
>>"%EOFTMP%" echo __P2Z_EOF__
findstr /x /c:"__P2Z_EOF__" "%EOFTMP%" >nul
if not errorlevel 1 set "HAS_EOL=1"
del /q "%EOFTMP%" >nul 2>nul
exit /b 0

:bad_payload
echo The installer payload is missing or incomplete.
echo Extract the whole installer folder from the zip before running install.cmd.
goto :fail

:bad_payload_file
echo Missing payload file: %~1
set "PAYLOAD_OK=0"
exit /b 0

:game_running
echo Pathologic 2 is running. Please exit the game, then run install.cmd again.
goto :fail

:fail_no_backup_room
echo Could not create the backup folder: %BAKROOT%
goto :fail

:fail_no_system_winhttp
echo Could not find %SystemRoot%\System32\winhttp.dll for the loader fallback.
goto :fail

:fail
echo.
echo Installation failed. Please read the messages above.
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
exit /b 1

:success
if not defined PATHOLOGIC2ZH_NO_PAUSE pause
exit /b 0
