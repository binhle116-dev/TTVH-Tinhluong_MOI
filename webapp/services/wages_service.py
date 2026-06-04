from __future__ import annotations

from collections.abc import Callable

import pandas as pd
from fastapi import HTTPException

from ..offices import BUSINESS_OFFICES, OFFICES, OfficeConfig, normalize_business_office, resolve_user_business_office
from ..services.availability import available_months_for_module


_CACHED_LABOR_DIRECTORY: Callable[[], dict] | None = None
_CLEAN_CELL_TEXT: Callable[[object], str] | None = None
_NORMALIZE_HRM_CODE: Callable[[object], str] | None = None
_LABOR_EMPLOYEE_KEY: Callable[[str, str, str], str] | None = None
_NORMALIZE_TEXT: Callable[[str], str] | None = None
_CACHED_PRICING: Callable[[], dict] | None = None
_PRICING_FOR_OFFICE: Callable[[OfficeConfig, dict], dict[str, float]] | None = None
_ANALYSIS_DATA: Callable[[OfficeConfig], tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]] | None = None
_APPLY_FILTERS: Callable[[pd.DataFrame, int | None, int | None, str | None], pd.DataFrame] | None = None
_TO_FLOAT_SERIES: Callable[[pd.Series], pd.Series] | None = None
_READ_KTC1_SHIFT_SCHEDULE: Callable[[int, int], pd.DataFrame] | None = None
_ALLOCATE_OFFICE_WAGE_BY_SHIFT_SCHEDULE: Callable[..., tuple[list[dict], list[dict]]] | None = None
_BUILD_COLLECTION: Callable[[str, int | None], dict] | None = None
_BUILD_TRANSPORT: Callable[[str, int | None], dict] | None = None
_BUILD_DELIVERY: Callable[[str, int | None], dict] | None = None
_NORMALIZE_MONTH: Callable[[int | None], int | None] | None = None
_NORMALIZE_SHIFT: Callable[[str | None], str | None] | None = None
_MONTH_LABEL: Callable[[int], str] | None = None
_SHIFT_LABELS_PROVIDER: Callable[[], dict[str, str]] | None = None


def register_wages_service_dependencies(
    *,
    cached_labor_directory: Callable[[], dict],
    clean_cell_text: Callable[[object], str],
    normalize_hrm_code: Callable[[object], str],
    labor_employee_key: Callable[[str, str, str], str],
    normalize_text: Callable[[str], str],
    cached_pricing: Callable[[], dict],
    pricing_for_office: Callable[[OfficeConfig, dict], dict[str, float]],
    analysis_data: Callable[[OfficeConfig], tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]],
    apply_filters: Callable[[pd.DataFrame, int | None, int | None, str | None], pd.DataFrame],
    to_float_series: Callable[[pd.Series], pd.Series],
    read_ktc1_shift_schedule: Callable[[int, int], pd.DataFrame],
    allocate_office_wage_by_shift_schedule: Callable[..., tuple[list[dict], list[dict]]],
    build_collection: Callable[[str, int | None], dict],
    build_transport: Callable[[str, int | None], dict],
    build_delivery: Callable[[str, int | None], dict],
    normalize_month: Callable[[int | None], int | None],
    normalize_shift: Callable[[str | None], str | None],
    month_label: Callable[[int], str],
    shift_labels_provider: Callable[[], dict[str, str]],
) -> None:
    global _CACHED_LABOR_DIRECTORY, _CLEAN_CELL_TEXT, _NORMALIZE_HRM_CODE, _LABOR_EMPLOYEE_KEY, _NORMALIZE_TEXT
    global _CACHED_PRICING, _PRICING_FOR_OFFICE, _ANALYSIS_DATA, _APPLY_FILTERS, _TO_FLOAT_SERIES
    global _READ_KTC1_SHIFT_SCHEDULE, _ALLOCATE_OFFICE_WAGE_BY_SHIFT_SCHEDULE
    global _BUILD_COLLECTION, _BUILD_TRANSPORT, _BUILD_DELIVERY
    global _NORMALIZE_MONTH, _NORMALIZE_SHIFT, _MONTH_LABEL, _SHIFT_LABELS_PROVIDER

    _CACHED_LABOR_DIRECTORY = cached_labor_directory
    _CLEAN_CELL_TEXT = clean_cell_text
    _NORMALIZE_HRM_CODE = normalize_hrm_code
    _LABOR_EMPLOYEE_KEY = labor_employee_key
    _NORMALIZE_TEXT = normalize_text
    _CACHED_PRICING = cached_pricing
    _PRICING_FOR_OFFICE = pricing_for_office
    _ANALYSIS_DATA = analysis_data
    _APPLY_FILTERS = apply_filters
    _TO_FLOAT_SERIES = to_float_series
    _READ_KTC1_SHIFT_SCHEDULE = read_ktc1_shift_schedule
    _ALLOCATE_OFFICE_WAGE_BY_SHIFT_SCHEDULE = allocate_office_wage_by_shift_schedule
    _BUILD_COLLECTION = build_collection
    _BUILD_TRANSPORT = build_transport
    _BUILD_DELIVERY = build_delivery
    _NORMALIZE_MONTH = normalize_month
    _NORMALIZE_SHIFT = normalize_shift
    _MONTH_LABEL = month_label
    _SHIFT_LABELS_PROVIDER = shift_labels_provider


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Wages service dependency is not configured: {name}")
    return value


def cached_labor_directory() -> dict:
    return _require_dependency(_CACHED_LABOR_DIRECTORY, "cached_labor_directory")()


def clean_cell_text(value) -> str:
    return _require_dependency(_CLEAN_CELL_TEXT, "clean_cell_text")(value)


def normalize_hrm_code(value) -> str:
    return _require_dependency(_NORMALIZE_HRM_CODE, "normalize_hrm_code")(value)


