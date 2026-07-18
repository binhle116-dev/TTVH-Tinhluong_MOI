from __future__ import annotations

import json
import tempfile
import unicodedata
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
PAYROLL_WARNING_NO_EMPLOYEE_ROWS = "PAYROLL_HAS_AMOUNT_BUT_NO_EMPLOYEE_ROWS"
ALLOCATION_METHOD_A1 = "A1_COEFFICIENT_WEIGHTED"
ALLOCATION_METHOD_A2 = "A2_SHIFT_COUNT"
DEFAULT_ALLOCATION_METHOD = ALLOCATION_METHOD_A1
ALLOWED_ALLOCATION_METHODS = {
    ALLOCATION_METHOD_A1,
    ALLOCATION_METHOD_A2,
}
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
ALLOWED_ATTENDANCE_ONLY_CLASSIFICATIONS = {
    "MISSING_PAYROLL_ENTRY",
    "VALID_ATTENDANCE_ONLY_FOR_ALLOCATION",
    "EXCLUDE_FROM_ATTENDANCE_PREVIEW",
    "NEEDS_PAYROLL_MAPPING",
    "UNKNOWN",
}
RECONCILIATION_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "attendance_530100_reconciliation_rules.json"
RECONCILIATION_RULES_SAMPLE_PATH = Path(__file__).resolve().parents[2] / "config" / "attendance_530100_reconciliation_rules.sample.json"
EMPLOYEE_MATCH_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "attendance_530100_employee_match_rules.json"
EMPLOYEE_MATCH_RULES_SAMPLE_PATH = Path(__file__).resolve().parents[2] / "config" / "attendance_530100_employee_match_rules.sample.json"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def get_reconciliation_rules_path() -> Path:
    return RECONCILIATION_RULES_PATH


def get_reconciliation_rules_sample_path() -> Path:
    return RECONCILIATION_RULES_SAMPLE_PATH


def get_employee_match_rules_path() -> Path:
    return EMPLOYEE_MATCH_RULES_PATH


def get_employee_match_rules_sample_path() -> Path:
    return EMPLOYEE_MATCH_RULES_SAMPLE_PATH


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


def normalize_allocation_method(value: Any) -> str:
    method = str(value or "").strip().upper() or DEFAULT_ALLOCATION_METHOD
    if method not in ALLOWED_ALLOCATION_METHODS:
        raise ValueError("allocation_method khong hop le")
    return method


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value or "").strip().lower()
    return text in {"1", "true", "yes", "y", "x"}


def _normalize_classification(value: Any, allowed: set[str] | None = None) -> str:
    classification = str(value or "").strip().upper() or "UNKNOWN"
    allowed_values = allowed or ALLOWED_RECONCILIATION_CLASSIFICATIONS
    return classification if classification in allowed_values else "UNKNOWN"


def _maybe_fix_mojibake_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    if not any(marker in text for marker in ("Ã", "Æ", "áº", "á»", "Ä", "Ð", "ð")):
        return text
    try:
        fixed = text.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
    return fixed or text


def normalize_employee_code(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or ""))
    text = "".join(text.split()).upper()
    return text


def normalize_employee_name(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or ""))
    text = " ".join(text.split())
    return text.casefold()


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _comparable_employee_name(value: Any) -> str:
    normalized = _strip_accents(normalize_employee_name(value))
    return "".join(char for char in normalized if char.isalnum())


def build_employee_key(employee_code: Any, employee_name: Any, office_code: Any) -> str:
    normalized_code = normalize_employee_code(employee_code)
    if normalized_code:
        return f"HRM::{normalized_code}"
    normalized_name = normalize_employee_name(employee_name)
    office_text = str(office_code or "").strip()
    if normalized_name:
        return f"NAME::{office_text}::{normalized_name}"
    return f"UNKNOWN::{office_text}"


def _empty_rules() -> dict:
    return {
        "attendance_only_classification": {},
        "payroll_only_classification": {},
        "unallocated_classification": {},
    }


def _empty_employee_match_rules() -> dict:
    return {
        "manual_employee_matches": {},
    }


def get_rule_classification(rule: dict | None, allowed: set[str] | None = None) -> str:
    payload = rule or {}
    return _normalize_classification(
        payload.get("manual_classification") or payload.get("classification"),
        allowed,
    )


def get_rule_note(rule: dict | None) -> str:
    payload = rule or {}
    return str(payload.get("manual_note") or payload.get("note") or "").strip()


def _normalize_process_key(value: Any) -> str:
    text = _maybe_fix_mojibake_text(value)
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = _strip_accents(text)
    text = text.upper()
    pieces = []
    current = []
    for char in text:
        if char.isalnum():
            current.append(char)
            continue
        if current:
            pieces.append("".join(current))
            current = []
    if current:
        pieces.append("".join(current))
    return "_".join(piece for piece in pieces if piece)


def _candidate_process_keys(*values: Any) -> list[str]:
    candidates: list[str] = []
    for value in values:
        raw = str(value or "").strip()
        fixed = _maybe_fix_mojibake_text(raw).strip()
        for item in (raw, fixed, raw.upper().replace(" ", "_"), fixed.upper().replace(" ", "_"), _normalize_process_key(raw), _normalize_process_key(fixed)):
            normalized = str(item or "").strip()
            if normalized and normalized not in candidates:
                candidates.append(normalized)
    return candidates


def _find_rule_by_candidate_keys(
    rules: dict[str, Any],
    candidate_keys: list[str],
    *,
    normalizer=None,
) -> tuple[str | None, dict | None]:
    if not rules:
        return None, None
    exact_lookup: dict[str, tuple[str, dict]] = {}
    normalized_lookup: dict[str, tuple[str, dict]] = {}
    for raw_key, raw_rule in rules.items():
        key = str(raw_key or "").strip()
        if not key or not isinstance(raw_rule, dict):
            continue
        exact_lookup.setdefault(key, (key, raw_rule))
        if normalizer is not None:
            normalized_key = str(normalizer(key) or "").strip()
            if normalized_key:
                normalized_lookup.setdefault(normalized_key, (key, raw_rule))
    for candidate in candidate_keys:
        exact_match = exact_lookup.get(str(candidate or "").strip())
        if exact_match:
            return exact_match
    if normalizer is not None:
        for candidate in candidate_keys:
            normalized_candidate = str(normalizer(candidate) or "").strip()
            if not normalized_candidate:
                continue
            normalized_match = normalized_lookup.get(normalized_candidate)
            if normalized_match:
                return normalized_match
    return None, None


def _attendance_rule_candidates(row: dict, attendance_entry: dict | None) -> list[str]:
    candidates: list[str] = []
    employee_key = str(row.get("employee_key") or "").strip()
    employee_code = str(row.get("employee_code") or "").strip()
    normalized_code = normalize_employee_code(employee_code)
    source_keys = sorted(attendance_entry.get("source_employee_keys") or []) if attendance_entry else []
    for value in [employee_key, employee_code, normalized_code]:
        text = str(value or "").strip()
        if text and text not in candidates:
            candidates.append(text)
    if normalized_code:
        for value in [f"HRM::{normalized_code}", f"hrm::{normalized_code}", f"HRM::{employee_code.strip()}"]:
            text = str(value or "").strip()
            if text and text not in candidates:
                candidates.append(text)
    for value in source_keys:
        text = str(value or "").strip()
        if text and text not in candidates:
            candidates.append(text)
    return candidates


def _normalize_rule_payload(rule: dict | None, *, allowed: set[str]) -> dict:
    payload = dict(rule or {})
    classification = get_rule_classification(payload, allowed)
    note = get_rule_note(payload)
    return {
        "classification": classification,
        "manual_classification": str(payload.get("manual_classification") or classification).strip().upper() if classification else "",
        "note": note,
        "manual_note": str(payload.get("manual_note") or note).strip(),
        "exclude_from_formula_preview": _parse_bool(payload.get("exclude_from_formula_preview", False)),
    }


