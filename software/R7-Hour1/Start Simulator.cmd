@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call "%~dp0Setup.cmd"
if not exist ".venv\Scripts\python.exe" exit /b 1
.venv\Scripts\python.exe -c "import http.client,json,webbrowser; c=http.client.HTTPConnection('127.0.0.1',8767,timeout=1); c.request('GET','/api/state'); s=json.load(c.getresponse()); assert s['mode']=='sim' and 'yawSteps' in s; webbrowser.open('http://127.0.0.1:8767/')" 2>nul
if not errorlevel 1 exit /b 0
.venv\Scripts\python.exe server.py
if errorlevel 1 pause
