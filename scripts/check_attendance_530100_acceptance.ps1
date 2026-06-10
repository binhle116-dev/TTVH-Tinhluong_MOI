param(
    [string]$Month = "2026-06"
)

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
$logPath = Join-Path $logsDir "attendance_530100_acceptance_$timestamp.log"
$tempScript = Join-Path $env:TEMP "attendance_530100_acceptance_$timestamp.py"

@'
from __future__ import annotations

import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from openpyxl import load_workbook

from webapp.repositories.attendance_530100_repository import (
    attendance_530100_archived_legacy_dir,
    attendance_530100_backup_dir,
    attendance_530100_legacy_storage_path,
    attendance_530100_storage_path,
    load_attendance_530100_payload,
)
from webapp.services.attendance_530100_service import export_attendance_530100, get_attendance_530100_history, get_attendance_530100_status


def latest_path(paths):
    if not paths:
        return None
    return max(paths, key=lambda path: path.stat().st_mtime)


month = "MONTH_PLACEHOLDER"
payload = load_attendance_530100_payload()
storage = attendance_530100_storage_path()
legacy = attendance_530100_legacy_storage_path()
archived = attendance_530100_archived_legacy_dir()
backups = sorted(attendance_530100_backup_dir().glob("attendance_530100_*.json"))
latest_backup = latest_path(backups)
legacy_archived = bool(sorted(archived.glob("attendance_530100_legacy_*.json")))

status_payload = get_attendance_530100_status(month)
history_payload = get_attendance_530100_history(month)

export_ok = False
export_sheets = []
export_error = None
try:
    year_text, month_text = month.split("-", 1)
    export_path = export_attendance_530100(int(year_text), int(month_text))
    workbook = load_workbook(export_path)
    export_sheets = workbook.sheetnames
    export_ok = True
    Path(export_path).unlink(missing_ok=True)
except Exception as exc:
    export_error = str(exc)

latest_history = history_payload["rows"][0] if history_payload["rows"] else None

print(f"StorageExists        : {storage.exists()}")
print(f"LegacyExists         : {legacy.exists()}")
print(f"LegacyArchived       : {legacy_archived}")
print(f"BackupCount          : {len(backups)}")
print(f"LatestBackup         : {latest_backup if latest_backup else '-'}")
print(f"Month                : {month}")
print(f"MonthStatus          : {status_payload.get('status')}")
print(f"Rows                 : {status_payload.get('row_count')}")
print(f"Errors               : {status_payload.get('warning_count')}")
print(f"HistoryCount         : {history_payload.get('count')}")
if latest_history:
    print(f"LatestHistoryAction  : {latest_history.get('action')}")
    print(f"LatestHistoryAt      : {latest_history.get('timestamp')}")
    print(f"LatestHistoryReason  : {latest_history.get('reason') or '-'}")
else:
    print("LatestHistoryAction  : -")
    print("LatestHistoryAt      : -")
    print("LatestHistoryReason  : -")
print(f"ExportCheck          : {'OK' if export_ok else 'FAILED'}")
if export_ok:
    print(f"ExportSheets         : {', '.join(export_sheets)}")
else:
    print(f"ExportError          : {export_error}")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month) | Set-Content -LiteralPath $tempScript -Encoding UTF8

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
