from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from ..config import ROOT_DIR


ATTENDANCE_530100_OFFICE_CODE = "530100"
ATTENDANCE_530100_VERSION = 2
MAX_ATTENDANCE_530100_BACKUPS = 30


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def attendance_530100_storage_dir() -> Path:
    return ROOT_DIR / "data" / "app_data" / "attendance_530100"


def attendance_530100_storage_path() -> Path:
    return attendance_530100_storage_dir() / "attendance_530100.json"


def attendance_530100_legacy_storage_path() -> Path:
    return ROOT_DIR / "temp" / "attendance_530100" / "attendance_530100.json"


def attendance_530100_backup_dir() -> Path:
    return attendance_530100_storage_dir() / "backups"


def attendance_530100_legacy_archive_dir() -> Path:
    return attendance_530100_storage_dir() / "legacy_archive"


def attendance_530100_archived_legacy_dir() -> Path:
    return ROOT_DIR / "temp" / "attendance_530100" / "archived"


def _default_month_record(month: str) -> dict:
    return {
        "month": month,
        "office_code": ATTENDANCE_530100_OFFICE_CODE,
        "status": "DRAFT",
        "rows": [],
        "history": [],
        "updated_at": None,
        "saved_by": None,
        "locked_at": None,
        "locked_by": None,
        "unlocked_at": None,
        "unlocked_by": None,
        "unlock_reason": None,
    }


def default_attendance_530100_payload() -> dict:
    return {
        "version": ATTENDANCE_530100_VERSION,
        "office_code": ATTENDANCE_530100_OFFICE_CODE,
        "months": {},
        "updated_at": None,
        "migrated_from_legacy": False,
    }


def month_key(year: int, month: int) -> str:
    return f"{int(year):04d}-{int(month):02d}"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _timestamp_for_filename() -> str:
    return datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")


def _next_available_backup_path(directory: Path, prefix: str, suffix: str = ".json") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    base_name = f"{prefix}_{_timestamp_for_filename()}"
    candidate = directory / f"{base_name}{suffix}"
    if not candidate.exists():
        return candidate
    counter = 1
    while True:
        candidate = directory / f"{base_name}_{counter:03d}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def normalize_attendance_530100_payload(payload: dict | None) -> dict:
    payload = dict(payload or {})
    months_payload = payload.get("months")
    if isinstance(months_payload, dict):
        months = {}
        for key, value in months_payload.items():
            month = str(key)
            record = _default_month_record(month)
            record.update(dict(value or {}))
            record["month"] = month
            record["office_code"] = ATTENDANCE_530100_OFFICE_CODE
            record["rows"] = list(record.get("rows") or [])
            record["history"] = list(record.get("history") or [])
            months[month] = record
        normalized = default_attendance_530100_payload()
        normalized.update(
            {
                "version": ATTENDANCE_530100_VERSION,
                "office_code": ATTENDANCE_530100_OFFICE_CODE,
                "months": months,
                "updated_at": payload.get("updated_at"),
                "migrated_from_legacy": bool(payload.get("migrated_from_legacy")),
            }
        )
        return normalized

    rows = list(payload.get("rows") or [])
    months: dict[str, dict] = {}
    for row in rows:
        date_text = str(row.get("date") or "").strip()
        if len(date_text) < 7:
            continue
        month = date_text[:7]
        record = months.setdefault(month, _default_month_record(month))
        record["rows"].append(dict(row))
    normalized = default_attendance_530100_payload()
    normalized["months"] = months
    normalized["updated_at"] = payload.get("updated_at")
    return normalized


def write_attendance_530100_payload(payload: dict) -> None:
    path = attendance_530100_storage_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(normalize_attendance_530100_payload(payload), ensure_ascii=False, indent=2), encoding="utf-8")


def migrate_legacy_attendance_530100_if_needed() -> dict | None:
    current_path = attendance_530100_storage_path()
    legacy_path = attendance_530100_legacy_storage_path()
    if current_path.exists() or not legacy_path.exists():
        return None
    legacy_payload = normalize_attendance_530100_payload(_load_json(legacy_path))
    legacy_payload["migrated_from_legacy"] = True
    write_attendance_530100_payload(legacy_payload)
    return legacy_payload


def load_attendance_530100_payload() -> dict:
    migrated = migrate_legacy_attendance_530100_if_needed()
    if migrated is not None:
        return migrated
    path = attendance_530100_storage_path()
    if not path.exists():
        return default_attendance_530100_payload()
    normalized = normalize_attendance_530100_payload(_load_json(path))
    if normalized.get("version") != ATTENDANCE_530100_VERSION:
        normalized["version"] = ATTENDANCE_530100_VERSION
        write_attendance_530100_payload(normalized)
    return normalized


def backup_attendance_530100_payload_if_exists() -> Path | None:
    source = attendance_530100_storage_path()
    if not source.exists():
        return None
    backup_dir = attendance_530100_backup_dir()
    backup_path = _next_available_backup_path(backup_dir, "attendance_530100")
    backup_path.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return backup_path


def prune_attendance_530100_backups(max_keep: int = MAX_ATTENDANCE_530100_BACKUPS) -> None:
    backup_dir = attendance_530100_backup_dir()
    if not backup_dir.exists():
        return
    backups = sorted(backup_dir.glob("attendance_530100_*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    for extra in backups[max_keep:]:
        extra.unlink(missing_ok=True)


def save_attendance_530100_payload(payload: dict, *, backup: bool = True) -> None:
    if backup:
        backup_attendance_530100_payload_if_exists()
    normalized = normalize_attendance_530100_payload(payload)
    normalized["updated_at"] = normalized.get("updated_at") or _now_iso()
    write_attendance_530100_payload(normalized)
    prune_attendance_530100_backups()
