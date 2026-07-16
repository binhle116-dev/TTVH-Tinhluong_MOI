from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from ..db import warehouse_ready
from ..offices import OFFICES, normalize_business_office
from .availability import available_months_for_module
from .filter_date_service import CURRENT_YEAR
from .operations_service import build_collection, build_delivery, build_transport
from .pricing_service import cached_pricing
from .wages_service import build_payroll_board_for_office, build_payroll_v2, build_wages_for_office


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _sanitize_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "office_code": str(row.get("office_code") or ""),
        "office_name": str(row.get("office_name") or ""),
        "process_name": str(row.get("process_name") or ""),
        "employee_name": str(row.get("employee_name") or ""),
        "employee_code": str(row.get("employee_code") or ""),
        "granularity": str(row.get("granularity") or ""),
        "wage": round(float(row.get("wage", row.get("total_wage", 0.0)) or 0.0), 2),
        "output_count": int(row.get("output_count", row.get("total_output", 0)) or 0),
        "weight_kg": round(float(row.get("weight_kg", row.get("total_weight_kg", 0.0)) or 0.0), 3),
        "trip_count": int(row.get("trip_count", row.get("total_trips", 0)) or 0),
        "note": str(row.get("note") or ""),
    }


def _date_range_used(year: int, month: int) -> dict[str, str | int]:
    next_year = year + 1 if month == 12 else year
    next_month = 1 if month == 12 else month + 1
    return {
        "mode": "MONTH_ONLY_WITH_CURRENT_YEAR_PIPELINE",
        "requested_year": year,
        "effective_year": CURRENT_YEAR,
        "month": month,
        "from": date(year, month, 1).isoformat(),
        "to_exclusive": date(next_year, next_month, 1).isoformat(),
    }


def classify_payroll_source_status(
    *,
    raw_row_count: int,
    employee_row_count: int,
    unallocated_row_count: int,
    zero_amount_row_count: int,
    nonzero_amount_row_count: int,
    total_amount: float,
    employee_total_amount: float,
    unallocated_total_amount: float,
    warehouse_enabled: bool,
    available_months: list[int],
    requested_month: int,
    pricing_row_count: int,
) -> str:
    if requested_month not in set(int(value) for value in available_months):
        return "FILTERED_OUT_BY_MONTH"
    if raw_row_count == 0:
        return "WAREHOUSE_EMPTY" if warehouse_enabled else "NO_ROWS"
    if raw_row_count > 0 and employee_row_count == 0 and unallocated_row_count > 0 and nonzero_amount_row_count == 0:
        return "NO_ACTIVE_AMOUNT"
    if raw_row_count > 0 and employee_row_count == 0 and unallocated_row_count > 0 and employee_total_amount == 0 and unallocated_total_amount > 0:
        return "ONLY_UNALLOCATED"
    if raw_row_count > 0 and employee_row_count == 0:
        return "NO_EMPLOYEE_ROWS"
    if total_amount == 0 and zero_amount_row_count == raw_row_count:
        return "NO_ACTIVE_AMOUNT"
    if warehouse_enabled and pricing_row_count == 0 and total_amount == 0 and raw_row_count > 0:
        return "NO_ACTIVE_AMOUNT"
    if nonzero_amount_row_count > 0:
        return "OK"
    return "SOURCE_ERROR"


