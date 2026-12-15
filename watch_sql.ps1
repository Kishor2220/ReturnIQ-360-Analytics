param(
    [string]$DataDirectory = (Join-Path $PSScriptRoot 'data\postgresql'),
    [int]$PollSeconds = 1
)

$ErrorActionPreference = 'Stop'
$logDirectory = Join-Path $DataDirectory 'log'
$activePath = $null
$position = 0L

Write-Host "Watching PostgreSQL SQL logs in $logDirectory (Ctrl+C to stop)."

while ($true) {
    $next = Get-ChildItem -LiteralPath $logDirectory -Filter 'returniq-sql-*.log' -File -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime, Name |
        Select-Object -Last 1

    if ($null -eq $next) {
        Start-Sleep -Seconds $PollSeconds
        continue
    }

    if ($next.FullName -ne $activePath) {
        $activePath = $next.FullName
        $position = 0L
        Write-Host "Following $($next.Name)"
    }

    $stream = [System.IO.File]::Open($activePath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    try {
        if ($stream.Length -lt $position) { $position = 0L }
        [void]$stream.Seek($position, [System.IO.SeekOrigin]::Begin)
        $reader = [System.IO.StreamReader]::new($stream)
        try {
            $text = $reader.ReadToEnd()
            $position = $stream.Position
        }
        finally {
            $reader.Dispose()
        }
    }
    finally {
        $stream.Dispose()
    }

    if (-not [string]::IsNullOrEmpty($text)) { Write-Host -NoNewline $text }
    Start-Sleep -Seconds $PollSeconds
}
