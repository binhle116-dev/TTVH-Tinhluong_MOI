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

$logsDir = Join-Path $repoRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
$logPath = Join-Path $logsDir "attendance_530100_wage_reconciliation_$timestamp.log"
$tempScript = Join-Path $env:TEMP "attendance_530100_wage_reconciliation_$timestamp.py"

@'
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.attendance_wage_preview_service import build_attendance_wage_preview


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            normalized = {}
            for key in columns:
                value = row.get(key)
                if isinstance(value, (list, tuple)):
                    normalized[key] = ", ".join(str(item) for item in value)
                else:
                    normalized[key] = value
            writer.writerow(normalized)


month = "MONTH_PLACEHOLDER"
export_csv = EXPORT_FLAG_PLACEHOLDER

payload = build_attendance_wage_preview(month)
summary = payload.get("summary") or {}
rows = payload.get("rows") or []
attendance_only = payload.get("attendance_only_employees") or []
payroll_only = payload.get("payroll_only_employees") or []
unallocated_rows = payload.get("unallocated_rows") or []
warnings = payload.get("warning_items") or []
matched_rows = [row for row in rows if row.get("attendance_status") == "MATCHED"]

print(f"Month                  : {payload.get('month')}")
print(f"OfficeCode             : {payload.get('office_code')}")
print(f"MonthStatus            : {payload.get('month_status')}")
print(f"MatchedEmployees       : {summary.get('matched_employee_count')}")
print(f"AttendanceOnlyEmployees: {summary.get('attendance_only_count')}")
print(f"AttendanceOnlyRuleMatched : {summary.get('attendance_only_rule_matched_count')}")
print(f"AttendanceOnlyRuleMissing : {summary.get('attendance_only_rule_missing_count')}")
print(f"AttendanceOnlyExcluded : {summary.get('attendance_only_excluded_count')}")
print(f"AttendanceOnlyNeedsReview : {summary.get('attendance_only_needs_review_count')}")
print(f"PayrollOnlyEmployees   : {summary.get('payroll_only_count')}")
print(f"PayrollOnlyRuleMatched : {summary.get('payroll_only_rule_matched_count')}")
print(f"PayrollOnlyRuleMissing : {summary.get('payroll_only_rule_missing_count')}")
print(f"UnallocatedRows        : {summary.get('unallocated_count')}")
print(f"UnallocatedRuleMatched : {summary.get('unallocated_rule_matched_count')}")
print(f"UnallocatedRuleMissing : {summary.get('unallocated_rule_missing_count')}")
print(f"PayrollOnlyExcluded    : {summary.get('payroll_only_excluded_count')}")
print(f"PayrollOnlyNeedsReview : {summary.get('payroll_only_needs_review_count')}")
print(f"UnallocatedExcluded    : {summary.get('unallocated_excluded_count')}")
print(f"UnallocatedNeedsReview : {summary.get('unallocated_needs_review_count')}")
print(f"ReconciliationReady    : {summary.get('reconciliation_ready')}")
print(f"WarningCount           : {summary.get('warning_count')}")
print(f"ErrorCount             : {summary.get('error_count')}")
print(f"PreviewFormulaStatus   : {summary.get('preview_formula_status')}")
print(f"RulesPath              : {payload.get('reconciliation_rules_path')}")

if payroll_only:
    print("PayrollOnlyDetails     :")
    for row in payroll_only[:10]:
        print(
            f"  - {row.get('employee_code') or '-'} | "
            f"{row.get('employee_name') or '-'} | "
            f"{row.get('classification') or 'UNKNOWN'} | "
            f"{row.get('wage_current_amount') or 0}"
        )

if attendance_only:
    print("AttendanceOnlyDetails  :")
    for row in attendance_only[:10]:
        print(
            f"  - {row.get('employee_code') or '-'} | "
            f"{row.get('employee_name') or '-'} | "
            f"{row.get('classification') or 'UNKNOWN'} | "
            f"rule={row.get('rule_key_matched') or '-'} | "
            f"source={row.get('classification_source') or '-'} | "
            f"review={row.get('needs_review')} | "
            f"{row.get('shift_count') or 0} ca"
        )