def validate_reconciliation_rules_payload(payload: dict | None) -> dict:
    data = payload or {}
    errors: list[str] = []
    attendance_only_rules = data.get("attendance_only_classification")
    payroll_only_rules = data.get("payroll_only_classification")
    unallocated_rules = data.get("unallocated_classification")

    if attendance_only_rules is None:
        attendance_only_rules = {}
    if payroll_only_rules is None:
        payroll_only_rules = {}
    if unallocated_rules is None:
        unallocated_rules = {}
    if not isinstance(attendance_only_rules, dict):
        errors.append("attendance_only_classification phai la object.")
        attendance_only_rules = {}
    if not isinstance(payroll_only_rules, dict):
        errors.append("payroll_only_classification phai la object.")
        payroll_only_rules = {}
    if not isinstance(unallocated_rules, dict):
        errors.append("unallocated_classification phai la object.")
        unallocated_rules = {}

    unknown_count = 0
    exclude_count = 0
    missing_note_count = 0

    stats = {
        "attendance_only_rule_count": len(attendance_only_rules),
        "attendance_only_unknown_count": 0,
        "attendance_only_exclude_count": 0,
        "attendance_only_missing_note_count": 0,
        "payroll_only_rule_count": len(payroll_only_rules),
        "payroll_only_unknown_count": 0,
        "payroll_only_exclude_count": 0,
        "payroll_only_missing_note_count": 0,
        "unallocated_rule_count": len(unallocated_rules),
        "unallocated_unknown_count": 0,
        "unallocated_exclude_count": 0,
        "unallocated_missing_note_count": 0,
    }

    def validate_entry(section: str, key: str, rule: Any, allowed: set[str], prefix: str) -> None:
        nonlocal unknown_count, exclude_count, missing_note_count
        if not isinstance(rule, dict):
            errors.append(f"{section}.{key} phai la object.")
            return
        classification = get_rule_classification(rule, allowed)
        if classification not in allowed:
            errors.append(f"{section}.{key}.classification khong hop le: {classification or '<empty>'}.")
        if classification == "UNKNOWN":
            unknown_count += 1
            stats[f"{prefix}_unknown_count"] += 1
        exclude_value = rule.get("exclude_from_formula_preview", False)
        if not isinstance(exclude_value, bool):
            errors.append(f"{section}.{key}.exclude_from_formula_preview phai la true/false.")
        elif exclude_value:
            exclude_count += 1
            stats[f"{prefix}_exclude_count"] += 1
        note = get_rule_note(rule)
        if not note:
            missing_note_count += 1
            stats[f"{prefix}_missing_note_count"] += 1

    for key, rule in attendance_only_rules.items():
        validate_entry("attendance_only_classification", str(key), rule, ALLOWED_ATTENDANCE_ONLY_CLASSIFICATIONS, "attendance_only")
    for key, rule in payroll_only_rules.items():
        validate_entry("payroll_only_classification", str(key), rule, ALLOWED_RECONCILIATION_CLASSIFICATIONS, "payroll_only")
    for key, rule in unallocated_rules.items():
        validate_entry("unallocated_classification", str(key), rule, ALLOWED_RECONCILIATION_CLASSIFICATIONS, "unallocated")

    return {
        "valid": not errors,
        "errors": errors,
        "stats": {
            **stats,
            "unknown_count": unknown_count,
            "exclude_from_formula_preview_count": exclude_count,
            "missing_note_count": missing_note_count,
        },
    }


