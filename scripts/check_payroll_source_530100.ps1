param(
    [int]$Year = 2026,
    [int]$Month = 6,
    [string]$OfficeCode = "530100",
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
$tempScript = Join-Path $env:TEMP "payroll_source_diag_$timestamp.py"
$exportDir = $null
if ($ExportCsv) {
    $exportDir = Join-Path $repoRoot ("exports\payroll_source_diagnostics\{0}" -f $timestamp)
}
@'
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(os.environ["PAYROLL_DIAG_REPO_ROOT"])
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.payroll_source_diagnostics_service import build_payroll_source_diagnostics

payload = build_payroll_source_diagnostics(
    office_code=os.environ["PAYROLL_DIAG_OFFICE_CODE"],
    year=int(os.environ["PAYROLL_DIAG_YEAR"]),
    month=int(os.environ["PAYROLL_DIAG_MONTH"]),
)

print(f"OfficeCode           : {payload.get('office_code')}")
print(f"Year                 : {payload.get('year')}")
print(f"Month                : {payload.get('month')}")
print(f"SourceMode           : {payload.get('payroll_source_mode')}")
print(f"WarehouseEnabled     : {payload.get('warehouse_enabled')}")
print(f"PayrollSourceStatus  : {payload.get('status')}")
print(f"RawRows              : {payload.get('raw_row_count')}")
print(f"EmployeeRows         : {payload.get('employee_row_count')}")
print(f"UnallocatedRows      : {payload.get('unallocated_row_count')}")
print(f"ZeroAmountRows       : {payload.get('zero_amount_row_count')}")
print(f"NonZeroAmountRows    : {payload.get('nonzero_amount_row_count')}")
print(f"TotalAmount          : {payload.get('total_amount')}")
print(f"EmployeeTotalAmount  : {payload.get('employee_total_amount')}")
print(f"UnallocatedTotalAmount: {payload.get('unallocated_total_amount')}")
print(f"ProcessCount         : {payload.get('process_count')}")
print(f"EmployeeCount        : {payload.get('employee_count')}")
print(f"DateRangeUsed        : {payload.get('date_range_used')}")
print("Warnings             :")
for item in payload.get("warnings") or []:
    print(f"  - {item}")

export_dir_text = os.environ.get("PAYROLL_DIAG_EXPORT_DIR", "")
if export_dir_text:
    export_dir = Path(export_dir_text)
    export_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(payload.get("raw_rows") or []).to_csv(export_dir / "payroll_raw_rows.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(payload.get("employee_rows") or []).to_csv(export_dir / "payroll_employee_rows.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(payload.get("unallocated_rows") or []).to_csv(export_dir / "payroll_unallocated_rows.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([{"warning": item} for item in (payload.get("warnings") or [])]).to_csv(export_dir / "payroll_warnings.csv", index=False, encoding="utf-8-sig")
    print(f"ExportDir            : {export_dir}")
'@ | Set-Content -LiteralPath $tempScript -Encoding UTF8

$env:PAYROLL_DIAG_REPO_ROOT = $repoRoot
$env:PAYROLL_DIAG_OFFICE_CODE = $OfficeCode
$env:PAYROLL_DIAG_YEAR = [string]$Year
$env:PAYROLL_DIAG_MONTH = [string]$Month
if ($exportDir) {
    $env:PAYROLL_DIAG_EXPORT_DIR = $exportDir
} else {
    Remove-Item Env:PAYROLL_DIAG_EXPORT_DIR -ErrorAction SilentlyContinue
}

$oldErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $pythonExe $tempScript 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
    if ($ExportCsv -and $exportDir -and (Test-Path $exportDir)) {
        Write-Host "ExportDir            : $exportDir"
    }
} finally {
    $ErrorActionPreference = $oldErrorActionPreference
    if (Test-Path -LiteralPath $tempScript) {
        Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
    }
    Remove-Item Env:PAYROLL_DIAG_REPO_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:PAYROLL_DIAG_OFFICE_CODE -ErrorAction SilentlyContinue
    Remove-Item Env:PAYROLL_DIAG_YEAR -ErrorAction SilentlyContinue
    Remove-Item Env:PAYROLL_DIAG_MONTH -ErrorAction SilentlyContinue
    Remove-Item Env:PAYROLL_DIAG_EXPORT_DIR -ErrorAction SilentlyContinue
}
