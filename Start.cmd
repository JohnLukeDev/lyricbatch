@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist runtime\python.exe goto missing
"runtime\python.exe" -E -s -X utf8 app.py
if errorlevel 1 pause
exit /b
:missing
echo Run MakePortable.cmd first and open Start.cmd in the completed folder.
pause