def load_reconciliation_rules() -> dict:
    if not RECONCILIATION_RULES_PATH.exists():
        return _empty_rules()
    try:
        payload = json.loads(RECONCILIATION_RULES_PATH.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return _empty_rules()
    validation = validate_reconciliation_rules_payload(payload)
    if not validation["valid"]:
        return _empty_rules()
    return {
        "attendance_only_classification": {
            str(key): _normalize_rule_payload(value, allowed=ALLOWED_ATTENDANCE_ONLY_CLASSIFICATIONS)
            for key, value in (payload.get("attendance_only_classification") or {}).items()
            if isinstance(value, dict)
        },
        "payroll_only_classification": {
            str(key): _normalize_rule_payload(value, allowed=ALLOWED_RECONCILIATION_CLASSIFICATIONS)
            for key, value in (payload.get("payroll_only_classification") or {}).items()
            if isinstance(value, dict)
        },
        "unallocated_classification": {
            str(key): _normalize_rule_payload(value, allowed=ALLOWED_RECONCILIATION_CLASSIFICATIONS)
            for key, value in (payload.get("unallocated_classification") or {}).items()
            if isinstance(value, dict)
        },
    }


def load_employee_match_rules() -> dict:
    if not EMPLOYEE_MATCH_RULES_PATH.exists():
        return _empty_employee_match_rules()
    try:
        payload = json.loads(EMPLOYEE_MATCH_RULES_PATH.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return _empty_employee_match_rules()
    manual_matches = payload.get("manual_employee_matches")
    if not isinstance(manual_matches, dict):
        return _empty_employee_match_rules()
    normalized_rules: dict[str, dict[str, str]] = {}
    for attendance_key, item in manual_matches.items():
        if not isinstance(item, dict):
            continue
        payroll_employee_key = str(item.get("payroll_employee_key") or "").strip()
        if not payroll_employee_key:
            continue
        normalized_rules[str(attendance_key).strip()] = {
            "payroll_employee_key": payroll_employee_key,
            "note": str(item.get("note") or "").strip(),
        }
    return {
        "manual_employee_matches": normalized_rules,
    }


def _normalize_manual_rule(rule: dict | None) -> dict:
    return _normalize_rule_payload(rule, allowed=ALLOWED_RECONCILIATION_CLASSIFICATIONS)


def _apply_manual_rule(
    auto_classification: str,
    auto_note: str,
    rule: dict | None,
    *,
    allowed: set[str] | None = None,
) -> tuple[str, str, bool, str, str]:
    if not rule:
        return auto_classification, auto_note, False, "AUTO_DETECTED", ""
    manual_rule = _normalize_rule_payload(rule, allowed=allowed or ALLOWED_RECONCILIATION_CLASSIFICATIONS)
    manual_classification = _normalize_classification(manual_rule["classification"], allowed)
    return (
        manual_classification,
        manual_rule["note"] or auto_note,
        manual_rule["exclude_from_formula_preview"],
        "MANUAL",
        manual_rule["manual_note"] or manual_rule["note"],
    )


def _attendance_only_needs_review(item: dict) -> bool:
    classification = str(item.get("classification") or "").strip().upper()
    source = str(item.get("classification_source") or "").strip().upper()
    note = str(item.get("manual_note") or item.get("note") or "").strip()
    if not item.get("rule_key_matched"):
        return True
    if classification in {"", "UNKNOWN", "NEEDS_PAYROLL_MAPPING"}:
        return True
    if classification in {"VALID_ATTENDANCE_ONLY_FOR_ALLOCATION", "EXCLUDE_FROM_ATTENDANCE_PREVIEW"}:
        return False
    if classification == "MISSING_PAYROLL_ENTRY":
        return not (source == "MANUAL" and bool(note))
    return False


def _payroll_only_needs_review(item: dict) -> bool:
    classification = str(item.get("classification") or "").strip().upper()
    if not item.get("rule_key_matched"):
        return True
    return classification in {"", "UNKNOWN"}


def _unallocated_needs_review(item: dict) -> bool:
    classification = str(item.get("classification") or "").strip().upper()
    if not item.get("rule_key_matched"):
        return True
    return classification not in {"AGGREGATE_PROCESS", "EXCLUDE_FROM_ATTENDANCE_PREVIEW"}


def _classify_attendance_only_entry(attendance_entry: dict) -> tuple[str, str]:
    shift_count = int(attendance_entry.get("shift_count", 0) or 0)
    coefficient_sum = round(sum(attendance_entry.get("coefficients", []) or []), 3)
    if shift_count > 0 and coefficient_sum > 0:
        return (
            "MISSING_PAYROLL_ENTRY",
            "Co cham cong nhung chua co dong luong ca nhan tuong ung.",
        )
    return (
        "NEEDS_PAYROLL_MAPPING",
        "Can kiem tra mapping payroll cho lao dong attendance-only.",
    )


def _base_identity_entry(source: str, employee_key: str, employee_code: Any, employee_name: Any, office_code: Any) -> dict[str, Any]:
    return {
        "source": source,
        "employee_key": employee_key,
        "employee_code": str(employee_code or "").strip(),
        "employee_name": str(employee_name or "").strip(),
        "normalized_employee_code": normalize_employee_code(employee_code),
        "normalized_employee_name": normalize_employee_name(employee_name),
        "comparable_employee_name": _comparable_employee_name(employee_name),
        "office_code": str(office_code or "").strip(),
    }


def _group_attendance_rows(rows: list[dict]) -> dict[str, dict]:
    grouped: dict[str, dict] = {}
    for row in rows:
        employee_key = build_employee_key(row.get("employee_code"), row.get("employee_name"), ATTENDANCE_OFFICE_CODE)
        base = _base_identity_entry(
            "ATTENDANCE",
            employee_key,
            row.get("employee_code"),
            row.get("employee_name"),
            ATTENDANCE_OFFICE_CODE,
        )
        item = grouped.setdefault(
            employee_key,
            {
                **base,
                "roles": set(),
                "shift_count": 0,
                "ca1_count": 0,
                "ca2_count": 0,
                "ca3_count": 0,
                "coefficients": [],
                "warning_texts": [],
                "source_employee_keys": set(),
            },
        )
        source_key = str(row.get("employee_key") or "").strip()
        if source_key:
            item["source_employee_keys"].add(source_key)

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


def _merge_process_summary(target: dict[str, dict], source: dict[str, dict] | None) -> dict[str, dict]:
    for process_name, meta in (source or {}).items():
        current = target.setdefault(
            process_name,
            {
                "output_count": 0,
                "total_weight_kg": 0.0,
                "total_trips": 0,
                "wage": 0.0,
            },
        )
        current["output_count"] += int(meta.get("output_count", 0) or 0)
        current["total_weight_kg"] = round(float(current["total_weight_kg"]) + float(meta.get("total_weight_kg", 0.0) or 0.0), 3)
        current["total_trips"] += int(meta.get("total_trips", 0) or 0)
        current["wage"] = round(float(current["wage"]) + float(meta.get("wage", 0.0) or 0.0), 2)
    return target


def _group_payroll_rows(rows: list[dict]) -> dict[str, dict]:
    grouped: dict[str, dict] = {}
    for row in rows:
        office_code = str(row.get("office_code") or ATTENDANCE_OFFICE_CODE).strip()
        employee_key = build_employee_key(row.get("employee_code"), row.get("employee_name"), office_code)
        base = _base_identity_entry(
            "PAYROLL",
            employee_key,
            row.get("employee_code"),
            row.get("employee_name"),
            office_code,
        )
        item = grouped.setdefault(
            employee_key,
            {
                **base,
                "office_name": str(row.get("office_name") or "").strip(),
                "phone": str(row.get("phone") or "").strip(),
                "job_title": str(row.get("job_title") or "").strip(),
                "contract_type": str(row.get("contract_type") or "").strip(),
                "process_guess": str(row.get("process_guess") or "").strip(),
                "process_summary": {},
                "total_wage": 0.0,
                "previous_total_wage": 0.0,
                "delta_wage": 0.0,
                "delta_pct": 0.0,
                "explanation": "",
                "source_employee_keys": set(),
            },
        )
        source_key = str(row.get("employee_key") or "").strip()
        if source_key:
            item["source_employee_keys"].add(source_key)
        item["total_wage"] = round(float(item["total_wage"]) + float(row.get("total_wage", 0.0) or 0.0), 2)
        item["previous_total_wage"] = round(
            float(item["previous_total_wage"]) + float(row.get("previous_total_wage", 0.0) or 0.0),
            2,
        )
        item["delta_wage"] = round(float(item["delta_wage"]) + float(row.get("delta_wage", 0.0) or 0.0), 2)
        item["delta_pct"] = float(row.get("delta_pct", item["delta_pct"]) or 0.0)
        item["explanation"] = item["explanation"] or str(row.get("explanation") or "").strip()
        item["process_summary"] = _merge_process_summary(item["process_summary"], row.get("process_summary") or {})
    return grouped


def _build_preview_row(
    month_key: str,
    employee_key: str,
    attendance_entry: dict | None,
    payroll_entry: dict | None,
    attendance_status: str,
    match_reason: str,
) -> dict:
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
    if attendance_status == "ATTENDANCE_ONLY":
        warnings.append("Co trong cham cong nhung chua co trong bang luong hien co.")
    elif attendance_status == "PAYROLL_ONLY":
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
    if payroll_entry and attendance_status == "MATCHED_MANUAL":
        preview_notes.append("Da ghep theo manual employee match rule.")
    if match_reason and match_reason not in {"MATCHED_BY_NORMALIZED_EMPLOYEE_KEY", "MATCHED_BY_MANUAL_RULE"}:
        preview_notes.append(match_reason)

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
        "attendance_status": "MATCHED" if attendance_status == "MATCHED_MANUAL" else attendance_status,
        "match_status": attendance_status,
        "match_reason": match_reason,
        "wage_current_amount": wage_current_amount,
        "wage_preview_amount": None,
        "difference_amount": None,
        "allocation_method": "",
        "allocation_base_shift_count": shift_count,
        "allocation_base_coefficient_sum": coefficient_sum if coefficient_sum is not None else 0.0,
        "allocation_weight": 0.0,
        "allocation_ratio": 0.0,
        "allocated_preview_amount": None,
        "allocation_note": "",
        "preview_note": " ".join(dict.fromkeys(note for note in preview_notes if note)).strip(),
        "payroll_employee_key": payroll_entry.get("employee_key", "") if payroll_entry else "",
    }


def _apply_preview_allocation(
    rows: list[dict],
    *,
    payroll_source_status: str,
    payroll_unallocated_amount: float,
    attendance_status: str,
    reconciliation_ready: bool,
    allocation_method: str,
) -> tuple[dict[str, Any], list[str]]:
    rounded_total_amount = int(round(float(payroll_unallocated_amount or 0.0)))
    summary = {
        "allocation_status": "NO_AMOUNT",
        "allocation_method": allocation_method,
        "allocation_total_amount": rounded_total_amount,
        "allocation_allocated_total": 0,
        "allocation_rounding_difference": 0,
        "allocation_employee_count": 0,
        "allocation_warning_count": 0,
    }
    warnings: list[str] = []

    if payroll_source_status != "ONLY_UNALLOCATED" or rounded_total_amount <= 0:
        return summary, warnings

    candidates = [row for row in rows if row.get("attendance_status") in {"MATCHED", "ATTENDANCE_ONLY"}]
    if allocation_method == ALLOCATION_METHOD_A1:
        for row in candidates:
            row["allocation_weight"] = float(row.get("allocation_base_coefficient_sum") or 0.0)
            row["allocation_note"] = "Preview A1 theo tong he so cham cong."
    else:
        for row in candidates:
            row["allocation_weight"] = float(row.get("allocation_base_shift_count") or 0.0)
            row["allocation_note"] = "Preview A2 theo tong so ca."

    total_weight = round(sum(float(row.get("allocation_weight") or 0.0) for row in candidates), 6)
    if attendance_status != ATTENDANCE_STATUS_LOCKED:
        warnings.append("Du lieu cham cong chua chot, chi xem thu.")
    if not reconciliation_ready:
        warnings.append("Du lieu doi soat chua san sang, ket qua phan bo chi de tham khao.")
    if total_weight <= 0:
        summary["allocation_status"] = "CANNOT_ALLOCATE_ZERO_WEIGHT"
        summary["allocation_warning_count"] = len(warnings)
        for row in rows:
            if row.get("attendance_status") == "PAYROLL_ONLY":
                row["allocation_note"] = "Khong phan bo cho payroll-only; pham vi preview chi ap dung tren cham cong 530100."
        return summary, warnings

    summary["allocation_status"] = "PREVIEW_ONLY"
    summary["allocation_employee_count"] = sum(1 for row in candidates if float(row.get("allocation_weight") or 0.0) > 0.0)

    max_weight_key = None
    max_weight_value = -1.0
    allocated_total = 0
    for row in candidates:
        weight = float(row.get("allocation_weight") or 0.0)
        ratio = weight / total_weight if total_weight > 0 else 0.0
        allocated_amount = int(round(rounded_total_amount * ratio))
        row["allocation_method"] = allocation_method
        row["allocation_ratio"] = round(ratio, 6)
        row["allocated_preview_amount"] = allocated_amount
        row["wage_preview_amount"] = allocated_amount
        current_amount = row.get("wage_current_amount")
        row["difference_amount"] = allocated_amount if current_amount is None else round(allocated_amount - float(current_amount or 0.0), 2)
        allocated_total += allocated_amount
        if weight > max_weight_value:
            max_weight_value = weight
            max_weight_key = row.get("employee_key")

    rounding_difference = int(rounded_total_amount - allocated_total)
    if rounding_difference and max_weight_key:
        for row in candidates:
            if row.get("employee_key") != max_weight_key:
                continue
            row["allocated_preview_amount"] = int((row.get("allocated_preview_amount") or 0) + rounding_difference)
            row["wage_preview_amount"] = row["allocated_preview_amount"]
            current_amount = row.get("wage_current_amount")
            row["difference_amount"] = row["allocated_preview_amount"] if current_amount is None else round(
                float(row["allocated_preview_amount"]) - float(current_amount or 0.0),
                2,
            )
            row["allocation_note"] = f"{row.get('allocation_note', '')} Dieu chinh chenhlech lam tron {rounding_difference:+d} dong.".strip()
            break

    for row in rows:
        if row.get("attendance_status") == "PAYROLL_ONLY":
            row["allocation_note"] = "Khong phan bo cho payroll-only; pham vi preview chi ap dung tren cham cong 530100."

    summary["allocation_allocated_total"] = sum(int(row.get("allocated_preview_amount") or 0) for row in candidates)
    summary["allocation_rounding_difference"] = int(rounded_total_amount - summary["allocation_allocated_total"])
    summary["allocation_warning_count"] = len(warnings)
    return summary, warnings


def _classify_payroll_only_entry(payroll_entry: dict) -> tuple[str, str]:
    process_names = sorted((payroll_entry.get("process_summary") or {}).keys())
    process_guess = str(payroll_entry.get("process_guess") or "").strip()
    support_processes = {"Thu gom", "Van chuyen", "Phat", "Qua giang", "Váº­n chuyá»ƒn", "PhÃ¡t", "QuÃ¡ giang"}
    attendance_processes = {"Khai thac", "Khai thÃ¡c", "XLNV/PHBC"}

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
    attendance_only_employees: list[dict],
    payroll_only_employees: list[dict],
    unallocated_rows: list[dict],
    error_count: int,
) -> tuple[dict, list[str]]:
    attendance_only_excluded_count = sum(1 for row in attendance_only_employees if row.get("exclude_from_formula_preview"))
    attendance_only_rule_matched_count = sum(1 for row in attendance_only_employees if row.get("rule_key_matched"))
    attendance_only_needs_review_count = sum(1 for row in attendance_only_employees if row.get("needs_review"))
    payroll_only_excluded_count = sum(1 for row in payroll_only_employees if row.get("exclude_from_formula_preview"))
    payroll_only_rule_matched_count = sum(1 for row in payroll_only_employees if row.get("rule_key_matched"))
    payroll_only_needs_review_count = sum(1 for row in payroll_only_employees if row.get("needs_review"))
    unallocated_excluded_count = sum(1 for row in unallocated_rows if row.get("exclude_from_formula_preview"))
    unallocated_rule_matched_count = sum(1 for row in unallocated_rows if row.get("rule_key_matched"))
    unallocated_needs_review_count = sum(1 for row in unallocated_rows if row.get("needs_review"))

    reasons: list[str] = []
    if month_status != ATTENDANCE_STATUS_LOCKED:
        reasons.append("Thang cham cong chua LOCKED.")
    if attendance_only_needs_review_count:
        reasons.append("Con attendance-only chua phan loai day du.")
    if payroll_only_needs_review_count:
        reasons.append("Con payroll-only chua phan loai day du.")
    if unallocated_needs_review_count:
        reasons.append("Con unallocated chua phan loai day du.")
    if error_count:
        reasons.append("Con loi validation trong cham cong.")

    return (
        {
            "attendance_only_excluded_count": attendance_only_excluded_count,
            "attendance_only_rule_matched_count": attendance_only_rule_matched_count,
            "attendance_only_rule_missing_count": max(len(attendance_only_employees) - attendance_only_rule_matched_count, 0),
            "attendance_only_needs_review_count": attendance_only_needs_review_count,
            "payroll_only_excluded_count": payroll_only_excluded_count,
            "payroll_only_rule_matched_count": payroll_only_rule_matched_count,
            "payroll_only_rule_missing_count": max(len(payroll_only_employees) - payroll_only_rule_matched_count, 0),
            "payroll_only_needs_review_count": payroll_only_needs_review_count,
            "unallocated_excluded_count": unallocated_excluded_count,
            "unallocated_rule_matched_count": unallocated_rule_matched_count,
            "unallocated_rule_missing_count": max(len(unallocated_rows) - unallocated_rule_matched_count, 0),
            "unallocated_needs_review_count": unallocated_needs_review_count,
            "reconciliation_ready": not reasons,
        },
        reasons,
    )


