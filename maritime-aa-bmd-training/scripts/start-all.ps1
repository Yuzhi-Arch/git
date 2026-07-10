Set-Location (Join-Path $PSScriptRoot '..')
Write-Host "Starting backend and frontend..."
& (Join-Path $PSScriptRoot 'start-backend.ps1')
& (Join-Path $PSScriptRoot 'start-frontend.ps1')
Write-Host ""
Write-Host "Frontend: http://127.0.0.1:5173/"
Write-Host "Backend:  http://127.0.0.1:8000/docs"
