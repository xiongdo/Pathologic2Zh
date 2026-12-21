@echo off
rem Resolve the Pathologic 2 game folder and store its full path in GAME.
rem Called by install.cmd and restore.cmd.
rem Usage: call game_root.cmd [optional game folder]
rem The PATHOLOGIC2ZH_GAME_ROOT environment variable is also accepted.
set "GAME="
if not "%~1"=="" set "GAME=%~1"
if not defined GAME if defined PATHOLOGIC2ZH_GAME_ROOT set "GAME=%PATHOLOGIC2ZH_GAME_ROOT%"
if defined GAME goto :check_given

for %%I in ("%~dp0..") do set "GAMEPARENT=%%~fI"
if exist "%GAMEPARENT%\Pathologic.exe" set "GAME=%GAMEPARENT%"
if defined GAME goto :check_given

set "STEAM="
call :read_reg "HKCU\Software\Valve\Steam" "SteamPath"
if not defined STEAM call :read_reg "HKLM\SOFTWARE\WOW6432Node\Valve\Steam" "SteamPath"
if not defined STEAM call :read_reg "HKLM\SOFTWARE\Valve\Steam" "SteamPath"
if not defined STEAM call :read_reg "HKLM\SOFTWARE\WOW6432Node\Valve\Steam" "InstallPath"
if not defined STEAM call :read_reg "HKLM\SOFTWARE\Valve\Steam" "InstallPath"

if not defined STEAM goto :after_steam
set "STEAM=%STEAM:/=\%"
if exist "%STEAM%\steamapps\common\Pathologic\Pathologic.exe" set "GAME=%STEAM%\steamapps\common\Pathologic"
if defined GAME goto :after_steam
if exist "%STEAM%\steamapps\libraryfolders.vdf" call :parse_library "%STEAM%\steamapps\libraryfolders.vdf"

:after_steam
if not defined GAME if exist "C:\Program Files (x86)\Steam\steamapps\common\Pathologic\Pathologic.exe" set "GAME=C:\Program Files (x86)\Steam\steamapps\common\Pathologic"
if not defined GAME if exist "C:\Program Files\Steam\steamapps\common\Pathologic\Pathologic.exe" set "GAME=C:\Program Files\Steam\steamapps\common\Pathologic"
if defined GAME goto :check_given

echo Could not locate Pathologic 2 automatically.
set "GAME="
set /p "GAME=Enter the Pathologic 2 game folder (contains Pathologic.exe): "
if not defined GAME exit /b 1
goto :check_given

:check_given
set "GAME=%GAME:"=%"
if not defined GAME exit /b 1
if not exist "%GAME%\Pathologic.exe" goto :bad_game_root
for %%I in ("%GAME%") do set "GAME=%%~fI"
echo Game folder: %GAME%
exit /b 0

:bad_game_root
echo Not a valid Pathologic 2 game folder: %GAME%
echo Expected to find Pathologic.exe in that folder.
exit /b 1

:read_reg
set "REGKEY=%~1"
set "REGVAL=%~2"
for /f "tokens=2,*" %%A in ('reg query "%REGKEY%" /v "%REGVAL%" 2^>nul ^| findstr /i /c:"%REGVAL%"') do if not defined STEAM set "STEAM=%%B"
exit /b 0

:parse_library
set "VDF=%~1"
for /f "usebackq delims=" %%L in (`findstr /i "path" "%VDF%" 2^>nul`) do if not defined GAME call :try_vdf_line "%%L"
exit /b 0

:try_vdf_line
if defined GAME exit /b 0
set "VLINE=%~1"
if not defined VLINE exit /b 0
set "VLINE=%VLINE:"=%"
for /f "tokens=1,*" %%A in ("%VLINE%") do set "VLIB=%%B"
if not defined VLIB exit /b 0
set "VLIB=%VLIB:\\=\%"
set "VLIB=%VLIB:/=\%"
if exist "%VLIB%\steamapps\common\Pathologic\Pathologic.exe" set "GAME=%VLIB%\steamapps\common\Pathologic"
exit /b 0
