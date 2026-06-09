import json
from pathlib import Path

import pandas as pd

from webapp.services import operations_health_service


def test_operations_health_service_import():
    assert callable(operations_health_service.build_operations_health)


def test_latest_rebuild_log_info_parses_success_log(tmp_path, monkeypatch):
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()
    log_file = logs_dir / "rebuild_warehouse_20260609_090000.log"
    log_file.write_text(
        "\n".join(
            [
                "StartedAt : 2026-06-09 09:00:00",
                "FinishedAt : 2026-06-09 09:01:35",
                "Duration  : 95 seconds",
                "ExitCode  : 0",
                "Done.",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(operations_health_service, "ROOT_DIR", tmp_path)

    payload = operations_health_service._latest_log_info("rebuild_warehouse_*.log", "rebuild")

    assert payload["status"] == "SUCCESS"
    assert payload["file"] == "logs\\rebuild_warehouse_20260609_090000.log"
    assert payload["exit_code"] == "0"
    assert payload["duration"] == "95 seconds"


def test_latest_backup_status_parses_success_log_and_counts(tmp_path, monkeypatch):
    logs_dir = tmp_path / "logs"
    backups_dir = tmp_path / "backups" / "operational" / "backup_20260609_082108"
    logs_dir.mkdir(parents=True)
    backups_dir.mkdir(parents=True)
    (backups_dir / "backup_manifest.json").write_text("{}", encoding="utf-8")
    (backups_dir / "warehouse_table_counts.json").write_text(
        json.dumps({"status": "SUCCESS", "tables": [{"table": "meta.office", "row_count": 7}], "errors": []}),
        encoding="utf-8",
    )
    (logs_dir / "backup_operational_20260609_082108.log").write_text(
        "\n".join(
            [
                "StartedAt : 2026-06-09 08:21:08",
                "warehouse counts export status: SUCCESS",
                "warehouse_table_counts.json created",
                "Status    : SUCCESS",
                "ExitCode  : 0",
                "FinishedAt: 2026-06-09 08:21:09",
                "Duration  : 1.19 seconds",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(operations_health_service, "ROOT_DIR", tmp_path)

    payload, warnings = operations_health_service._latest_backup_status()

    assert payload["status"] == "SUCCESS"
    assert payload["warehouse_counts_exists"] is True
    assert payload["warehouse_counts_status"] == "SUCCESS"
    assert warnings == []


def test_latest_backup_status_warning_when_log_warns(tmp_path, monkeypatch):
    logs_dir = tmp_path / "logs"
    backups_dir = tmp_path / "backups" / "operational" / "backup_20260609_082108"
    logs_dir.mkdir(parents=True)
    backups_dir.mkdir(parents=True)
    (backups_dir / "backup_manifest.json").write_text("{}", encoding="utf-8")
    (logs_dir / "backup_operational_20260609_082108.log").write_text(
        "\n".join(
            [
                "StartedAt : 2026-06-09 08:21:08",
                "WARNING: warehouse counts export fallback",
                "ExitCode  : 0",
                "FinishedAt: 2026-06-09 08:21:09",
                "Duration  : 1.19 seconds",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(operations_health_service, "ROOT_DIR", tmp_path)

    payload, warnings = operations_health_service._latest_backup_status()

    assert payload["status"] == "WARNING"
    assert warnings


def test_latest_backup_log_info_failed_on_syntax_error(tmp_path, monkeypatch):
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir(parents=True)
    (logs_dir / "backup_operational_20260609_082108.log").write_text(
        "\n".join(
            [
                "StartedAt : 2026-06-09 08:21:08",
                "SyntaxError: '(' was never closed",
                "ExitCode  : 1",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(operations_health_service, "ROOT_DIR", tmp_path)

    payload = operations_health_service._latest_log_info("backup_operational_*.log", "backup")

    assert payload["status"] == "FAILED"


def test_build_operations_health_no_logs_no_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(operations_health_service, "ROOT_DIR", tmp_path)
    monkeypatch.setattr(operations_health_service, "warehouse_ready", lambda: False)
    monkeypatch.setattr(operations_health_service, "resolve_sqlcmd_command", lambda: None)
    monkeypatch.setattr(operations_health_service.shutil, "which", lambda name: None)

    payload = operations_health_service.build_operations_health()

    assert payload["status"] in {"WARNING", "FAILED"}
    assert "runtime" in payload
    assert "warehouse" in payload
    assert "latest_rebuild" in payload
    assert "latest_backup" in payload
    assert "tasks" in payload
    assert "filesystem" in payload
    assert "tools" in payload


def test_build_operations_health_warehouse_counts_and_no_secret_leak(tmp_path, monkeypatch):
    monkeypatch.setattr(operations_health_service, "ROOT_DIR", tmp_path)
    monkeypatch.setattr(operations_health_service, "warehouse_ready", lambda: True)
    monkeypatch.setattr(operations_health_service, "resolve_sqlcmd_command", lambda: "sqlcmd")
    monkeypatch.setattr(operations_health_service.shutil, "which", lambda name: name)
    monkeypatch.setattr(
        operations_health_service,
        "_tasks_status",
        lambda: ([{"name": "TTVH WebApp LAN", "exists": True, "state": "Ready", "last_run_time": None, "last_task_result": 0, "next_run_time": None}], []),
    )

    def fake_run_local_sql(database: str, sql: str, columns: list[str], timeout: int = 180):
        assert columns == ["row_count"]
        return pd.DataFrame([{"row_count": 7}])

    monkeypatch.setattr(operations_health_service, "run_local_sql", fake_run_local_sql)

    payload = operations_health_service.build_operations_health()
    serialized = json.dumps(payload, ensure_ascii=False)

    assert payload["warehouse"]["ready"] is True
    assert payload["warehouse"]["tables"][0]["row_count"] == 7
    assert "PASSWORD" not in serialized.upper()
    assert "PWD=" not in serialized.upper()
