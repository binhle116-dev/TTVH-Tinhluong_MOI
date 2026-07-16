param(
    [string]$Month = "2026-06",
    [switch]$Force
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

$configDir = Join-Path $repoRoot "config"
New-Item -ItemType Directory -Force -Path $configDir | Out-Null
$rulesPath = Join-Path $configDir "attendance_530100_reconciliation_rules.json"
if ((Test-Path $rulesPath) -and (-not $Force)) {
    Write-Host "Rule file da ton tai: $rulesPath"
    Write-Host "Dung -Force neu muon tao lai."
    exit 0
}

$tempScript = Join-Path $env:TEMP ("attendance_530100_reconciliation_rules_init_{0}.py" -f (Get-Date -Format "yyyyMMdd_HHmmss_fff"))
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

from webapp.services.attendance_wage_preview_service import build_attendance_wage_preview

month = "MONTH_PLACEHOLDER"
rules_path = Path(r"RULES_PATH_PLACEHOLDER")
payload = build_attendance_wage_preview(month)

rules = {
    "payroll_only_classification": {},
    "unallocated_classification": {},
}

for row in payload.get("payroll_only_employees") or []:
    rules["payroll_only_classification"][row.get("employee_key") or ""] = {
        "classification": "UNKNOWN",
        "note": "",
        "exclude_from_formula_preview": False,
    }

for row in payload.get("unallocated_rows") or []:
    rules["unallocated_classification"][row.get("process_code") or ""] = {
        "classification": "UNKNOWN",
        "note": "",
        "exclude_from_formula_preview": False,
    }

rules_path.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Month      : {payload.get('month')}")
print(f"RulesPath  : {rules_path}")
print(f"PayrollOnly: {len(payload.get('payroll_only_employees') or [])}")
print(f"Unallocated: {len(payload.get('unallocated_rows') or [])}")
print("Status     : SUCCESS")
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("MONTH_PLACEHOLDER", $Month).Replace("RULES_PATH_PLACEHOLDER", $rulesPath.Replace("\", "\\")) | Set-Content -LiteralPath $tempScript -Encoding UTF8

try {
    & $pythonExe $tempScript
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
}
