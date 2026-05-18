$env:PYTHONPATH="D:\capstone"
cd D:\capstone
Write-Host "Starting Orchestrator..."
Start-Process -FilePath "py" -ArgumentList "neurocast_dt/orchestrator/service.py" -RedirectStandardOutput "D:\orchestrator_stdout.log" -RedirectStandardError "D:\orchestrator_stderr.log" -NoNewWindow

cd D:\capstone\neurocast_dt\dashboard
Write-Host "Starting Dashboard..."
Start-Process -FilePath "npm.cmd" -ArgumentList "run dev -- --host 0.0.0.0 --port 3000" -RedirectStandardOutput "D:\dashboard_stdout.log" -RedirectStandardError "D:\dashboard_stderr.log" -NoNewWindow
