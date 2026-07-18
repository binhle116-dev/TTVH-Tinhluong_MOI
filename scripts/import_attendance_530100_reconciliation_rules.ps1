param(
    [string]$AttendanceOnlyCsv = "",
    [string]$PayrollOnlyCsv = "",
    [string]$UnallocatedCsv = "",
    [string]$RulesPath = "config/attendance_530100_reconciliation_rules.json",
    [switch]$DryRun,
    [switch]$Force
)

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Khong tim thay $pythonExe"
    exit 1
}

if (-not $AttendanceOnlyCsv -and -not $PayrollOnlyCsv -and -not $UnallocatedCsv) {
    Write-Host "Can truyen -AttendanceOnlyCsv hoac -PayrollOnlyCsv hoac -UnallocatedCsv"
    exit 1
}

$resolvedRulesPath = if ([System.IO.Path]::IsPathRooted($RulesPath)) { $RulesPath } else { Join-Path $repoRoot $RulesPath }
$rulesDir = Split-Path -Parent $resolvedRulesPath
New-Item -ItemType Directory -Force -Path $rulesDir | Out-Null

$backupDir = Join-Path $repoRoot "config\\backups"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

$tempScript = Join-Path $env:TEMP ("attendance_530100_reconciliation_import_{0}.py" -f (Get-Date -Format "yyyyMMdd_HHmmss_fff"))
@'
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(r"REPO_ROOT_PLACEHOLDER")
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.attendance_wage_preview_service import (
    build_rules_payload_from_template_rows,
    validate_reconciliation_rules_payload,
)


def read_csv_rows(path_text: str) -> list[dict]:
    if not path_text:
        return []
    path = Path(path_text)
    if not path.exists():
        raise FileNotFoundError(f"Khong tim thay file CSV: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


payroll_csv = r"PAYROLL_CSV_PLACEHOLDER"
attendance_only_csv = r"ATTENDANCE_ONLY_CSV_PLACEHOLDER"
unallocated_csv = r"UNALLOCATED_CSV_PLACEHOLDER"
rules_path = Path(r"RULES_PATH_PLACEHOLDER")
dry_run = DRY_RUN_PLACEHOLDER
force_write = FORCE_PLACEHOLDER

attendance_only_rows = read_csv_rows(attendance_only_csv)
payroll_rows = read_csv_rows(payroll_csv)
unallocated_rows = read_csv_rows(unallocated_csv)
rules_payload = build_rules_payload_from_template_rows(attendance_only_rows, payroll_rows, unallocated_rows)
validation = validate_reconciliation_rules_payload(rules_payload)

print(f"RulesPath            : {rules_path}")
print(f"AttendanceOnlyRows   : {len(attendance_only_rows)}")
print(f"PayrollRows          : {len(payroll_rows)}")
print(f"UnallocatedRows      : {len(unallocated_rows)}")
print(f"DryRun               : {dry_run}")
print(f"Valid                : {validation['valid']}")
if validation["errors"]:
    print("Errors               :")
    for item in validation["errors"]:
        print(f"  - {item}")
    raise SystemExit(1)

if dry_run:
    print("Status               : DRY_RUN_OK")
    raise SystemExit(0)

if rules_path.exists() and not force_write:
    print("Status               : BLOCKED")
    print("Message              : Rule file da ton tai. Dung -Force neu muon ghi de.")
    raise SystemExit(2)

print(json.dumps(rules_payload, ensure_ascii=False, indent=2))
'@.Replace("REPO_ROOT_PLACEHOLDER", $repoRoot.Replace("\", "\\")).Replace("ATTENDANCE_ONLY_CSV_PLACEHOLDER", $AttendanceOnlyCsv).Replace("PAYROLL_CSV_PLACEHOLDER", $PayrollOnlyCsv).Replace("UNALLOCATED_CSV_PLACEHOLDER", $UnallocatedCsv).Replace("RULES_PATH_PLACEHOLDER", $resolvedRulesPath.Replace("\", "\\")).Replace("DRY_RUN_PLACEHOLDER", ($(if ($DryRun) { "True" } else { "False" }))).Replace("FORCE_PLACEHOLDER", ($(if ($Force) { "True" } else { "False" }))) | Set-Content -LiteralPath $tempScript -Encoding UTF8

$jsonOutput = $null
try {
    $jsonOutput = & $pythonExe $tempScript
    $exitCode = $LASTEXITCODE
    if ($exitCode -eq 1) {
        $jsonOutput | ForEach-Object { Write-Host $_ }
        exit 1
    }
    if ($exitCode -eq 2) {
        $jsonOutput | ForEach-Object { Write-Host $_ }
        exit 0
    }
    if ($exitCode -ne 0) {
        $jsonOutput | ForEach-Object { Write-Host $_ }
        exit $exitCode
    }
} finally {
    Remove-Item -LiteralPath $tempScript -Force -ErrorAction SilentlyContinue
}

if ($DryRun) {
    $jsonOutput | ForEach-Object { Write-Host $_ }
    exit 0
}

$lines = @($jsonOutput)
$jsonStart = ($lines | Select-String '^\{').LineNumber | Select-Object -First 1
if (-not $jsonStart) {
    $lines | ForEach-Object { Write-Host $_ }
    Write-Host "Khong doc duoc JSON output de ghi file."
    exit 1
}

$infoLines = $lines[0..($jsonStart - 2)]
$jsonLines = $lines[($jsonStart - 1)..($lines.Count - 1)]
$infoLines | ForEach-Object { Write-Host $_ }

if (Test-Path $resolvedRulesPath) {
    $backupPath = Join-Path $backupDir ("attendance_530100_reconciliation_rules_{0}.json" -f (Get-Date -Format "yyyyMMdd_HHmmssfff"))
    Copy-Item -LiteralPath $resolvedRulesPath -Destination $backupPath -Force
    Write-Host "BackupPath           : $backupPath"
}

$jsonText = ($jsonLines -join [Environment]::NewLine)
Set-Content -LiteralPath $resolvedRulesPath -Value $jsonText -Encoding UTF8
Write-Host "Status               : SUCCESS"
Write-Host "RulesWritten         : $resolvedRulesPath"