def _build_payroll_source_status(
    payroll_raw_row_count: int,
    payroll_employee_row_count: int,
    payroll_unallocated_row_count: int,
    payroll_total_amount: float,
) -> str:
    if payroll_total_amount <= 0 and payroll_raw_row_count == 0:
        return "EMPTY"
    if payroll_total_amount <= 0 and payroll_raw_row_count > 0:
        return "NO_ACTIVE_AMOUNT"
    if payroll_total_amount > 0 and payroll_employee_row_count == 0 and payroll_unallocated_row_count > 0:
        return "ONLY_UNALLOCATED"
    if payroll_total_amount > 0 and payroll_employee_row_count > 0 and payroll_unallocated_row_count > 0:
        return "PERSONAL_AND_UNALLOCATED"
    if payroll_total_amount > 0 and payroll_employee_row_count > 0:
        return "PERSONAL_ONLY"
    return "UNKNOWN"


def _build_key_diagnostic(
    source: str,
    entry: dict,
    reason: str,
    *,
    payroll_employee_key: str = "",
    manual_match_note: str = "",
) -> dict[str, Any]:
    return {
        "source": source,
        "employee_key": entry.get("employee_key", ""),
        "employee_code": entry.get("employee_code", ""),
        "employee_name": entry.get("employee_name", ""),
        "normalized_employee_code": entry.get("normalized_employee_code", ""),
        "normalized_employee_name": entry.get("normalized_employee_name", ""),
        "office_code": entry.get("office_code", ATTENDANCE_OFFICE_CODE),
        "reason": reason,
        "payroll_employee_key": payroll_employee_key,
        "manual_match_note": manual_match_note,
        "source_employee_keys": sorted(entry.get("source_employee_keys", set())),
    }


