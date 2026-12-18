$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

function Find-Python {
    foreach ($candidate in @(
        "$env:LocalAppData\Programs\Python\Python313\python.exe",
        "$env:LocalAppData\Programs\Python\Python312\python.exe",
        "$env:LocalAppData\Programs\Python\Python311\python.exe",
        'C:\Program Files\Python313\python.exe',
        'C:\Program Files\Python312\python.exe',
        'C:\Program Files\Python311\python.exe'
    )) {
        if (Test-Path -LiteralPath $candidate) {
            $version = & $candidate -c 'import sys; print(sys.version_info >= (3, 11))'
            if ($version -eq 'True') { return $candidate }
        }
    }
    foreach ($launcher in @('py', 'python')) {
        if (Get-Command $launcher -ErrorAction SilentlyContinue) {
            $version = & $launcher -c 'import sys; print(sys.version_info >= (3, 11))' 2>$null
            if ($version -eq 'True') { return $launcher }
        }
    }
    return $null
}

$python = Find-Python
if (-not $python) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) { throw 'Python 3.11+ is required. Install Python and rerun .\start.ps1.' }
    & $winget.Source install --id Python.Python.3.11 --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw 'Automatic Python installation failed.' }
    $python = Find-Python
    if (-not $python) { throw 'Python was installed but could not be located. Open a new PowerShell window and rerun .\start.ps1.' }
}

$pgBin = $env:RETURNIQ_PG_BIN
if (-not $pgBin) { $pgBin = 'C:\Program Files\PostgreSQL\17\bin' }
if (-not (Test-Path (Join-Path $pgBin 'pg_ctl.exe'))) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) { throw 'PostgreSQL 17 tools are required. Install PostgreSQL 17 and rerun .\start.ps1.' }
    & $winget.Source install --id PostgreSQL.PostgreSQL.17 --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw 'Automatic PostgreSQL 17 installation failed.' }
    if (-not (Test-Path (Join-Path $pgBin 'pg_ctl.exe'))) {
        throw 'PostgreSQL was installed but its tools were not found. Set RETURNIQ_PG_BIN and rerun .\start.ps1.'
    }
}
$env:RETURNIQ_PG_BIN = $pgBin

$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $python -m venv (Join-Path $root '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Python virtual environment creation failed.' }
}
& $venvPython -m pip install --disable-pip-version-check -r (Join-Path $root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }

if (-not $env:RETURNIQ_PORT) { $env:RETURNIQ_PORT = '55432' }
if (-not $env:RETURNIQ_PGDATA) { $env:RETURNIQ_PGDATA = Join-Path $root 'data\postgresql' }
& $venvPython (Join-Path $root 'returniq\scripts\portable_runtime.py') prepare
if ($LASTEXITCODE -ne 0) { throw 'ReturnIQ database preparation failed. See the error above; no existing data was deleted.' }
Write-Host 'ReturnIQ setup complete. The project database is private under data\postgresql.'
