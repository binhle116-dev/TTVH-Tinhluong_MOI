$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
Set-Location $repoRoot

$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Error "Khong tim thay Python virtualenv tai .venv\Scripts\python.exe"
}

$logsDir = Join-Path $repoRoot "logs"
if (-not (Test-Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir | Out-Null
}

$backupRoot = Join-Path $repoRoot "backups\operational"
if (-not (Test-Path $backupRoot)) {
    New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
}

$startedAt = Get-Date
$timestamp = $startedAt.ToString("yyyyMMdd_HHmmss")
$backupDir = Join-Path $backupRoot "backup_$timestamp"
$logPath = Join-Path $logsDir "backup_operational_$timestamp.log"
$manifestPath = Join-Path $backupDir "backup_manifest.json"
$warehouseCountsPath = Join-Path $backupDir "warehouse_table_counts.json"
$warehouseCountsScriptPath = Join-Path $backupDir "_warehouse_counts_export.py"

New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

$manifest = [ordered]@{
    backup_started_at = $startedAt.ToString("yyyy-MM-dd HH:mm:ss")
    repo_root = $repoRoot
    backup_dir = $backupDir
    status = "RUNNING"
    files = @()
    notes = @()
}

function Write-LogLine {
    param([string]$Message)
    $Message | Tee-Object -FilePath $logPath -Append
}

function Add-ManifestFile {
    param(
        [string]$RelativePath,
        [string]$DestinationPath
    )

    if (Test-Path $DestinationPath) {
        $item = Get-Item $DestinationPath
        $manifest.files += [ordered]@{
            path = $RelativePath
            size_bytes = $item.Length
        }
    }
}

function Copy-BackupItem {
    param(
        [string]$RelativePath
    )

    $sourcePath = Join-Path $repoRoot $RelativePath
    if (-not (Test-Path $sourcePath)) {
        $warning = "WARNING: Khong tim thay $RelativePath"
        Write-LogLine $warning
        $manifest.notes += $warning
        return
    }

    $destinationPath = Join-Path $backupDir $RelativePath
    $destinationParent = Split-Path -Parent $destinationPath
    if (-not (Test-Path $destinationParent)) {
        New-Item -ItemType Directory -Path $destinationParent -Force | Out-Null
    }

    $item = Get-Item $sourcePath
    if ($item.PSIsContainer) {
        Copy-Item -Path $sourcePath -Destination $destinationPath -Recurse -Force
        Get-ChildItem -Path $destinationPath -File -Recurse | ForEach-Object {
            $relative = $_.FullName.Substring($backupDir.Length + 1)
            Add-ManifestFile -RelativePath $relative -DestinationPath $_.FullName
        }
    } else {
        Copy-Item -Path $sourcePath -Destination $destinationPath -Force
        Add-ManifestFile -RelativePath $RelativePath -DestinationPath $destinationPath
    }
}

try {
    Write-LogLine "=== OPERATIONAL BACKUP START ==="
    Write-LogLine "StartedAt : $($startedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "RepoRoot  : $repoRoot"
    Write-LogLine "BackupDir : $backupDir"
    Write-LogLine "PythonExe : $pythonExe"
    Write-LogLine ""

    Copy-BackupItem -RelativePath ".env"
    Copy-BackupItem -RelativePath "docs"
    Copy-BackupItem -RelativePath "scripts"
    if (Test-Path (Join-Path $repoRoot "config")) {
        Copy-BackupItem -RelativePath "config"
    }
    if (Test-Path (Join-Path $repoRoot "webapp\config.json")) {
        Copy-BackupItem -RelativePath "webapp\config.json"
    }

    $warehouseTables = @(
        "meta.office",
        "meta.labor_directory",
        "meta.pricing_khaithac",
        "meta.pricing_collection",
        "meta.pricing_transport",
        "ops.production_item",
        "ops.transit_service",
        "ops.transit_route",
        "ops.transport_detail",
        "ops.collection_detail",
        "ops.delivery_detail",
        "mart.process_wage_month",
        "mart.employee_wage_month",
        "mart.employee_wage_process_month"
    )

    $tablesJson = ($warehouseTables | ConvertTo-Json -Compress)
    $countsScript = @"
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException

sys.path.insert(0, r'''$repoRoot''')

from webapp.config import WAREHOUSE_DB_NAME
from webapp.db import run_local_sql

tables = json.loads(r'''$tablesJson''')
output_path = Path(r'''$warehouseCountsPath''')
result = {
    "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
    "database": WAREHOUSE_DB_NAME,
    "status": "SUCCESS",
    "tables": [],
    "errors": [],
}

successful_tables = 0

for table_name in tables:
    try:
        count_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            f"SELECT COUNT(*) AS row_count FROM {table_name};",
            ["row_count"],
            timeout=60,
        )
        row_count = int(str(count_df.iloc[0]["row_count"])) if not count_df.empty else 0
        result["tables"].append({"table": table_name, "row_count": row_count})
        successful_tables += 1
    except HTTPException as exc:
        result["errors"].append({"table": table_name, "error": str(exc.detail)})
    except Exception as exc:
        result["errors"].append({"table": table_name, "error": str(exc)})

if result["errors"]:
    result["status"] = "WARNING" if successful_tables > 0 else "FAILED"

output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"warehouse counts export status: {result['status']}")
print(f"warehouse counts file: {output_path}")
"@
    Set-Content -Path $warehouseCountsScriptPath -Value $countsScript -Encoding UTF8

    Write-LogLine "Dang thu backup metadata warehouse..."
    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        & $pythonExe $warehouseCountsScriptPath 2>&1 | ForEach-Object { Write-LogLine "$_" }
        $warehouseExitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }

    if ($warehouseExitCode -ne 0 -or -not (Test-Path $warehouseCountsPath)) {
        $warning = "WARNING: Khong the tao warehouse_table_counts.json. Kiem tra warehouse SQL runtime neu can backup DB."
        Write-LogLine $warning
        $manifest.notes += $warning
        $manifest.status = "WARNING"
    } else {
        Add-ManifestFile -RelativePath "warehouse_table_counts.json" -DestinationPath $warehouseCountsPath
        Write-LogLine "warehouse_table_counts.json created"
        try {
            $warehouseCounts = Get-Content $warehouseCountsPath -Raw | ConvertFrom-Json
            if ($warehouseCounts.status -ne "SUCCESS") {
                $warning = "WARNING: warehouse_table_counts.json duoc tao nhung co canh bao trong phan warehouse."
                Write-LogLine $warning
                $manifest.notes += $warning
                $manifest.status = "WARNING"
            }
        } catch {
            $warning = "WARNING: Khong doc duoc warehouse_table_counts.json de xac dinh trang thai."
            Write-LogLine $warning
            $manifest.notes += $warning
            $manifest.status = "WARNING"
        }
    }

    if ($manifest.status -eq "RUNNING") {
        $manifest.status = "SUCCESS"
    }
    $finishedAt = Get-Date
    $duration = $finishedAt - $startedAt
    $manifest.backup_finished_at = $finishedAt.ToString("yyyy-MM-dd HH:mm:ss")
    $manifest.duration_seconds = [math]::Round($duration.TotalSeconds, 2)
    $manifest | ConvertTo-Json -Depth 6 | Set-Content -Path $manifestPath -Encoding UTF8

    Write-LogLine ""
    Write-LogLine "Status    : $($manifest.status)"
    Write-LogLine "ExitCode  : 0"
    Write-LogLine "FinishedAt: $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "Duration  : $([math]::Round($duration.TotalSeconds, 2)) seconds"
    Write-LogLine "=== OPERATIONAL BACKUP END ==="
    exit 0
} catch {
    $finishedAt = Get-Date
    $duration = $finishedAt - $startedAt
    $manifest.status = "FAILED"
    $manifest.notes += "POWERSHELL ERROR: $($_.Exception.Message)"
    $manifest.backup_finished_at = $finishedAt.ToString("yyyy-MM-dd HH:mm:ss")
    $manifest.duration_seconds = [math]::Round($duration.TotalSeconds, 2)
    $manifest | ConvertTo-Json -Depth 6 | Set-Content -Path $manifestPath -Encoding UTF8

    Write-LogLine ""
    Write-LogLine "POWERSHELL ERROR: $($_.Exception.Message)"
    Write-LogLine "ExitCode  : 1"
    Write-LogLine "FinishedAt: $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-LogLine "Duration  : $([math]::Round($duration.TotalSeconds, 2)) seconds"
    Write-LogLine "=== OPERATIONAL BACKUP END ==="
    exit 1
}
