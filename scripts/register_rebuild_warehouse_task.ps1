param(
    [string]$At = "05:30",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$taskName = "TTVH Rebuild Warehouse"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$runScriptPath = Join-Path $scriptDir "run_rebuild_warehouse_logged.ps1"

if (-not (Test-Path $runScriptPath)) {
    Write-Error "Khong tim thay script run_rebuild_warehouse_logged.ps1."
}

$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existingTask) {
    if (-not $Force) {
        $answer = Read-Host "Task '$taskName' da ton tai. Ghi de task nay? [y/N]"
        if ($answer -notin @("y", "Y", "yes", "YES")) {
            Write-Host "Huy thao tac."
            exit 0
        }
    }

    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Host "Da xoa task cu '$taskName'." -ForegroundColor Yellow
}

$runTime = [datetime]::Today.Add([timespan]::Parse($At))
$action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-ExecutionPolicy Bypass -File `"$runScriptPath`"" `
    -WorkingDirectory $repoRoot
$trigger = New-ScheduledTaskTrigger -Daily -At $runTime
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Tu dong rebuild warehouse TTVH theo lich." | Out-Null

Write-Host "Da dang ky Scheduled Task '$taskName' luc $At." -ForegroundColor Green
Write-Host "Script chay: $runScriptPath"
Write-Host "Working directory: $repoRoot"
