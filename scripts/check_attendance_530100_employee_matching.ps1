param(
    [string]$Month = "2026-06",
    [switch]$ExportCsv
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$tempScript = Join-Path $env:TEMP "attendance_530100_employee_matching_$timestamp.py"
$exportDir = $null
if ($ExportCsv) {
    $exportDir = Join-Path $repoRoot ("exports\attendance_530100_employee_matching\{0}" -f $timestamp)
}

$exportDirLiteral = ""
if ($exportDir) {
    $exportDirLiteral = $exportDir.Replace("\", "\\")
}

@'
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.attendance_wage_preview_service import build_attendance_wage_preview

month = "MONTH_PLACEHOLDER"
export_dir_text = "EXPORT_DIR_PLACEHOLDER"
payload = build_attendance_wage_preview(month)
summary = payload.get("summary") or {}

print(f"Month                   : {payload.get('month')}")
print(f"AttendanceEmployeeCount : {summary.get('attendance_employee_count')}")
print(f"PayrollEmployeeCount    : {summary.get('payroll_employee_count')}")
print(f"MatchedEmployees        : {summary.get('matched_employee_count')}")
print(f"AttendanceOnlyEmployees : {summary.get('attendance_only_count')}")
print(f"PayrollOnlyEmployees    : {summary.get('payroll_only_count')}")
print(f"UnallocatedRows         : {summary.get('unallocated_count')}")
print(f"PayrollSourceStatus     : {summary.get('payroll_source_status')}")
print(f"PossibleMatches         : {summary.get('possible_match_count')}")
print(f"ManualMatchesApplied    : {summary.get('manual_matches_applied_count')}")

if export_dir_text:
    export_dir = Path(export_dir_text)
    export_dir.mkdir(parents=True, exist_ok=True)
    exports = {
        "attendance_keys.csv": payload.get("attendance_keys") or [],
        "payroll_keys.csv": payload.get("payroll_keys") or [],
        "matched_keys.csv": payload.get("matched_keys") or [],
        "attendance_only_keys.csv": payload.get("attendance_only_keys") or [],
        "payroll_only_keys.csv": payload.get("payroll_only_keys") or [],
        "possible_matches.csv": payload.get("possible_matches") or [],
    }
    for filename, rows in exports.items():
        pd.DataFrame(rows).to_csv(export_dir / filename, index=False, encoding="utf-8-sig")
    print(f"ExportDir               : {export_dir}")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month).Replace("EXPORT_DIR_PLACEHOLDER", $exportDirLiteral) | Set-Content -LiteralPath $tempScript -Encoding UTF8

$oldErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $pythonExe $tempScript 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    $ErrorActionPreference = $oldErrorActionPreference
    Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
}