def labor_employee_key(employee_code: str, employee_name: str, office_code: str) -> str:
    return _require_dependency(_LABOR_EMPLOYEE_KEY, "labor_employee_key")(employee_code, employee_name, office_code)


def normalize_text(value: str) -> str:
    return _require_dependency(_NORMALIZE_TEXT, "normalize_text")(value)


def cached_pricing() -> dict:
    return _require_dependency(_CACHED_PRICING, "cached_pricing")()


def pricing_for_office(office: OfficeConfig, pricing: dict) -> dict[str, float]:
    return _require_dependency(_PRICING_FOR_OFFICE, "pricing_for_office")(office, pricing)


def analysis_data(office: OfficeConfig):
    return _require_dependency(_ANALYSIS_DATA, "analysis_data")(office)


def apply_filters(df: pd.DataFrame, month: int | None = None, day: int | None = None, shift: str | None = None) -> pd.DataFrame:
    return _require_dependency(_APPLY_FILTERS, "apply_filters")(df, month, day, shift)


def to_float_series(series: pd.Series) -> pd.Series:
    return _require_dependency(_TO_FLOAT_SERIES, "to_float_series")(series)


def read_ktc1_shift_schedule(month: int, year: int) -> pd.DataFrame:
    return _require_dependency(_READ_KTC1_SHIFT_SCHEDULE, "read_ktc1_shift_schedule")(month, year)


def allocate_office_wage_by_shift_schedule(*args, **kwargs) -> tuple[list[dict], list[dict]]:
    return _require_dependency(_ALLOCATE_OFFICE_WAGE_BY_SHIFT_SCHEDULE, "allocate_office_wage_by_shift_schedule")(*args, **kwargs)


def build_collection(office_code: str, month: int | None) -> dict:
    return _require_dependency(_BUILD_COLLECTION, "build_collection")(office_code, month)


def build_transport(office_code: str, month: int | None) -> dict:
    return _require_dependency(_BUILD_TRANSPORT, "build_transport")(office_code, month)


def build_delivery(office_code: str, month: int | None) -> dict:
    return _require_dependency(_BUILD_DELIVERY, "build_delivery")(office_code, month)


def normalize_wages_month(month: int | None) -> int | None:
    return _require_dependency(_NORMALIZE_MONTH, "normalize_month")(month)


def normalize_wages_shift(shift: str | None) -> str | None:
    return _require_dependency(_NORMALIZE_SHIFT, "normalize_shift")(shift)


def month_label(month: int) -> str:
    return _require_dependency(_MONTH_LABEL, "month_label")(month)


def shift_labels() -> dict[str, str]:
    return _require_dependency(_SHIFT_LABELS_PROVIDER, "shift_labels_provider")()

PAYROLL_V2_PROCESS_ORDER = {
    "Khai thác": 1,
    "Quá giang": 2,
    "Thu gom": 3,
    "Vận chuyển": 4,
    "Phát": 5,
    "XLNV/PHBC": 6,
}

def payroll_process_metric_label(process_name: str, row: dict) -> str:
    if process_name == "Vận chuyển":
        return f"{int(row.get('total_trips', 0) or 0)} chuyến / {round(float(row.get('total_weight_kg', 0.0) or 0.0), 3)} kg"
    if process_name == "Quá giang":
        return f"{int(row.get('output_count', 0) or 0)} túi / {round(float(row.get('total_weight_kg', 0.0) or 0.0), 3)} kg"
    return f"{int(row.get('output_count', 0) or 0)} sản lượng"

def explain_payroll_change(current_total: float, previous_total: float, current_processes: dict, previous_processes: dict, is_unallocated: bool) -> str:
    if is_unallocated:
        return "Nguồn SQL hiện mới tổng hợp theo bưu cục, chưa phân bổ được đến từng lao động."
    if current_total == 0 and previous_total == 0:
        return "Chưa phát sinh tiền lương từ các nguồn dữ liệu hiện có."
    process_names = sorted(set(current_processes) | set(previous_processes), key=lambda name: PAYROLL_V2_PROCESS_ORDER.get(name, 99))
    changes: list[tuple[float, str]] = []
    for process_name in process_names:
        current_row = current_processes.get(process_name, {})
        previous_row = previous_processes.get(process_name, {})
        current_wage = float(current_row.get("wage", 0.0) or 0.0)
        previous_wage = float(previous_row.get("wage", 0.0) or 0.0)
        delta = current_wage - previous_wage
        if abs(delta) < 0.5:
            continue
        if previous_wage == 0 and current_wage > 0:
            changes.append((abs(delta), f"Phát sinh lương ở công đoạn {process_name}: {payroll_process_metric_label(process_name, current_row)}."))
            continue
        if current_wage == 0 and previous_wage > 0:
            changes.append((abs(delta), f"Không còn phát sinh lương ở công đoạn {process_name} so với tháng trước."))
            continue
        current_output = int(current_row.get("output_count", 0) or 0)
        previous_output = int(previous_row.get("output_count", 0) or 0)
        current_weight = round(float(current_row.get("total_weight_kg", 0.0) or 0.0), 3)
        previous_weight = round(float(previous_row.get("total_weight_kg", 0.0) or 0.0), 3)
        current_trips = int(current_row.get("total_trips", 0) or 0)
        previous_trips = int(previous_row.get("total_trips", 0) or 0)
        if process_name == "Vận chuyển":
            reason = (
                f"{process_name} thay đổi do chuyến {previous_trips} -> {current_trips}, "
                f"km/kg quy đổi sang lương tháng này khác tháng trước."
            )
        elif process_name == "Quá giang":
            reason = f"{process_name} thay đổi do số túi/khối lượng {previous_output} túi, {previous_weight} kg -> {current_output} túi, {current_weight} kg."
        else:
            reason = f"{process_name} thay đổi do sản lượng {previous_output} -> {current_output}."
        changes.append((abs(delta), reason))
    if not changes:
        return "Tổng lương gần như không thay đổi so với tháng trước."
    changes.sort(key=lambda item: item[0], reverse=True)
    return " ".join(reason for _, reason in changes[:2])

