param([switch]$DashboardOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'ReturnIQ is not set up. Nothing was stopped.' }
$arguments = @((Join-Path $root 'returniq\scripts\portable_runtime.py'), 'stop')
if ($DashboardOnly) { $arguments += '--dashboard-only' }
& $python @arguments
if ($LASTEXITCODE -ne 0) { throw 'ReturnIQ shutdown was incomplete.' }
