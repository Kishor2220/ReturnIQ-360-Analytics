param([switch]$DashboardOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pgData = Join-Path $root 'data\postgresql'
$statePath = Join-Path $root '.returniq-dashboard.json'
if (Test-Path -LiteralPath $statePath) {
    $state = Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
    $process = Get-Process -Id $state.pid -ErrorAction SilentlyContinue
    if ($process) {
        if ($process.StartTime.ToUniversalTime().ToString('o') -ne $state.started) { throw 'Process ID was reused. Refusing to stop it.' }
        $detail = Get-CimInstance Win32_Process -Filter "ProcessId=$($state.pid)"
        if ($detail.CommandLine -notlike ('*' + $state.script + '*')) { throw 'Dashboard command does not match. Refusing to stop it.' }
        Stop-Process -Id $state.pid
    }
    Remove-Item -LiteralPath $statePath
}
if ($DashboardOnly) { Write-Host 'Dashboard stopped. PostgreSQL remains running.'; exit }
& 'C:\Program Files\PostgreSQL\17\bin\pg_ctl.exe' -D $pgData status 2>$null
if ($LASTEXITCODE -eq 0) {
    & 'C:\Program Files\PostgreSQL\17\bin\pg_ctl.exe' -D $pgData -w -t 60 stop -m fast
    if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL stop failed.' }
}
Write-Host 'Stopped tracked ReturnIQ dashboard and project PostgreSQL runtime.'
