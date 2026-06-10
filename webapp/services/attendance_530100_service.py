from __future__ import annotations

import calendar
import tempfile
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from fastapi import HTTPException
from openpyxl import load_workbook

from ..repositories.attendance_530100_repository import (
    attendance_530100_legacy_storage_path,
    attendance_530100_storage_path,
    load_attendance_530100_payload,
    month_key,
    save_attendance_530100_payload,
)
from ..services.labor_service import cached_labor_directory, labor_employee_key, normalize_hrm_code
from ..utils.office_names import get_canonical_office_name


ATTENDANCE_OFFICE_CODE = "530100"
ATTENDANCE_OFFICE_NAME = get_canonical_office_name(ATTENDANCE_OFFICE_CODE, "KTC1 Huế 1")
ATTENDANCE_STATUS_DRAFT = "DRAFT"
ATTENDANCE_STATUS_LOCKED = "LOCKED"
ATTENDANCE_STATUS_UNLOCKED = "UNLOCKED"
ATTENDANCE_ALLOWED_STATUSES = {ATTENDANCE_STATUS_DRAFT, ATTENDANCE_STATUS_LOCKED, ATTENDANCE_STATUS_UNLOCKED}

SHIFT_DEFINITIONS = {
    "CA1": {"shift_name": "Ca 1", "shift_time": "05h00-13h00"},
    "CA2": {"shift_name": "Ca 2", "shift_time": "13h00-21h00"},
    "CA3": {"shift_name": "Ca 3", "shift_time": "21h00-05h00"},
}
ROLE_DEFINITIONS = {
    "CA_TRUONG": {"role_label": "Ca trưởng", "default_coefficient": 1.2, "min": 0.0, "max": 1.2},
    "KTV": {"role_label": "Khai thác viên", "default_coefficient": 1.0, "min": 0.7, "max": 1.0},
}


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def ensure_attendance_530100_access(user: dict) -> None:
    allowed = {str(code) for code in user.get("allowed_offices", [])}
    if ATTENDANCE_OFFICE_CODE not in allowed and not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Ban khong duoc phep su dung cham cong KTC1 530100")


def ensure_attendance_530100_admin(user: dict) -> None:
    ensure_attendance_530100_access(user)
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Chi admin moi duoc khoa/mo khoa cham cong 530100")


def _actor_meta(user: dict | None) -> tuple[str | None, str]:
    if not user:
        return None, "system"
    return str(user.get("username") or "") or None, "admin" if user.get("is_admin") else "office_user"


def _attendance_labor_rows() -> list[dict]:
    payload = cached_labor_directory()
    rows = [
        {
            "employee_key": row.get("employee_key") or labor_employee_key(row.get("employee_code", ""), row.get("employee_name", ""), ATTENDANCE_OFFICE_CODE),
            "employee_code": row.get("employee_code", ""),
            "employee_name": row.get("employee_name", ""),
            "phone": row.get("phone", ""),
            "job_title": row.get("job_title", ""),
            "contract_type": row.get("contract_type", ""),
            "process_guess": row.get("process_guess", ""),
        }
        for row in payload.get("rows", [])
        if row.get("office_code") == ATTENDANCE_OFFICE_CODE
    ]
    rows.sort(key=lambda item: (item.get("employee_name", ""), item.get("employee_code", "")))
    return rows


def get_attendance_530100_labor() -> dict:
    rows = _attendance_labor_rows()
    warning = None if rows else "Chua co lao dong thuoc buu cuc 530100 trong nguon lao dong hien tai."
    return {
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "count": len(rows),
        "rows": rows,
        "warning": warning,
    }


def _normalize_month_year(year: int | None, month: int | None) -> tuple[int, int]:
    now = datetime.now()
    year_value = int(year or now.year)
    month_value = int(month or now.month)
    if month_value < 1 or month_value > 12:
        raise HTTPException(status_code=400, detail="month khong hop le")
    if year_value < 2020 or year_value > 2100:
        raise HTTPException(status_code=400, detail="year khong hop le")
    return year_value, month_value


