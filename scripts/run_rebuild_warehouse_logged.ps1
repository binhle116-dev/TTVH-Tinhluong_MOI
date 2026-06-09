$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Error "Khong tim thay Python virtualenv tai .venv\Scripts\python.exe"
}

Write-Host "Kiem tra import scripts.rebuild_warehouse..." -ForegroundColor Cyan
& $pythonExe -c "import scripts.rebuild_warehouse; print('rebuild import ok')"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Import scripts.rebuild_warehouse that bai."
}

$logsDir = Join-Path $repoRoot "logs"
if (-not (Test-Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir | Out-Null
}

$startedAt = Get-Date
$timestamp = $startedAt.ToString("yyyyMMdd_HHmmss")
$logPath = Join-Path $logsDir "rebuild_warehouse_$timestamp.log"
$rebuildScript = Join-Path $repoRoot "scripts\rebuild_warehouse.py"
$tempOutputPath = Join-Path $logsDir "rebuild_warehouse_$timestamp.tmp"

function Write-LogLine {
    param(
        [string]$Message
    )

    $Message | Tee-Object -FilePath $logPath -Append
}

try {
    Write-LogLine "=== REBUILD WAREHOUSE START ==="
    Write-LogLine "StartedAt : $($startedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "RepoRoot  : $repoRoot"
    Write-LogLine "PythonExe : $pythonExe"
    Write-LogLine "Script    : $rebuildScript"
    Write-LogLine ""

    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        & $pythonExe scripts\rebuild_warehouse.py 2>&1 | Tee-Object -FilePath $tempOutputPath
        $rebuildExitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }

    if (Test-Path $tempOutputPath) {
        Get-Content $tempOutputPath | Add-Content $logPath
        Remove-Item $tempOutputPath -Force -ErrorAction SilentlyContinue
    }

    $finishedAt = Get-Date
    $duration = $finishedAt - $startedAt

    Write-LogLine ""
    Write-LogLine "ExitCode  : $rebuildExitCode"
    Write-LogLine "FinishedAt: $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "Duration  : $([math]::Round($duration.TotalSeconds, 2)) seconds"
    Write-LogLine "=== REBUILD WAREHOUSE END ==="

    if ($rebuildExitCode -ne 0) {
        exit $rebuildExitCode
    } else {
        exit 0
    }
} catch {
    $finishedAt = Get-Date
    $duration = $finishedAt - $startedAt
    $errorMessage = $_.Exception.Message

    Write-LogLine ""
    Write-LogLine "POWERSHELL ERROR: $errorMessage"
    Write-LogLine "FinishedAt: $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "Duration  : $([math]::Round($duration.TotalSeconds, 2)) seconds"
    Write-LogLine "ExitCode  : 1"
    Write-LogLine "=== REBUILD WAREHOUSE END ==="

    if (Test-Path $tempOutputPath) {
        Remove-Item $tempOutputPath -Force -ErrorAction SilentlyContinue
    }

    exit 1
}