def _find_possible_matches(
    attendance_only_entries: dict[str, dict],
    payroll_only_entries: dict[str, dict],
    manual_rule_map: dict[str, dict],
) -> list[dict[str, Any]]:
    payroll_name_index: dict[str, list[dict]] = defaultdict(list)
    for entry in payroll_only_entries.values():
        name_key = entry.get("comparable_employee_name", "")
        if name_key:
            payroll_name_index[name_key].append(entry)

    possible_matches: list[dict[str, Any]] = []
    for attendance_entry in attendance_only_entries.values():
        name_key = attendance_entry.get("comparable_employee_name", "")
        if not name_key:
            continue
        candidates = payroll_name_index.get(name_key, [])
        for payroll_entry in candidates:
            if attendance_entry["employee_key"] == payroll_entry["employee_key"]:
                continue
            if attendance_entry["employee_key"] in manual_rule_map:
                continue
            possible_matches.append(
                {
                    "attendance_employee_key": attendance_entry["employee_key"],
                    "attendance_employee_code": attendance_entry.get("employee_code", ""),
                    "attendance_employee_name": attendance_entry.get("employee_name", ""),
                    "payroll_employee_key": payroll_entry["employee_key"],
                    "payroll_employee_code": payroll_entry.get("employee_code", ""),
                    "payroll_employee_name": payroll_entry.get("employee_name", ""),
                    "normalized_attendance_code": attendance_entry.get("normalized_employee_code", ""),
                    "normalized_payroll_code": payroll_entry.get("normalized_employee_code", ""),
                    "normalized_employee_name": attendance_entry.get("normalized_employee_name", ""),
                    "office_code": ATTENDANCE_OFFICE_CODE,
                    "reason": "SAME_NORMALIZED_NAME_DIFFERENT_KEY",
                }
            )
    return possible_matches


def _apply_manual_employee_matches(
    attendance_map: dict[str, dict],
    payroll_map: dict[str, dict],
    manual_rule_map: dict[str, dict],
) -> tuple[list[tuple[str, str, str]], list[str]]:
    pairs: list[tuple[str, str, str]] = []
    errors: list[str] = []
    used_payroll_keys: set[str] = set()
    for attendance_key, rule in manual_rule_map.items():
        payroll_key = str(rule.get("payroll_employee_key") or "").strip()
        if not attendance_key or not payroll_key:
            continue
        if attendance_key not in attendance_map:
            errors.append(f"Manual match bo qua: attendance key {attendance_key} khong ton tai trong preview.")
            continue
        if payroll_key not in payroll_map:
            errors.append(f"Manual match bo qua: payroll key {payroll_key} khong ton tai trong preview.")
            continue
        if payroll_key in used_payroll_keys:
            errors.append(f"Manual match bo qua: payroll key {payroll_key} da duoc gan cho key khac.")
            continue
        used_payroll_keys.add(payroll_key)
        pairs.append((attendance_key, payroll_key, str(rule.get("note") or "").strip()))
    return pairs, errors


