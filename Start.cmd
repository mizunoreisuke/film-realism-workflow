@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
where py >nul 2>&1
if errorlevel 1 (python setup_studio.py --install-tools --open) else (py -3 setup_studio.py --install-tools --open)
if errorlevel 1 pause
