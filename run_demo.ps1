$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
& .\.venv\Scripts\python.exe returniq\scripts\simulate_returns.py 10 --seed 360
& 'C:\Program Files\PostgreSQL\17\bin\psql.exe' -h localhost -p 55432 -U 32kis -d returniq_demo -c "SELECT * FROM reporting.vw_return_financial_summary;"
