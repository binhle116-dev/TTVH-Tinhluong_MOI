param(
    [string]$RulesPath = "config/attendance_530100_reconciliation_rules.json"
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$resolvedRulesPath = if ([System.IO.Path]::IsPathRooted($RulesPath)) { $RulesPath } else { Join-Path $repoRoot $RulesPath }
$tempScript = Join-Path $env:TEMP ("attendance_530100_reconciliation_validate_{0}.py" -f (Get-Date -Format "yyyyMMdd_HHmmss_fff"))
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

from webapp.services.attendance_wage_preview_service import validate_reconciliation_rules_payload

rules_path = Path(r"RULES_PATH_PLACEHOLDER")
if not rules_path.exists():
    print(f"RulesPath  : {rules_path}")
    print("Status     : FAILED")
    print("Message    : Rule file khong ton tai.")
    raise SystemExit(1)

payload = json.loads(rules_path.read_text(encoding="utf-8-sig"))
result = validate_reconciliation_rules_payload(payload)
stats = result["stats"]

print(f"RulesPath  : {rules_path}")
print(f"AttendanceOnlyRules   : {stats['attendance_only_rule_count']}")
print(f"AttendanceOnlyUnknownCount : {stats['attendance_only_unknown_count']}")
print(f"AttendanceOnlyExcludeCount : {stats['attendance_only_exclude_count']}")
print(f"AttendanceOnlyMissingNoteCount : {stats['attendance_only_missing_note_count']}")
print(f"PayrollOnlyRules     : {stats['payroll_only_rule_count']}")
print(f"PayrollOnlyUnknownCount : {stats['payroll_only_unknown_count']}")
print(f"PayrollOnlyExcludeCount : {stats['payroll_only_exclude_count']}")
print(f"PayrollOnlyMissingNoteCount : {stats['payroll_only_missing_note_count']}")
print(f"UnallocatedRules     : {stats['unallocated_rule_count']}")
print(f"UnallocatedUnknownCount : {stats['unallocated_unknown_count']}")
print(f"UnallocatedExcludeCount : {stats['unallocated_exclude_count']}")
print(f"UnallocatedMissingNoteCount : {stats['unallocated_missing_note_count']}")
print(f"UnknownCount         : {stats['unknown_count']}")
print(f"ExcludeCount         : {stats['exclude_from_formula_preview_count']}")
print(f"MissingNoteCount     : {stats['missing_note_count']}")
print(f"Valid                : {result['valid']}")
if result["errors"]:
    print("Errors               :")
    for item in result["errors"]:
        print(f"  - {item}")
    raise SystemExit(1)
print("Status     : SUCCESS")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("RULES_PATH_PLACEHOLDER", $resolvedRulesPath.Replace("\", "\\")) | Set-Content -LiteralPath $tempScript -Encoding UTF8

try {
    & $pythonExe $tempScript
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
}
