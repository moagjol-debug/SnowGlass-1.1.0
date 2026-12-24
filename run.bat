@echo off
setlocal
cd /d "%~dp0"
title SnowGlass

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY goto :nopython

if exist ".venv\Scripts\pythonw.exe" goto :deps

echo ==============================================
echo  SnowGlass: first launch - creating environment
echo ==============================================
%PY% -m venv .venv
if errorlevel 1 goto :fail

:deps
if exist ".venv\.deps2" goto :launch
echo Installing components (1-2 minutes, internet required)...
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
echo Installing media integration (Spotify / Yandex Music / Telegram)...
".venv\Scripts\python.exe" -m pip install -r requirements-optional.txt
if errorlevel 1 echo [!] Media integration was not installed. The player still works with local files.
echo ok>".venv\.deps2"

:launch
start "" ".venv\Scripts\pythonw.exe" main.py
exit /b 0

:nopython
echo Python 3.9+ was not found.
echo Install it from https://www.python.org/downloads/ and TICK "Add python.exe to PATH".
start https://www.python.org/downloads/
pause
exit /b 1

:fail
echo.
echo Installation failed. Check your internet connection and try again.
pause
exit /b 1
