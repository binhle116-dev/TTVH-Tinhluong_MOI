param(
    [string]$Month = "2026-06",
    [string]$OutputDir = ""
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

if (-not $OutputDir) {
    $OutputDir = Join-Path $repoRoot ("exports\\attendance_530100_reconciliation_template\\{0}" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
}

$tempScript = Join-Path $env:TEMP ("attendance_530100_reconciliation_template_export_{0}.py" -f (Get-Date -Format "yyyyMMdd_HHmmss_fff"))
@'
from __future__ import annotations

import csv
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.attendance_wage_preview_service import build_reconciliation_template


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column) for column in columns})


month = "MONTH_PLACEHOLDER"
output_dir = Path(r"OUTPUT_DIR_PLACEHOLDER")
output_dir.mkdir(parents=True, exist_ok=True)

template = build_reconciliation_template(month)
write_csv(
    output_dir / "attendance_only_to_classify.csv",
    template["attendance_only_rows"],
    [
        "employee_key",
        "employee_code",
        "employee_name",
        "shift_count",
        "coefficient_sum",
        "auto_classification",
        "manual_classification",
        "manual_note",
        "exclude_from_formula_preview",
    ],
)
write_csv(
    output_dir / "payroll_only_to_classify.csv",
    template["payroll_only_rows"],
    [
        "employee_key",
        "employee_code",
        "employee_name",
        "wage_current_amount",
        "auto_classification",
        "manual_classification",
        "manual_note",
        "exclude_from_formula_preview",
    ],
)
write_csv(
    output_dir / "unallocated_to_classify.csv",
    template["unallocated_rows"],
    [
        "process_key",
        "process_code",
        "process_name",
        "amount",
        "auto_classification",
        "manual_classification",
        "manual_note",
        "exclude_from_formula_preview",
    ],
)

print(f"Month      : {template['month']}")
print(f"OutputDir  : {output_dir}")
print(f"AttendCsv  : {output_dir / 'attendance_only_to_classify.csv'}")
print(f"PayrollCsv : {output_dir / 'payroll_only_to_classify.csv'}")
print(f"UnallocCsv : {output_dir / 'unallocated_to_classify.csv'}")
print(f"RulesPath  : {template['rules_path']}")
print("Status     : SUCCESS")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month).Replace("OUTPUT_DIR_PLACEHOLDER", $OutputDir.Replace("\", "\\")) | Set-Content -LiteralPath $tempScript -Encoding UTF8

try {
    & $pythonExe $tempScript
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
}
