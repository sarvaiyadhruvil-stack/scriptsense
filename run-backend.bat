@echo off
title ScriptSense Backend (API + model)
cd /d "%~dp0backend"
set SCRIPTSENSE_DATA_DIR=C:\Users\Dhruvil\scriptsense_data
echo Starting ScriptSense backend on http://localhost:8000 ...
echo (Keep this window open during the demo. Close it to stop the server.)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
