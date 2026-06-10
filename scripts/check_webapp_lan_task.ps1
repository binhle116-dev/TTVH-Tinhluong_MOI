$ErrorActionPreference = "Stop"

function Get-ListenInfo {
    param([int]$Port)

    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $connections) {
        return @()
    }
    $results = foreach ($processId in ($connections | Select-Object -ExpandProperty OwningProcess -Unique)) {
        $proc = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if ($proc) {
            [PSCustomObject]@{
                Id = $proc.Id
                ProcessName = $proc.ProcessName
                LocalAddress = ($connections | Where-Object { $_.OwningProcess -eq $processId } | Select-Object -ExpandProperty LocalAddress -Unique) -join ", "
            }
        }
    }
    return @($results)
}

$taskName = "TTVH WebApp LAN"
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
$port = 8501

if (-not $task) {
    Write-Host "Task '$taskName': KHONG TON TAI" -ForegroundColor Yellow
} else {
    $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName
    $action = $task.Actions | Select-Object -First 1
    Write-Host "Task '$taskName': TON TAI" -ForegroundColor Green
    Write-Host "State            : $($task.State)"
    Write-Host "LastRunTime      : $($taskInfo.LastRunTime)"
    Write-Host "LastTaskResult   : $($taskInfo.LastTaskResult)"
    Write-Host "NextRunTime      : $($taskInfo.NextRunTime)"
    Write-Host "Action           : $($action.Execute) $($action.Arguments)"
    Write-Host "WorkingDirectory : $($action.WorkingDirectory)"
}

Write-Host ""
$listenInfo = Get-ListenInfo -Port $port
if ($listenInfo.Count -eq 0) {
    Write-Host "Port $port       : CHUA LISTEN" -ForegroundColor Yellow
} else {
    foreach ($item in $listenInfo) {
        Write-Host "Port $port       : LISTEN PID=$($item.Id) Process=$($item.ProcessName) Address=$($item.LocalAddress)" -ForegroundColor Green
    }
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$latestLog = Get-ChildItem -Path (Join-Path $repoRoot "logs") -Filter "webapp_lan_*.log" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

Write-Host ""
if ($latestLog) {
    Write-Host "LatestLog        : $($latestLog.FullName)"
} else {
    Write-Host "LatestLog        : -"
}
