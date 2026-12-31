@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0HoneyBear.ps1" stop
