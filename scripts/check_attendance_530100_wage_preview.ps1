param(
    [string]$Month = "2026-06",
    [string]$AllocationMethod = "A1_COEFFICIENT_WEIGHTED"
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
$logPath = Join-Path $logsDir "attendance_530100_wage_preview_check_${timestamp}_$uniqueId.log"
$tempScript = Join-Path $env:TEMP "attendance_530100_wage_preview_check_${timestamp}_$uniqueId.py"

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

from webapp.services.attendance_wage_preview_service import build_attendance_wage_preview, export_attendance_wage_preview

month = "MONTH_PLACEHOLDER"
allocation_method = "ALLOCATION_METHOD_PLACEHOLDER"
payload = build_attendance_wage_preview(month, allocation_method=allocation_method)
summary = payload.get("summary") or {}

export_ok = False
export_sheets = []
export_error = None
try:
    export_path = export_attendance_wage_preview(month, allocation_method=allocation_method)
    workbook = load_workbook(export_path)
    export_sheets = workbook.sheetnames
    export_ok = True
    Path(export_path).unlink(missing_ok=True)
except Exception as exc:
    export_error = str(exc)

print(f"Month                : {payload.get('month')}")
print(f"OfficeCode           : {payload.get('office_code')}")
print(f"MonthStatus          : {payload.get('month_status')}")
print(f"AllocationMethod     : {payload.get('allocation_method')}")
print(f"AttendanceRows       : {summary.get('attendance_row_count')}")
print(f"PreviewRows          : {len(payload.get('rows') or [])}")
print(f"MatchedEmployees     : {summary.get('matched_employee_count')}")
print(f"AttendanceOnlyEmployees : {summary.get('attendance_only_count')}")
print(f"PayrollOnlyEmployees : {summary.get('payroll_only_count')}")
print(f"UnallocatedRows      : {summary.get('unallocated_count')}")
print(f"WarningCount         : {summary.get('warning_count')}")
print(f"ErrorCount           : {summary.get('error_count')}")
print(f"PreviewFormulaStatus : {summary.get('preview_formula_status')}")
print(f"AllocationStatus     : {summary.get('allocation_status')}")
print(f"AllocationTotal      : {summary.get('allocation_total_amount')}")
print(f"AllocatedPreviewTotal: {summary.get('allocation_allocated_total')}")
print(f"AllocationEmployees  : {summary.get('allocation_employee_count')}")
print(f"RoundingDifference   : {summary.get('allocation_rounding_difference')}")
print(f"AllocationWarnings   : {summary.get('allocation_warning_count')}")
print(f"GeneratedAt          : {payload.get('generated_at')}")
print(f"ExportCheck          : {'OK' if export_ok else 'FAILED'}")
if export_ok:
    print(f"ExportSheets         : {', '.join(export_sheets)}")
else:
    print(f"ExportError          : {export_error}")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month).Replace("ALLOCATION_METHOD_PLACEHOLDER", $AllocationMethod) | Set-Content -LiteralPath $tempScript -Encoding UTF8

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
