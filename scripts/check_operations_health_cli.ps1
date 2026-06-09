param(
    [switch]$Json
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\\Scripts\\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay .venv\\Scripts\\python.exe" -ForegroundColor Red
    exit 1
}

$logsDir = Join-Path $repoRoot "logs"
if (-not (Test-Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = Join-Path $logsDir "operations_health_cli_$timestamp.log"
$tempPy = Join-Path $env:TEMP "operations_health_cli_$timestamp.py"

$pythonCode = @"
from __future__ import annotations
import json
import sys
from pathlib import Path

repo_root = Path(r"$repoRoot")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.operations_health_service import build_operations_health

payload = build_operations_health()
print(json.dumps(payload, ensure_ascii=False))
"@

Set-Content -Path $tempPy -Value $pythonCode -Encoding UTF8

function Write-LogLine {
    param([string]$Message)
    Add-Content -Path $logPath -Value $Message -Encoding UTF8
}

$startedAt = Get-Date
Write-LogLine "StartedAt : $($startedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
Write-LogLine "Script    : scripts/check_operations_health_cli.ps1"
Write-LogLine "Mode      : $(if ($Json) { 'JSON' } else { 'SUMMARY' })"

$savedErrorActionPreference = $ErrorActionPreference
$payload = $null
try {
    $ErrorActionPreference = "Continue"
    $jsonText = & $pythonExe $tempPy 2>&1 | ForEach-Object {
        $line = "$_"
        if ($line) {
            Write-LogLine $line
            if ($Json) {
                Write-Host $line
            }
        }
        $line
    }
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw "Python process exited with code $exitCode"
    }
    $payload = ($jsonText -join [Environment]::NewLine | ConvertFrom-Json)
}
catch {
    Write-LogLine "POWERSHELL ERROR: $($_.Exception.Message)"
    $finishedAt = Get-Date
    $duration = [math]::Round(($finishedAt - $startedAt).TotalSeconds, 2)
    Write-LogLine "FinishedAt : $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "Duration   : $duration seconds"
    Write-LogLine "ExitCode   : 1"
    if (Test-Path $tempPy) {
        Remove-Item -LiteralPath $tempPy -Force -ErrorAction SilentlyContinue
    }
    exit 1
}
finally {
    $ErrorActionPreference = $savedErrorActionPreference
}

if ($Json) {
    $payload | ConvertTo-Json -Depth 10
} else {
    Write-Host ""
    Write-Host "Operations Health" -ForegroundColor Cyan
    Write-Host "Status          : $($payload.status)"
    Write-Host "CheckedAt       : $($payload.checked_at)"
    Write-Host "Warehouse       : $($payload.warehouse.status) (ready=$($payload.warehouse.ready))"
    Write-Host "Latest Rebuild  : $($payload.latest_rebuild.status) | ExitCode=$($payload.latest_rebuild.exit_code) | File=$($payload.latest_rebuild.file)"
    Write-Host "Latest Backup   : $($payload.latest_backup.status) | ExitCode=$($payload.latest_backup.exit_code) | File=$($payload.latest_backup.file)"
    Write-Host "Warnings        : $((@($payload.warnings)).Count)"
    Write-Host "Errors          : $((@($payload.errors)).Count)"
    Write-Host ""
    Write-Host "Task Summary" -ForegroundColor Cyan
    @($payload.tasks) | ForEach-Object {
        Write-Host "- $($_.name): state=$($_.state), exists=$($_.exists), lastResult=$($_.last_task_result)"
    }
}

$finishedAt = Get-Date
$duration = [math]::Round(($finishedAt - $startedAt).TotalSeconds, 2)
Write-LogLine "FinishedAt : $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
Write-LogLine "Duration   : $duration seconds"
Write-LogLine "ExitCode   : 0"

if (Test-Path $tempPy) {
    Remove-Item -LiteralPath $tempPy -Force -ErrorAction SilentlyContinue
}
