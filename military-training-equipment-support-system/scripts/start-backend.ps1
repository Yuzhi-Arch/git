Set-Location (Join-Path $PSScriptRoot '..')
$sitePackages = Join-Path $env:APPDATA 'Python\Python311\site-packages'
$backendPath = Join-Path (Get-Location) 'backend'
$env:PYTHONPATH = "$sitePackages;$backendPath"
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
