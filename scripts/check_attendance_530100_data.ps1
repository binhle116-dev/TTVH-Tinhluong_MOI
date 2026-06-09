param()

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\\Scripts\\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$logsDir = Join-Path $repoRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = Join-Path $logsDir "attendance_530100_check_$timestamp.log"
$tempScript = Join-Path $env:TEMP "attendance_530100_check_$timestamp.py"

@'
from __future__ import annotations

import json
import sys
from pathlib import Path

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.repositories.attendance_530100_repository import (
    MAX_ATTENDANCE_530100_BACKUPS,
    attendance_530100_archived_legacy_dir,
    attendance_530100_backup_dir,
    attendance_530100_legacy_archive_dir,
    attendance_530100_legacy_storage_path,
    attendance_530100_storage_path,
    load_attendance_530100_payload,
)


def latest_path(paths):
    if not paths:
        return None
    return max(paths, key=lambda path: path.stat().st_mtime)


payload = load_attendance_530100_payload()
storage = attendance_530100_storage_path()
legacy = attendance_530100_legacy_storage_path()
backup_dir = attendance_530100_backup_dir()
legacy_archive_dir = attendance_530100_legacy_archive_dir()
archived_dir = attendance_530100_archived_legacy_dir()
backups = sorted(backup_dir.glob("attendance_530100_*.json"))
legacy_archives = sorted(legacy_archive_dir.glob("attendance_530100_legacy_*.json"))
legacy_moved = sorted(archived_dir.glob("attendance_530100_legacy_*.json"))
latest_backup = latest_path(backups)
latest_legacy_archive = latest_path(legacy_archives or legacy_moved)
months = payload.get("months") or {}

warnings = []
if not storage.exists():
    warnings.append("Storage moi khong ton tai.")
if legacy.exists():
    warnings.append("Legacy file van con ton tai, chua archive.")
if len(backups) > MAX_ATTENDANCE_530100_BACKUPS:
    warnings.append("So backup vuot qua nguong giu lai.")

month_lines = []
for month_key, record in sorted(months.items()):
    rows = list((record or {}).get("rows") or [])
    severe_errors = sum(1 for row in rows if row.get("valid_status") == "ERROR")
    if str(record.get("status")) == "LOCKED" and severe_errors > 0:
        warnings.append(f"Thang {month_key} dang LOCKED nhung con {severe_errors} dong ERROR.")
    month_lines.append(
        {
            "month": month_key,
            "status": record.get("status"),
            "rows": len(rows),
            "errors": severe_errors,
            "updated_at": record.get("updated_at"),
        }
    )

print(f"StorageExists        : {storage.exists()}")
print(f"StoragePath          : {storage}")
print(f"LegacyExists         : {legacy.exists()}")
print(f"LegacyPath           : {legacy}")
print(f"LegacyArchived       : {bool(legacy_archives or legacy_moved)}")
print(f"LegacyArchiveLatest  : {latest_legacy_archive if latest_legacy_archive else '-'}")
print(f"BackupCount          : {len(backups)}")
print(f"BackupLatest         : {latest_backup if latest_backup else '-'}")
print(f"BackupKeepMax        : {MAX_ATTENDANCE_530100_BACKUPS}")
print(f"MonthCount           : {len(month_lines)}")
for item in month_lines:
    print(
        "Month                : {month} | Status={status} | Rows={rows} | Errors={errors} | UpdatedAt={updated}".format(
            month=item["month"],
            status=item["status"],
            rows=item["rows"],
            errors=item["errors"],
            updated=item["updated_at"],
        )
    )
if warnings:
    print("Warnings             :")
    for item in warnings:
        print(f"- {item}")
else:
    print("Warnings             : NONE")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")) | Set-Content -LiteralPath $tempScript -Encoding UTF8

$oldErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $pythonExe $tempScript 2>&1 | Tee-Object -FilePath $logPath | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    $ErrorActionPreference = $oldErrorActionPreference
    Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
}

Write-Host "Log: $logPath"
