@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>&1
if errorlevel 1 goto standard
if not exist ".venv\Scripts\python.exe" uv venv --python 3.12 .venv
if errorlevel 1 goto fail
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
if errorlevel 1 goto fail
goto done
:standard
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
:done
echo Simulator installed. Open Start Simulator.cmd.
exit /b 0
:fail
echo Setup failed. Verify Python 3.12 or uv and network access.
pause
exit /b 1
