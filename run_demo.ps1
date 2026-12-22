$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
& .\.venv\Scripts\python.exe -m returniq.scripts.portable_runtime simulate
if ($LASTEXITCODE -ne 0) { throw 'Simulation failed. Verify the latest run before retrying.' }
