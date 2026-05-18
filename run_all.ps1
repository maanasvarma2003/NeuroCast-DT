# NeuroCast-DT: build dashboard, start API+UI on port 8000, wait until ready, open browser
$ErrorActionPreference = "Stop"
$capstone = $PSScriptRoot
$dashboard = Join-Path $capstone "neurocast_dt\dashboard"
$orchestrator = Join-Path $capstone "neurocast_dt\orchestrator"

Write-Host "Freeing ports 8000 / 3000..."
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 2

$envPath = Join-Path $capstone ".env"
if (Test-Path $envPath) {
    Get-Content $envPath | ForEach-Object {
        if ($_ -match '^\s*GROQ_API_KEY=(.+)$') { $env:GROQ_API_KEY = $Matches[1].Trim() }
    }
}

$npm = $null
foreach ($c in @("npm", "npm.cmd")) {
    try { $npm = (Get-Command $c -ErrorAction Stop).Source } catch { }
    if ($npm) { break }
}
if (-not $npm -and (Test-Path "C:\Program Files\nodejs\npm.cmd")) { $npm = "C:\Program Files\nodejs\npm.cmd" }

if ($npm) {
    Write-Host "Building dashboard..."
    Push-Location $dashboard
    try {
        if (-not (Test-Path "node_modules")) { & $npm install }
        & $npm run build
    } finally { Pop-Location }
} else {
    Write-Host "npm not found; skipping build (use existing dist/ or install Node.js)."
}

# Preflight: fail fast with a clear message if Python/API deps are missing
$env:PYTHONPATH = $capstone
Push-Location $orchestrator
try {
    $preflight = py -3 -c "import uvicorn, fastapi; print('ok')" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Python check failed: $preflight"
        Write-Host "Fix: py -3 -m pip install -r `"$(Join-Path $capstone 'requirements.txt')`""
        exit 1
    }
} finally {
    Pop-Location
}

# Escape single quotes for nested PowerShell command
$gk = ($env:GROQ_API_KEY -replace "'", "''")
$capEsc = ($capstone -replace "'", "''")
$orcEsc = ($orchestrator -replace "'", "''")

$startCmd = @"
`$env:PYTHONPATH='$capEsc'
`$env:GROQ_API_KEY='$gk'
Set-Location '$orcEsc'
Write-Host 'NeuroCast orchestrator on http://127.0.0.1:8000 (Ctrl+C to stop)'
py -3 service.py
"@

Write-Host "Starting backend in a new window (PYTHONPATH=$capstone)..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", $startCmd -WindowStyle Normal

Write-Host "Waiting for http://127.0.0.1:8000/ ..."
$ready = $false
$deadline = (Get-Date).AddSeconds(120)
while ((Get-Date) -lt $deadline) {
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/" -UseBasicParsing -TimeoutSec 3
        if ($r.StatusCode -eq 200) { $ready = $true; break }
    } catch {
        Start-Sleep -Seconds 2
    }
}

if ($ready) {
    Start-Process "http://127.0.0.1:8000/"
    Write-Host "OK: site is up. Opened http://127.0.0.1:8000/ - API docs: http://127.0.0.1:8000/docs"
} else {
    Write-Host "ERROR: Server did not respond in 120s. Check the orchestrator PowerShell window for Python errors. Install deps: pip install -r requirements.txt"
    exit 1
}
