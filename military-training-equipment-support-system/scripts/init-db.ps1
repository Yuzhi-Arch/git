Set-Location (Join-Path $PSScriptRoot '..')
$sitePackages = Join-Path $env:APPDATA 'Python\Python311\site-packages'
$backendPath = Join-Path (Get-Location) 'backend'
$env:PYTHONPATH = "$sitePackages;$backendPath"
python .\backend\init_db.py