def build_payroll_source_diagnostics(office_code: str = "530100", year: int = 2026, month: int = 6) -> dict[str, Any]:
    business = normalize_business_office(office_code)
    warehouse_enabled = bool(warehouse_ready())
    summary_rows, detail_rows = build_payroll_board_for_office(business["code"], month, None, None)
    payroll_v2_payload = build_payroll_v2(business["code"], month)
    available_months = available_months_for_module(business["code"], "wages")
    pricing_payload = cached_pricing()
    pricing_rows = pricing_payload.get("rows") or []

    sql_totals: dict[str, Any] = {}
    sql_component_status = "NOT_CONFIGURED"
    sql_code = business.get("sql_code")
    if sql_code and sql_code in OFFICES:
        sql_totals = (build_wages_for_office(OFFICES[sql_code], month, None, None) or {}).get("totals", {}) or {}
        sql_component_status = "OK" if sql_totals else "EMPTY"

    transport_payload = build_transport(business["code"], month) or {}
    collection_payload = build_collection(business["code"], month) or {}
    delivery_payload = build_delivery(business["code"], month) or {}

    raw_rows = [_sanitize_row(row) for row in detail_rows]
    employee_rows = [row for row in raw_rows if row.get("granularity") == "employee"]
    unallocated_rows = [row for row in raw_rows if row.get("granularity") != "employee"]
    zero_amount_rows = [row for row in raw_rows if float(row.get("wage", 0.0) or 0.0) == 0.0]
    nonzero_amount_rows = [row for row in raw_rows if float(row.get("wage", 0.0) or 0.0) != 0.0]

    total_amount = round(sum(float(row.get("wage", 0.0) or 0.0) for row in raw_rows), 2)
    employee_total_amount = round(sum(float(row.get("wage", 0.0) or 0.0) for row in employee_rows), 2)
    unallocated_total_amount = round(sum(float(row.get("wage", 0.0) or 0.0) for row in unallocated_rows), 2)
    process_count = len({str(row.get("process_name") or "") for row in raw_rows if str(row.get("process_name") or "")})
    employee_count = len(
        {
            (str(row.get("employee_code") or "").strip(), str(row.get("employee_name") or "").strip())
            for row in employee_rows
        }
    )

    status = classify_payroll_source_status(
        raw_row_count=len(raw_rows),
        employee_row_count=len(employee_rows),
        unallocated_row_count=len(unallocated_rows),
        zero_amount_row_count=len(zero_amount_rows),
        nonzero_amount_row_count=len(nonzero_amount_rows),
        total_amount=total_amount,
        employee_total_amount=employee_total_amount,
        unallocated_total_amount=unallocated_total_amount,
        warehouse_enabled=warehouse_enabled,
        available_months=available_months,
        requested_month=month,
        pricing_row_count=len(pricing_rows),
    )

    warnings: list[str] = []
    if year != CURRENT_YEAR:
        warnings.append(
            f"Requested year {year} nhung pipeline payroll hien dang van hanh theo CURRENT_YEAR={CURRENT_YEAR}; tham so year hien chi phuc vu diagnostics."
        )
    if len(pricing_rows) == 0:
        warnings.append("Pricing metadata `meta.pricing_khaithac` dang rong, pricing_for_office se tra ve {}.")
    if sql_totals and float(sql_totals.get("items_count", 0) or 0) > 0 and float(sql_totals.get("items_wage", 0.0) or 0.0) == 0.0:
        warnings.append("Nhanh SQL co san luong Khai thac nhung items_wage = 0.0.")
    if sql_totals and float(sql_totals.get("transit_weight_kg", 0.0) or 0.0) > 0 and float(sql_totals.get("transit_wage", 0.0) or 0.0) == 0.0:
        warnings.append("Nhanh SQL co khoi luong Qua giang nhung transit_wage = 0.0.")
    if status == "FILTERED_OUT_BY_MONTH":
        warnings.append(f"Month {month} khong nam trong available_months_for_module({business['code']}, 'wages').")
    if status == "NO_ACTIVE_AMOUNT":
        warnings.append("Raw payroll rows ton tai nhung toan bo amount sau tong hop dang = 0.")

    return {
        "generated_at": _now_iso(),
        "office_code": business["code"],
        "office_name": business["name"],
        "year": year,
        "month": month,
        "payroll_source_mode": "build_payroll_board_for_office -> build_payroll_v2 (month-only pipeline)",
        "warehouse_enabled": warehouse_enabled,
        "status": status,
        "raw_row_count": len(raw_rows),
        "employee_row_count": len(employee_rows),
        "unallocated_row_count": len(unallocated_rows),
        "zero_amount_row_count": len(zero_amount_rows),
        "nonzero_amount_row_count": len(nonzero_amount_rows),
        "total_amount": total_amount,
        "employee_total_amount": employee_total_amount,
        "unallocated_total_amount": unallocated_total_amount,
        "process_count": process_count,
        "employee_count": employee_count,
        "date_range_used": _date_range_used(year, month),
        "filters_applied": {
            "requested_office_code": office_code,
            "normalized_office_code": business["code"],
            "requested_year": year,
            "effective_year": CURRENT_YEAR,
            "requested_month": month,
            "day": None,
            "shift": None,
        },
        "office_mapping_used": {
            "requested_office_code": office_code,
            "normalized_office_code": business["code"],
            "office_name": business["name"],
            "sql_code": business.get("sql_code"),
        },
        "source_tables_or_functions": [
            "wages_service.build_payroll_board_for_office",
            "wages_service.build_payroll_v2",
            "wages_service.build_wages_for_office",
            "operations_service.build_collection",
            "operations_service.build_transport",
            "operations_service.build_delivery",
            "production_repository.analysis_data",
            "meta.pricing_khaithac",
            "ops.production_item",
            "ops.transit_service",
            "ops.transport_detail",
            "ops.collection_detail",
            "ops.delivery_detail",
        ],
        "available_months": available_months,
        "warnings": warnings,
        "sample_rows": raw_rows[:10],
        "raw_rows": raw_rows,
        "employee_rows": employee_rows,
        "unallocated_rows": unallocated_rows,
        "component_breakdown": {
            "sql_component_status": sql_component_status,
            "sql_totals": {
                "items_count": int(sql_totals.get("items_count", 0) or 0),
                "items_wage": round(float(sql_totals.get("items_wage", 0.0) or 0.0), 2),
                "transit_bags": int(sql_totals.get("transit_bags", 0) or 0),
                "transit_weight_kg": round(float(sql_totals.get("transit_weight_kg", 0.0) or 0.0), 3),
                "transit_wage": round(float(sql_totals.get("transit_wage", 0.0) or 0.0), 2),
                "grand_total": round(float(sql_totals.get("grand_total", 0.0) or 0.0), 2),
            },
            "pricing_source": pricing_payload.get("source") or ("warehouse" if warehouse_enabled else "file"),
            "pricing_file": pricing_payload.get("file"),
            "pricing_row_count": len(pricing_rows),
            "transport_summary": transport_payload.get("summary", {}),
            "transport_diagnostics": transport_payload.get("diagnostics", {}),
            "collection_summary": collection_payload.get("summary", {}),
            "collection_diagnostics": collection_payload.get("diagnostics", {}),
            "delivery_summary": delivery_payload.get("summary", {}),
            "delivery_diagnostics": delivery_payload.get("diagnostics", {}),
            "payroll_v2_summary": payroll_v2_payload.get("summary", {}),
            "payroll_v2_selected_month": payroll_v2_payload.get("selected_month"),
            "payroll_board_summary_rows": summary_rows,
        },
    }
