# Run NeuroCast backend with GROQ_API_KEY from d:\capstone\.env
$capstone = (Get-Item $PSScriptRoot).Parent.Parent.FullName
$env:PYTHONPATH = $capstone
$envPath = Join-Path $capstone ".env"
if (Test-Path $envPath) {
    Get-Content $envPath | ForEach-Object {
        if ($_ -match '^\s*GROQ_API_KEY=(.+)$') { $env:GROQ_API_KEY = $Matches[1].Trim() }
    }
}
if (-not $env:GROQ_API_KEY) { Write-Host "WARNING: GROQ_API_KEY not set. Create .env in project root." }
Set-Location $PSScriptRoot
py -3 service.py
