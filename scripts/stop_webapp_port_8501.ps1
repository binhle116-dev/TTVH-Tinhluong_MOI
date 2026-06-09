param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$connections = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if (-not $connections) {
    Write-Host "Khong co process nao dang listen port 8501."
    exit 0
}

$owningProcessIds = $connections | Select-Object -ExpandProperty OwningProcess -Unique
$processes = foreach ($processId in $owningProcessIds) {
    Get-Process -Id $processId -ErrorAction SilentlyContinue
}

if (-not $processes) {
    Write-Host "Tim thay ket noi listen port 8501 nhung khong resolve duoc process."
    exit 1
}

Write-Host "Process dang listen port 8501:" -ForegroundColor Cyan
$processes | Select-Object Id, ProcessName | Format-Table -AutoSize

if (-not $Force) {
    $answer = Read-Host "Dung cac process tren? [y/N]"
    if ($answer -notin @("y", "Y", "yes", "YES")) {
        Write-Host "Huy thao tac."
        exit 0
    }
}

foreach ($proc in $processes) {
    try {
        Stop-Process -Id $proc.Id -Force -ErrorAction Stop
        Write-Host "Da dung PID $($proc.Id) ($($proc.ProcessName))." -ForegroundColor Green
    } catch {
        $message = $_.Exception.Message
        if ($message -match "Access is denied" -or $message -match "Cannot stop process") {
            Write-Host "Khong the dung PID $($proc.Id) ($($proc.ProcessName)): Access is denied." -ForegroundColor Yellow
            Write-Host "Huong dan:" -ForegroundColor Yellow
            Write-Host "  1. Chay PowerShell bang Run as administrator" -ForegroundColor Yellow
            Write-Host "  2. Hoac dung: taskkill /PID $($proc.Id) /F" -ForegroundColor Yellow
            continue
        }

        Write-Host "Khong the dung PID $($proc.Id) ($($proc.ProcessName)): $message" -ForegroundColor Red
    }
}
