@echo off
title ScriptSense Launcher
echo ============================================
echo   ScriptSense - starting the demo
echo ============================================
echo.
echo Opening two windows (backend + frontend)...
start "ScriptSense Backend" "%~dp0run-backend.bat"
start "ScriptSense Frontend" "%~dp0run-frontend.bat"
echo.
echo Waiting for the servers to warm up (about 20 seconds)...
timeout /t 20 /nobreak >nul
echo Opening the app in your browser...
start "" http://localhost:5173
echo.
echo Done. If the page is blank, wait a few seconds and refresh.
echo Login:  student@example.com  /  Student@123
echo Keep the two server windows open during your presentation.
pause