def build_attendance_wage_preview(month: str, allocation_method: str | None = None) -> dict:
    year_value, month_value, month_key = _normalize_month_text(month)
    allocation_method_normalized = normalize_allocation_method(allocation_method)
    attendance_payload = get_attendance_530100(year=year_value, month=month_value)
    payroll_payload = build_payroll_v2(ATTENDANCE_OFFICE_CODE, month_value)
    reconciliation_rules = load_reconciliation_rules()
    employee_match_rules = load_employee_match_rules()
    attendance_only_rules = reconciliation_rules.get("attendance_only_classification") or {}
    payroll_only_rules = reconciliation_rules.get("payroll_only_classification") or {}
    unallocated_rules = reconciliation_rules.get("unallocated_classification") or {}
    manual_rule_map = employee_match_rules.get("manual_employee_matches") or {}

    attendance_rows = list(attendance_payload.get("rows") or [])
    payroll_all_rows = list(payroll_payload.get("payroll_rows") or [])
    payroll_active_employee_rows = [
        row for row in payroll_all_rows if not row.get("is_unallocated") and float(row.get("total_wage", 0.0) or 0.0) > 0
    ]
    unallocated_payroll_rows = [
        row for row in payroll_all_rows if row.get("is_unallocated") and float(row.get("total_wage", 0.0) or 0.0) > 0
    ]

    attendance_map = _group_attendance_rows(attendance_rows)
    payroll_map = _group_payroll_rows(payroll_active_employee_rows)

    manual_matches, manual_match_errors = _apply_manual_employee_matches(attendance_map, payroll_map, manual_rule_map)
    manual_attendance_keys = {attendance_key for attendance_key, _, _ in manual_matches}
    manual_payroll_keys = {payroll_key for _, payroll_key, _ in manual_matches}
    auto_matched_keys = sorted(set(attendance_map) & set(payroll_map))

    rows: list[dict] = []
    matched_keys: list[dict] = []
    attendance_only_keys: list[dict] = []
    payroll_only_keys: list[dict] = []
    key_diagnostics: list[dict] = []

    for employee_key in sorted(
        auto_matched_keys,
        key=lambda key: (
            str(attendance_map.get(key, {}).get("employee_name") or payroll_map.get(key, {}).get("employee_name") or ""),
            str(attendance_map.get(key, {}).get("employee_code") or payroll_map.get(key, {}).get("employee_code") or ""),
        ),
    ):
        preview_row = _build_preview_row(
            month_key,
            employee_key,
            attendance_map.get(employee_key),
            payroll_map.get(employee_key),
            "MATCHED",
            "MATCHED_BY_NORMALIZED_EMPLOYEE_KEY",
        )
        rows.append(preview_row)
        matched_diagnostic = _build_key_diagnostic(
            "BOTH",
            attendance_map[employee_key],
            "MATCHED_BY_NORMALIZED_EMPLOYEE_KEY",
            payroll_employee_key=payroll_map[employee_key]["employee_key"],
        )
        matched_keys.append(matched_diagnostic)
        key_diagnostics.append(matched_diagnostic)

    for attendance_key, payroll_key, note in manual_matches:
        preview_row = _build_preview_row(
            month_key,
            attendance_key,
            attendance_map.get(attendance_key),
            payroll_map.get(payroll_key),
            "MATCHED_MANUAL",
            "MATCHED_BY_MANUAL_RULE",
        )
        rows.append(preview_row)
        matched_diagnostic = _build_key_diagnostic(
            "BOTH",
            attendance_map[attendance_key],
            "MATCHED_BY_MANUAL_RULE",
            payroll_employee_key=payroll_key,
            manual_match_note=note,
        )
        matched_keys.append(matched_diagnostic)
        key_diagnostics.append(matched_diagnostic)

    attendance_only_entries = {
        key: entry
        for key, entry in attendance_map.items()
        if key not in auto_matched_keys and key not in manual_attendance_keys
    }
    payroll_only_entries = {
        key: entry
        for key, entry in payroll_map.items()
        if key not in auto_matched_keys and key not in manual_payroll_keys
    }

    for employee_key, entry in sorted(
        attendance_only_entries.items(),
        key=lambda item: (str(item[1].get("employee_name") or ""), str(item[1].get("employee_code") or "")),
    ):
        rows.append(_build_preview_row(month_key, employee_key, entry, None, "ATTENDANCE_ONLY", "ATTENDANCE_KEY_NOT_FOUND_IN_PAYROLL"))
        diagnostic = _build_key_diagnostic("ATTENDANCE", entry, "ATTENDANCE_KEY_NOT_FOUND_IN_PAYROLL")
        attendance_only_keys.append(diagnostic)
        key_diagnostics.append(diagnostic)

    for employee_key, entry in sorted(
        payroll_only_entries.items(),
        key=lambda item: (str(item[1].get("employee_name") or ""), str(item[1].get("employee_code") or "")),
    ):
        rows.append(_build_preview_row(month_key, employee_key, None, entry, "PAYROLL_ONLY", "PAYROLL_KEY_NOT_FOUND_IN_ATTENDANCE"))
        diagnostic = _build_key_diagnostic("PAYROLL", entry, "PAYROLL_KEY_NOT_FOUND_IN_ATTENDANCE")
        payroll_only_keys.append(diagnostic)
        key_diagnostics.append(diagnostic)

    attendance_keys = [
        _build_key_diagnostic("ATTENDANCE", entry, "ATTENDANCE_NORMALIZED_KEY")
        for _, entry in sorted(attendance_map.items(), key=lambda item: (str(item[1].get("employee_name") or ""), item[0]))
    ]
    payroll_keys = [
        _build_key_diagnostic("PAYROLL", entry, "PAYROLL_NORMALIZED_KEY")
        for _, entry in sorted(payroll_map.items(), key=lambda item: (str(item[1].get("employee_name") or ""), item[0]))
    ]
    for row in unallocated_payroll_rows:
        diagnostic_entry = _base_identity_entry(
            "UNALLOCATED",
            str(row.get("employee_key") or "").strip(),
            row.get("employee_code"),
            row.get("employee_name"),
            row.get("office_code") or ATTENDANCE_OFFICE_CODE,
        )
        diagnostic_entry["source_employee_keys"] = {str(row.get("employee_key") or "").strip()} if row.get("employee_key") else set()
        key_diagnostics.append(_build_key_diagnostic("UNALLOCATED", diagnostic_entry, "PAYROLL_UNALLOCATED_ROW"))

    possible_matches = _find_possible_matches(attendance_only_entries, payroll_only_entries, manual_rule_map)

    warnings: list[str] = []
    if attendance_payload.get("status") != ATTENDANCE_STATUS_LOCKED:
        warnings.append("Du lieu cham cong chua chot, chi xem thu.")
    for warning in attendance_payload.get("warnings") or []:
        if warning and warning not in warnings:
            warnings.append(str(warning))
    for error in manual_match_errors:
        if error not in warnings:
            warnings.append(error)

    attendance_only = [row for row in rows if row["attendance_status"] == "ATTENDANCE_ONLY"]
    payroll_only = [row for row in rows if row["attendance_status"] == "PAYROLL_ONLY"]
    attendance_only_employees = []
    for row in attendance_only:
        attendance_entry = attendance_map.get(row["employee_key"], {})
        attendance_rule_candidates = _attendance_rule_candidates(row, attendance_entry)
        rule_key_matched, matched_rule = _find_rule_by_candidate_keys(
            attendance_only_rules,
            attendance_rule_candidates,
        )
        auto_classification, auto_note = _classify_attendance_only_entry(attendance_entry)
        classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
            auto_classification,
            auto_note,
            matched_rule,
            allowed=ALLOWED_ATTENDANCE_ONLY_CLASSIFICATIONS,
        )
        item = {
            "employee_key": row["employee_key"],
            "employee_code": row["employee_code"],
            "employee_name": row["employee_name"],
            "shift_count": row["shift_count"],
            "coefficient_sum": row["coefficient_sum"],
            "auto_classification": auto_classification,
            "classification": classification,
            "manual_classification": classification if classification_source == "MANUAL" else "",
            "manual_note": manual_note,
            "exclude_from_formula_preview": exclude_from_formula_preview,
            "classification_source": classification_source,
            "note": note or row["preview_note"],
            "candidate_rule_keys": attendance_rule_candidates,
            "rule_key_matched": rule_key_matched,
        }
        item["needs_review"] = _attendance_only_needs_review(item)
        attendance_only_employees.append(
            item
        )

    payroll_only_employees = []
    for row in payroll_only:
        payroll_entry = payroll_map.get(row["employee_key"], {})
        payroll_rule_candidates = [str(row.get("employee_key") or "").strip()]
        payroll_code = normalize_employee_code(row.get("employee_code"))
        if payroll_code:
            payroll_rule_candidates.extend([payroll_code, f"HRM::{payroll_code}"])
        payroll_rule_candidates = [value for idx, value in enumerate(payroll_rule_candidates) if value and value not in payroll_rule_candidates[:idx]]
        rule_key_matched, matched_rule = _find_rule_by_candidate_keys(
            payroll_only_rules,
            payroll_rule_candidates,
        )
        auto_classification, auto_note = _classify_payroll_only_entry(payroll_entry)
        classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
            auto_classification,
            auto_note,
            matched_rule,
            allowed=ALLOWED_RECONCILIATION_CLASSIFICATIONS,
        )
        item = {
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
            "candidate_rule_keys": payroll_rule_candidates,
            "rule_key_matched": rule_key_matched,
        }
        item["needs_review"] = _payroll_only_needs_review(item)
        payroll_only_employees.append(
            item
        )

    unallocated_rows = []
    for row in unallocated_payroll_rows:
        process_summary = row.get("process_summary") or {}
        if process_summary:
            for process_name, process_meta in process_summary.items():
                process_code = _normalize_process_key(process_name)
                process_candidates = _candidate_process_keys(
                    process_code,
                    process_name,
                )
                rule_key_matched, matched_rule = _find_rule_by_candidate_keys(
                    unallocated_rules,
                    process_candidates,
                    normalizer=_normalize_process_key,
                )
                auto_classification = "AGGREGATE_PROCESS"
                classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
                    auto_classification,
                    "Dong luong tong hop chua phan bo ca nhan.",
                    matched_rule,
                    allowed=ALLOWED_RECONCILIATION_CLASSIFICATIONS,
                )
                item = {
                    "process_key": process_code,
                    "process_code": process_code,
                    "process_name": _maybe_fix_mojibake_text(process_name),
                    "amount": round(float(process_meta.get("wage", 0.0) or 0.0), 2),
                    "auto_classification": auto_classification,
                    "classification": classification,
                    "manual_classification": classification if classification_source == "MANUAL" else "",
                    "manual_note": manual_note,
                    "exclude_from_formula_preview": exclude_from_formula_preview,
                    "classification_source": classification_source,
                    "note": note,
                    "candidate_rule_keys": process_candidates,
                    "rule_key_matched": rule_key_matched,
                }
                item["needs_review"] = _unallocated_needs_review(item)
                unallocated_rows.append(item)
        else:
            process_name = row.get("process_guess") or row.get("employee_name") or ""
            process_code = _normalize_process_key(process_name)
            process_candidates = _candidate_process_keys(
                process_code,
                process_name,
            )
            rule_key_matched, matched_rule = _find_rule_by_candidate_keys(
                unallocated_rules,
                process_candidates,
                normalizer=_normalize_process_key,
            )
            auto_classification = "UNALLOCATED_NEEDS_MAPPING"
            classification, note, exclude_from_formula_preview, classification_source, manual_note = _apply_manual_rule(
                auto_classification,
                "Dong luong tong hop chua phan bo ca nhan.",
                matched_rule,
                allowed=ALLOWED_RECONCILIATION_CLASSIFICATIONS,
            )
            item = {
                "process_key": process_code,
                "process_code": process_code,
                "process_name": _maybe_fix_mojibake_text(process_name),
                "amount": round(float(row.get("total_wage", 0.0) or 0.0), 2),
                "auto_classification": auto_classification,
                "classification": classification,
                "manual_classification": classification if classification_source == "MANUAL" else "",
                "manual_note": manual_note,
                "exclude_from_formula_preview": exclude_from_formula_preview,
                "classification_source": classification_source,
                "note": note,
                "candidate_rule_keys": process_candidates,
                "rule_key_matched": rule_key_matched,
            }
            item["needs_review"] = _unallocated_needs_review(item)
            unallocated_rows.append(item)

    if attendance_only:
        warnings.append(f"Co {len(attendance_only)} lao dong trong cham cong nhung chua co trong luong hien co.")
    if payroll_only:
        warnings.append(f"Co {len(payroll_only)} lao dong trong luong hien co nhung khong co trong cham cong.")
    if unallocated_payroll_rows:
        warnings.append(f"Co {len(unallocated_payroll_rows)} dong luong tong hop chua phan bo ca nhan.")
    if possible_matches:
        warnings.append(f"Co {len(possible_matches)} cap possible match can nghiep vu xac nhan.")

    grouped_warning_counts: dict[str, int] = defaultdict(int)
    error_count = 0
    for row in attendance_rows:
        if row.get("valid_status") == "ERROR":
            error_count += 1
        if row.get("valid_status") == "WARNING" and row.get("validation_message"):
            grouped_warning_counts[str(row["validation_message"])] += 1
    for message, count in grouped_warning_counts.items():
        warnings.append(f"{message} ({count} dong)")

    payroll_raw_row_count = len(payroll_all_rows)
    payroll_employee_row_count = len(payroll_active_employee_rows)
    payroll_unallocated_row_count = len(unallocated_payroll_rows)
    payroll_total_amount = round(sum(float(row.get("total_wage", 0.0) or 0.0) for row in payroll_all_rows), 2)
    payroll_personal_amount = round(sum(float(row.get("total_wage", 0.0) or 0.0) for row in payroll_active_employee_rows), 2)
    payroll_unallocated_amount = round(sum(float(row.get("total_wage", 0.0) or 0.0) for row in unallocated_payroll_rows), 2)
    payroll_source_status = _build_payroll_source_status(
        payroll_raw_row_count,
        payroll_employee_row_count,
        payroll_unallocated_row_count,
        payroll_total_amount,
    )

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
    if payroll_total_amount > 0 and payroll_employee_row_count == 0:
        warning_items.append(
            {
                "type": PAYROLL_WARNING_NO_EMPLOYEE_ROWS,
                "count": payroll_unallocated_row_count,
                "description": "Payroll co tien nhung khong co dong ca nhan; matched=0 khong duoc xem la loi cham cong.",
            }
        )
        warnings.append("Payroll co tong tien nhung chua co dong ca nhan; can kiem tra nguon payroll/unallocated.")
    if possible_matches:
        warning_items.append(
            {
                "type": "POSSIBLE_MATCHES",
                "count": len(possible_matches),
                "description": "Co cap ten gan giong nhau nhung chua du dieu kien auto-match.",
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
        attendance_only_employees,
        payroll_only_employees,
        unallocated_rows,
        error_count,
    )
    if reconciliation_summary["attendance_only_needs_review_count"]:
        warning_items.append(
            {
                "type": "ATTENDANCE_ONLY_NEEDS_REVIEW",
                "count": reconciliation_summary["attendance_only_needs_review_count"],
                "description": "Con attendance-only chua duoc phan loai thu cong.",
            }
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
        "payroll_employee_count": len(payroll_map),
        "matched_employee_count": len(matched_keys),
        "attendance_only_count": len(attendance_only),
        "payroll_only_count": len(payroll_only),
        "unallocated_count": len(unallocated_rows),
        "warning_count": len(warnings),
        "error_count": error_count,
        "current_wage_total": round(sum(float(row.get("wage_current_amount") or 0.0) for row in rows), 2),
        "preview_wage_total": None,
        "difference_total": None,
        "preview_formula_status": PREVIEW_FORMULA_PENDING_STATUS,
        "payroll_raw_row_count": payroll_raw_row_count,
        "payroll_employee_row_count": payroll_employee_row_count,
        "payroll_unallocated_row_count": payroll_unallocated_row_count,
        "payroll_total_amount": payroll_total_amount,
        "payroll_personal_amount": payroll_personal_amount,
        "payroll_unallocated_amount": payroll_unallocated_amount,
        "payroll_source_status": payroll_source_status,
        "possible_match_count": len(possible_matches),
        "manual_matches_applied_count": len(manual_matches),
        "allocation_status": "NO_AMOUNT",
        "allocation_method": allocation_method_normalized,
        "allocation_total_amount": 0,
        "allocation_allocated_total": 0,
        "allocation_rounding_difference": 0,
        "allocation_employee_count": 0,
        "allocation_warning_count": 0,
        **reconciliation_summary,
    }

    allocation_summary, allocation_warnings = _apply_preview_allocation(
        rows,
        payroll_source_status=payroll_source_status,
        payroll_unallocated_amount=payroll_unallocated_amount,
        attendance_status=attendance_payload.get("status") or "DRAFT",
        reconciliation_ready=bool(reconciliation_summary.get("reconciliation_ready")),
        allocation_method=allocation_method_normalized,
    )
    summary.update(allocation_summary)
    summary["preview_wage_total"] = summary["allocation_allocated_total"] if summary["allocation_allocated_total"] else None
    summary["difference_total"] = (
        round(float(summary["allocation_allocated_total"] or 0.0) - float(summary["current_wage_total"] or 0.0), 2)
        if summary["allocation_allocated_total"]
        else None
    )
    for warning in allocation_warnings:
        if warning not in warnings:
            warnings.append(warning)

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
        "employee_match_rules_path": str(EMPLOYEE_MATCH_RULES_PATH),
        "generated_at": _now_iso(),
        "preview_mode": "READ_ONLY",
        "allocation_method": allocation_method_normalized,
        "payroll_source_month": payroll_payload.get("selected_month"),
        "attendance_keys": attendance_keys,
        "payroll_keys": payroll_keys,
        "matched_keys": matched_keys,
        "attendance_only_keys": attendance_only_keys,
        "payroll_only_keys": payroll_only_keys,
        "key_diagnostics": key_diagnostics,
        "possible_matches": possible_matches,
        "manual_matches_applied": [
            {
                "attendance_employee_key": attendance_key,
                "payroll_employee_key": payroll_key,
                "note": note,
            }
            for attendance_key, payroll_key, note in manual_matches
        ],
    }


