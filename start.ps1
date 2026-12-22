$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
& (Join-Path $root 'setup.ps1')
if ($LASTEXITCODE -ne 0) { throw 'ReturnIQ setup failed.' }

$python = Join-Path $root '.venv\Scripts\python.exe'
& $python '-m' 'returniq.scripts.portable_runtime' start-dashboard
if ($LASTEXITCODE -ne 0) { throw 'ReturnIQ dashboard startup failed.' }
