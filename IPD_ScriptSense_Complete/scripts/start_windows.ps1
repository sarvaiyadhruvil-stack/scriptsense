$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

$backend = "Set-Location '$Root\backend'; & '.\.venv\Scripts\python.exe' -m uvicorn app.main:app --reload --port 8000"
$frontend = "Set-Location '$Root\frontend'; npm run dev"

Start-Process powershell -ArgumentList "-NoExit", "-Command", $backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontend

Write-Host "Backend: http://localhost:8000/docs"
Write-Host "Frontend: http://localhost:5173"
