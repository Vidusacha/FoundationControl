param(
    [int]$PollIntervalSeconds = 120
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TasksDirectory = Join-Path $ProjectRoot 'tasks'
$LogDirectory = Join-Path $ProjectRoot 'data\logs'
$LogPath = Join-Path $LogDirectory 'task_queue_watch.log'

New-Item -ItemType Directory -Path $LogDirectory -Force | Out-Null
$Seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
Add-Content -LiteralPath $LogPath -Value ('{0} WATCHER_STARTED interval_seconds={1}' -f (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'), $PollIntervalSeconds) -Encoding utf8

while ($true) {
    if (Test-Path -LiteralPath $TasksDirectory) {
        $TodoFiles = Get-ChildItem -LiteralPath $TasksDirectory -Filter '*.todo' -File -ErrorAction SilentlyContinue
        foreach ($TodoFile in $TodoFiles) {
            $TaskName = [System.IO.Path]::GetFileNameWithoutExtension($TodoFile.Name)
            $HasOtherState = @('.doing', '.done', '.close', '.close.txt' | ForEach-Object {
                Test-Path -LiteralPath (Join-Path $TasksDirectory ($TaskName + $_))
            } | Where-Object { $_ }).Count -gt 0

            if (-not $HasOtherState -and $Seen.Add($TodoFile.FullName)) {
                $Line = '{0} TODO_AVAILABLE {1}' -f (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'), $TodoFile.Name
                Add-Content -LiteralPath $LogPath -Value $Line -Encoding utf8
            }
        }
    }

    Start-Sleep -Seconds $PollIntervalSeconds
}
