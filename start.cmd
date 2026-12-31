@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0HoneyBear.ps1" start
if errorlevel 1 (
  pause
  exit /b 1
)
start "" "http://127.0.0.1:18080/"
