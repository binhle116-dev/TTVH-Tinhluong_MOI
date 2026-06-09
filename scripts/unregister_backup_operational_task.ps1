param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$taskName = "TTVH Operational Backup"
$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

if (-not $existingTask) {
    Write-Host "Khong tim thay task '$taskName'."
    exit 0
}

if (-not $Force) {
    $answer = Read-Host "Xoa task '$taskName'? [y/N]"
    if ($answer -notin @("y", "Y", "yes", "YES")) {
        Write-Host "Huy thao tac."
        exit 0
    }
}

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
Write-Host "Da xoa task '$taskName'." -ForegroundColor Green
