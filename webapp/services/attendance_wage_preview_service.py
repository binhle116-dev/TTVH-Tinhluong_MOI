from __future__ import annotations

import json
import tempfile
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook

from ..services.attendance_530100_service import (
    ATTENDANCE_OFFICE_CODE,
    ATTENDANCE_OFFICE_NAME,
    ATTENDANCE_STATUS_LOCKED,
    get_attendance_530100,
)
from ..services.wages_service import build_payroll_v2


PREVIEW_DISABLED_NOTE = (
    "Chua ap dung cong thuc PREVIEW tien luong tu dong; chi doi chieu cham cong voi luong hien co."
)
PREVIEW_FORMULA_PENDING_STATUS = "PENDING_APPROVAL"
ALLOWED_RECONCILIATION_CLASSIFICATIONS = {
    "NO_ATTENDANCE_BUT_HAS_WAGE",
    "POSSIBLE_OFFICE_SUPPORT",
    "POSSIBLE_NON_SHIFT_WORK",
    "MISSING_ATTENDANCE_ENTRY",
    "AGGREGATE_PROCESS",
    "UNALLOCATED_NEEDS_MAPPING",
    "EXCLUDE_FROM_ATTENDANCE_PREVIEW",
    "UNKNOWN",
}
RECONCILIATION_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "attendance_530100_reconciliation_rules.json"
RECONCILIATION_RULES_SAMPLE_PATH = Path(__file__).resolve().parents[2] / "config" / "attendance_530100_reconciliation_rules.sample.json"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def get_reconciliation_rules_path() -> Path:
    return RECONCILIATION_RULES_PATH


def get_reconciliation_rules_sample_path() -> Path:
    return RECONCILIATION_RULES_SAMPLE_PATH


def _normalize_month_text(month: str) -> tuple[int, int, str]:
    text = str(month or "").strip()
    if not text or "-" not in text:
        raise ValueError("month phai theo dinh dang YYYY-MM")
    year_text, month_text = text.split("-", 1)
    year_value = int(year_text)
    month_value = int(month_text)
    if month_value < 1 or month_value > 12:
        raise ValueError("month phai theo dinh dang YYYY-MM")
    return year_value, month_value, f"{year_value:04d}-{month_value:02d}"


def _normalize_warning_text(text: str | None) -> str | None:
    value = str(text or "").strip()
    return value or None


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value or "").strip().lower()
    return text in {"1", "true", "yes", "y", "x"}


def _normalize_classification(value: Any) -> str:
    classification = str(value or "").strip().upper() or "UNKNOWN"
    return classification if classification in ALLOWED_RECONCILIATION_CLASSIFICATIONS else "UNKNOWN"


def _empty_rules() -> dict:
    return {
        "payroll_only_classification": {},
        "unallocated_classification": {},
    }


def validate_reconciliation_rules_payload(payload: dict | None) -> dict:
    data = payload or {}
    errors: list[str] = []
    payroll_only_rules = data.get("payroll_only_classification")
    unallocated_rules = data.get("unallocated_classification")

    if payroll_only_rules is None:
        payroll_only_rules = {}
    if unallocated_rules is None:
        unallocated_rules = {}
    if not isinstance(payroll_only_rules, dict):
        errors.append("payroll_only_classification phai la object.")
        payroll_only_rules = {}
    if not isinstance(unallocated_rules, dict):
        errors.append("unallocated_classification phai la object.")
        unallocated_rules = {}

    unknown_count = 0
    exclude_count = 0
    missing_note_count = 0

    def validate_entry(section: str, key: str, rule: Any) -> None:
        nonlocal unknown_count, exclude_count, missing_note_count
        if not isinstance(rule, dict):
            errors.append(f"{section}.{key} phai la object.")
            return
        classification = str(rule.get("classification") or "").strip().upper()
        if classification not in ALLOWED_RECONCILIATION_CLASSIFICATIONS:
            errors.append(f"{section}.{key}.classification khong hop le: {classification or '<empty>'}.")
        if classification == "UNKNOWN":
            unknown_count += 1
        exclude_value = rule.get("exclude_from_formula_preview", False)
        if not isinstance(exclude_value, bool):
            errors.append(f"{section}.{key}.exclude_from_formula_preview phai la true/false.")
        elif exclude_value:
            exclude_count += 1
        note = str(rule.get("note") or "").strip()
        if not note:
            missing_note_count += 1

    for key, rule in payroll_only_rules.items():
        validate_entry("payroll_only_classification", str(key), rule)
    for key, rule in unallocated_rules.items():
        validate_entry("unallocated_classification", str(key), rule)

    return {
        "valid": not errors,
        "errors": errors,
        "stats": {
            "payroll_only_rule_count": len(payroll_only_rules),
            "unallocated_rule_count": len(unallocated_rules),
            "unknown_count": unknown_count,
            "exclude_from_formula_preview_count": exclude_count,
            "missing_note_count": missing_note_count,
        },
    }