def build_reconciliation_template(month: str) -> dict:
    payload = build_attendance_wage_preview(month)
    attendance_only_rows = [
        {
            "employee_key": row.get("employee_key"),
            "employee_code": row.get("employee_code"),
            "employee_name": row.get("employee_name"),
            "shift_count": row.get("shift_count"),
            "coefficient_sum": row.get("coefficient_sum"),
            "auto_classification": row.get("auto_classification") or row.get("classification"),
            "classification": row.get("classification") or "",
            "manual_classification": row.get("manual_classification") or "",
            "note": row.get("note") or "",
            "manual_note": row.get("manual_note") or "",
            "exclude_from_formula_preview": row.get("exclude_from_formula_preview", False),
            "rule_key_matched": row.get("rule_key_matched"),
        }
        for row in payload.get("attendance_only_employees") or []
    ]
    payroll_only_rows = [
        {
            "employee_key": row.get("employee_key"),
            "employee_code": row.get("employee_code"),
            "employee_name": row.get("employee_name"),
            "wage_current_amount": row.get("wage_current_amount"),
            "auto_classification": row.get("auto_classification") or row.get("classification"),
            "classification": row.get("classification") or "",
            "manual_classification": row.get("manual_classification") or "",
            "note": row.get("note") or "",
            "manual_note": row.get("manual_note") or "",
            "exclude_from_formula_preview": row.get("exclude_from_formula_preview", False),
            "rule_key_matched": row.get("rule_key_matched"),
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
            "classification": row.get("classification") or "",
            "manual_classification": row.get("manual_classification") or "",
            "note": row.get("note") or "",
            "manual_note": row.get("manual_note") or "",
            "exclude_from_formula_preview": row.get("exclude_from_formula_preview", False),
            "rule_key_matched": row.get("rule_key_matched"),
        }
        for row in payload.get("unallocated_rows") or []
    ]
    return {
        "month": payload.get("month"),
        "rules_path": payload.get("reconciliation_rules_path"),
        "attendance_only_rows": attendance_only_rows,
        "payroll_only_rows": payroll_only_rows,
        "unallocated_rows": unallocated_rows,
    }


