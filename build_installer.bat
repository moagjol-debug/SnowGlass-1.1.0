@echo off
setlocal
cd /d "%~dp0"
title SnowGlass - build installer

if not exist ".venv\Scripts\python.exe" (
  echo Run run.bat first to create the environment.
  pause
  exit /b 1
)

echo [1/3] Building the application...
".venv\Scripts\python.exe" -m pip install pyinstaller
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed ^
  --name SnowGlass --icon assets\app.ico ^
  --collect-submodules winrt --collect-all pycaw --collect-submodules comtypes --hidden-import psutil main.py
if errorlevel 1 goto :fail

echo [2/3] Looking for Inno Setup...
call :findiscc
if defined ISCC goto :compile
echo Inno Setup not found - installing it with winget...
winget install -e --id JRSoftware.InnoSetup --silent --accept-package-agreements --accept-source-agreements
call :findiscc
if defined ISCC goto :compile
echo.
echo Could not find Inno Setup. Install it from https://jrsoftware.org/isdl.php
echo and run this file again.
pause
exit /b 1

:compile
echo [3/3] Building the installer...
"%ISCC%" installer.iss
if errorlevel 1 goto :fail
echo.
echo ==============================================
echo  Done!  Output\SnowGlass-Setup.exe
echo ==============================================
explorer Output
pause
exit /b 0

:findiscc
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
exit /b 0

:fail
echo Build failed.
pause
exit /b 1
