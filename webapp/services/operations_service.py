from __future__ import annotations

from collections.abc import Callable

import pandas as pd
from fastapi import HTTPException

from ..offices import normalize_business_office


TRANSPORT_RATE_PER_KM = 0.0
TRANSPORT_RATE_PER_KG = 0.0

_NORMALIZE_MONTH: Callable[[int | None], int | None] | None = None
_CACHED_LABOR_DIRECTORY: Callable[[], dict] | None = None
_CLEAN_PHONE_TEXT: Callable[[object], str] | None = None
_CACHED_TRANSPORT: Callable[[], dict] | None = None
_TRANSPORT_DATA: Callable[..., pd.DataFrame] | None = None
_TRANSPORT_BREAKDOWNS: Callable[[pd.DataFrame], tuple[dict, list[dict], list[dict], list[dict]]] | None = None
_TRANSPORT_MONTHS_FOR_OFFICE: Callable[[str], list[int]] | None = None
_BUILD_TRANSPORT_MONTHLY_COMPARISON: Callable[[str | None], list[dict]] | None = None
_MONTH_LABEL: Callable[[int], str] | None = None
_WAREHOUSE_READY: Callable[[], bool] | None = None
_BUILD_DELIVERY_SQL: Callable[[str, int | None], dict] | None = None
_CACHED_DELIVERY: Callable[[], dict] | None = None
_DELIVERY_DATA: Callable[..., pd.DataFrame] | None = None
_DELIVERY_MONTHS_FOR_OFFICE: Callable[[str], list[int]] | None = None
_BUILD_DELIVERY_MONTHLY_COMPARISON: Callable[[str], list[dict]] | None = None
_CACHED_COLLECTION: Callable[[], dict] | None = None
_COLLECTION_DATA: Callable[[str, int | None], tuple[pd.DataFrame, pd.DataFrame]] | None = None
_COLLECTION_MONTHS_FOR_OFFICE: Callable[[str], list[int]] | None = None
_ADD_COLLECTION_WAGES: Callable[[pd.DataFrame], pd.DataFrame] | None = None
_EMPTY_COLLECTION_SUMMARY_DF: Callable[[], pd.DataFrame] | None = None
_EMPTY_COLLECTION_DETAIL_DF: Callable[[], pd.DataFrame] | None = None
_COLLECTION_VEHICLE_ORDER: Callable[[object], int] | None = None
_IS_COLLECTION_KNOWN_OFFICE: Callable[[object], bool] | None = None
_BUILD_COLLECTION_MONTHLY_COMPARISON: Callable[[str], list[dict]] | None = None


