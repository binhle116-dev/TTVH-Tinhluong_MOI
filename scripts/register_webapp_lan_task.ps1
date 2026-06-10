param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$taskName = "TTVH WebApp LAN"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$runScriptPath = Join-Path $scriptDir "run_webapp_lan.ps1"

if (-not (Test-Path $runScriptPath)) {
    Write-Error "Khong tim thay script run_webapp_lan.ps1."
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

$actionArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$runScriptPath`""
$action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument $actionArgs `
    -WorkingDirectory $repoRoot

$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Tu dong chay webapp LAN TTVH khi dang nhap Windows." | Out-Null

Write-Host "Da dang ky Scheduled Task '$taskName'." -ForegroundColor Green
Write-Host "Action          : powershell.exe $actionArgs"
Write-Host "WorkingDirectory: $repoRoot"
Write-Host "Trigger         : At logon"
