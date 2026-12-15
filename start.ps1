$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$pgData = Join-Path $root 'data\postgresql'
$pgCtl = 'C:\Program Files\PostgreSQL\17\bin\pg_ctl.exe'
if (-not (Test-Path '.venv\Scripts\python.exe')) { throw 'Run setup.ps1 first.' }
if (-not (Test-Path (Join-Path $pgData 'PG_VERSION'))) { throw "Missing ReturnIQ database runtime: $pgData" }
& $pgCtl -D $pgData status 2>$null
if ($LASTEXITCODE -ne 0) { & $pgCtl -D $pgData -w -t 60 -o '-p 55432' start }
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL startup failed.' }
if (Get-NetTCPConnection -LocalPort 8081 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 8081 is already in use. No process was stopped.' }
$python = Join-Path $root '.venv\Scripts\python.exe'
$dashboard = Join-Path $root 'returniq\dashboard.py'
$process = Start-Process -FilePath $python -ArgumentList ('"' + $dashboard + '"') -WorkingDirectory $root -WindowStyle Hidden -PassThru
@{ pid = $process.Id; started = $process.StartTime.ToUniversalTime().ToString('o'); script = $dashboard } | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $root '.returniq-dashboard.json')
Write-Host 'ReturnIQ dashboard: http://127.0.0.1:8081'