def register_operations_service_dependencies(
    *,
    normalize_month: Callable[[int | None], int | None],
    cached_labor_directory: Callable[[], dict],
    clean_phone_text: Callable[[object], str],
    cached_transport: Callable[[], dict],
    transport_data: Callable[..., pd.DataFrame],
    transport_breakdowns: Callable[[pd.DataFrame], tuple[dict, list[dict], list[dict], list[dict]]],
    transport_months_for_office: Callable[[str], list[int]],
    build_transport_monthly_comparison: Callable[[str | None], list[dict]],
    month_label: Callable[[int], str],
    warehouse_ready: Callable[[], bool],
    build_delivery_sql: Callable[[str, int | None], dict],
    cached_delivery: Callable[[], dict],
    delivery_data: Callable[..., pd.DataFrame],
    delivery_months_for_office: Callable[[str], list[int]],
    build_delivery_monthly_comparison: Callable[[str], list[dict]],
    cached_collection: Callable[[], dict],
    collection_data: Callable[[str, int | None], tuple[pd.DataFrame, pd.DataFrame]],
    collection_months_for_office: Callable[[str], list[int]],
    add_collection_wages: Callable[[pd.DataFrame], pd.DataFrame],
    empty_collection_summary_df: Callable[[], pd.DataFrame],
    empty_collection_detail_df: Callable[[], pd.DataFrame],
    collection_vehicle_order: Callable[[object], int],
    is_collection_known_office: Callable[[object], bool],
    build_collection_monthly_comparison: Callable[[str], list[dict]],
    transport_rate_per_km: float,
    transport_rate_per_kg: float,
) -> None:
    global TRANSPORT_RATE_PER_KM, TRANSPORT_RATE_PER_KG
    global _NORMALIZE_MONTH, _CACHED_LABOR_DIRECTORY, _CLEAN_PHONE_TEXT, _CACHED_TRANSPORT, _TRANSPORT_DATA, _TRANSPORT_BREAKDOWNS
    global _TRANSPORT_MONTHS_FOR_OFFICE, _BUILD_TRANSPORT_MONTHLY_COMPARISON, _MONTH_LABEL
    global _WAREHOUSE_READY, _BUILD_DELIVERY_SQL, _CACHED_DELIVERY, _DELIVERY_DATA, _DELIVERY_MONTHS_FOR_OFFICE, _BUILD_DELIVERY_MONTHLY_COMPARISON
    global _CACHED_COLLECTION, _COLLECTION_DATA, _COLLECTION_MONTHS_FOR_OFFICE, _ADD_COLLECTION_WAGES
    global _EMPTY_COLLECTION_SUMMARY_DF, _EMPTY_COLLECTION_DETAIL_DF, _COLLECTION_VEHICLE_ORDER, _IS_COLLECTION_KNOWN_OFFICE, _BUILD_COLLECTION_MONTHLY_COMPARISON

    _NORMALIZE_MONTH = normalize_month
    _CACHED_LABOR_DIRECTORY = cached_labor_directory
    _CLEAN_PHONE_TEXT = clean_phone_text
    _CACHED_TRANSPORT = cached_transport
    _TRANSPORT_DATA = transport_data
    _TRANSPORT_BREAKDOWNS = transport_breakdowns
    _TRANSPORT_MONTHS_FOR_OFFICE = transport_months_for_office
    _BUILD_TRANSPORT_MONTHLY_COMPARISON = build_transport_monthly_comparison
    _MONTH_LABEL = month_label
    _WAREHOUSE_READY = warehouse_ready
    _BUILD_DELIVERY_SQL = build_delivery_sql
    _CACHED_DELIVERY = cached_delivery
    _DELIVERY_DATA = delivery_data
    _DELIVERY_MONTHS_FOR_OFFICE = delivery_months_for_office
    _BUILD_DELIVERY_MONTHLY_COMPARISON = build_delivery_monthly_comparison
    _CACHED_COLLECTION = cached_collection
    _COLLECTION_DATA = collection_data
    _COLLECTION_MONTHS_FOR_OFFICE = collection_months_for_office
    _ADD_COLLECTION_WAGES = add_collection_wages
    _EMPTY_COLLECTION_SUMMARY_DF = empty_collection_summary_df
    _EMPTY_COLLECTION_DETAIL_DF = empty_collection_detail_df
    _COLLECTION_VEHICLE_ORDER = collection_vehicle_order
    _IS_COLLECTION_KNOWN_OFFICE = is_collection_known_office
    _BUILD_COLLECTION_MONTHLY_COMPARISON = build_collection_monthly_comparison
    TRANSPORT_RATE_PER_KM = transport_rate_per_km
    TRANSPORT_RATE_PER_KG = transport_rate_per_kg


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Operations service dependency is not configured: {name}")
    return value


def normalize_operations_month(month: int | None) -> int | None:
    return _require_dependency(_NORMALIZE_MONTH, "normalize_month")(month)


def cached_labor_directory() -> dict:
    return _require_dependency(_CACHED_LABOR_DIRECTORY, "cached_labor_directory")()


def clean_phone_text(value) -> str:
    return _require_dependency(_CLEAN_PHONE_TEXT, "clean_phone_text")(value)


def cached_transport() -> dict:
    return _require_dependency(_CACHED_TRANSPORT, "cached_transport")()


