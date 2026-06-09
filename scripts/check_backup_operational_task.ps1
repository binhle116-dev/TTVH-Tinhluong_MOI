$ErrorActionPreference = "Stop"

$taskName = "TTVH Operational Backup"
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

if (-not $task) {
    Write-Host "Task '$taskName': KHONG TON TAI" -ForegroundColor Yellow
} else {
    $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName
    Write-Host "Task '$taskName': TON TAI" -ForegroundColor Green
    Write-Host "State         : $($task.State)"
    Write-Host "LastRunTime   : $($taskInfo.LastRunTime)"
    Write-Host "LastTaskResult: $($taskInfo.LastTaskResult)"
    Write-Host "NextRunTime   : $($taskInfo.NextRunTime)"
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$backupRoot = Join-Path $repoRoot "backups\operational"
$latestBackup = Get-ChildItem -Path $backupRoot -Directory -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
$logsDir = Join-Path $repoRoot "logs"
$latestLog = Get-ChildItem -Path $logsDir -Filter "backup_operational_*.log" -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

Write-Host ""
if ($latestBackup) {
    Write-Host "Backup moi nhat: $($latestBackup.FullName)"
} else {
    Write-Host "Chua tim thay backup operational nao."
}

if ($latestLog) {
    Write-Host "Log backup moi nhat: $($latestLog.FullName)"
} else {
    Write-Host "Chua tim thay log backup operational nao."
}

Write-Host "Goi y: .\scripts\check_backup_operational_logs.ps1 -Tail 80"
