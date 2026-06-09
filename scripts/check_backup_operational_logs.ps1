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

$logFiles = Get-ChildItem -Path $logsDir -Filter "backup_operational_*.log" -File |
    Sort-Object LastWriteTime -Descending

if (-not $logFiles) {
    Write-Host "Khong tim thay log backup operational."
    exit 0
}

function Get-LogStatus {
    param([string]$Path)
    $content = Get-Content $Path -ErrorAction SilentlyContinue
    $joined = $content -join "`n"

    if ($joined -match "POWERSHELL ERROR" -or $joined -match "ExitCode\s*:\s*[1-9]" -or $joined -match "SyntaxError") {
        return "FAILED"
    }
    if ($joined -match "WARNING:") {
        return "WARNING"
    }
    if ($joined -match "warehouse_table_counts\.json created" -and $joined -match "ExitCode\s*:\s*0") {
        return "SUCCESS"
    }
    if ($joined -match "ExitCode\s*:\s*0") {
        return "UNKNOWN"
    }
    return "UNKNOWN"
}

$latestLog = $logFiles[0]

Write-Host "10 log backup gan nhat:" -ForegroundColor Cyan
$logFiles | Select-Object -First 10 | ForEach-Object {
    [PSCustomObject]@{
        FileName      = $_.Name
        LastWriteTime = $_.LastWriteTime
        SizeKB        = [math]::Round($_.Length / 1KB, 2)
        Status        = Get-LogStatus -Path $_.FullName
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