def build_rules_payload_from_template_rows(
    attendance_only_rows: list[dict],
    payroll_rows: list[dict],
    unallocated_rows: list[dict],
) -> dict:
    rules = _empty_rules()
    for row in attendance_only_rows:
        employee_key = str(row.get("employee_key") or "").strip()
        if not employee_key:
            continue
        classification = _normalize_classification(
            row.get("manual_classification") or row.get("classification"),
            ALLOWED_ATTENDANCE_ONLY_CLASSIFICATIONS,
        )
        note = str(row.get("manual_note") or row.get("note") or "").strip()
        rules["attendance_only_classification"][employee_key] = {
            "classification": classification,
            "manual_classification": classification,
            "note": note,
            "manual_note": note,
            "exclude_from_formula_preview": _parse_bool(row.get("exclude_from_formula_preview")),
        }
    for row in payroll_rows:
        employee_key = str(row.get("employee_key") or "").strip()
        if not employee_key:
            continue
        classification = _normalize_classification(row.get("manual_classification") or row.get("classification"))
        note = str(row.get("manual_note") or row.get("note") or "").strip()
        rules["payroll_only_classification"][employee_key] = {
            "classification": classification,
            "manual_classification": classification,
            "note": note,
            "manual_note": note,
            "exclude_from_formula_preview": _parse_bool(row.get("exclude_from_formula_preview")),
        }
    for row in unallocated_rows:
        process_key = str(row.get("process_key") or row.get("process_code") or "").strip()
        if not process_key:
            continue
        classification = _normalize_classification(row.get("manual_classification") or row.get("classification"))
        note = str(row.get("manual_note") or row.get("note") or "").strip()
        rules["unallocated_classification"][process_key] = {
            "classification": classification,
            "manual_classification": classification,
            "note": note,
            "manual_note": note,
            "exclude_from_formula_preview": _parse_bool(row.get("exclude_from_formula_preview")),
        }
    return rules


def export_attendance_wage_preview(month: str, allocation_method: str | None = None) -> Path:
    payload = build_attendance_wage_preview(month, allocation_method=allocation_method)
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
            {"metric": "attendance_only_excluded_count", "value": (payload.get("summary") or {}).get("attendance_only_excluded_count")},
            {"metric": "attendance_only_rule_matched_count", "value": (payload.get("summary") or {}).get("attendance_only_rule_matched_count")},
            {"metric": "attendance_only_rule_missing_count", "value": (payload.get("summary") or {}).get("attendance_only_rule_missing_count")},
            {"metric": "attendance_only_needs_review_count", "value": (payload.get("summary") or {}).get("attendance_only_needs_review_count")},
            {"metric": "payroll_only_count", "value": (payload.get("summary") or {}).get("payroll_only_count")},
            {"metric": "payroll_only_rule_matched_count", "value": (payload.get("summary") or {}).get("payroll_only_rule_matched_count")},
            {"metric": "payroll_only_rule_missing_count", "value": (payload.get("summary") or {}).get("payroll_only_rule_missing_count")},
            {"metric": "unallocated_count", "value": (payload.get("summary") or {}).get("unallocated_count")},
            {"metric": "unallocated_rule_matched_count", "value": (payload.get("summary") or {}).get("unallocated_rule_matched_count")},
            {"metric": "unallocated_rule_missing_count", "value": (payload.get("summary") or {}).get("unallocated_rule_missing_count")},
            {"metric": "warning_count", "value": (payload.get("summary") or {}).get("warning_count")},
            {"metric": "error_count", "value": (payload.get("summary") or {}).get("error_count")},
            {"metric": "payroll_raw_row_count", "value": (payload.get("summary") or {}).get("payroll_raw_row_count")},
            {"metric": "payroll_employee_row_count", "value": (payload.get("summary") or {}).get("payroll_employee_row_count")},
            {"metric": "payroll_unallocated_row_count", "value": (payload.get("summary") or {}).get("payroll_unallocated_row_count")},
            {"metric": "payroll_total_amount", "value": (payload.get("summary") or {}).get("payroll_total_amount")},
            {"metric": "payroll_personal_amount", "value": (payload.get("summary") or {}).get("payroll_personal_amount")},
            {"metric": "payroll_unallocated_amount", "value": (payload.get("summary") or {}).get("payroll_unallocated_amount")},
            {"metric": "payroll_source_status", "value": (payload.get("summary") or {}).get("payroll_source_status")},
            {"metric": "possible_match_count", "value": (payload.get("summary") or {}).get("possible_match_count")},
            {"metric": "manual_matches_applied_count", "value": (payload.get("summary") or {}).get("manual_matches_applied_count")},
            {"metric": "allocation_status", "value": (payload.get("summary") or {}).get("allocation_status")},
            {"metric": "allocation_method", "value": (payload.get("summary") or {}).get("allocation_method")},
            {"metric": "allocation_total_amount", "value": (payload.get("summary") or {}).get("allocation_total_amount")},
            {"metric": "allocation_allocated_total", "value": (payload.get("summary") or {}).get("allocation_allocated_total")},
            {"metric": "allocation_rounding_difference", "value": (payload.get("summary") or {}).get("allocation_rounding_difference")},
            {"metric": "allocation_employee_count", "value": (payload.get("summary") or {}).get("allocation_employee_count")},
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
            "candidate_rule_keys",
            "rule_key_matched",
            "needs_review",
        ],
    )
    attendance_only_df = pd.DataFrame(
        payload.get("attendance_only_employees") or [],
        columns=[
            "employee_key",
            "employee_code",
            "employee_name",
            "shift_count",
            "coefficient_sum",
            "auto_classification",
            "classification",
            "manual_classification",
            "manual_note",
            "exclude_from_formula_preview",
            "classification_source",
            "note",
            "candidate_rule_keys",
            "rule_key_matched",
            "needs_review",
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
            "candidate_rule_keys",
            "rule_key_matched",
            "needs_review",
        ],
    )
    key_diagnostics_df = pd.DataFrame(
        payload.get("key_diagnostics") or [],
        columns=[
            "source",
            "employee_key",
            "employee_code",
            "employee_name",
            "normalized_employee_code",
            "normalized_employee_name",
            "office_code",
            "reason",
            "payroll_employee_key",
            "manual_match_note",
            "source_employee_keys",
        ],
    )
    possible_matches_df = pd.DataFrame(
        payload.get("possible_matches") or [],
        columns=[
            "attendance_employee_key",
            "attendance_employee_code",
            "attendance_employee_name",
            "payroll_employee_key",
            "payroll_employee_code",
            "payroll_employee_name",
            "normalized_attendance_code",
            "normalized_payroll_code",
            "normalized_employee_name",
            "office_code",
            "reason",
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
            {"section": "A1", "note": "A1 la phan bo theo tong he so cham cong."},
            {"section": "A2", "note": "A2 la phan bo theo tong so ca."},
            {"section": "ALLOCATION", "note": "Preview phan bo chua ghi vao luong chinh, chua thay doi cong thuc luong chinh, chua thay doi don gia."},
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
        attendance_only_df.to_excel(writer, sheet_name="AttendanceOnly", index=False)
        unallocated_df.to_excel(writer, sheet_name="Unallocated", index=False)
        rows_df.to_excel(writer, sheet_name="Allocation_Detail", index=False)
        key_diagnostics_df.to_excel(writer, sheet_name="KeyDiagnostics", index=False)
        possible_matches_df.to_excel(writer, sheet_name="PossibleMatches", index=False)
        formula_note_df.to_excel(writer, sheet_name="GhiChu_CongThuc", index=False)

    workbook = load_workbook(temp_path)
    for sheet_name in workbook.sheetnames:
        ws = workbook[sheet_name]
        ws.freeze_panes = "A2"
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = ws.dimensions
    workbook.save(temp_path)
    return temp_path
