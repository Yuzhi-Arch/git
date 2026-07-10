Set-Location (Join-Path $PSScriptRoot '..')
$projectRoot = Get-Location
$backendPath = Join-Path $projectRoot 'backend'
$localDeps = Join-Path $projectRoot 'backend\.deps'
$sitePackages = Join-Path $env:APPDATA 'Python\Python311\site-packages'
$pythonPaths = @($backendPath)
if (Test-Path -LiteralPath $localDeps) {
    $pythonPaths += $localDeps
}
if (Test-Path -LiteralPath $sitePackages) {
    $pythonPaths += $sitePackages
}
$env:PYTHONPATH = [string]::Join(';', $pythonPaths)
python .\backend\init_db.py
