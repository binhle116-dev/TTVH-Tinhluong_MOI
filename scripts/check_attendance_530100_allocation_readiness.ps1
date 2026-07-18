param(
    [string]$Month = "2026-06"
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$tempScript = Join-Path $env:TEMP ("attendance_530100_allocation_readiness_" + [guid]::NewGuid().ToString("N") + ".py")

@'
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.attendance_wage_allocation_comparison_service import build_attendance_wage_allocation_comparison

month = "MONTH_PLACEHOLDER"
payload = build_attendance_wage_allocation_comparison(month)
summary = payload.get("summary") or {}
readiness = payload.get("readiness") or {}

print(f"Month                    : {payload.get('month')}")
print(f"MonthStatus              : {readiness.get('month_status')}")
print(f"ReconciliationReady      : {readiness.get('reconciliation_ready')}")
print(f"PreviewFormulaStatus     : {readiness.get('preview_formula_status')}")
print(f"AllocationComparisonStatus: {readiness.get('allocation_comparison_status')}")
print(f"ReadyForReview           : {readiness.get('ready_for_review')}")
print(f"AttendanceOnlyCount      : {readiness.get('attendance_only_count')}")
print(f"AttendanceOnlyRuleMatched: {readiness.get('attendance_only_rule_matched_count')}")
print(f"AttendanceOnlyRuleMissing: {readiness.get('attendance_only_rule_missing_count')}")
print(f"AttendanceOnlyExcluded   : {readiness.get('attendance_only_excluded_count')}")
print(f"AttendanceOnlyNeedsReview: {readiness.get('attendance_only_needs_review_count')}")
print(f"PayrollOnlyCount         : {readiness.get('payroll_only_count')}")
print(f"PayrollOnlyRuleMatched   : {readiness.get('payroll_only_rule_matched_count')}")
print(f"PayrollOnlyRuleMissing   : {readiness.get('payroll_only_rule_missing_count')}")
print(f"UnallocatedCount         : {readiness.get('unallocated_count')}")
print(f"UnallocatedRuleMatched   : {readiness.get('unallocated_rule_matched_count')}")
print(f"UnallocatedRuleMissing   : {readiness.get('unallocated_rule_missing_count')}")
print(f"UnallocatedNeedsReview   : {readiness.get('unallocated_needs_review_count')}")
print("BlockingReasons          :")
for item in readiness.get("blocking_reasons") or ["NONE"]:
    print(f"  - {item}")
print("NextActions              :")
for item in readiness.get("next_actions") or ["NONE"]:
    print(f"  - {item}")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month) | Set-Content -LiteralPath $tempScript -Encoding UTF8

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
