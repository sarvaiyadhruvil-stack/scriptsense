@echo off
title ScriptSense Frontend (website)
cd /d "%~dp0frontend"
echo Starting ScriptSense frontend on http://localhost:5173 ...
echo (Keep this window open during the demo. Close it to stop the website.)
call npm run dev
pause
