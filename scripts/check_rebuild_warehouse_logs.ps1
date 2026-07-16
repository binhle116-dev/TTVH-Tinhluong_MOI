param(
    [int]$Tail = 0,
    [switch]$Latest
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$logsDir = Join-Path $repoRoot "logs"

if (-not (Test-Path $logsDir)) {
    Write-Host "Khong tim thay thu muc logs."
    exit 0
}

$logFiles = Get-ChildItem -Path $logsDir -Filter "rebuild_warehouse_*.log" -File |
    Sort-Object LastWriteTime -Descending

if (-not $logFiles) {
    Write-Host "Khong tim thay log rebuild warehouse."
    exit 0
}

function Get-LogStatus {
    param(
        [string]$Path
    )

    $content = Get-Content $Path -ErrorAction SilentlyContinue
    $joined = $content -join "`n"

    if ($joined -match "audit_write_failed" -or $joined -match "load_audit status:\s*WARNING") {
        if ($joined -match "ExitCode\s*:\s*0" -or $joined -match "Done\.") {
            return "WARNING"
        }
    }
    if ($joined -match "ExitCode\s*:\s*[1-9]" -or $joined -match "Traceback" -or $joined -match "POWERSHELL ERROR" -or $joined -match "(^|[^A-Z])ERROR([^A-Z]|$)") {
        return "FAILED"
    }
    if ($joined -match "Done\." -or $joined -match "ExitCode\s*:\s*0") {
        return "SUCCESS"
    }
    return "UNKNOWN"
}

$latestLog = $logFiles[0]

Write-Host "10 log rebuild gan nhat:" -ForegroundColor Cyan
$logFiles | Select-Object -First 10 | ForEach-Object {
    $status = Get-LogStatus -Path $_.FullName
    [PSCustomObject]@{
        FileName      = $_.Name
        LastWriteTime = $_.LastWriteTime
        SizeKB        = [math]::Round($_.Length / 1KB, 2)
        Status        = $status
    }
} | Format-Table -AutoSize

if ($Latest) {
    Write-Host ""
    Write-Host "Log moi nhat: $($latestLog.FullName)" -ForegroundColor Green
    Get-Content $latestLog.FullName
}

if ($Tail -gt 0) {
    Write-Host ""
    Write-Host "Tail $Tail dong cuoi cua log moi nhat: $($latestLog.FullName)" -ForegroundColor Green
    Get-Content $latestLog.FullName -Tail $Tail
}