def round_money(value: float) -> float:
    return round(float(value or 0.0), 2)

def build_payroll_v2(office_code: str, month: int | None, employee_key: str | None = None) -> dict:
    business = normalize_business_office(office_code)
    months_available = available_months_for_module(business["code"], "wages")
    selected_month = month or (months_available[-1] if months_available else None)
    previous_month = selected_month - 1 if selected_month and selected_month > 1 else None

    labor_payload = cached_labor_directory()
    labor_rows = labor_payload.get("rows", [])
    office_labor_rows = [row for row in labor_rows if row.get("office_code") == business["code"]]
    office_labor_rows.sort(key=lambda row: (PAYROLL_V2_PROCESS_ORDER.get(row.get("process_guess", ""), 99), row.get("employee_name", "")))

    roster_map = {row["employee_key"]: dict(row) for row in office_labor_rows}

    def identity_for_detail(row: dict) -> tuple[str, dict]:
        granularity = clean_cell_text(row.get("granularity", ""))
        process_name = clean_cell_text(row.get("process_name", ""))
        code = normalize_hrm_code(row.get("employee_code", ""))
        name = clean_cell_text(row.get("employee_name", "")) or "Chưa rõ"
        if granularity != "employee":
            key = f"UNALLOCATED::{business['code']}::{process_name}"
            return key, {
                "employee_key": key,
                "employee_code": "",
                "employee_name": f"Chưa phân bổ cá nhân - {process_name}",
                "office_code": business["code"],
                "office_name": business["name"],
                "phone": "",
                "job_title": "Nguồn SQL tổng theo bưu cục",
                "contract_type": "",
                "process_guess": process_name,
                "is_mapped": True,
                "is_unallocated": True,
            }
        key = labor_employee_key(code, name, business["code"])
        roster = roster_map.get(key)
        if not roster:
            for candidate in office_labor_rows:
                if normalize_text(candidate.get("employee_name", "")) == normalize_text(name):
                    roster = candidate
                    key = candidate["employee_key"]
                    code = normalize_hrm_code(candidate.get("employee_code", ""))
                    break
        base = dict(roster) if roster else {
            "employee_key": key,
            "employee_code": code,
            "employee_name": name,
            "office_code": business["code"],
            "office_name": business["name"],
            "phone": "",
            "job_title": "",
            "contract_type": clean_cell_text(row.get("contract_type", "")),
            "process_guess": process_name,
            "is_mapped": True,
        }
        base["is_unallocated"] = False
        if not base.get("contract_type"):
            base["contract_type"] = clean_cell_text(row.get("contract_type", ""))
        return key, base

    def aggregate_rows(detail_rows: list[dict]) -> dict[str, dict]:
        aggregated: dict[str, dict] = {}
        for row in detail_rows:
            key, base = identity_for_detail(row)
            item = aggregated.setdefault(
                key,
                {
                    **base,
                    "processes": {},
                    "total_wage": 0.0,
                },
            )
            process_name = clean_cell_text(row.get("process_name", "")) or "Khác"
            process_entry = item["processes"].setdefault(
                process_name,
                {
                    "process_name": process_name,
                    "output_count": 0,
                    "total_weight_kg": 0.0,
                    "total_trips": 0,
                    "wage": 0.0,
                    "note": "",
                    "granularity": clean_cell_text(row.get("granularity", "")),
                },
            )
            output_count = row.get("output_count", row.get("bag_count", 0))
            total_weight = row.get("total_weight_kg", row.get("weight_kg", 0.0))
            total_trips = row.get("total_trips", row.get("trip_count", 0))
            process_entry["output_count"] += int(output_count or 0)
            process_entry["total_weight_kg"] = round(float(process_entry["total_weight_kg"]) + float(total_weight or 0.0), 3)
            process_entry["total_trips"] += int(total_trips or 0)
            process_entry["wage"] = round_money(float(process_entry["wage"]) + float(row.get("wage", 0.0) or 0.0))
            process_entry["note"] = clean_cell_text(row.get("note", "")) or process_entry["note"]
            item["total_wage"] = round_money(float(item["total_wage"]) + float(row.get("wage", 0.0) or 0.0))
        return aggregated

    current_detail = build_payroll_board_for_office(business["code"], selected_month, None, None)[1] if selected_month else []
    previous_detail = build_payroll_board_for_office(business["code"], previous_month, None, None)[1] if previous_month else []

    current_map = aggregate_rows(current_detail)
    previous_map = aggregate_rows(previous_detail)

    for key, row in roster_map.items():
        current_map.setdefault(key, {**row, "is_unallocated": False, "processes": {}, "total_wage": 0.0})

    all_keys = sorted(
        set(current_map) | set(previous_map),
        key=lambda key: (
            1 if str(key).startswith("UNALLOCATED::") else 0,
            -float((current_map.get(key) or previous_map.get(key) or {}).get("total_wage", 0.0) or 0.0),
            str((current_map.get(key) or previous_map.get(key) or {}).get("employee_name", "")),
        ),
    )

    process_catalog = [
        {"name": process_name, "order": order}
        for process_name, order in PAYROLL_V2_PROCESS_ORDER.items()
        if any(process_name in (current_map.get(key, {}).get("processes", {}) or previous_map.get(key, {}).get("processes", {})) for key in all_keys)
        or process_name in {"Khai thác", "Quá giang", "Thu gom", "Vận chuyển", "Phát"}
    ]

    directory_rows = []
    payroll_rows = []
    variance_rows = []
    payslip_options = []
    selected_payslip = None

    for key in all_keys:
        current_entry = current_map.get(key, {})
        previous_entry = previous_map.get(key, {})
        entry = dict(previous_entry)
        entry.update(current_entry)
        current_total = round_money(current_entry.get("total_wage", 0.0))
        previous_total = round_money(previous_entry.get("total_wage", 0.0))
        delta = round_money(current_total - previous_total)
        delta_pct = round((delta / previous_total) * 100, 1) if previous_total else (100.0 if current_total else 0.0)
        explanation = explain_payroll_change(current_total, previous_total, current_entry.get("processes", {}), previous_entry.get("processes", {}), bool(entry.get("is_unallocated")))

        directory_rows.append(
            {
                "employee_key": key,
                "employee_code": entry.get("employee_code", ""),
                "employee_name": entry.get("employee_name", ""),
                "office_code": entry.get("office_code", business["code"]),
                "office_name": entry.get("office_name", business["name"]),
                "phone": entry.get("phone", ""),
                "job_title": entry.get("job_title", ""),
                "contract_type": entry.get("contract_type", ""),
                "process_guess": entry.get("process_guess", ""),
                "is_unallocated": bool(entry.get("is_unallocated")),
            }
        )

        process_summary = {}
        payslip_process_rows = []
        for process_meta in process_catalog:
            process_name = process_meta["name"]
            current_process = current_entry.get("processes", {}).get(process_name, {})
            previous_process = previous_entry.get("processes", {}).get(process_name, {})
            process_summary[process_name] = {
                "output_count": int(current_process.get("output_count", 0) or 0),
                "total_weight_kg": round(float(current_process.get("total_weight_kg", 0.0) or 0.0), 3),
                "total_trips": int(current_process.get("total_trips", 0) or 0),
                "wage": round_money(current_process.get("wage", 0.0)),
            }
            if round_money(current_process.get("wage", 0.0)) > 0:
                payslip_process_rows.append(
                    {
                        "process_name": process_name,
                        "output_count": int(current_process.get("output_count", 0) or 0),
                        "total_weight_kg": round(float(current_process.get("total_weight_kg", 0.0) or 0.0), 3),
                        "total_trips": int(current_process.get("total_trips", 0) or 0),
                        "wage": round_money(current_process.get("wage", 0.0)),
                        "previous_wage": round_money(previous_process.get("wage", 0.0)),
                        "delta_wage": round_money(round_money(current_process.get("wage", 0.0)) - round_money(previous_process.get("wage", 0.0))),
                        "note": clean_cell_text(current_process.get("note", "")) or clean_cell_text(previous_process.get("note", "")),
                    }
                )

        payroll_rows.append(
            {
                "employee_key": key,
                "employee_code": entry.get("employee_code", ""),
                "employee_name": entry.get("employee_name", ""),
                "office_code": entry.get("office_code", business["code"]),
                "office_name": entry.get("office_name", business["name"]),
                "phone": entry.get("phone", ""),
                "job_title": entry.get("job_title", ""),
                "contract_type": entry.get("contract_type", ""),
                "process_guess": entry.get("process_guess", ""),
                "is_unallocated": bool(entry.get("is_unallocated")),
                "process_summary": process_summary,
                "total_wage": current_total,
                "previous_total_wage": previous_total,
                "delta_wage": delta,
                "delta_pct": delta_pct,
                "explanation": explanation,
            }
        )

        if current_total or previous_total:
            variance_rows.append(
                {
                    "employee_key": key,
                    "employee_code": entry.get("employee_code", ""),
                    "employee_name": entry.get("employee_name", ""),
                    "office_name": entry.get("office_name", business["name"]),
                    "process_guess": entry.get("process_guess", ""),
                    "job_title": entry.get("job_title", ""),
                    "contract_type": entry.get("contract_type", ""),
                    "total_wage": current_total,
                    "previous_total_wage": previous_total,
                    "delta_wage": delta,
                    "delta_pct": delta_pct,
                    "explanation": explanation,
                    "process_summary": process_summary,
                    "is_unallocated": bool(entry.get("is_unallocated")),
                }
            )

        payslip_options.append(
            {
                "employee_key": key,
                "employee_label": entry.get("employee_name", ""),
                "employee_code": entry.get("employee_code", ""),
                "is_unallocated": bool(entry.get("is_unallocated")),
            }
        )

        if employee_key and employee_key == key:
            selected_payslip = {
                "employee_key": key,
                "employee_name": entry.get("employee_name", ""),
                "employee_code": entry.get("employee_code", ""),
                "office_name": entry.get("office_name", business["name"]),
                "phone": entry.get("phone", ""),
                "job_title": entry.get("job_title", ""),
                "contract_type": entry.get("contract_type", ""),
                "process_guess": entry.get("process_guess", ""),
                "total_wage": current_total,
                "previous_total_wage": previous_total,
                "delta_wage": delta,
                "delta_pct": delta_pct,
                "explanation": explanation,
                "process_rows": sorted(payslip_process_rows, key=lambda row: PAYROLL_V2_PROCESS_ORDER.get(row["process_name"], 99)),
            }

    if not selected_payslip and payslip_options:
        selected_key = employee_key or payslip_options[0]["employee_key"]
        for row in payroll_rows:
            if row["employee_key"] == selected_key:
                fallback_process_rows = []
                for process_name, process_meta in (row.get("process_summary") or {}).items():
                    if any(
                        [
                            process_meta.get("wage", 0.0),
                        ]
                    ):
                        fallback_process_rows.append(
                            {
                                "process_name": process_name,
                                "output_count": int(process_meta.get("output_count", 0) or 0),
                                "total_weight_kg": round(float(process_meta.get("total_weight_kg", 0.0) or 0.0), 3),
                                "total_trips": int(process_meta.get("total_trips", 0) or 0),
                                "wage": round_money(process_meta.get("wage", 0.0)),
                                "previous_wage": 0.0,
                                "delta_wage": round_money(process_meta.get("wage", 0.0)),
                                "note": "",
                            }
                        )
                selected_payslip = {
                    "employee_key": row["employee_key"],
                    "employee_name": row["employee_name"],
                    "employee_code": row["employee_code"],
                    "office_name": row["office_name"],
                    "phone": row["phone"],
                    "job_title": row["job_title"],
                    "contract_type": row["contract_type"],
                    "process_guess": row["process_guess"],
                    "total_wage": row["total_wage"],
                    "previous_total_wage": row["previous_total_wage"],
                    "delta_wage": row["delta_wage"],
                    "delta_pct": row["delta_pct"],
                    "explanation": row["explanation"],
                    "process_rows": sorted(fallback_process_rows, key=lambda item: PAYROLL_V2_PROCESS_ORDER.get(item["process_name"], 99)),
                }
                break

    payroll_rows.sort(key=lambda row: (1 if row["is_unallocated"] else 0, -row["total_wage"], row["employee_name"]))
    variance_rows.sort(key=lambda row: (-abs(row["delta_wage"]), 1 if row["is_unallocated"] else 0, row["employee_name"]))

    return {
        "office_code": business["code"],
        "office_name": business["name"],
        "selected_month": selected_month,
        "previous_month": previous_month,
        "months_available": months_available,
        "process_catalog": process_catalog,
        "labor_directory": directory_rows,
        "directory_count": len(directory_rows),
        "payroll_rows": payroll_rows,
        "variance_rows": variance_rows,
        "payslip_options": payslip_options,
        "selected_employee_key": selected_payslip.get("employee_key", "") if selected_payslip else "",
        "selected_payslip": selected_payslip,
        "summary": {
            "total_labor": len([row for row in directory_rows if not row["is_unallocated"]]),
            "active_payroll_labor": len([row for row in payroll_rows if not row["is_unallocated"] and row["total_wage"] > 0]),
            "unallocated_total_wage": round_money(sum(row["total_wage"] for row in payroll_rows if row["is_unallocated"])),
            "grand_total_wage": round_money(sum(row["total_wage"] for row in payroll_rows)),
        },
        "labor_error": labor_payload.get("error"),
    }

