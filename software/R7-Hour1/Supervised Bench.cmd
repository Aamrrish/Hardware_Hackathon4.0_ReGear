@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe server.py --mode bench
if errorlevel 1 pause
