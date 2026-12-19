@echo off
setlocal
cd /d "%~dp0"
title Lazarus R7 Studio
python -c "import uvicorn, fastapi, pydantic; assert pydantic.VERSION.startswith('2.')" >nul 2>&1
if errorlevel 1 (
  python -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
python server.py
if not errorlevel 1 exit /b
:failed
pause
