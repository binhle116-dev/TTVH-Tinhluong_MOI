param(
    [int]$Year = 2026,
    [string]$OfficeCode = "530100"
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$tempScript = Join-Path $env:TEMP ("payroll_source_diag_range_{0}.py" -f (Get-Date -Format "yyyyMMdd_HHmmssfff"))

@'
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.payroll_source_diagnostics_service import build_payroll_source_diagnostics

office_code = "OFFICE_PLACEHOLDER"
year = YEAR_PLACEHOLDER
months = [5, 6, 7]

print("YearMonth | RawRows | EmployeeRows | UnallocatedRows | TotalAmount | EmployeeTotalAmount | PayrollSourceStatus")
for month in months:
    payload = build_payroll_source_diagnostics(office_code=office_code, year=year, month=month)
    print(
        f"{year:04d}-{month:02d} | "
        f"{payload.get('raw_row_count')} | "
        f"{payload.get('employee_row_count')} | "
        f"{payload.get('unallocated_row_count')} | "
        f"{payload.get('total_amount')} | "
        f"{payload.get('employee_total_amount')} | "
        f"{payload.get('status')}"
    )
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("OFFICE_PLACEHOLDER", $OfficeCode).Replace("YEAR_PLACEHOLDER", [string]$Year) | Set-Content -LiteralPath $tempScript -Encoding UTF8

$oldErrorActionPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = "Continue"
    & $pythonExe $tempScript 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    $ErrorActionPreference = $oldErrorActionPreference
    if (Test-Path -LiteralPath $tempScript) {
        Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
    }
}