def loai_to_price_key(loai: str) -> str | None:
    if not loai:
        return None
    loai = str(loai)
    if loai == "KT1":
        return "KT1"
    if loai.startswith("E_"):
        return "E"
    if loai.startswith("R_"):
        return "R"
    if loai.startswith("C_"):
        return "C"
    if loai.startswith("U_"):
        return "U"
    return None

def build_wages_for_office(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> dict:
    pricing = cached_pricing()
    prices = pricing_for_office(office, pricing)
    if pricing.get("error"):
        return {
            "office_code": office.code,
            "office_name": office.name,
            "error": pricing["error"],
            "prices": prices,
            "totals": {"items_count": 0, "items_wage": 0.0, "transit_bags": 0, "transit_wage": 0.0, "grand_total": 0.0},
            "by_shift": [],
            "by_day": [],
        }

    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month, day, shift)
    transit = apply_filters(transit, month, day, shift)

    # Item wages
    item_calc = item.copy()
    if item_calc.empty:
        item_calc = pd.DataFrame(columns=["Loai", "Ca", "Ngay", "SoLuong"])
    item_calc["PriceKey"] = item_calc["Loai"].map(loai_to_price_key)
    item_calc["UnitPrice"] = item_calc["PriceKey"].map(lambda k: prices.get(k, 0.0) if k else 0.0).astype(float)
    item_calc["Wage"] = to_float_series(item_calc["UnitPrice"]) * to_float_series(item_calc.get("SoLuong", pd.Series(dtype=float)))

    # Transit wages (per kg)
    transit_calc = transit.copy()
    if transit_calc.empty:
        transit_calc = pd.DataFrame(columns=["Ca", "Ngay", "SoTui", "TongKhoiLuongKg"])
    transit_unit = float(prices.get("TRANSIT", 0.0))
    transit_calc["UnitPrice"] = transit_unit
    transit_calc["TongKhoiLuongKg"] = to_float_series(transit_calc.get("TongKhoiLuongKg", pd.Series(dtype=float)))
    transit_calc["Wage"] = transit_unit * transit_calc["TongKhoiLuongKg"]

    totals = {
        "items_count": int(item_calc["SoLuong"].sum()) if "SoLuong" in item_calc.columns and not item_calc.empty else 0,
        "items_wage": float(item_calc["Wage"].sum()) if not item_calc.empty else 0.0,
        "transit_bags": int(transit_calc["SoTui"].sum()) if "SoTui" in transit_calc.columns and not transit_calc.empty else 0,
        "transit_weight_kg": float(transit_calc["TongKhoiLuongKg"].sum()) if ("TongKhoiLuongKg" in transit_calc.columns and not transit_calc.empty) else 0.0,
        "transit_wage": float(transit_calc["Wage"].sum()) if not transit_calc.empty else 0.0,
    }
    totals["grand_total"] = float(totals["items_wage"] + totals["transit_wage"])

    # By shift
    by_shift = []
    for shift_code in ["CA1", "CA2", "CA3"]:
        items_wage = float(item_calc.loc[item_calc["Ca"] == shift_code, "Wage"].sum()) if (not item_calc.empty and "Ca" in item_calc.columns) else 0.0
        items_count = int(item_calc.loc[item_calc["Ca"] == shift_code, "SoLuong"].sum()) if (not item_calc.empty and "Ca" in item_calc.columns) else 0
        transit_wage = float(transit_calc.loc[transit_calc["Ca"] == shift_code, "Wage"].sum()) if (not transit_calc.empty and "Ca" in transit_calc.columns) else 0.0
        transit_bags = int(transit_calc.loc[transit_calc["Ca"] == shift_code, "SoTui"].sum()) if (not transit_calc.empty and "Ca" in transit_calc.columns) else 0
        transit_weight = float(transit_calc.loc[transit_calc["Ca"] == shift_code, "TongKhoiLuongKg"].sum()) if (not transit_calc.empty and "Ca" in transit_calc.columns) else 0.0
        by_shift.append(
            {
                "code": shift_code,
                "label": SHIFT_LABELS.get(shift_code, shift_code),
                "items_count": items_count,
                "items_wage": round(items_wage, 2),
                "transit_bags": transit_bags,
                "transit_weight_kg": round(transit_weight, 3),
                "transit_wage": round(transit_wage, 2),
                "grand_total": round(items_wage + transit_wage, 2),
            }
        )

    # By day (within current filter scope)
    if "Ngay" in item_calc.columns or "Ngay" in transit_calc.columns:
        days = sorted(set(item_calc.get("Ngay", pd.Series(dtype=int)).tolist()) | set(transit_calc.get("Ngay", pd.Series(dtype=int)).tolist()))
    else:
        days = []
    by_day = []
    for d in days:
        items_wage = float(item_calc.loc[item_calc["Ngay"] == d, "Wage"].sum()) if (not item_calc.empty and "Ngay" in item_calc.columns) else 0.0
        transit_wage = float(transit_calc.loc[transit_calc["Ngay"] == d, "Wage"].sum()) if (not transit_calc.empty and "Ngay" in transit_calc.columns) else 0.0
        transit_weight = float(transit_calc.loc[transit_calc["Ngay"] == d, "TongKhoiLuongKg"].sum()) if (not transit_calc.empty and "Ngay" in transit_calc.columns) else 0.0
        by_day.append(
            {
                "day": int(d),
                "items_wage": round(items_wage, 2),
                "transit_weight_kg": round(transit_weight, 3),
                "transit_wage": round(transit_wage, 2),
                "grand_total": round(items_wage + transit_wage, 2),
            }
        )

    return {
        "office_code": office.code,
        "office_name": office.name,
        "pricing_file": pricing.get("file", ""),
        "prices": prices,
        "totals": {
            **totals,
            "items_wage": round(float(totals["items_wage"]), 2),
            "transit_weight_kg": round(float(totals["transit_weight_kg"]), 3),
            "transit_wage": round(float(totals["transit_wage"]), 2),
            "grand_total": round(float(totals["grand_total"]), 2),
        },
        "by_shift": by_shift,
        "by_day": by_day,
    }

