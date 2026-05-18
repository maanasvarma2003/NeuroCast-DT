# NeuroCast-DT: build dashboard (if Node available), start API + UI on port 8000, open browser
$ErrorActionPreference = "Stop"
$capstone = $PSScriptRoot
$dashboard = Join-Path $capstone "neurocast_dt\dashboard"
$orchestrator = Join-Path $capstone "neurocast_dt\orchestrator"

# Free port 8000
Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue | ForEach-Object {
    Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 2

# Build frontend so FastAPI can serve dist/ (single URL — fixes "site can't be reached" on :3000)
$npm = $null
foreach ($c in @("npm", "npm.cmd")) {
    try { $npm = (Get-Command $c -ErrorAction Stop).Source } catch { }
    if ($npm) { break }
}
if (-not $npm -and (Test-Path "C:\Program Files\nodejs\npm.cmd")) { $npm = "C:\Program Files\nodejs\npm.cmd" }

if ($npm) {
    Write-Host "Building dashboard with npm..."
    Push-Location $dashboard
    try {
        if (-not (Test-Path "node_modules")) { & $npm install }
        & $npm run build
    } finally { Pop-Location }
} else {
    Write-Host "WARNING: npm not found. If dist/ is missing, open http://127.0.0.1:8000/docs or install Node.js."
}

# GROQ from .env
$envPath = Join-Path $capstone ".env"
if (Test-Path $envPath) {
    Get-Content $envPath | ForEach-Object {
        if ($_ -match '^\s*GROQ_API_KEY=(.+)$') { $env:GROQ_API_KEY = $Matches[1].Trim() }
    }
}

Write-Host "Starting backend on http://127.0.0.1:8000 ..."
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$orchestrator'; `$env:GROQ_API_KEY='$($env:GROQ_API_KEY)'; py -3 service.py"
) -WindowStyle Normal

Start-Sleep -Seconds 6
Start-Process "http://127.0.0.1:8000/"
Write-Host "Opened http://127.0.0.1:8000/ (dashboard if build succeeded, else /docs)."
