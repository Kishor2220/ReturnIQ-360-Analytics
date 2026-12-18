$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
& (Join-Path $root 'setup.ps1')
if ($LASTEXITCODE -ne 0) { throw 'ReturnIQ setup failed.' }

if (-not $env:RETURNIQ_PORT) { $env:RETURNIQ_PORT = '55432' }
if (-not $env:RETURNIQ_DB_USER) { $env:RETURNIQ_DB_USER = 'returniq_owner' }
$env:DATABASE_URL = "postgresql://$($env:RETURNIQ_DB_USER)@127.0.0.1:$($env:RETURNIQ_PORT)/returniq_demo"
$python = Join-Path $root '.venv\Scripts\python.exe'
& $python (Join-Path $root 'returniq\scripts\portable_runtime.py') start-dashboard
if ($LASTEXITCODE -ne 0) { throw 'ReturnIQ dashboard startup failed.' }
