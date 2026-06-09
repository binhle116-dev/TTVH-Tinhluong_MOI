param(
    [switch]$DryRun,
    [switch]$Force
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$legacyPath = Join-Path $repoRoot "temp\attendance_530100\attendance_530100.json"
$storagePath = Join-Path $repoRoot "data\app_data\attendance_530100\attendance_530100.json"
$archiveDir = Join-Path $repoRoot "data\app_data\attendance_530100\legacy_archive"
$legacyArchivedDir = Join-Path $repoRoot "temp\attendance_530100\archived"
$logsDir = Join-Path $repoRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss_ffffff"
$logPath = Join-Path $logsDir "attendance_530100_archive_$timestamp.log"

function Write-LogLine {
    param([string]$Message)
    $Message | Tee-Object -FilePath $logPath -Append | ForEach-Object { Write-Host $_ }
}

Write-LogLine "Archive legacy attendance 530100"
Write-LogLine "LegacyPath : $legacyPath"
Write-LogLine "StoragePath: $storagePath"
Write-LogLine "DryRun     : $DryRun"

if (-not (Test-Path $legacyPath)) {
    Write-LogLine "Status     : SKIP"
    Write-LogLine "Message    : Legacy file khong ton tai."
    exit 0
}

if (-not (Test-Path $storagePath)) {
    Write-LogLine "Status     : FAILED"
    Write-LogLine "Message    : Storage moi khong ton tai, khong duoc archive legacy."
    exit 1
}

$pythonExe = Join-Path $repoRoot ".venv\\Scripts\\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-LogLine "Status     : FAILED"
    Write-LogLine "Message    : Khong tim thay python trong .venv."
    exit 1
}

$checkScript = Join-Path $env:TEMP "attendance_530100_archive_check_$timestamp.py"
@'
from __future__ import annotations

import json
import sys
from pathlib import Path

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

legacy_path = Path(r"LEGACY_PATH_PLACEHOLDER")
storage_path = Path(r"STORAGE_PATH_PLACEHOLDER")

legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
storage = json.loads(storage_path.read_text(encoding="utf-8"))

legacy_rows = list(legacy.get("rows") or [])
storage_months = storage.get("months") or {}
storage_rows = sum(len((record or {}).get("rows") or []) for record in storage_months.values())

print(f"LegacyRows  : {len(legacy_rows)}")
print(f"StorageRows : {storage_rows}")
print(f"Migrated    : {storage.get('migrated_from_legacy')}")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).
   Replace("LEGACY_PATH_PLACEHOLDER", $legacyPath.Replace("\", "\\")).
   Replace("STORAGE_PATH_PLACEHOLDER", $storagePath.Replace("\", "\\")) | Set-Content -LiteralPath $checkScript -Encoding UTF8

try {
    & $pythonExe $checkScript 2>&1 | Tee-Object -FilePath $logPath -Append | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        Write-LogLine "Status     : FAILED"
        Write-LogLine "Message    : Khong doc duoc payload legacy/storage."
        exit $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $checkScript -Force -ErrorAction SilentlyContinue
}

$archiveName = "attendance_530100_legacy_$timestamp.json"
$archivePath = Join-Path $archiveDir $archiveName
$movedLegacyPath = Join-Path $legacyArchivedDir $archiveName

Write-LogLine "ArchivePath : $archivePath"
Write-LogLine "MovedLegacy : $movedLegacyPath"

if ($DryRun) {
    Write-LogLine "Status     : DRYRUN"
    Write-LogLine "Message    : Chua copy va chua di chuyen file legacy."
    exit 0
}

if (-not $Force) {
    $confirmation = Read-Host "Archive legacy attendance 530100? (y/N)"
    if ($confirmation -notin @("y", "Y", "yes", "YES")) {
        Write-LogLine "Status     : CANCELLED"
        Write-LogLine "Message    : Nguoi dung huy archive."
        exit 0
    }
}

New-Item -ItemType Directory -Force -Path $archiveDir | Out-Null
New-Item -ItemType Directory -Force -Path $legacyArchivedDir | Out-Null

Copy-Item -LiteralPath $legacyPath -Destination $archivePath -Force
if (-not (Test-Path $archivePath)) {
    Write-LogLine "Status     : FAILED"
    Write-LogLine "Message    : Copy archive khong thanh cong, giu nguyen file legacy."
    exit 1
}

Move-Item -LiteralPath $legacyPath -Destination $movedLegacyPath -Force
Write-LogLine "Status     : SUCCESS"
Write-LogLine "Message    : Da archive legacy thanh cong."
Write-LogLine "Log        : $logPath"