if unallocated_rows:
    print("UnallocatedDetails     :")
    for row in unallocated_rows[:10]:
        print(
            f"  - {row.get('process_code') or '-'} | "
            f"{row.get('process_name') or '-'} | "
            f"rule={row.get('rule_key_matched') or '-'} | "
            f"source={row.get('classification_source') or '-'} | "
            f"review={row.get('needs_review')} | "
            f"{row.get('amount') or 0}"
        )

if warnings:
    print("Warnings               :")
    for row in warnings:
        print(f"  - {row.get('type')}: {row.get('description')} ({row.get('count')})")

if not summary.get("reconciliation_ready"):
    print("ReconciliationReasons  :")
    for reason in payload.get("reconciliation_reasons") or []:
        print(f"  - {reason}")
    print("NextSteps             :")
    print("  - Chay .\\scripts\\export_attendance_530100_reconciliation_template.ps1 -Month 2026-06")
    print("  - Dien attendance_only_to_classify.csv va unallocated_to_classify.csv")
    print("  - Chay .\\scripts\\import_attendance_530100_reconciliation_rules.ps1 -AttendanceOnlyCsv <...> -UnallocatedCsv <...> -DryRun")
    print("  - Chay import that voi -Force neu can ghi de file rule")
    print("  - Chay .\\scripts\\validate_attendance_530100_reconciliation_rules.ps1")
    print("  - Chay lai .\\scripts\\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06")
    print("  - Neu thang chua LOCKED, vao UI Cham cong 530100 va bam Khoa thang")

if export_csv:
    export_root = repo_root / "exports" / "attendance_530100_reconciliation"
    export_dir = export_root / datetime.now().strftime("%Y%m%d_%H%M%S")
    export_dir.mkdir(parents=True, exist_ok=True)

    write_csv(
        export_dir / "matched_employees.csv",
        matched_rows,
        [
            "employee_key",
            "employee_code",
            "employee_name",
            "attendance_status",
            "shift_count",
            "coefficient_sum",
            "wage_current_amount",
            "preview_note",
        ],
    )
    write_csv(
        export_dir / "attendance_only_employees.csv",
        attendance_only,
        [
            "employee_key",
            "employee_code",
            "employee_name",
            "shift_count",
            "coefficient_sum",
            "manual_classification",
            "manual_note",
            "exclude_from_formula_preview",
            "classification_source",
            "note",
            "rule_key_matched",
            "needs_review",
            "candidate_rule_keys",
        ],
    )
    write_csv(
        export_dir / "payroll_only_employees.csv",
        payroll_only,
        [
            "employee_key",
            "employee_code",
            "employee_name",
            "wage_current_amount",
            "payroll_processes",
            "classification",
            "manual_classification",
            "manual_note",
            "exclude_from_formula_preview",
            "classification_source",
            "note",
            "rule_key_matched",
            "needs_review",
            "candidate_rule_keys",
        ],
    )
    write_csv(
        export_dir / "unallocated_rows.csv",
        unallocated_rows,
        [
            "process_code",
            "process_name",
            "amount",
            "classification",
            "manual_classification",
            "manual_note",
            "exclude_from_formula_preview",
            "classification_source",
            "note",
            "rule_key_matched",
            "needs_review",
            "candidate_rule_keys",
        ],
    )
    write_csv(
        export_dir / "warnings.csv",
        warnings,
        ["type", "count", "description"],
    )
    print(f"ExportDir              : {export_dir}")
    print("ExportStatus           : SUCCESS")
else:
    print("ExportStatus           : SKIPPED")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month).Replace("EXPORT_FLAG_PLACEHOLDER", ($(if ($ExportCsv) { "True" } else { "False" }))) | Set-Content -LiteralPath $tempScript -Encoding UTF8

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
