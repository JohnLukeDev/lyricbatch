@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "OLD=D:\LyricBatch"
if not "%~1"=="" set "OLD=%~f1"
set "PY=%OLD%\.venv\Scripts\python.exe"
if not exist "%PY%" goto fresh
echo Checking your existing LyricBatch environment...
"%PY%" -E -s -X utf8 pack.py --probe
if not errorlevel 1 goto build
echo Existing environment failed checks. Trying a separate clean build.
:fresh
set "VER="
py -3.11 -c "import tkinter,sys;sys.exit(sys.maxsize<2**32)" 2>nul && set "VER=3.11"
if defined VER goto chosen
py -3.12 -c "import tkinter,sys;sys.exit(sys.maxsize<2**32)" 2>nul && set "VER=3.12"
:chosen
if not defined VER goto missing
set "CLEAN=.build-%VER%"
set "PY=%CD%\%CLEAN%\Scripts\python.exe"
py -%VER% -m venv "%CLEAN%" || goto fail
"%PY%" -m pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu || goto fail
"%PY%" -m pip install numpy==1.26.4 demucs==4.0.1 imageio-ffmpeg==0.6.0 || goto fail
:build
"%PY%" -E -s -X utf8 pack.py "%OLD%" || goto fail
echo Ready. Open LyricBatch-3.1.2\Start.cmd
pause
exit /b 0
:missing
echo No clean fallback found. Install Python 3.11 or 3.12 x64 with Tk and py launcher.
:fail
echo Build incomplete. Read the error above and README.txt.
pause
exit /b 1
