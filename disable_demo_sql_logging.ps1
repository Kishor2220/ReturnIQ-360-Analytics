param([switch]$Restart)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$psql = 'C:\Program Files\PostgreSQL\17\bin\psql.exe'
$pgCtl = 'C:\Program Files\PostgreSQL\17\bin\pg_ctl.exe'
$dataDirectory = Join-Path $root 'data\postgresql'
$connection = @('-h', '127.0.0.1', '-p', '55432', '-U', '32kis', '-d', 'returniq_demo', '-v', 'ON_ERROR_STOP=1')

& $psql @connection -c "ALTER DATABASE returniq_demo RESET log_statement;"
& $psql @connection -c "ALTER SYSTEM RESET logging_collector;"
& $psql @connection -c "ALTER SYSTEM RESET log_parameter_max_length;"
& $psql @connection -c "ALTER SYSTEM RESET log_parameter_max_length_on_error;"
& $psql @connection -c "ALTER SYSTEM RESET log_line_prefix;"
& $psql @connection -c "ALTER SYSTEM RESET log_filename;"
& $psql @connection -c "SELECT pg_reload_conf();"

if ($Restart) {
    & $pgCtl -D $dataDirectory -w -t 60 restart
}
else {
    Write-Host 'Statement logging is disabled for new returniq_demo sessions. Restart this isolated 55432 cluster to stop logging_collector: .\disable_demo_sql_logging.ps1 -Restart'
}
