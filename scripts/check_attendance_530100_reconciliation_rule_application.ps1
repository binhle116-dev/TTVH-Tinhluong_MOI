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

$tempScript = Join-Path $env:TEMP ("attendance_530100_rule_application_" + [guid]::NewGuid().ToString("N") + ".py")

@'
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.attendance_wage_preview_service import build_attendance_wage_preview

month = "MONTH_PLACEHOLDER"
payload = build_attendance_wage_preview(month)
summary = payload.get("summary") or {}
attendance_only_rows = payload.get("attendance_only_employees") or []
unallocated_rows = payload.get("unallocated_rows") or []

print(f"Month                    : {payload.get('month')}")
print(f"RulesPath                : {payload.get('reconciliation_rules_path')}")
print(f"AttendanceOnlyRows       : {len(attendance_only_rows)}")
print(f"AttendanceOnlyRuleMatched: {summary.get('attendance_only_rule_matched_count')}")
print(f"AttendanceOnlyRuleMissing: {summary.get('attendance_only_rule_missing_count')}")
print(f"AttendanceOnlyNeedsReview: {summary.get('attendance_only_needs_review_count')}")
print(f"UnallocatedRows          : {len(unallocated_rows)}")
print(f"UnallocatedRuleMatched   : {summary.get('unallocated_rule_matched_count')}")
print(f"UnallocatedRuleMissing   : {summary.get('unallocated_rule_missing_count')}")
print(f"UnallocatedNeedsReview   : {summary.get('unallocated_needs_review_count')}")

def print_detail(row_type: str, rows: list[dict]) -> None:
    if not rows:
        print(f"{row_type}Details            : NONE")
        return
    print(f"{row_type}Details            :")
    for row in rows:
        row_key = row.get("employee_key") or row.get("process_key") or row.get("process_code") or "-"
        candidate_keys = row.get("candidate_rule_keys") or []
        print(
            "  - "
            f"type={row_type} | "
            f"row_key={row_key} | "
            f"candidate_keys={'; '.join(str(item) for item in candidate_keys) or '-'} | "
            f"rule_key_matched={row.get('rule_key_matched') or 'null'} | "
            f"classification={row.get('classification') or 'UNKNOWN'} | "
            f"classification_source={row.get('classification_source') or '-'} | "
            f"note_exists={bool((row.get('manual_note') or row.get('note') or '').strip())} | "
            f"exclude_from_formula_preview={row.get('exclude_from_formula_preview')} | "
            f"needs_review={row.get('needs_review')}"
        )

print_detail("AttendanceOnly", attendance_only_rows)
print_detail("Unallocated", unallocated_rows)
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
