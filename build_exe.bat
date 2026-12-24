@echo off
setlocal
cd /d "%~dp0"
title SnowGlass - build EXE

if not exist ".venv\Scripts\python.exe" (
  echo Run run.bat first to create the environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install pyinstaller
if errorlevel 1 goto :fail

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed ^
  --name SnowGlass --icon assets\app.ico ^
  --collect-submodules winrt --collect-all pycaw --collect-submodules comtypes --hidden-import psutil main.py
if errorlevel 1 goto :fail

copy /y config.json dist\SnowGlass\config.json >nul
echo.
echo ==============================================
echo  Done!  dist\SnowGlass\SnowGlass.exe
echo ==============================================
explorer dist\SnowGlass
pause
exit /b 0

:fail
echo Build failed.
pause
exit /b 1
