from __future__ import annotations

import json
import platform
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException

from ..config import BCP_PATH, ROOT_DIR, SQLCMD_PATH, WAREHOUSE_DB_NAME
from ..db import redact_text, resolve_sqlcmd_command, run_local_sql, warehouse_ready


SERVICE_STARTED_AT = datetime.now(UTC)

IMPORTANT_WAREHOUSE_TABLES = [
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
    "mart.employee_wage_process_month",
]

TASK_NAMES = [
    "TTVH WebApp LAN",
    "TTVH Rebuild Warehouse",
    "TTVH Operational Backup",
]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _safe_relative(path: Path | None) -> str:
    if not path:
        return ""
    try:
        return str(path.resolve().relative_to(ROOT_DIR.resolve()))
    except Exception:
        return path.name


def _parse_datetime(text: str) -> str | None:
    raw = str(text or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).isoformat()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(raw).isoformat()
    except ValueError:
        return raw


def _extract_log_field(content: str, label: str) -> str:
    match = re.search(rf"^\s*{re.escape(label)}\s*:\s*(.+?)\s*$", content, flags=re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _read_log_content(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8", "utf-8-sig", "utf-16le", "utf-16", "cp1258", "cp1252"):
        try:
            text = raw.decode(encoding)
            return text.replace("\x00", "")
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore").replace("\x00", "")


def _log_status_from_content(content: str, kind: str) -> str:
    upper = content.upper()
    exit_code = _extract_log_field(content, "ExitCode")
    if "TRACEBACK" in upper or "POWERSHELL ERROR" in upper or "SYNTAXERROR" in upper:
        return "FAILED"
    if exit_code and exit_code != "0":
        return "FAILED"
    if re.search(r"^\s*STATUS\s*:\s*WARNING\s*$", content, flags=re.MULTILINE | re.IGNORECASE):
        return "WARNING"
    if kind == "backup" and (
        "WAREHOUSE COUNTS WARNING" in upper
        or "WAREHOUSE_TABLE_COUNTS WARNING" in upper
        or re.search(r"^\s*STATUS\s*:\s*SUCCESS\s*$", content, flags=re.MULTILINE | re.IGNORECASE)
        and "WARNING" in upper
    ):
        return "WARNING"
    if kind == "backup":
        if re.search(r"^\s*STATUS\s*:\s*SUCCESS\s*$", content, flags=re.MULTILINE | re.IGNORECASE) and (
            "WAREHOUSE_TABLE_COUNTS.JSON CREATED" in upper or "WAREHOUSE COUNTS EXPORT STATUS: SUCCESS" in upper
        ):
            return "SUCCESS"
    if re.search(r"^\s*STATUS\s*:\s*SUCCESS\s*$", content, flags=re.MULTILINE | re.IGNORECASE) or "DONE." in upper or exit_code == "0":
        return "SUCCESS"
    return "UNKNOWN"


def _latest_log_info(pattern: str, kind: str) -> dict:
    logs_dir = ROOT_DIR / "logs"
    files = sorted(logs_dir.glob(pattern), key=lambda item: item.stat().st_mtime, reverse=True) if logs_dir.exists() else []
    if not files:
        return {"status": "UNKNOWN", "file": "", "message": f"Chua co log {kind}"}

    latest = files[0]
    try:
        content = _read_log_content(latest)
    except OSError as exc:
        return {
            "status": "WARNING",
            "file": _safe_relative(latest),
            "last_write_time": datetime.fromtimestamp(latest.stat().st_mtime, UTC).isoformat(),
            "message": redact_text(str(exc)),
        }

    return {
        "status": _log_status_from_content(content, kind),
        "file": _safe_relative(latest),
        "last_write_time": datetime.fromtimestamp(latest.stat().st_mtime, UTC).isoformat(),
        "started_at": _parse_datetime(_extract_log_field(content, "StartedAt")),
        "finished_at": _parse_datetime(_extract_log_field(content, "FinishedAt")),
        "duration": _extract_log_field(content, "Duration"),
        "exit_code": _extract_log_field(content, "ExitCode") or None,
    }


def _runtime_status() -> dict:
    now = datetime.now(UTC)
    uptime_seconds = int((now - SERVICE_STARTED_AT).total_seconds())
    return {
        "status": "OK",
        "checked_at": now.isoformat(),
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "cwd": _safe_relative(Path.cwd()),
        "repo_root": str(ROOT_DIR),
        "started_at": SERVICE_STARTED_AT.isoformat(),
        "uptime_seconds": uptime_seconds,
    }


def _warehouse_status() -> tuple[dict, list[str], list[str]]:
    warnings: list[str] = []
    errors: list[str] = []
    payload = {"status": "UNKNOWN", "ready": False, "tables": []}

    try:
        ready = warehouse_ready()
        payload["ready"] = ready
    except Exception as exc:
        errors.append(f"Warehouse health check loi: {redact_text(str(exc))[:200]}")
        payload["status"] = "FAILED"
        return payload, warnings, errors

    if not payload["ready"]:
        warnings.append("Warehouse chua san sang.")
        payload["status"] = "WARNING"
        return payload, warnings, errors

    table_rows = []
    table_errors = []
    for table_name in IMPORTANT_WAREHOUSE_TABLES:
        try:
            df = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"SELECT COUNT(1) AS row_count FROM {table_name};",
                ["row_count"],
                timeout=30,
            )
            row_count = int(df.iloc[0]["row_count"]) if not df.empty else 0
            table_rows.append({"table": table_name, "row_count": row_count})
        except HTTPException as exc:
            message = redact_text(str(exc.detail))[:200]
            table_errors.append({"table": table_name, "message": message})
        except Exception as exc:
            message = redact_text(str(exc))[:200]
            table_errors.append({"table": table_name, "message": message})

    payload["tables"] = table_rows
    if table_errors:
        payload["table_errors"] = table_errors
        warnings.append("Co bang warehouse khong dem duoc row_count.")
        payload["status"] = "WARNING"
    else:
        payload["status"] = "OK"
    return payload, warnings, errors


def _latest_backup_status() -> tuple[dict, list[str]]:
    warnings: list[str] = []
    backups_root = ROOT_DIR / "backups" / "operational"
    result = _latest_log_info("backup_operational_*.log", "backup")

    if not backups_root.exists():
        result["backup_dir"] = ""
        result["manifest_exists"] = False
        result["warehouse_counts_exists"] = False
        warnings.append("Thu muc backup operational chua ton tai.")
        result["status"] = "WARNING" if result.get("status") != "FAILED" else result["status"]
        return result, warnings

    backup_dirs = sorted([item for item in backups_root.iterdir() if item.is_dir()], key=lambda item: item.stat().st_mtime, reverse=True)
    if not backup_dirs:
        result["backup_dir"] = ""
        result["manifest_exists"] = False
        result["warehouse_counts_exists"] = False
        warnings.append("Chua co ban backup operational nao.")
        result["status"] = "WARNING" if result.get("status") != "FAILED" else result["status"]
        return result, warnings

    latest_dir = backup_dirs[0]
    manifest_file = latest_dir / "backup_manifest.json"
    counts_file = latest_dir / "warehouse_table_counts.json"
    result["backup_dir"] = _safe_relative(latest_dir)
    result["manifest_exists"] = manifest_file.exists()
    result["warehouse_counts_exists"] = counts_file.exists()

    if counts_file.exists():
        try:
            counts_payload = json.loads(counts_file.read_text(encoding="utf-8"))
            result["warehouse_counts_status"] = counts_payload.get("status", "UNKNOWN")
            result["warehouse_counts_tables"] = counts_payload.get("tables", [])
            if counts_payload.get("errors"):
                warnings.append("warehouse_table_counts.json co canh bao.")
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"Khong doc duoc warehouse_table_counts.json: {redact_text(str(exc))[:200]}")
            result["warehouse_counts_status"] = "WARNING"
    else:
        warnings.append("Backup moi nhat chua co warehouse_table_counts.json.")
        result["warehouse_counts_status"] = "WARNING"

    if not result["manifest_exists"]:
        warnings.append("Backup moi nhat chua co backup_manifest.json.")
        result["status"] = "WARNING" if result.get("status") != "FAILED" else result["status"]

    if warnings and result.get("status") == "SUCCESS":
        result["status"] = "WARNING"
    return result, warnings