PROCESS_PAYROLL_ORDER = {
    "Khai thác": 1,
    "Quá giang": 2,
    "Thu gom": 3,
    "Vận chuyển": 4,
    "Phát": 5,
}

def build_payroll_board_for_office(office_code: str, month: int | None, day: int | None, shift: str | None) -> tuple[list[dict], list[dict]]:
    business = normalize_business_office(office_code)
    summary_rows: list[dict] = []
    detail_rows: list[dict] = []

    sql_code = business.get("sql_code")
    if sql_code and sql_code in OFFICES:
        wage_payload = build_wages_for_office(OFFICES[sql_code], month, day, shift)
        totals = wage_payload.get("totals", {})
        items_count = int(totals.get("items_count", 0) or 0)
        items_wage = float(totals.get("items_wage", 0.0) or 0.0)
        transit_bags = int(totals.get("transit_bags", 0) or 0)
        transit_weight = float(totals.get("transit_weight_kg", 0.0) or 0.0)
        transit_wage = float(totals.get("transit_wage", 0.0) or 0.0)

        # Special rule: allocate KTC1 (530100) Khai thác + Quá giang wages by shift schedule (03/2026).
        allocated_summary: list[dict] = []
        allocated_details: list[dict] = []
        if business["code"] == "530100" and month == 3 and day is None and shift is None:
            schedule_df = read_ktc1_shift_schedule(3, 2026)
            if not schedule_df.empty:
                day_shift_totals: dict[tuple[int, str], dict] = {}
                for row in schedule_df[["day", "shift_code"]].drop_duplicates().to_dict(orient="records"):
                    day_value = int(row["day"])
                    shift_code = str(row["shift_code"])
                    payload = build_wages_for_office(OFFICES[sql_code], month, day_value, shift_code)
                    day_shift_totals[(day_value, shift_code)] = payload.get("totals", {}) if isinstance(payload, dict) else {}
                allocated_summary, allocated_details = allocate_office_wage_by_shift_schedule(
                    OFFICES[sql_code], month, 2026, schedule_df, day_shift_totals
                )

                allocated_items_total = round_money(sum(row.get("wage", 0.0) or 0.0 for row in allocated_details if row.get("process_name") == "Khai thác"))
                allocated_transit_total = round_money(sum(row.get("wage", 0.0) or 0.0 for row in allocated_details if row.get("process_name") == "Quá giang"))
                if abs(round_money(items_wage) - allocated_items_total) >= 0.5:
                    remainder = round_money(round_money(items_wage) - allocated_items_total)
                    allocated_summary.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Khai thác",
                            "employee_count": 0,
                            "total_output": items_count,
                            "total_weight_kg": 0.0,
                            "total_trips": 0,
                            "total_wage": round_money(remainder),
                            "note": "Phần chênh lệch do thiếu phân ca hoặc làm tròn; giữ ở nhóm chưa phân bổ cá nhân.",
                        }
                    )
                    allocated_details.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Khai thác",
                            "employee_name": "Chưa phân bổ cá nhân",
                            "employee_code": "",
                            "contract_type": "",
                            "vehicle": "",
                            "output_count": items_count,
                            "weight_kg": 0.0,
                            "trip_count": 0,
                            "bag_count": 0,
                            "wage": round_money(remainder),
                            "note": "Phần còn lại không phân bổ được theo bảng chấm công ca.",
                            "granularity": "office",
                        }
                    )
                if abs(round_money(transit_wage) - allocated_transit_total) >= 0.5:
                    remainder = round_money(round_money(transit_wage) - allocated_transit_total)
                    allocated_summary.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Quá giang",
                            "employee_count": 0,
                            "total_output": transit_bags,
                            "total_weight_kg": round(transit_weight, 3),
                            "total_trips": 0,
                            "total_wage": round_money(remainder),
                            "note": "Phần chênh lệch do thiếu phân ca hoặc làm tròn; giữ ở nhóm chưa phân bổ cá nhân.",
                        }
                    )
                    allocated_details.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Quá giang",
                            "employee_name": "Chưa phân bổ cá nhân",
                            "employee_code": "",
                            "contract_type": "",
                            "vehicle": "",
                            "output_count": transit_bags,
                            "weight_kg": round(transit_weight, 3),
                            "trip_count": 0,
                            "bag_count": transit_bags,
                            "wage": round_money(remainder),
                            "note": "Phần còn lại không phân bổ được theo bảng chấm công ca.",
                            "granularity": "office",
                        }
                    )

                if allocated_summary or allocated_details:
                    summary_rows.extend(allocated_summary)
                    detail_rows.extend(allocated_details)

        if allocated_details:
            # Skip default unallocated rows for these 2 processes when we have schedule allocation.
            items_count = 0
            items_wage = 0.0
            transit_bags = 0
            transit_weight = 0.0
            transit_wage = 0.0

        if items_count > 0 or items_wage > 0:
            summary_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Khai thác",
                    "employee_count": 0,
                    "total_output": items_count,
                    "total_weight_kg": 0.0,
                    "total_trips": 0,
                    "total_wage": round(items_wage, 2),
                    "note": "Nguồn SQL hiện chưa phân bổ tới từng cá nhân lao động.",
                }
            )
            detail_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Khai thác",
                    "employee_name": "Chưa phân bổ cá nhân",
                    "employee_code": "",
                    "contract_type": "",
                    "vehicle": "",
                    "output_count": items_count,
                    "weight_kg": 0.0,
                    "trip_count": 0,
                    "bag_count": 0,
                    "wage": round(items_wage, 2),
                    "note": "Tổng tiền khai thác theo bưu cục.",
                    "granularity": "office",
                }
            )

        if transit_bags > 0 or transit_weight > 0 or transit_wage > 0:
            summary_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Quá giang",
                    "employee_count": 0,
                    "total_output": transit_bags,
                    "total_weight_kg": round(transit_weight, 3),
                    "total_trips": 0,
                    "total_wage": round(transit_wage, 2),
                    "note": "Nguồn SQL hiện chưa phân bổ tới từng cá nhân lao động.",
                }
            )
            detail_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Quá giang",
                    "employee_name": "Chưa phân bổ cá nhân",
                    "employee_code": "",
                    "contract_type": "",
                    "vehicle": "",
                    "output_count": transit_bags,
                    "weight_kg": round(transit_weight, 3),
                    "trip_count": 0,
                    "bag_count": transit_bags,
                    "wage": round(transit_wage, 2),
                    "note": "Tổng tiền quá giang theo bưu cục.",
                    "granularity": "office",
                }
            )

    collection_payload = build_collection(business["code"], month)
    collection_summary = collection_payload.get("summary", {})
    collection_employees = collection_payload.get("employee_wages", []) or []
    if collection_summary.get("total_wage", 0):
        summary_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Thu gom",
                "employee_count": int(collection_summary.get("employee_count", 0) or 0),
                "total_output": int(collection_summary.get("total_items", 0) or 0),
                "total_weight_kg": 0.0,
                "total_trips": 0,
                "total_wage": round(float(collection_summary.get("total_wage", 0.0) or 0.0), 2),
                "note": f"<=2kg: {int(collection_summary.get('total_under_2kg', 0) or 0)} / >2kg: {int(collection_summary.get('total_over_2kg', 0) or 0)}",
            }
        )
    for row in collection_employees:
        detail_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Thu gom",
                "employee_name": row.get("EmployeeName", "") or "Chưa rõ",
                "employee_code": normalize_hrm_code(row.get("EmployeeHRM", "")),
                "contract_type": row.get("LoaiHopDong", "") or "",
                "vehicle": row.get("PhuongTien", "") or "",
                "output_count": int(row.get("total_items", 0) or 0),
                "weight_kg": 0.0,
                "trip_count": int(row.get("route_count", 0) or 0),
                "bag_count": 0,
                "wage": round(float(row.get("total_wage", 0.0) or 0.0), 2),
                "note": f"<=2kg: {int(row.get('total_under_2kg', 0) or 0)} / >2kg: {int(row.get('total_over_2kg', 0) or 0)}",
                "granularity": "employee",
            }
        )

    transport_payload = build_transport(business["code"], month)
    transport_summary = transport_payload.get("summary", {})
    transport_drivers = transport_payload.get("by_driver", []) or []
    if transport_summary.get("grand_total", 0):
        summary_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Vận chuyển",
                "employee_count": int(transport_summary.get("driver_count", 0) or 0),
                "total_output": int(transport_summary.get("route_count", 0) or 0),
                "total_weight_kg": round(float(transport_summary.get("total_weight_kg", 0.0) or 0.0), 3),
                "total_trips": int(transport_summary.get("trip_count", 0) or 0),
                "total_wage": round(float(transport_summary.get("grand_total", 0.0) or 0.0), 2),
                "note": f"Tổng km: {round(float(transport_summary.get('total_km', 0.0) or 0.0), 3)}",
            }
        )
    for row in transport_drivers:
        detail_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Vận chuyển",
                "employee_name": row.get("driver_name", "") or "Chưa rõ",
                "employee_code": normalize_hrm_code(row.get("driver_hrm", "")),
                "contract_type": row.get("contract_type", "") or "",
                "vehicle": "Ô tô",
                "output_count": int(row.get("route_count", 0) or 0),
                "weight_kg": round(float(row.get("total_weight_kg", 0.0) or 0.0), 3),
                "trip_count": int(row.get("trip_count", 0) or 0),
                "bag_count": 0,
                "wage": round(float(row.get("grand_total", 0.0) or 0.0), 2),
                "note": f"Đơn vị chính: {row.get('primary_unit', '') or '-'} / Km: {round(float(row.get('total_km', 0.0) or 0.0), 3)}",
                "granularity": "employee",
            }
        )

    delivery_payload = build_delivery(business["code"], month)
    delivery_summary = delivery_payload.get("summary", {})
    delivery_employees = delivery_payload.get("by_employee", []) or []
    if delivery_summary.get("total_wage", 0):
        summary_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Phát",
                "employee_count": int(delivery_summary.get("employee_count", 0) or 0),
                "total_output": int(delivery_summary.get("item_total", 0) or 0),
                "total_weight_kg": round(float(delivery_summary.get("total_weight_kg", 0.0) or 0.0), 3),
                "total_trips": int(delivery_summary.get("route_count", 0) or 0),
                "total_wage": round(float(delivery_summary.get("total_wage", 0.0) or 0.0), 2),
                "note": f"Số tuyến: {int(delivery_summary.get('route_count', 0) or 0)} / Điều chỉnh: {int(delivery_summary.get('adjustment_count', 0) or 0)}",
            }
        )
    for row in delivery_employees:
        detail_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Phát",
                "employee_name": row.get("employee_name", "") or "Chưa rõ",
                "employee_code": normalize_hrm_code(row.get("employee_hrm", "")),
                "contract_type": "",
                "vehicle": "",
                "output_count": int(row.get("item_total", 0) or 0),
                "weight_kg": round(float(row.get("total_weight_kg", 0.0) or 0.0), 3),
                "trip_count": int(row.get("route_count", 0) or 0),
                "bag_count": 0,
                "wage": round(float(row.get("total_wage", 0.0) or 0.0), 2),
                "note": f"Mã bưu tá: {row.get('postman_code', '') or '-'}",
                "granularity": "employee",
            }
        )

    summary_rows.sort(
        key=lambda row: (
            row.get("office_code", ""),
            PROCESS_PAYROLL_ORDER.get(row.get("process_name", ""), 99),
        )
    )
    detail_rows.sort(
        key=lambda row: (
            row.get("office_code", ""),
            PROCESS_PAYROLL_ORDER.get(row.get("process_name", ""), 99),
            0 if row.get("granularity") == "employee" else 1,
            -float(row.get("wage", 0.0) or 0.0),
            str(row.get("employee_name", "")),
        )
    )
    return summary_rows, detail_rows