def transport_data(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(_TRANSPORT_DATA, "transport_data")(*args, **kwargs)


def transport_breakdowns(data: pd.DataFrame):
    return _require_dependency(_TRANSPORT_BREAKDOWNS, "transport_breakdowns")(data)


def transport_months_for_office(office_code: str) -> list[int]:
    return _require_dependency(_TRANSPORT_MONTHS_FOR_OFFICE, "transport_months_for_office")(office_code)


def build_transport_monthly_comparison(office_code: str | None = None) -> list[dict]:
    return _require_dependency(_BUILD_TRANSPORT_MONTHLY_COMPARISON, "build_transport_monthly_comparison")(office_code)


def month_label(month: int) -> str:
    return _require_dependency(_MONTH_LABEL, "month_label")(month)


def warehouse_ready() -> bool:
    return _require_dependency(_WAREHOUSE_READY, "warehouse_ready")()


def build_delivery_sql(office_code: str, month: int | None) -> dict:
    return _require_dependency(_BUILD_DELIVERY_SQL, "build_delivery_sql")(office_code, month)


def cached_delivery() -> dict:
    return _require_dependency(_CACHED_DELIVERY, "cached_delivery")()


def delivery_data(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(_DELIVERY_DATA, "delivery_data")(*args, **kwargs)


def delivery_months_for_office(office_code: str) -> list[int]:
    return _require_dependency(_DELIVERY_MONTHS_FOR_OFFICE, "delivery_months_for_office")(office_code)


def build_delivery_monthly_comparison(office_code: str) -> list[dict]:
    return _require_dependency(_BUILD_DELIVERY_MONTHLY_COMPARISON, "build_delivery_monthly_comparison")(office_code)


def cached_collection() -> dict:
    return _require_dependency(_CACHED_COLLECTION, "cached_collection")()


def collection_data(office_code: str, month: int | None):
    return _require_dependency(_COLLECTION_DATA, "collection_data")(office_code, month)


def collection_months_for_office(office_code: str) -> list[int]:
    return _require_dependency(_COLLECTION_MONTHS_FOR_OFFICE, "collection_months_for_office")(office_code)


def add_collection_wages(data: pd.DataFrame) -> pd.DataFrame:
    return _require_dependency(_ADD_COLLECTION_WAGES, "add_collection_wages")(data)


def empty_collection_summary_df() -> pd.DataFrame:
    return _require_dependency(_EMPTY_COLLECTION_SUMMARY_DF, "empty_collection_summary_df")()


def empty_collection_detail_df() -> pd.DataFrame:
    return _require_dependency(_EMPTY_COLLECTION_DETAIL_DF, "empty_collection_detail_df")()


def collection_vehicle_order(value) -> int:
    return _require_dependency(_COLLECTION_VEHICLE_ORDER, "collection_vehicle_order")(value)


def is_collection_known_office(value) -> bool:
    return _require_dependency(_IS_COLLECTION_KNOWN_OFFICE, "is_collection_known_office")(value)


def build_collection_monthly_comparison(office_code: str) -> list[dict]:
    return _require_dependency(_BUILD_COLLECTION_MONTHLY_COMPARISON, "build_collection_monthly_comparison")(office_code)


def build_labor_directory(office_code: str) -> dict:
    business = normalize_business_office(office_code)
    labor_payload = cached_labor_directory()
    rows = [
        {
            "office_code": row.get("office_code", ""),
            "office_name": row.get("office_name", ""),
            "employee_code": row.get("employee_code", ""),
            "employee_name": row.get("employee_name", ""),
            "phone": clean_phone_text(row.get("phone", "")),
            "job_title": row.get("job_title", ""),
            "contract_type": row.get("contract_type", ""),
            "process_guess": row.get("process_guess", ""),
        }
        for row in labor_payload.get("rows", [])
        if row.get("office_code") == business["code"]
    ]
    rows.sort(key=lambda row: (row.get("employee_name", ""), row.get("employee_code", "")))
    return {
        "office_code": business["code"],
        "office_name": business["name"],
        "count": len(rows),
        "rows": rows,
        "error": labor_payload.get("error"),
    }


def build_transport(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    payload = cached_transport()
    all_data = transport_data(office_code=business["code"])
    filtered = transport_data(month, office_code=business["code"])
    summary, by_unit, by_route, by_driver = transport_breakdowns(filtered)
    period_label = month_label(month) if month else "Tất cả tháng"
    note = "Nguồn VCC2 là file Excel tổng hợp lái xe vận chuyển dùng chung toàn mạng; bộ lọc ngày/ca không áp dụng cho module này."
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "source_note": note,
        "rate_per_km": TRANSPORT_RATE_PER_KM,
        "rate_per_kg": TRANSPORT_RATE_PER_KG,
        "available_months": transport_months_for_office(business["code"]),
        "files": payload.get("files", []),
        "summary": summary,
        "monthly_comparison": build_transport_monthly_comparison(business["code"]),
        "by_unit": by_unit,
        "by_route": by_route,
        "by_driver": by_driver,
    }
    if payload.get("error"):
        response["error"] = payload["error"]
    if month is not None and month not in set(response["available_months"]):
        response["warning"] = f"Chưa có file VCC2 cho {month_label(month)}"
    if all_data.empty:
        response.setdefault("warning", f"Chưa có dữ liệu vận chuyển VCC2 cho {business['name']}")
    return response


def build_delivery(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    if warehouse_ready():
        return build_delivery_sql(business["code"], month)
    payload = cached_delivery()
    data = delivery_data(month=month, office_code=business["code"])
    period_label = month_label(month) if month else "Tat ca thang"
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "available_months": delivery_months_for_office(business["code"]),
        "source_note": "Nguon cong doan Phat doc tu file XLSB co che phat; san luong tinh theo tong QUANTITY, tien luong tinh theo cac cot cong thuc AJ/AK/AL da co san trong file.",
        "summary": {
            "row_count": 0,
            "item_total": 0,
            "total_weight_kg": 0.0,
            "total_wage": 0.0,
            "employee_count": 0,
            "route_count": 0,
            "adjustment_count": 0,
            "top_employee": "",
            "top_route": "",
            "top_service": "",
        },
        "monthly_comparison": build_delivery_monthly_comparison(business["code"]),
        "by_service": [],
        "by_route": [],
        "by_employee": [],
        "details": [],
    }
    if "error" in payload:
        response["error"] = payload["error"]
    if month is not None and month not in set(response["available_months"]):
        response["warning"] = f"Chua co file cong doan Phat cho {month_label(month)}"
    if data.empty:
        response.setdefault("warning", f"Chua co du lieu cong doan Phat cho {business['name']}")
        return response

    positive = data[(data["quantity"] > 0) & (data["status_code"].fillna("").astype(str).str.strip().str.upper().eq("PTC"))].copy()
    negative = data[data["quantity"] < 0].copy()
    if positive.empty:
        response.setdefault("warning", f"Chua co dong QUANTITY = 1 cho {business['name']}")
        response["summary"]["adjustment_count"] = int(len(negative))
        return response

    by_service = (
        positive.groupby(["type_code_payroll", "type_name_payroll", "service_name_payroll"], as_index=False)
        .agg(item_total=("LadingCode", "count"), total_weight_kg=("weight_kg", "sum"), total_wage=("delivery_wage", "sum"))
        .sort_values(["total_wage", "item_total"], ascending=False)
    )
    by_service["total_weight_kg"] = by_service["total_weight_kg"].round(3)
    by_service["total_wage"] = by_service["total_wage"].round(2)

    by_route = (
        positive.groupby(["route_code", "route_name", "route_group"], as_index=False)
        .agg(
            employee_count=("employee_name", "nunique"),
            item_total=("LadingCode", "count"),
            total_weight_kg=("weight_kg", "sum"),
            total_wage=("delivery_wage", "sum"),
        )
        .sort_values(["total_wage", "item_total"], ascending=False)
    )
    by_route["total_weight_kg"] = by_route["total_weight_kg"].round(3)
    by_route["total_wage"] = by_route["total_wage"].round(2)

    by_employee = (
        positive.groupby(["employee_hrm", "employee_name", "postman_code"], as_index=False)
        .agg(
            route_count=("route_code", "nunique"),
            item_total=("LadingCode", "count"),
            total_weight_kg=("weight_kg", "sum"),
            total_wage=("delivery_wage", "sum"),
        )
        .sort_values(["total_wage", "item_total"], ascending=False)
    )
    by_employee["total_weight_kg"] = by_employee["total_weight_kg"].round(3)
    by_employee["total_wage"] = by_employee["total_wage"].round(2)

    response["summary"] = {
        "row_count": int(len(positive)),
        "item_total": int(len(positive)),
        "total_weight_kg": round(float(positive["weight_kg"].sum()), 3),
        "total_wage": round(float(positive["delivery_wage"].sum()), 2),
        "employee_count": int(by_employee["employee_name"].nunique()),
        "route_count": int(by_route["route_code"].nunique()),
        "adjustment_count": int(len(negative)),
        "top_employee": str(by_employee.iloc[0]["employee_name"]) if not by_employee.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_service": str(by_service.iloc[0]["type_name_payroll"]) if not by_service.empty else "",
    }
    response["by_service"] = by_service.to_dict(orient="records")
    response["by_route"] = by_route.to_dict(orient="records")
    response["by_employee"] = by_employee.to_dict(orient="records")
    response["details"] = (
        positive.sort_values(["delivery_wage", "weight_kg"], ascending=False)
        .head(300)
        .to_dict(orient="records")
    )
    return response


def build_collection(office_code: str, month: int | None) -> dict:
    office = normalize_business_office(office_code)
    payload = cached_collection()
    summary_df, detail_df = collection_data(office_code, month)
    available_months = collection_months_for_office(office_code)
    priced_detail_df = add_collection_wages(detail_df)
    route_detail_df = priced_detail_df[priced_detail_df.get("RowType", "").fillna("").eq("route")].copy() if not priced_detail_df.empty and "RowType" in priced_detail_df.columns else priced_detail_df.copy()

    all_summaries = payload.get("summaries")
    all_details = payload.get("details")
    global_summary_df = all_summaries.copy() if isinstance(all_summaries, pd.DataFrame) else empty_collection_summary_df()
    global_detail_df = all_details.copy() if isinstance(all_details, pd.DataFrame) else empty_collection_detail_df()
    if month is not None:
        if not global_summary_df.empty:
            global_summary_df = global_summary_df[global_summary_df["Thang"] == month].copy()
        if not global_detail_df.empty:
            global_detail_df = global_detail_df[global_detail_df["Thang"] == month].copy()
    global_priced_df = add_collection_wages(global_detail_df)
    if not global_priced_df.empty and "RowType" in global_priced_df.columns:
        global_priced_df = global_priced_df[global_priced_df["RowType"].fillna("").eq("route")].copy()

    by_contract = []
    by_vehicle = []
    detail_rows = []
    by_employee = []
    other_offices = []
    top_contract = ""
    top_vehicle = ""

    if not route_detail_df.empty:
        by_contract_df = (
            route_detail_df.groupby("LoaiHopDong", as_index=False)
            .agg(total_items=("TongSanLuong", "sum"), total_wage=("TongTienCong", "sum"))
            .sort_values(["total_items", "total_wage", "LoaiHopDong"], ascending=[False, False, True])
        )
        by_vehicle_df = (
            route_detail_df.groupby("PhuongTien", as_index=False)
            .agg(total_items=("TongSanLuong", "sum"), total_wage=("TongTienCong", "sum"))
            .assign(_vehicle_order=lambda df: df["PhuongTien"].map(collection_vehicle_order))
            .sort_values(["_vehicle_order", "total_items", "total_wage", "PhuongTien"], ascending=[True, False, False, True])
            .drop(columns=["_vehicle_order"])
        )
        top_contract = str(by_contract_df.iloc[0]["LoaiHopDong"]) if not by_contract_df.empty else ""
        top_vehicle = str(by_vehicle_df.iloc[0]["PhuongTien"]) if not by_vehicle_df.empty else ""
        by_contract = by_contract_df.to_dict(orient="records")
        by_vehicle = by_vehicle_df.to_dict(orient="records")
        detail_rows = (
            route_detail_df.sort_values(["TongTienCong", "TongSanLuong", "LoaiHopDong", "PhuongTien"], ascending=[False, False, True, True])
            .head(20)
            .to_dict(orient="records")
        )

        if "EmployeeName" in route_detail_df.columns:
            employee_source = route_detail_df[route_detail_df["EmployeeName"].fillna("").astype(str).str.strip().ne("")].copy()
            if not employee_source.empty:
                employee_df = (
                    employee_source.groupby(["EmployeeName", "EmployeeHRM", "LoaiHopDong", "PhuongTien"], as_index=False)
                    .agg(
                        route_count=("RouteCode", "nunique"),
                        total_items=("TongSanLuong", "sum"),
                        total_under_2kg=("Den2kgTong", "sum"),
                        total_over_2kg=("Tren2Den5kg", "sum"),
                        total_5_10kg=("Tren5Den10kg", "sum"),
                        total_over_10kg=("Tren10kg", "sum"),
                        total_wage=("TongTienCong", "sum"),
                    )
                    .assign(_vehicle_order=lambda df: df["PhuongTien"].map(collection_vehicle_order))
                    .sort_values(["total_wage", "_vehicle_order", "total_items", "EmployeeName"], ascending=[False, True, False, True])
                    .drop(columns=["_vehicle_order"])
                )
                employee_df["total_over_2kg"] = employee_df["total_over_2kg"] + employee_df["total_5_10kg"] + employee_df["total_over_10kg"]
                employee_df.drop(columns=["total_5_10kg", "total_over_10kg"], inplace=True)
                by_employee = employee_df.head(50).to_dict(orient="records")

    if not global_priced_df.empty:
        other_route_df = global_priced_df[~global_priced_df["OfficeName"].map(is_collection_known_office)].copy()
        if not other_route_df.empty:
            other_office_df = (
                other_route_df.groupby(["SourceCode", "OfficeName"], as_index=False)
                .agg(
                    total_items=("TongSanLuong", "sum"),
                    total_under_2kg=("Den2kgTong", "sum"),
                    total_over_2kg=("Tren2Den5kg", "sum"),
                    total_5_10kg=("Tren5Den10kg", "sum"),
                    total_over_10kg=("Tren10kg", "sum"),
                    total_wage=("TongTienCong", "sum"),
                )
                .sort_values(["total_items", "OfficeName"], ascending=[False, True])
            )
            other_office_df["total_over_2kg"] = other_office_df["total_over_2kg"] + other_office_df["total_5_10kg"] + other_office_df["total_over_10kg"]
            other_office_df["total_wage"] = other_office_df["total_wage"].fillna(0.0).round(2)
            other_office_df.drop(columns=["total_5_10kg", "total_over_10kg"], inplace=True)
            other_offices = other_office_df.head(50).to_dict(orient="records")

    total_items = int(round(float(route_detail_df["TongSanLuong"].sum()), 0)) if not route_detail_df.empty else (int(round(float(summary_df["TongSanLuong"].sum()), 0)) if not summary_df.empty else 0)
    total_under_2kg = int(round(float(route_detail_df["Den2kgTong"].sum()), 0)) if not route_detail_df.empty else (int(round(float(summary_df["Den2kgTong"].sum()), 0)) if not summary_df.empty else 0)
    total_over_2kg = int(round(float((route_detail_df["Tren2Den5kg"] + route_detail_df["Tren5Den10kg"] + route_detail_df["Tren10kg"]).sum()), 0)) if not route_detail_df.empty else (int(round(float((summary_df["Tren2Den5kg"] + summary_df["Tren5Den10kg"] + summary_df["Tren10kg"]).sum()), 0)) if not summary_df.empty else 0)
    total_wage = round(float(route_detail_df["TongTienCong"].sum()), 2) if not route_detail_df.empty and "TongTienCong" in route_detail_df.columns else 0.0
    priced_row_count = int(len(route_detail_df)) if not route_detail_df.empty else 0

    response = {
        "selected_office": office["code"],
        "selected_office_name": office["name"],
        "scope_label": month_label(month) if month else "Tat ca thang",
        "source_note": "Thu gom doc truc tiep tu Google Sheets; chi tinh cac dong co ma tuyen va ten tuyen thu gom.",
        "available_months": available_months,
        "files": payload.get("files", []),
        "summary": {
            "row_count": int(len(summary_df)),
            "detail_count": int(len(detail_df)),
            "priced_row_count": priced_row_count,
            "total_items": total_items,
            "total_under_2kg": total_under_2kg,
            "total_over_2kg": total_over_2kg,
            "total_wage": total_wage,
            "employee_count": len(by_employee),
            "top_contract": top_contract,
            "top_vehicle": top_vehicle,
        },
        "monthly_comparison": build_collection_monthly_comparison(office_code),
        "by_contract": by_contract,
        "by_vehicle": by_vehicle,
        "details": detail_rows,
        "employee_wages": by_employee,
        "other_offices": other_offices,
    }
    if payload.get("error"):
        response["error"] = payload["error"]
    if payload.get("pricing_error"):
        response["google_error"] = payload["pricing_error"]
    if month is not None and month not in set(available_months):
        response["warning"] = f"Chua co file Thu gom cho {month_label(month)}"
    if summary_df.empty:
        response.setdefault("warning", f"Chua co du lieu Thu gom cho {office['name']}")
    return response
