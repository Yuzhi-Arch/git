Set-Location (Join-Path $PSScriptRoot '..')
$projectRoot = Get-Location
$frontendPath = Join-Path $projectRoot 'frontend'

if (-not (Test-Path -LiteralPath (Join-Path $frontendPath 'index.html'))) {
    throw "Frontend index.html not found: $frontendPath"
}

$existing = Get-NetTCPConnection -LocalPort 5173 -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
if ($existing) {
    Write-Host "Frontend already listening at http://127.0.0.1:5173"
    return
}

Start-Process -WindowStyle Hidden -FilePath 'python' -ArgumentList @('-m','http.server','5173','--bind','127.0.0.1','--directory',$frontendPath) -WorkingDirectory $projectRoot
Start-Sleep -Seconds 2

try {
    $status = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5173/' -TimeoutSec 5 | Select-Object -ExpandProperty StatusCode
    Write-Host "Frontend started: http://127.0.0.1:5173/ status=$status"
} catch {
    Write-Host "Frontend failed to start. Check that Python is available and port 5173 is free."
    throw
}
