param(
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
$tempScript = Join-Path $env:TEMP ("pricing_diag_{0}.py" -f $timestamp)
$exportDir = $null
if ($ExportCsv) {
    $exportDir = Join-Path $repoRoot ("exports\pricing_khaithac_diagnostics\{0}" -f $timestamp)
}

@'
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

repo_root = Path(os.environ["PRICING_DIAG_REPO_ROOT"])
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from webapp.services.pricing_diagnostics_service import build_pricing_diagnostics

payload = build_pricing_diagnostics(office_code=os.environ["PRICING_DIAG_OFFICE_CODE"])

print(f"OfficeCode            : {payload.get('office_code')}")
print(f"WarehouseEnabled      : {payload.get('warehouse_enabled')}")
print(f"PricingSourceStatus   : {payload.get('pricing_source_status')}")
print(f"PricingTableExists    : {payload.get('pricing_table_exists')}")
print(f"PricingRowCount       : {payload.get('pricing_row_count')}")
print(f"WarehousePricingRows  : {payload.get('warehouse_pricing_row_count')}")
print(f"PricingOfficeCount    : {payload.get('pricing_office_count')}")
print(f"PricingProcessCount   : {payload.get('pricing_process_count')}")
print(f"PricingForOfficeCount : {payload.get('pricing_for_office_count')}")
print(f"ZeroUnitPriceCount    : {payload.get('zero_unit_price_count')}")
print(f"NonZeroUnitPriceCount : {payload.get('nonzero_unit_price_count')}")
print(f"PricingSource         : {payload.get('pricing_payload_source')}")
print(f"PricingFile           : {payload.get('pricing_payload_file')}")
print("Warnings              :")
for item in payload.get("warnings") or []:
    print(f"  - {item}")
print("SampleRows            :")
for row in payload.get("sample_pricing_rows") or []:
    print(f"  - {row}")

export_dir_text = os.environ.get("PRICING_DIAG_EXPORT_DIR", "")
if export_dir_text:
    export_dir = Path(export_dir_text)
    export_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(payload.get("pricing_rows") or []).to_csv(export_dir / "pricing_rows.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([payload.get("pricing_for_office") or {}]).to_csv(export_dir / "pricing_for_office.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([{"warning": item} for item in (payload.get("warnings") or [])]).to_csv(export_dir / "pricing_warnings.csv", index=False, encoding="utf-8-sig")
    print(f"ExportDir             : {export_dir}")
'@ | Set-Content -LiteralPath $tempScript -Encoding UTF8

$env:PRICING_DIAG_REPO_ROOT = $repoRoot
$env:PRICING_DIAG_OFFICE_CODE = $OfficeCode
if ($exportDir) {
    $env:PRICING_DIAG_EXPORT_DIR = $exportDir
} else {
    Remove-Item Env:PRICING_DIAG_EXPORT_DIR -ErrorAction SilentlyContinue
}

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
    Remove-Item Env:PRICING_DIAG_REPO_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:PRICING_DIAG_OFFICE_CODE -ErrorAction SilentlyContinue
    Remove-Item Env:PRICING_DIAG_EXPORT_DIR -ErrorAction SilentlyContinue
}
