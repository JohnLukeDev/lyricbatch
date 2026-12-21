@echo off
setlocal
cd /d "%~dp0" || exit /b 1
"runtime\python.exe" -E -s -X utf8 check.py
pause