def load_reconciliation_rules() -> dict:
    if not RECONCILIATION_RULES_PATH.exists():
        return _empty_rules()
    try:
        payload = json.loads(RECONCILIATION_RULES_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _empty_rules()
    validation = validate_reconciliation_rules_payload(payload)
    if not validation["valid"]:
        return _empty_rules()
    return {
        "payroll_only_classification": payload.get("payroll_only_classification") or {},
        "unallocated_classification": payload.get("unallocated_classification") or {},
    }


def _normalize_manual_rule(rule: dict | None) -> dict:
    payload = dict(rule or {})
    return {
        "classification": _normalize_classification(payload.get("classification")),
        "note": str(payload.get("note") or "").strip(),
        "exclude_from_formula_preview": _parse_bool(payload.get("exclude_from_formula_preview", False)),
    }


def _apply_manual_rule(auto_classification: str, auto_note: str, rule: dict | None) -> tuple[str, str, bool, str, str]:
    if not rule:
        return auto_classification, auto_note, False, "AUTO", ""
    manual_rule = _normalize_manual_rule(rule)
    return (
        manual_rule["classification"],
        manual_rule["note"] or auto_note,
        manual_rule["exclude_from_formula_preview"],
        "MANUAL",
        manual_rule["note"],
    )


def _needs_review(item: dict) -> bool:
    if item.get("classification") in {"", "UNKNOWN"}:
        return True
    return item.get("classification_source") != "MANUAL"


def _group_attendance_rows(rows: list[dict]) -> dict[str, dict]:
    grouped: dict[str, dict] = {}
    for row in rows:
        employee_key = str(row.get("employee_key") or "").strip()
        if not employee_key:
            continue
        item = grouped.setdefault(
            employee_key,
            {
                "employee_key": employee_key,
                "employee_code": str(row.get("employee_code") or "").strip(),
                "employee_name": str(row.get("employee_name") or "").strip(),
                "roles": set(),
                "shift_count": 0,
                "ca1_count": 0,
                "ca2_count": 0,
                "ca3_count": 0,
                "coefficients": [],
                "warning_texts": [],
            },
        )
        if not item["employee_code"]:
            item["employee_code"] = str(row.get("employee_code") or "").strip()
        if not item["employee_name"]:
            item["employee_name"] = str(row.get("employee_name") or "").strip()

        role_label = str(row.get("role_label") or row.get("role") or "").strip()
        if role_label:
            item["roles"].add(role_label)

        item["shift_count"] += 1
        shift_code = str(row.get("shift_code") or "").strip().upper()
        if shift_code == "CA1":
            item["ca1_count"] += 1
        elif shift_code == "CA2":
            item["ca2_count"] += 1
        elif shift_code == "CA3":
            item["ca3_count"] += 1

        coefficient = row.get("quality_coefficient")
        if coefficient is not None and coefficient != "":
            try:
                item["coefficients"].append(float(coefficient))
            except (TypeError, ValueError):
                pass

        warning_text = _normalize_warning_text(row.get("validation_message"))
        if warning_text:
            item["warning_texts"].append(warning_text)
    return grouped


def _build_preview_row(
    month_key: str,
    attendance_map: dict[str, dict],
    payroll_map: dict[str, dict],
    employee_key: str,
) -> dict:
    attendance_entry = attendance_map.get(employee_key)
    payroll_entry = payroll_map.get(employee_key)

    employee_code = ""
    employee_name = ""
    if attendance_entry:
        employee_code = attendance_entry.get("employee_code", "")
        employee_name = attendance_entry.get("employee_name", "")
    if payroll_entry:
        employee_code = employee_code or payroll_entry.get("employee_code", "")
        employee_name = employee_name or payroll_entry.get("employee_name", "")

    coefficients = attendance_entry.get("coefficients", []) if attendance_entry else []
    if coefficients:
        coefficient_min = round(min(coefficients), 3)
        coefficient_max = round(max(coefficients), 3)
        coefficient_avg = round(sum(coefficients) / len(coefficients), 3)
        coefficient_sum = round(sum(coefficients), 3)
    else:
        coefficient_min = None
        coefficient_max = None
        coefficient_avg = None
        coefficient_sum = None

    warnings: list[str] = []
    attendance_status = "MATCHED"
    if attendance_entry and not payroll_entry:
        attendance_status = "ATTENDANCE_ONLY"
        warnings.append("Co trong cham cong nhung chua co trong bang luong hien co.")
    elif payroll_entry and not attendance_entry:
        attendance_status = "PAYROLL_ONLY"
        warnings.append("Co trong bang luong hien co nhung khong co trong cham cong.")

    if attendance_entry:
        for message in attendance_entry.get("warning_texts", []):
            if message not in warnings:
                warnings.append(message)
        role_summary = ", ".join(sorted(attendance_entry.get("roles", set())))
        shift_count = attendance_entry.get("shift_count", 0)
        ca1_count = attendance_entry.get("ca1_count", 0)
        ca2_count = attendance_entry.get("ca2_count", 0)
        ca3_count = attendance_entry.get("ca3_count", 0)
    else:
        role_summary = ""
        shift_count = 0
        ca1_count = 0
        ca2_count = 0
        ca3_count = 0

    wage_current_amount = round(float(payroll_entry.get("total_wage", 0.0) or 0.0), 2) if payroll_entry else None
    preview_notes = list(warnings)
    preview_notes.append(PREVIEW_DISABLED_NOTE)
    if payroll_entry and payroll_entry.get("is_unallocated"):
        preview_notes.append("Co dong luong tong hop chua phan bo ca nhan, can kiem tra them.")

    return {
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "month": month_key,
        "employee_code": employee_code,
        "employee_key": employee_key,
        "employee_name": employee_name,
        "role_summary": role_summary,
        "shift_count": shift_count,
        "ca1_count": ca1_count,
        "ca2_count": ca2_count,
        "ca3_count": ca3_count,
        "coefficient_min": coefficient_min,
        "coefficient_max": coefficient_max,
        "coefficient_avg": coefficient_avg,
        "coefficient_sum": coefficient_sum,
        "attendance_status": attendance_status,
        "wage_current_amount": wage_current_amount,
        "wage_preview_amount": None,
        "difference_amount": None,
        "preview_note": " ".join(dict.fromkeys(note for note in preview_notes if note)).strip(),
    }


def _classify_payroll_only_entry(payroll_entry: dict) -> tuple[str, str]:
    process_names = sorted((payroll_entry.get("process_summary") or {}).keys())
    process_guess = str(payroll_entry.get("process_guess") or "").strip()
    support_processes = {"Thu gom", "Van chuyen", "Phat", "Qua giang", "Vận chuyển", "Phát", "Quá giang"}
    attendance_processes = {"Khai thac", "Khai thác", "XLNV/PHBC"}

    if process_guess in support_processes or any(name in support_processes for name in process_names):
        return (
            "POSSIBLE_OFFICE_SUPPORT",
            "Co luong o cong doan ho tro, can xac nhan co thuoc pham vi cham cong ca 530100 khong.",
        )
    if process_guess in attendance_processes or any(name in attendance_processes for name in process_names):
        return (
            "MISSING_ATTENDANCE_ENTRY",
            "Co luong nhung chua thay trong cham cong, can kiem tra thieu dong cham cong.",
        )
    if process_names:
        return (
            "POSSIBLE_NON_SHIFT_WORK",
            "Co luong hien co nhung chua thay ca cham cong; co the la cong viec khong di qua bang cham cong ca.",
        )
    return (
        "NO_ATTENDANCE_BUT_HAS_WAGE",
        "Co trong bang luong hien co nhung khong co ban ghi cham cong tuong ung.",
    )


def _build_reconciliation_summary(
    month_status: str,
    attendance_only_count: int,
    payroll_only_employees: list[dict],
    unallocated_rows: list[dict],
    error_count: int,
) -> tuple[dict, list[str]]:
    payroll_only_excluded_count = sum(1 for row in payroll_only_employees if row.get("exclude_from_formula_preview"))
    payroll_only_needs_review_count = sum(1 for row in payroll_only_employees if _needs_review(row))
    unallocated_excluded_count = sum(1 for row in unallocated_rows if row.get("exclude_from_formula_preview"))
    unallocated_needs_review_count = sum(1 for row in unallocated_rows if _needs_review(row))

    reasons: list[str] = []
    if month_status != ATTENDANCE_STATUS_LOCKED:
        reasons.append("Thang cham cong chua LOCKED.")
    if attendance_only_count:
        reasons.append("Con lao dong attendance-only chua doi soat.")
    if payroll_only_needs_review_count:
        reasons.append("Con payroll-only chua phan loai day du.")
    if unallocated_needs_review_count:
        reasons.append("Con unallocated chua phan loai day du.")
    if error_count:
        reasons.append("Con loi validation trong cham cong.")

    return (
        {
            "payroll_only_excluded_count": payroll_only_excluded_count,
            "payroll_only_needs_review_count": payroll_only_needs_review_count,
            "unallocated_excluded_count": unallocated_excluded_count,
            "unallocated_needs_review_count": unallocated_needs_review_count,
            "reconciliation_ready": not reasons,
        },
        reasons,
    )


def build_attendance_wage_preview(month: str) -> dict:
    year_value, month_value, month_key = _normalize_month_text(month)
    attendance_payload = get_attendance_530100(year=year_value, month=month_value)
    payroll_payload = build_payroll_v2(ATTENDANCE_OFFICE_CODE, month_value)
    reconciliation_rules = load_reconciliation_rules()
    payroll_only_rules = reconciliation_rules.get("payroll_only_classification") or {}
    unallocated_rules = reconciliation_rules.get("unallocated_classification") or {}

    attendance_rows = list(attendance_payload.get("rows") or [])
    payroll_rows = [row for row in (payroll_payload.get("payroll_rows") or []) if not row.get("is_unallocated")]
    unallocated_payroll_rows = [row for row in (payroll_payload.get("payroll_rows") or []) if row.get("is_unallocated")]

    attendance_map = _group_attendance_rows(attendance_rows)
    payroll_map = {str(row.get("employee_key") or ""): row for row in payroll_rows if str(row.get("employee_key") or "").strip()}

    all_keys = sorted(
        set(attendance_map) | set(payroll_map),
        key=lambda key: (
            str(attendance_map.get(key, {}).get("employee_name") or payroll_map.get(key, {}).get("employee_name") or ""),
            str(attendance_map.get(key, {}).get("employee_code") or payroll_map.get(key, {}).get("employee_code") or ""),
        ),
    )
    rows = [_build_preview_row(month_key, attendance_map, payroll_map, employee_key) for employee_key in all_keys]

    warnings: list[str] = []
    if attendance_payload.get("status") != ATTENDANCE_STATUS_LOCKED:
        warnings.append("Du lieu cham cong chua chot, chi xem thu.")
    for warning in attendance_payload.get("warnings") or []:
        if warning and warning not in warnings:
            warnings.append(str(warning))

    attendance_only = [row for row in rows if row["attendance_status"] == "ATTENDANCE_ONLY"]
    payroll_only = [row for row in rows if row["attendance_status"] == "PAYROLL_ONLY"]
    attendance_only_employees = [
        {
            "employee_key": row["employee_key"],
            "employee_code": row["employee_code"],
            "employee_name": row["employee_name"],
            "shift_count": row["shift_count"],
            "coefficient_sum": row["coefficient_sum"],
            "note": row["preview_note"],
        }
        for row in attendance_only
    ]

    payroll_only_employees = []
    for row in payroll_only:
        payroll_entry = payroll_map.get(row["employee_key"], {})
        auto_classification, auto_note = _classify_payroll_only_entry(payroll_entry)
        classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
            auto_classification,
            auto_note,
            payroll_only_rules.get(row["employee_key"]),
        )
        payroll_only_employees.append(
            {
                "employee_key": row["employee_key"],
                "employee_code": row["employee_code"],
                "employee_name": row["employee_name"],
                "wage_current_amount": row["wage_current_amount"],
                "payroll_processes": sorted((payroll_entry.get("process_summary") or {}).keys()),
                "auto_classification": auto_classification,
                "classification": classification,
                "manual_classification": classification if classification_source == "MANUAL" else "",
                "manual_note": manual_note,
                "exclude_from_formula_preview": exclude_from_formula_preview,
                "classification_source": classification_source,
                "note": note,
            }
        )

    unallocated_rows = []
    for row in unallocated_payroll_rows:
        process_summary = row.get("process_summary") or {}
        if process_summary:
            for process_name, process_meta in process_summary.items():
                process_code = str(process_name or "").upper().replace(" ", "_")
                auto_classification = "AGGREGATE_PROCESS"
                classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
                    auto_classification,
                    "Dong luong tong hop chua phan bo ca nhan.",
                    unallocated_rules.get(process_code),
                )
                unallocated_rows.append(
                    {
                        "process_key": process_code,
                        "process_code": process_code,
                        "process_name": process_name,
                        "amount": round(float(process_meta.get("wage", 0.0) or 0.0), 2),
                        "auto_classification": auto_classification,
                        "classification": classification,
                        "manual_classification": classification if classification_source == "MANUAL" else "",
                        "manual_note": manual_note,
                        "exclude_from_formula_preview": exclude_from_formula_preview,
                        "classification_source": classification_source,
                        "note": note,
                    }
                )
        else:
            process_code = str(row.get("process_guess") or row.get("employee_name") or "").upper().replace(" ", "_")
            auto_classification = "UNALLOCATED_NEEDS_MAPPING"
            classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
                auto_classification,
                "Dong luong tong hop chua phan bo ca nhan.",
                unallocated_rules.get(process_code),
            )
            unallocated_rows.append(
                {
                    "process_key": process_code,
                    "process_code": process_code,
                    "process_name": row.get("process_guess") or row.get("employee_name") or "",
                    "amount": round(float(row.get("total_wage", 0.0) or 0.0), 2),
                    "auto_classification": auto_classification,
                    "classification": classification,
                    "manual_classification": classification if classification_source == "MANUAL" else "",
                    "manual_note": manual_note,
                    "exclude_from_formula_preview": exclude_from_formula_preview,
                    "classification_source": classification_source,
                    "note": note,
                }
            )

    if attendance_only:
        warnings.append(f"Co {len(attendance_only)} lao dong trong cham cong nhung chua co trong luong hien co.")
    if payroll_only:
        warnings.append(f"Co {len(payroll_only)} lao dong trong luong hien co nhung khong co trong cham cong.")
    if unallocated_payroll_rows:
        warnings.append(f"Co {len(unallocated_payroll_rows)} dong luong tong hop chua phan bo ca nhan.")

    grouped_warning_counts: dict[str, int] = defaultdict(int)
    error_count = 0
    for row in attendance_rows:
        if row.get("valid_status") == "ERROR":
            error_count += 1
        if row.get("valid_status") == "WARNING" and row.get("validation_message"):
            grouped_warning_counts[str(row["validation_message"])] += 1
    for message, count in grouped_warning_counts.items():
        warnings.append(f"{message} ({count} dong)")

    warning_items = [
        {
            "type": "MONTH_NOT_LOCKED",
            "count": 1,
            "description": "Du lieu cham cong chua chot, chi xem thu.",
        }
    ] if attendance_payload.get("status") != ATTENDANCE_STATUS_LOCKED else []
    if attendance_only:
        warning_items.append(
            {
                "type": "ATTENDANCE_ONLY",
                "count": len(attendance_only),
                "description": "Co lao dong trong cham cong nhung chua co trong luong hien co.",
            }
        )
    if payroll_only:
        warning_items.append(
            {
                "type": "PAYROLL_ONLY",
                "count": len(payroll_only),
                "description": "Co lao dong trong luong hien co nhung khong co trong cham cong.",
            }
        )
    if unallocated_payroll_rows:
        warning_items.append(
            {
                "type": "UNALLOCATED",
                "count": len(unallocated_payroll_rows),
                "description": "Co dong luong tong hop chua phan bo ca nhan.",
            }
        )
    for message, count in grouped_warning_counts.items():
        warning_items.append(
            {
                "type": "ATTENDANCE_WARNING",
                "count": count,
                "description": message,
            }
        )

    reconciliation_summary, reconciliation_reasons = _build_reconciliation_summary(
        attendance_payload.get("status") or "DRAFT",
        len(attendance_only),
        payroll_only_employees,
        unallocated_rows,
        error_count,
    )
    if reconciliation_summary["payroll_only_needs_review_count"]:
        warning_items.append(
            {
                "type": "PAYROLL_ONLY_NEEDS_REVIEW",
                "count": reconciliation_summary["payroll_only_needs_review_count"],
                "description": "Con payroll-only chua duoc phan loai thu cong.",
            }
        )
    if reconciliation_summary["unallocated_needs_review_count"]:
        warning_items.append(
            {
                "type": "UNALLOCATED_NEEDS_REVIEW",
                "count": reconciliation_summary["unallocated_needs_review_count"],
                "description": "Con unallocated chua duoc phan loai thu cong.",
            }
        )

    summary = {
        "attendance_row_count": len(attendance_rows),
        "attendance_employee_count": len(attendance_map),
        "payroll_employee_count": len(payroll_rows),
        "matched_employee_count": len([row for row in rows if row["attendance_status"] == "MATCHED"]),
        "attendance_only_count": len(attendance_only),
        "payroll_only_count": len(payroll_only),
        "unallocated_count": len(unallocated_rows),
        "warning_count": len(warnings),
        "error_count": error_count,
        "current_wage_total": round(sum(float(row.get("wage_current_amount") or 0.0) for row in rows), 2),
        "preview_wage_total": None,
        "difference_total": None,
        "preview_formula_status": PREVIEW_FORMULA_PENDING_STATUS,
        **reconciliation_summary,
    }

    return {
        "month": month_key,
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "month_status": attendance_payload.get("status") or "DRAFT",
        "summary": summary,
        "rows": rows,
        "attendance_only_employees": attendance_only_employees,
        "payroll_only_employees": payroll_only_employees,
        "unallocated_rows": unallocated_rows,
        "warnings": warnings,
        "warning_items": warning_items,
        "reconciliation_reasons": reconciliation_reasons,
        "reconciliation_rules_path": str(RECONCILIATION_RULES_PATH),
        "generated_at": _now_iso(),
        "preview_mode": "READ_ONLY",
        "payroll_source_month": payroll_payload.get("selected_month"),
    }


