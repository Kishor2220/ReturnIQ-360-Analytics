$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$pgBin = 'C:\Program Files\PostgreSQL\17\bin'
$pgData = Join-Path $root 'data\postgresql'
if (-not (Test-Path '.venv\Scripts\python.exe')) { py -3.11 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
if (-not (Test-Path (Join-Path $pgData 'PG_VERSION'))) { throw "Missing ReturnIQ database runtime: $pgData" }
& (Join-Path $pgBin 'pg_ctl.exe') -D $pgData status 2>$null
if ($LASTEXITCODE -ne 0) { & (Join-Path $pgBin 'pg_ctl.exe') -D $pgData -w -t 60 -o '-p 55432' start }
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL startup failed.' }
& (Join-Path $pgBin 'psql.exe') -h localhost -p 55432 -U 32kis -d returniq_demo -v ON_ERROR_STOP=1 -c 'SELECT current_database(), current_user;'
if ($LASTEXITCODE -ne 0) { throw 'Database connectivity check failed.' }
Write-Host 'Setup complete. PostgreSQL runtime is data\postgresql. Configure returniq_bi password privately with psql \password returniq_bi.'