def build_payroll_board(target_codes: list[str], month: int | None, day: int | None, shift: str | None) -> dict:
    summary_rows: list[dict] = []
    detail_rows: list[dict] = []
    for code in target_codes:
        office_summary, office_details = build_payroll_board_for_office(code, month, day, shift)
        summary_rows.extend(office_summary)
        detail_rows.extend(office_details)

    employee_count = len(
        {
            (
                str(row.get("office_code", "")),
                str(row.get("process_name", "")),
                str(row.get("employee_name", "")),
                str(row.get("employee_code", "")),
            )
            for row in detail_rows
            if row.get("granularity") == "employee"
        }
    )
    grand_total = round(sum(float(row.get("total_wage", 0.0) or 0.0) for row in summary_rows), 2)
    return {
        "summary_rows": summary_rows,
        "detail_rows": detail_rows,
        "employee_count": employee_count,
        "grand_total": grand_total,
    }

def build_wages_response(
    user: dict,
    office: str | None = None,
    month: int | None = None,
    day: int | None = None,
    shift: str | None = None,
    compare: bool = False,
    employee_key: str | None = None,
) -> dict:
    # If compare=true, compute for all offices the user can access (or a single office if only one is available).
    shift_norm = normalize_wages_shift(shift)
    month_norm = normalize_wages_month(month)
    labels = shift_labels()
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    selected_office = resolve_user_business_office(user, office)
    target_codes = [selected_office["code"]]
    if compare:
        target_codes = allowed or [selected_office["code"]]

    scope = [month_label(month_norm) if month_norm else "T?t c? th?ng", f"Ng?y {day}" if day else "To?n th?ng", labels.get(shift_norm, "T?t c? ca")]
    office_rows = []
    for code in target_codes:
        business = BUSINESS_OFFICES.get(code)
        if not business:
            continue
        sql_code = business.get("sql_code")
        if sql_code and sql_code in OFFICES:
            office_rows.append(build_wages_for_office(OFFICES[sql_code], month_norm, day, shift_norm))
        else:
            office_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "error": f"{business['name']} ch?a c? Database cho c?ng ?o?n ti?n l??ng",
                    "totals": {"grand_total": 0, "items_wage": 0, "transit_wage": 0, "transit_weight_kg": 0, "items_count": 0, "transit_bags": 0},
                    "by_shift": [],
                    "by_day": [],
                }
            )
    payroll_board = build_payroll_board(target_codes, month_norm, day, shift_norm)
    payroll_v2 = build_payroll_v2(selected_office["code"], month_norm, employee_key=employee_key)
    return {
        "scope_label": " / ".join(scope),
        "selected_office": selected_office["code"],
        "currency": "VND",
        "offices": office_rows,
        "payroll_summary": payroll_board["summary_rows"],
        "payroll_rows": payroll_board["detail_rows"],
        "payroll_employee_count": payroll_board["employee_count"],
        "payroll_grand_total": payroll_board["grand_total"],
        "payroll_v2": payroll_v2,
    }