def build_reconciliation_template(month: str) -> dict:
    payload = build_attendance_wage_preview(month)
    payroll_only_rows = [
        {
            "employee_key": row.get("employee_key"),
            "employee_code": row.get("employee_code"),
            "employee_name": row.get("employee_name"),
            "wage_current_amount": row.get("wage_current_amount"),
            "auto_classification": row.get("auto_classification") or row.get("classification"),
            "manual_classification": row.get("manual_classification") or "",
            "manual_note": row.get("manual_note") or "",
            "exclude_from_formula_preview": row.get("exclude_from_formula_preview", False),
        }
        for row in payload.get("payroll_only_employees") or []
    ]
    unallocated_rows = [
        {
            "process_key": row.get("process_key") or row.get("process_code"),
            "process_code": row.get("process_code"),
            "process_name": row.get("process_name"),
            "amount": row.get("amount"),
            "auto_classification": row.get("auto_classification") or row.get("classification"),
            "manual_classification": row.get("manual_classification") or "",
            "manual_note": row.get("manual_note") or "",
            "exclude_from_formula_preview": row.get("exclude_from_formula_preview", False),
        }
        for row in payload.get("unallocated_rows") or []
    ]
    return {
        "month": payload.get("month"),
        "rules_path": payload.get("reconciliation_rules_path"),
        "payroll_only_rows": payroll_only_rows,
        "unallocated_rows": unallocated_rows,
    }


