param(
    [string]$Month = "2026-06",
    [switch]$ExportExcelCheck
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$logsDir = Join-Path $repoRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
$uniqueId = [guid]::NewGuid().ToString("N")
$logPath = Join-Path $logsDir "attendance_530100_allocation_comparison_check_${timestamp}_$uniqueId.log"
$tempScript = Join-Path $env:TEMP "attendance_530100_allocation_comparison_check_${timestamp}_$uniqueId.py"

@'
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from openpyxl import load_workbook

from webapp.services.attendance_wage_allocation_comparison_service import (
    build_attendance_wage_allocation_comparison,
    export_attendance_wage_allocation_comparison,
)

month = "MONTH_PLACEHOLDER"
export_excel_check = "EXPORT_CHECK_PLACEHOLDER" == "1"

payload = build_attendance_wage_allocation_comparison(month)
summary = payload.get("summary") or {}
recommendation = payload.get("recommendation") or {}
readiness = payload.get("readiness") or {}

export_ok = False
export_sheets = []
export_error = None

if export_excel_check:
    try:
        export_path = export_attendance_wage_allocation_comparison(month)
        workbook = load_workbook(export_path)
        export_sheets = workbook.sheetnames
        export_ok = True
        Path(export_path).unlink(missing_ok=True)
        export_path.parent.rmdir()
    except Exception as exc:
        export_error = str(exc)

print(f"Month                : {payload.get('month')}")
print(f"OfficeCode           : {payload.get('office_code')}")
print(f"EmployeeCount        : {summary.get('employee_count')}")
print(f"TotalAmount          : {summary.get('total_amount')}")
print(f"A1Total              : {summary.get('a1_total')}")
print(f"A2Total              : {summary.get('a2_total')}")
print(f"A1RoundingDifference : {summary.get('a1_rounding_difference')}")
print(f"A2RoundingDifference : {summary.get('a2_rounding_difference')}")
print(f"ChangedEmployees     : {summary.get('employees_changed_count')}")
print(f"RecommendationStatus : {recommendation.get('recommendation_status')}")
print(f"RecommendedMethod    : {recommendation.get('recommended_method')}")
print(f"RecommendationMsg    : {recommendation.get('message')}")
print(f"ReadyForReview       : {readiness.get('ready_for_review')}")
print(f"MonthStatus          : {readiness.get('month_status')}")
print(f"ReconciliationReady  : {readiness.get('reconciliation_ready')}")
print(f"PreviewFormulaStatus : {readiness.get('preview_formula_status')}")
print(f"WarningCount         : {len(payload.get('warnings') or [])}")
print(f"ExportCheck          : {'OK' if export_ok else ('SKIPPED' if not export_excel_check else 'FAILED')}")
if export_sheets:
    print(f"ExportSheets         : {', '.join(export_sheets)}")
if export_error:
    print(f"ExportError          : {export_error}")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month).Replace("EXPORT_CHECK_PLACEHOLDER", $(if ($ExportExcelCheck) { "1" } else { "0" })) | Set-Content -LiteralPath $tempScript -Encoding UTF8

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
