Set-Location (Join-Path $PSScriptRoot '..')
$projectRoot = Get-Location
$sitePackages = Join-Path $env:APPDATA 'Python\Python311\site-packages'
$localDeps = Join-Path $projectRoot 'backend\.deps'
$backendPath = Join-Path $projectRoot 'backend'
$pythonPaths = @($backendPath)
if (Test-Path -LiteralPath $localDeps) {
    $pythonPaths += $localDeps
}
if (Test-Path -LiteralPath $sitePackages) {
    $pythonPaths += $sitePackages
}
$env:PYTHONPATH = [string]::Join(';', $pythonPaths)

$existing = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
if ($existing) {
    Write-Host "Backend already listening at http://127.0.0.1:8000"
    return
}

Start-Process -WindowStyle Hidden -FilePath 'python' -ArgumentList @('-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8000') -WorkingDirectory $projectRoot
Start-Sleep -Seconds 4

try {
    $content = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 5 | Select-Object -ExpandProperty Content
    Write-Host "Backend started: http://127.0.0.1:8000/health $content"
} catch {
    Write-Host "Backend failed to start. Check that backend dependencies are installed: python -m pip install -r backend\requirements.txt"
    throw
}