def build_rules_payload_from_template_rows(payroll_rows: list[dict], unallocated_rows: list[dict]) -> dict:
    rules = _empty_rules()
    for row in payroll_rows:
        employee_key = str(row.get("employee_key") or "").strip()
        if not employee_key:
            continue
        rules["payroll_only_classification"][employee_key] = {
            "classification": _normalize_classification(row.get("manual_classification")),
            "note": str(row.get("manual_note") or "").strip(),
            "exclude_from_formula_preview": _parse_bool(row.get("exclude_from_formula_preview")),
        }
    for row in unallocated_rows:
        process_key = str(row.get("process_key") or row.get("process_code") or "").strip()
        if not process_key:
            continue
        rules["unallocated_classification"][process_key] = {
            "classification": _normalize_classification(row.get("manual_classification")),
            "note": str(row.get("manual_note") or "").strip(),
            "exclude_from_formula_preview": _parse_bool(row.get("exclude_from_formula_preview")),
        }
    return rules


def export_attendance_wage_preview(month: str) -> Path:
    payload = build_attendance_wage_preview(month)
    rows_df = pd.DataFrame(payload.get("rows") or [])
    summary_df = pd.DataFrame(
        [
            {
                "office_code": payload["office_code"],
                "office_name": payload["office_name"],
                "month": payload["month"],
                "month_status": payload["month_status"],
                **(payload.get("summary") or {}),
            }
        ]
    )
    warnings_df = pd.DataFrame(payload.get("warning_items") or [], columns=["type", "count", "description"])
    reconciliation_df = pd.DataFrame(
        [
            {"metric": "attendance_employee_count", "value": (payload.get("summary") or {}).get("attendance_employee_count")},
            {"metric": "payroll_employee_count", "value": (payload.get("summary") or {}).get("payroll_employee_count")},
            {"metric": "matched_employee_count", "value": (payload.get("summary") or {}).get("matched_employee_count")},
            {"metric": "attendance_only_count", "value": (payload.get("summary") or {}).get("attendance_only_count")},
            {"metric": "payroll_only_count", "value": (payload.get("summary") or {}).get("payroll_only_count")},
            {"metric": "unallocated_count", "value": (payload.get("summary") or {}).get("unallocated_count")},
            {"metric": "warning_count", "value": (payload.get("summary") or {}).get("warning_count")},
            {"metric": "error_count", "value": (payload.get("summary") or {}).get("error_count")},
            {"metric": "payroll_only_excluded_count", "value": (payload.get("summary") or {}).get("payroll_only_excluded_count")},
            {"metric": "payroll_only_needs_review_count", "value": (payload.get("summary") or {}).get("payroll_only_needs_review_count")},
            {"metric": "unallocated_excluded_count", "value": (payload.get("summary") or {}).get("unallocated_excluded_count")},
            {"metric": "unallocated_needs_review_count", "value": (payload.get("summary") or {}).get("unallocated_needs_review_count")},
            {"metric": "reconciliation_ready", "value": (payload.get("summary") or {}).get("reconciliation_ready")},
        ]
    )
    payroll_only_df = pd.DataFrame(
        payload.get("payroll_only_employees") or [],
        columns=[
            "employee_key",
            "employee_code",
            "employee_name",
            "wage_current_amount",
            "payroll_processes",
            "auto_classification",
            "classification",
            "manual_classification",
            "manual_note",
            "exclude_from_formula_preview",
            "classification_source",
            "note",
        ],
    )
    unallocated_df = pd.DataFrame(
        payload.get("unallocated_rows") or [],
        columns=[
            "process_key",
            "process_code",
            "process_name",
            "amount",
            "auto_classification",
            "classification",
            "manual_classification",
            "manual_note",
            "exclude_from_formula_preview",
            "classification_source",
            "note",
        ],
    )
    formula_note_df = pd.DataFrame(
        [
            {"section": "STATUS", "note": PREVIEW_FORMULA_PENDING_STATUS},
            {"note": "Day la du lieu preview, chua ghi vao luong chinh."},
            {"note": "Khong thay doi don gia va cong thuc luong chinh hien co."},
            {"note": "He so cham cong duoc tong hop de doi chieu voi luong hien co cua 530100."},
            {"note": "Chi nen dung lam can cu tinh chinh thuc khi thang cham cong da LOCKED va da xu ly het canh bao."},
            {"note": PREVIEW_DISABLED_NOTE},
            {"section": "PHUONG_AN_A", "note": "Phan bo lai trong noi bo tong luong hien co theo tong he so/so ca, khong tang tong quy luong."},
            {"section": "PHUONG_AN_B", "note": "Nhan he so vao don gia/ngay cong/ca neu duoc duyet ro cong thuc va kiem soat tong quy luong."},
            {"section": "PHUONG_AN_C", "note": "Chi xuat chi so cham cong, he so, canh bao; chua tinh tien."},
        ]
    )
    if payload.get("month_status") != ATTENDANCE_STATUS_LOCKED:
        formula_note_df.loc[len(formula_note_df)] = {
            "section": "MONTH_WARNING",
            "note": "Du lieu cham cong chua chot, chi xem thu.",
        }
    for reason in payload.get("reconciliation_reasons") or []:
        formula_note_df.loc[len(formula_note_df)] = {
            "section": "RECONCILIATION_BLOCKER",
            "note": reason,
        }

    handle = tempfile.NamedTemporaryFile(
        prefix=f"attendance_wage_preview_530100_{payload['month'].replace('-', '_')}_",
        suffix=".xlsx",
        delete=False,
    )
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        rows_df.to_excel(writer, sheet_name="Preview_Luong_530100", index=False)
        summary_df.to_excel(writer, sheet_name="ChamCong_Summary", index=False)
        warnings_df.to_excel(writer, sheet_name="CanhBao", index=False)
        reconciliation_df.to_excel(writer, sheet_name="DoiSoat", index=False)
        payroll_only_df.to_excel(writer, sheet_name="PayrollOnly", index=False)
        unallocated_df.to_excel(writer, sheet_name="Unallocated", index=False)
        formula_note_df.to_excel(writer, sheet_name="GhiChu_CongThuc", index=False)

    workbook = load_workbook(temp_path)
    for sheet_name in workbook.sheetnames:
        ws = workbook[sheet_name]
        ws.freeze_panes = "A2"
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = ws.dimensions
    workbook.save(temp_path)
    return temp_path
