from __future__ import annotations

import json
from pathlib import Path

from ..config import ROOT_DIR


ATTENDANCE_530100_DIR = ROOT_DIR / "temp" / "attendance_530100"
ATTENDANCE_530100_FILE = ATTENDANCE_530100_DIR / "attendance_530100.json"


def attendance_530100_storage_path() -> Path:
    ATTENDANCE_530100_DIR.mkdir(parents=True, exist_ok=True)
    return ATTENDANCE_530100_FILE


def load_attendance_530100_payload() -> dict:
    path = attendance_530100_storage_path()
    if not path.exists():
        return {"office_code": "530100", "rows": [], "updated_at": None}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"office_code": "530100", "rows": [], "updated_at": None}


def save_attendance_530100_payload(payload: dict) -> Path:
    path = attendance_530100_storage_path()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