def _parse_month_text(value: str) -> tuple[int, int]:
    text = str(value or "").strip()
    if not text or "-" not in text:
        raise HTTPException(status_code=400, detail="month phai theo dinh dang YYYY-MM")
    try:
        year_text, month_text = text.split("-", 1)
        return _normalize_month_year(int(year_text), int(month_text))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="month phai theo dinh dang YYYY-MM") from exc


def _resolve_save_target_month(year: int | str | None, month: int | str | None, rows: list[dict]) -> tuple[int, int]:
    if isinstance(month, str) and month.strip() and "-" in month:
        return _parse_month_text(month)
    if year is not None or month is not None:
        try:
            year_value = int(year) if year is not None else None
            month_value = int(month) if month is not None else None
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="month phai theo dinh dang YYYY-MM hoac year/month hop le") from exc
        if year_value is None or month_value is None:
            raise HTTPException(status_code=400, detail="Thieu year/month de luu cham cong")
        return _normalize_month_year(year_value, month_value)

    for row in rows:
        date_text = str((row or {}).get("date") or "").strip()
        if len(date_text) >= 7:
            return _parse_month_text(date_text[:7])
    raise HTTPException(status_code=400, detail="Khong xac dinh duoc thang cham cong tu payload")


def _month_record(payload: dict, year: int, month: int, *, create: bool = False) -> dict | None:
    key = month_key(year, month)
    months = payload.setdefault("months", {})
    record = months.get(key)
    if record is None and create:
        record = {
            "month": key,
            "office_code": ATTENDANCE_OFFICE_CODE,
            "status": ATTENDANCE_STATUS_DRAFT,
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
        months[key] = record
    return record


def _base_payload(year: int, month: int, rows: list[dict], *, status: str, updated_at: str | None, warning: str | None = None, warnings: list[str] | None = None, record: dict | None = None) -> dict:
    return {
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "year": year,
        "month": month,
        "count": len(rows),
        "rows": rows,
        "warnings": warnings or [],
        "warning": warning,
        "updated_at": updated_at,
        "status": status,
        "locked_at": record.get("locked_at") if record else None,
        "locked_by": record.get("locked_by") if record else None,
        "unlocked_at": record.get("unlocked_at") if record else None,
        "unlocked_by": record.get("unlocked_by") if record else None,
        "unlock_reason": record.get("unlock_reason") if record else None,
        "history_count": len(record.get("history") or []) if record else 0,
        "storage": str(attendance_530100_storage_path().relative_to(attendance_530100_storage_path().parents[2])).replace("\\", "/"),
        "legacy_storage": str(attendance_530100_legacy_storage_path().relative_to(attendance_530100_legacy_storage_path().parents[2])).replace("\\", "/"),
        "editable": status != ATTENDANCE_STATUS_LOCKED,
    }


def build_attendance_530100_template(year: int | None, month: int | None) -> dict:
    year_value, month_value = _normalize_month_year(year, month)
    _, day_count = calendar.monthrange(year_value, month_value)
    rows = []
    for day in range(1, day_count + 1):
        date_text = f"{year_value:04d}-{month_value:02d}-{day:02d}"
        for shift_code, meta in SHIFT_DEFINITIONS.items():
            rows.append(
                {
                    "date": date_text,
                    "office_code": ATTENDANCE_OFFICE_CODE,
                    "office_name": ATTENDANCE_OFFICE_NAME,
                    "shift_code": shift_code,
                    "shift_name": meta["shift_name"],
                    "shift_time": meta["shift_time"],
                    "employee_key": "",
                    "employee_code": "",
                    "employee_name": "",
                    "role": "CA_TRUONG",
                    "role_label": ROLE_DEFINITIONS["CA_TRUONG"]["role_label"],
                    "shift_leader_name": "",
                    "quality_coefficient": ROLE_DEFINITIONS["CA_TRUONG"]["default_coefficient"],
                    "note": "",
                    "valid_status": "DRAFT",
                    "validation_message": "",
                    "created_at": None,
                    "updated_at": None,
                }
            )
    labor = get_attendance_530100_labor()
    return {
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "year": year_value,
        "month": month_value,
        "shifts": [{"shift_code": code, **meta} for code, meta in SHIFT_DEFINITIONS.items()],
        "rows": rows,
        "labor_count": labor["count"],
        "warning": labor.get("warning"),
        "status": ATTENDANCE_STATUS_DRAFT,
        "editable": True,
    }


def _filter_rows(rows: list[dict], year: int | None = None, month: int | None = None, date_from: str | None = None, date_to: str | None = None) -> list[dict]:
    filtered = []
    for row in rows:
        date_text = str(row.get("date") or "")
        if not date_text:
            continue
        if year and not date_text.startswith(f"{year:04d}-"):
            continue
        if month and date_text[5:7] != f"{month:02d}":
            continue
        if date_from and date_text < date_from:
            continue
        if date_to and date_text > date_to:
            continue
        filtered.append(row)
    return filtered


def _is_blank_row(row: dict) -> bool:
    return not any(
        str(row.get(field) or "").strip()
        for field in ("employee_key", "employee_code", "employee_name", "note", "shift_leader_name")
    )


def _validate_row(row: dict, labor_by_key: dict[str, dict], labor_by_code: dict[str, dict], created_at: str | None = None) -> dict:
    normalized = dict(row)
    normalized["office_code"] = ATTENDANCE_OFFICE_CODE
    normalized["office_name"] = ATTENDANCE_OFFICE_NAME
    shift_code = str(normalized.get("shift_code") or "").strip().upper()
    role = str(normalized.get("role") or "").strip().upper()
    errors: list[str] = []
    warnings: list[str] = []

    if shift_code not in SHIFT_DEFINITIONS:
        errors.append("shift_code chi nhan CA1, CA2, CA3")
    else:
        normalized["shift_code"] = shift_code
        normalized["shift_name"] = SHIFT_DEFINITIONS[shift_code]["shift_name"]
        normalized["shift_time"] = SHIFT_DEFINITIONS[shift_code]["shift_time"]

    if role not in ROLE_DEFINITIONS:
        errors.append("role chi nhan CA_TRUONG hoac KTV")
    else:
        normalized["role"] = role
        normalized["role_label"] = ROLE_DEFINITIONS[role]["role_label"]

    try:
        date_text = str(normalized.get("date") or "").strip()
        datetime.strptime(date_text, "%Y-%m-%d")
        normalized["date"] = date_text
    except ValueError:
        errors.append("date khong dung dinh dang YYYY-MM-DD")

    employee_key = str(normalized.get("employee_key") or "").strip()
    employee_code = normalize_hrm_code(normalized.get("employee_code"))
    labor_row = labor_by_key.get(employee_key) if employee_key else None
    if not labor_row and employee_code:
        labor_row = labor_by_code.get(employee_code)
    if labor_row:
        normalized["employee_key"] = labor_row["employee_key"]
        normalized["employee_code"] = labor_row["employee_code"]
        normalized["employee_name"] = labor_row["employee_name"]
    else:
        errors.append("Lao dong khong thuoc danh sach 530100")

    try:
        coefficient = float(normalized.get("quality_coefficient"))
        normalized["quality_coefficient"] = round(coefficient, 3)
    except (TypeError, ValueError):
        errors.append("quality_coefficient khong hop le")
        coefficient = None

    if coefficient is not None and role in ROLE_DEFINITIONS:
        if role == "CA_TRUONG" and coefficient > 1.2:
            errors.append("Ca truong chi duoc cham toi da 1.2")
        if role == "KTV" and (coefficient < 0.7 or coefficient > 1.0):
            errors.append("KTV chi duoc cham tu 0.7 den 1.0")

    normalized["shift_leader_name"] = str(normalized.get("shift_leader_name") or "").strip()
    normalized["note"] = str(normalized.get("note") or "").strip()
    normalized["created_at"] = normalized.get("created_at") or created_at or _now_iso()
    normalized["updated_at"] = _now_iso()

    if errors:
        normalized["valid_status"] = "ERROR"
        normalized["validation_message"] = "; ".join(errors)
    elif warnings:
        normalized["valid_status"] = "WARNING"
        normalized["validation_message"] = "; ".join(warnings)
    else:
        normalized["valid_status"] = "VALID"
        normalized["validation_message"] = ""
    return normalized


def _apply_group_warnings(rows: list[dict]) -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    by_shift = defaultdict(list)
    by_employee_day = defaultdict(list)
    for index, row in enumerate(rows):
        by_shift[(row.get("date"), row.get("shift_code"))].append(index)
        by_employee_day[(row.get("date"), row.get("employee_key"))].append(index)

    for (date_text, shift_code), indexes in by_shift.items():
        if not indexes:
            continue
        has_leader = any(rows[idx].get("role") == "CA_TRUONG" for idx in indexes)
        if not has_leader:
            warnings.append(f"{date_text} {shift_code} chua co Ca truong.")
            for idx in indexes:
                if rows[idx]["valid_status"] == "VALID":
                    rows[idx]["valid_status"] = "WARNING"
                    rows[idx]["validation_message"] = "Ca nay chua co Ca truong"

    for (date_text, employee_key), indexes in by_employee_day.items():
        if employee_key and len(indexes) > 1:
            warnings.append(f"Lao dong {employee_key} bi xep trung nhieu ca trong ngay {date_text}.")
            for idx in indexes:
                if rows[idx]["valid_status"] == "VALID":
                    rows[idx]["valid_status"] = "WARNING"
                    rows[idx]["validation_message"] = "Lao dong bi xep trung nhieu ca trong ngay"

    return rows, warnings


def _summarize_rows(rows: list[dict], warnings: list[str]) -> dict:
    return {
        "rows": len(rows),
        "warnings": len(warnings),
        "leaders": sum(1 for row in rows if row.get("role") == "CA_TRUONG"),
        "ktv": sum(1 for row in rows if row.get("role") == "KTV"),
    }


def _history_entry(*, action: str, year: int, month: int, user: dict | None, reason: str | None = None, row_count_before: int = 0, row_count_after: int = 0, warnings: list[str] | None = None) -> dict:
    username, role = _actor_meta(user)
    return {
        "timestamp": _now_iso(),
        "action": action,
        "month": month_key(year, month),
        "user": username,
        "role": role,
        "summary": {
            "warning_count": len(warnings or []),
        },
        "row_count_before": row_count_before,
        "row_count_after": row_count_after,
        "reason": reason,
    }


def get_attendance_530100(year: int | None = None, month: int | None = None, date_from: str | None = None, date_to: str | None = None) -> dict:
    year_value, month_value = _normalize_month_year(year, month)
    payload = load_attendance_530100_payload()
    record = _month_record(payload, year_value, month_value, create=False)
    rows = _filter_rows(list(record.get("rows") or []) if record else [], year=year_value, month=month_value, date_from=date_from, date_to=date_to)
    warnings = sorted({row.get("validation_message") for row in rows if row.get("valid_status") == "WARNING" and row.get("validation_message")})
    status = record.get("status") if record else ATTENDANCE_STATUS_DRAFT
    warning = "Thang cham cong dang bi khoa, chi duoc xem va xuat Excel." if status == ATTENDANCE_STATUS_LOCKED else None
    return _base_payload(year_value, month_value, rows, status=status, updated_at=record.get("updated_at") if record else payload.get("updated_at"), warning=warning, warnings=warnings, record=record or {})


def get_attendance_530100_status(month: str) -> dict:
    year_value, month_value = _parse_month_text(month)
    payload = load_attendance_530100_payload()
    record = _month_record(payload, year_value, month_value, create=False) or {}
    status = record.get("status") or ATTENDANCE_STATUS_DRAFT
    rows = list(record.get("rows") or [])
    warnings = [row.get("validation_message") for row in rows if row.get("valid_status") == "WARNING" and row.get("validation_message")]
    return {
        "month": month_key(year_value, month_value),
        "status": status,
        "editable": status != ATTENDANCE_STATUS_LOCKED,
        "locked_at": record.get("locked_at"),
        "locked_by": record.get("locked_by"),
        "unlocked_at": record.get("unlocked_at"),
        "unlocked_by": record.get("unlocked_by"),
        "unlock_reason": record.get("unlock_reason"),
        "updated_at": record.get("updated_at") or payload.get("updated_at"),
        "row_count": len(rows),
        "warning_count": len(warnings),
        "history_count": len(record.get("history") or []),
    }


def get_attendance_530100_history(month: str) -> dict:
    year_value, month_value = _parse_month_text(month)
    payload = load_attendance_530100_payload()
    record = _month_record(payload, year_value, month_value, create=False) or {}
    history = list(record.get("history") or [])
    history.sort(key=lambda item: item.get("timestamp") or "", reverse=True)
    return {
        "month": month_key(year_value, month_value),
        "status": record.get("status") or ATTENDANCE_STATUS_DRAFT,
        "count": len(history),
        "rows": history,
    }


def save_attendance_530100(year: int | str | None, month: int | str | None, rows: list[dict], user: dict | None = None) -> dict:
    year_value, month_value = _resolve_save_target_month(year, month, rows)
    labor = get_attendance_530100_labor()["rows"]
    labor_by_key = {row["employee_key"]: row for row in labor}
    labor_by_code = {row["employee_code"]: row for row in labor if row.get("employee_code")}

    payload = load_attendance_530100_payload()
    record = _month_record(payload, year_value, month_value, create=True)
    if record.get("status") == ATTENDANCE_STATUS_LOCKED:
        raise HTTPException(status_code=400, detail="Tháng chấm công đã chốt, không được sửa.")

    normalized_rows: list[dict] = []
    for raw_row in rows:
        if _is_blank_row(raw_row):
            continue
        normalized = _validate_row(raw_row, labor_by_key, labor_by_code, created_at=raw_row.get("created_at"))
        if normalized["date"][:7] != month_key(year_value, month_value):
            normalized["valid_status"] = "ERROR"
            normalized["validation_message"] = "Du lieu save chi duoc phep trong thang dang chon"
        normalized_rows.append(normalized)

    normalized_rows, group_warnings = _apply_group_warnings(normalized_rows)
    if any(row["valid_status"] == "ERROR" for row in normalized_rows):
        raise HTTPException(status_code=400, detail={"message": "Du lieu cham cong khong hop le", "rows": normalized_rows})

    row_count_before = len(record.get("rows") or [])
    updated_at = _now_iso()
    username, _ = _actor_meta(user)
    record["rows"] = normalized_rows
    record["status"] = ATTENDANCE_STATUS_UNLOCKED if record.get("status") == ATTENDANCE_STATUS_UNLOCKED else ATTENDANCE_STATUS_DRAFT
    record["updated_at"] = updated_at
    record["saved_by"] = username
    record.setdefault("history", []).append(
        _history_entry(
            action="SAVE",
            year=year_value,
            month=month_value,
            user=user,
            row_count_before=row_count_before,
            row_count_after=len(normalized_rows),
            warnings=group_warnings,
        )
    )
    payload["updated_at"] = updated_at
    save_attendance_530100_payload(payload)

    warning = "Thang cham cong da mo khoa, can khoa lai sau khi kiem tra." if record.get("status") == ATTENDANCE_STATUS_UNLOCKED else None
    return _base_payload(year_value, month_value, normalized_rows, status=record["status"], updated_at=updated_at, warning=warning, warnings=group_warnings, record=record)


def lock_attendance_530100_month(month: str, user: dict) -> dict:
    ensure_attendance_530100_admin(user)
    year_value, month_value = _parse_month_text(month)
    payload = load_attendance_530100_payload()
    record = _month_record(payload, year_value, month_value, create=True)
    rows = list(record.get("rows") or [])
    if not rows:
        raise HTTPException(status_code=400, detail="Khong co du lieu cham cong de khoa")
    if any(row.get("valid_status") == "ERROR" for row in rows):
        raise HTTPException(status_code=400, detail="Khong the khoa thang khi con dong loi")
    warnings = [row.get("validation_message") for row in rows if row.get("valid_status") == "WARNING" and row.get("validation_message")]
    username, _ = _actor_meta(user)
    record["status"] = ATTENDANCE_STATUS_LOCKED
    record["locked_at"] = _now_iso()
    record["locked_by"] = username
    record["updated_at"] = record["locked_at"]
    record.setdefault("history", []).append(
        _history_entry(
            action="LOCK",
            year=year_value,
            month=month_value,
            user=user,
            row_count_before=len(rows),
            row_count_after=len(rows),
            warnings=warnings,
        )
    )
    payload["updated_at"] = record["updated_at"]
    save_attendance_530100_payload(payload)
    return {
        "month": month_key(year_value, month_value),
        "status": record["status"],
        "warning_count": len(warnings),
        "warnings": warnings,
        "locked_at": record["locked_at"],
        "locked_by": record["locked_by"],
        "row_count": len(rows),
    }


def unlock_attendance_530100_month(month: str, reason: str, user: dict) -> dict:
    ensure_attendance_530100_admin(user)
    if not str(reason or "").strip():
        raise HTTPException(status_code=400, detail="Phai nhap ly do mo khoa")
    year_value, month_value = _parse_month_text(month)
    payload = load_attendance_530100_payload()
    record = _month_record(payload, year_value, month_value, create=True)
    username, _ = _actor_meta(user)
    record["status"] = ATTENDANCE_STATUS_UNLOCKED
    record["unlocked_at"] = _now_iso()
    record["unlocked_by"] = username
    record["unlock_reason"] = str(reason).strip()
    record["updated_at"] = record["unlocked_at"]
    record.setdefault("history", []).append(
        _history_entry(
            action="UNLOCK",
            year=year_value,
            month=month_value,
            user=user,
            reason=record["unlock_reason"],
            row_count_before=len(record.get("rows") or []),
            row_count_after=len(record.get("rows") or []),
        )
    )
    payload["updated_at"] = record["updated_at"]
    save_attendance_530100_payload(payload)
    return {
        "month": month_key(year_value, month_value),
        "status": record["status"],
        "unlocked_at": record["unlocked_at"],
        "unlocked_by": record["unlocked_by"],
        "unlock_reason": record["unlock_reason"],
        "row_count": len(record.get("rows") or []),
    }


def export_attendance_530100(year: int | None, month: int | None) -> Path:
    year_value, month_value = _normalize_month_year(year, month)
    attendance = get_attendance_530100(year=year_value, month=month_value)
    labor = get_attendance_530100_labor()
    quy_dinh = pd.DataFrame(
        [
            {"role": "CA_TRUONG", "role_label": "Ca trưởng", "coefficient_min": "", "coefficient_max": 1.2, "default": 1.2},
            {"role": "KTV", "role_label": "Khai thác viên", "coefficient_min": 0.7, "coefficient_max": 1.0, "default": 1.0},
        ]
    )
    detail_df = pd.DataFrame(attendance["rows"])
    tong_hop = (
        detail_df.groupby(["employee_key", "employee_name", "role_label"], as_index=False).agg(
            shift_count=("shift_code", "count"),
            total_quality_coefficient=("quality_coefficient", "sum"),
        )
        if not detail_df.empty
        else pd.DataFrame(columns=["employee_key", "employee_name", "role_label", "shift_count", "total_quality_coefficient"])
    )
    meta_df = pd.DataFrame(
        [
            {
                "office_code": ATTENDANCE_OFFICE_CODE,
                "office_name": ATTENDANCE_OFFICE_NAME,
                "month": month_key(year_value, month_value),
                "status": attendance.get("status"),
                "locked_at": attendance.get("locked_at"),
                "locked_by": attendance.get("locked_by"),
                "updated_at": attendance.get("updated_at"),
            }
        ]
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"attendance_530100_{year_value}_{month_value:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        detail_df.to_excel(writer, sheet_name="ChamCong_530100", index=False)
        pd.DataFrame(labor["rows"]).to_excel(writer, sheet_name="DanhSach_LaoDong_530100", index=False)
        quy_dinh.to_excel(writer, sheet_name="QuyDinh_HeSo", index=False)
        tong_hop.to_excel(writer, sheet_name="TongHop", index=False)
        meta_df.to_excel(writer, sheet_name="TrangThaiThang", index=False)

    workbook = load_workbook(temp_path)
    for sheet_name in workbook.sheetnames:
        ws = workbook[sheet_name]
        ws.freeze_panes = "A2"
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = ws.dimensions
    workbook.save(temp_path)
    return temp_path