def _run_powershell_json(command: str) -> list[dict]:
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise RuntimeError("Khong tim thay powershell.exe")
    result = subprocess.run(
        [powershell, "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0:
        stderr = redact_text(result.stderr or result.stdout)
        raise RuntimeError(stderr[:300] or "Khong doc duoc Scheduled Task")
    content = (result.stdout or "").strip()
    if not content:
        return []
    return json.loads(content)


def _tasks_status() -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    tasks: list[dict] = []
    if platform.system().lower() != "windows":
        for name in TASK_NAMES:
            tasks.append({"name": name, "exists": False, "state": "UNKNOWN", "message": "Chi ho tro tren Windows"})
        return tasks, warnings

    ps_command = """
$ErrorActionPreference = 'Stop'
$taskNames = @('TTVH WebApp LAN','TTVH Rebuild Warehouse','TTVH Operational Backup')
$rows = @()
foreach ($name in $taskNames) {
  $task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  if (-not $task) {
    $rows += [PSCustomObject]@{ name=$name; exists=$false; state='UNKNOWN'; lastRunTime=$null; lastTaskResult=$null; nextRunTime=$null }
    continue
  }
  $info = Get-ScheduledTaskInfo -TaskName $name -ErrorAction SilentlyContinue
  $rows += [PSCustomObject]@{
    name=$name
    exists=$true
    state=[string]$task.State
    lastRunTime=$info.LastRunTime
    lastTaskResult=$info.LastTaskResult
    nextRunTime=$info.NextRunTime
  }
}
$rows | ConvertTo-Json -Depth 4
"""
    try:
        raw = _run_powershell_json(ps_command)
        if isinstance(raw, dict):
            raw = [raw]
        for item in raw:
            tasks.append(
                {
                    "name": item.get("name", ""),
                    "exists": bool(item.get("exists")),
                    "state": item.get("state") or "UNKNOWN",
                    "last_run_time": _parse_datetime(str(item.get("lastRunTime") or "")),
                    "last_task_result": item.get("lastTaskResult"),
                    "next_run_time": _parse_datetime(str(item.get("nextRunTime") or "")),
                }
            )
    except Exception as exc:
        message = redact_text(str(exc))[:200]
        warnings.append(f"Khong doc duoc Scheduled Task: {message}")
        for name in TASK_NAMES:
            tasks.append({"name": name, "exists": False, "state": "UNKNOWN", "message": "Khong doc duoc Scheduled Task"})
    return tasks, warnings


def _filesystem_and_tools() -> tuple[dict, dict]:
    env_file = ROOT_DIR / ".env"
    logs_dir = ROOT_DIR / "logs"
    backups_dir = ROOT_DIR / "backups" / "operational"
    disk = shutil.disk_usage(ROOT_DIR)
    filesystem = {
        "status": "OK",
        "env_exists": env_file.exists(),
        "logs_exists": logs_dir.exists(),
        "operational_backups_exists": backups_dir.exists(),
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "disk_free_gb": round(disk.free / (1024**3), 2),
    }
    tools = {
        "sqlcmd": {"found": bool(resolve_sqlcmd_command()), "path": Path(str(resolve_sqlcmd_command() or SQLCMD_PATH)).name},
        "bcp": {"found": bool(shutil.which(str(BCP_PATH)) or (Path(str(BCP_PATH)).exists())), "path": Path(str(BCP_PATH)).name},
        "powershell": {"found": bool(shutil.which("powershell.exe") or shutil.which("powershell")), "path": "powershell.exe"},
    }
    if not filesystem["logs_exists"] or not filesystem["operational_backups_exists"]:
        filesystem["status"] = "WARNING"
    return filesystem, tools


def build_operations_health() -> dict:
    warnings: list[str] = []
    errors: list[str] = []

    runtime = _runtime_status()
    warehouse, warehouse_warnings, warehouse_errors = _warehouse_status()
    warnings.extend(warehouse_warnings)
    errors.extend(warehouse_errors)

    latest_rebuild = _latest_log_info("rebuild_warehouse_*.log", "rebuild")
    if latest_rebuild.get("status") in {"WARNING", "UNKNOWN"}:
        warnings.append("Can kiem tra log rebuild warehouse moi nhat.")
    elif latest_rebuild.get("status") == "FAILED":
        errors.append("Log rebuild warehouse moi nhat dang FAILED.")

    latest_backup, backup_warnings = _latest_backup_status()
    warnings.extend(backup_warnings)
    if latest_backup.get("status") == "FAILED":
        errors.append("Log backup operational moi nhat dang FAILED.")

    tasks, task_warnings = _tasks_status()
    warnings.extend(task_warnings)
    filesystem, tools = _filesystem_and_tools()

    overall = "OK"
    if errors:
        overall = "FAILED"
    elif warnings or warehouse.get("status") == "WARNING" or latest_rebuild.get("status") in {"WARNING", "UNKNOWN"} or latest_backup.get("status") in {"WARNING", "UNKNOWN"} or filesystem.get("status") == "WARNING":
        overall = "WARNING"

    return {
        "status": overall,
        "checked_at": _now_iso(),
        "runtime": runtime,
        "warehouse": warehouse,
        "latest_rebuild": latest_rebuild,
        "latest_backup": latest_backup,
        "tasks": tasks,
        "filesystem": filesystem,
        "tools": tools,
        "warnings": warnings,
        "errors": errors,
    }
