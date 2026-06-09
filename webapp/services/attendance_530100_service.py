from __future__ import annotations

import calendar
import tempfile
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from fastapi import HTTPException
from openpyxl import load_workbook

from ..repositories.attendance_530100_repository import load_attendance_530100_payload, save_attendance_530100_payload
from ..services.labor_service import cached_labor_directory, labor_employee_key, normalize_hrm_code
from ..utils.office_names import get_canonical_office_name


ATTENDANCE_OFFICE_CODE = "530100"
ATTENDANCE_OFFICE_NAME = get_canonical_office_name(ATTENDANCE_OFFICE_CODE, "KTC1 Hu\u1ebf 1")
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


def get_attendance_530100(year: int | None = None, month: int | None = None, date_from: str | None = None, date_to: str | None = None) -> dict:
    payload = load_attendance_530100_payload()
    year_value, month_value = _normalize_month_year(year, month) if (year or month) else (None, None)
    rows = _filter_rows(payload.get("rows", []), year=year_value, month=month_value, date_from=date_from, date_to=date_to)
    warnings = sorted({row.get("validation_message") for row in rows if row.get("valid_status") == "WARNING" and row.get("validation_message")})
    return {
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "year": year_value,
        "month": month_value,
        "count": len(rows),
        "rows": rows,
        "warnings": warnings,
        "updated_at": payload.get("updated_at"),
        "storage": "temp/attendance_530100/attendance_530100.json",
    }


def save_attendance_530100(year: int | None, month: int | None, rows: list[dict]) -> dict:
    year_value, month_value = _normalize_month_year(year, month)
    labor = get_attendance_530100_labor()["rows"]
    labor_by_key = {row["employee_key"]: row for row in labor}
    labor_by_code = {row["employee_code"]: row for row in labor if row.get("employee_code")}

    normalized_rows: list[dict] = []
    for raw_row in rows:
        if _is_blank_row(raw_row):
            continue
        normalized = _validate_row(raw_row, labor_by_key, labor_by_code, created_at=raw_row.get("created_at"))
        if normalized["date"][:7] != f"{year_value:04d}-{month_value:02d}":
            normalized["valid_status"] = "ERROR"
            normalized["validation_message"] = "Du lieu save chi duoc phep trong thang dang chon"
        normalized_rows.append(normalized)

    normalized_rows, group_warnings = _apply_group_warnings(normalized_rows)
    if any(row["valid_status"] == "ERROR" for row in normalized_rows):
        raise HTTPException(status_code=400, detail={"message": "Du lieu cham cong khong hop le", "rows": normalized_rows})

    stored = load_attendance_530100_payload()
    kept_rows = [row for row in stored.get("rows", []) if str(row.get("date", ""))[:7] != f"{year_value:04d}-{month_value:02d}"]
    all_rows = kept_rows + normalized_rows
    updated_at = _now_iso()
    save_attendance_530100_payload({"office_code": ATTENDANCE_OFFICE_CODE, "rows": all_rows, "updated_at": updated_at})

    return {
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "year": year_value,
        "month": month_value,
        "count": len(normalized_rows),
        "rows": normalized_rows,
        "warnings": group_warnings,
        "updated_at": updated_at,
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
    tong_hop = (
        pd.DataFrame(attendance["rows"]).groupby(["date", "shift_code", "role_label"], as_index=False).agg(
            labor_count=("employee_key", "nunique"),
            avg_quality_coefficient=("quality_coefficient", "mean"),
        )
        if attendance["rows"]
        else pd.DataFrame(columns=["date", "shift_code", "role_label", "labor_count", "avg_quality_coefficient"])
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"attendance_530100_{year_value}_{month_value:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        pd.DataFrame(attendance["rows"]).to_excel(writer, sheet_name="ChamCong_530100", index=False)
        pd.DataFrame(labor["rows"]).to_excel(writer, sheet_name="DanhSach_LaoDong_530100", index=False)
        quy_dinh.to_excel(writer, sheet_name="QuyDinh_HeSo", index=False)
        tong_hop.to_excel(writer, sheet_name="TongHop", index=False)

    workbook = load_workbook(temp_path)
    for sheet_name in workbook.sheetnames:
        ws = workbook[sheet_name]
        ws.freeze_panes = "A2"
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = ws.dimensions
    workbook.save(temp_path)
    return temp_path
