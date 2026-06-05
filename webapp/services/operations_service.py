from __future__ import annotations

import pandas as pd

from ..db import warehouse_ready as db_warehouse_ready
from ..offices import normalize_business_office
from ..services.delivery_service import build_delivery_sql
from ..services.labor_service import cached_labor_directory
from ..services.filter_date_service import month_label, normalize_month
from ..repositories.collection_repository import (
    add_collection_wages as repo_add_collection_wages,
    build_collection_monthly_comparison as repo_build_collection_monthly_comparison,
    cached_collection as repo_cached_collection,
    collection_data as repo_collection_data,
    collection_months_for_office as repo_collection_months_for_office,
    collection_vehicle_order as repo_collection_vehicle_order,
    empty_collection_detail_df as repo_empty_collection_detail_df,
    empty_collection_summary_df as repo_empty_collection_summary_df,
    is_collection_known_office as repo_is_collection_known_office,
)
from ..repositories.delivery_repository import (
    build_delivery_monthly_comparison as repo_build_delivery_monthly_comparison,
    cached_delivery as repo_cached_delivery,
    delivery_data as repo_delivery_data,
    delivery_months_for_office as repo_delivery_months_for_office,
)
from ..repositories.transport_repository import (
    TRANSPORT_RATE_PER_KG as REPO_TRANSPORT_RATE_PER_KG,
    TRANSPORT_RATE_PER_KM as REPO_TRANSPORT_RATE_PER_KM,
    build_transport_monthly_comparison as repo_build_transport_monthly_comparison,
    cached_transport as repo_cached_transport,
    transport_breakdowns as repo_transport_breakdowns,
    transport_data as repo_transport_data,
    transport_months_for_office as repo_transport_months_for_office,
)
from ..utils.dataframe import clean_phone_text as normalize_phone_text


TRANSPORT_RATE_PER_KM = REPO_TRANSPORT_RATE_PER_KM
TRANSPORT_RATE_PER_KG = REPO_TRANSPORT_RATE_PER_KG

def normalize_operations_month(month: int | None) -> int | None:
    return normalize_month(month)
def clean_phone_text(value) -> str:
    return normalize_phone_text(value)


def cached_transport() -> dict:
    return repo_cached_transport()


def transport_data(*args, **kwargs) -> pd.DataFrame:
    return repo_transport_data(*args, **kwargs)


def transport_breakdowns(data: pd.DataFrame):
    return repo_transport_breakdowns(data)


def transport_months_for_office(office_code: str) -> list[int]:
    return repo_transport_months_for_office(office_code)


def build_transport_monthly_comparison(office_code: str | None = None) -> list[dict]:
    return repo_build_transport_monthly_comparison(office_code)


def warehouse_ready() -> bool:
    return db_warehouse_ready()


def cached_delivery() -> dict:
    return repo_cached_delivery()


def delivery_data(*args, **kwargs) -> pd.DataFrame:
    return repo_delivery_data(*args, **kwargs)


def delivery_months_for_office(office_code: str) -> list[int]:
    return repo_delivery_months_for_office(office_code)


def build_delivery_monthly_comparison(office_code: str) -> list[dict]:
    return repo_build_delivery_monthly_comparison(office_code)


def cached_collection() -> dict:
    return repo_cached_collection()


def collection_data(office_code: str, month: int | None):
    return repo_collection_data(office_code, month)


def collection_months_for_office(office_code: str) -> list[int]:
    return repo_collection_months_for_office(office_code)


def add_collection_wages(data: pd.DataFrame) -> pd.DataFrame:
    return repo_add_collection_wages(data)


def empty_collection_summary_df() -> pd.DataFrame:
    return repo_empty_collection_summary_df()


def empty_collection_detail_df() -> pd.DataFrame:
    return repo_empty_collection_detail_df()


def collection_vehicle_order(value) -> int:
    return repo_collection_vehicle_order(value)


def is_collection_known_office(value) -> bool:
    return repo_is_collection_known_office(value)


def build_collection_monthly_comparison(office_code: str) -> list[dict]:
    return repo_build_collection_monthly_comparison(office_code)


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



def _diagnostic_file_count(payload: dict) -> int:
    return len(payload.get("files", []) or [])


def _safe_office_aliases(business: dict, alias_key: str) -> list[str]:
    return [str(alias).strip() for alias in business.get(alias_key, []) if str(alias).strip()]


def _transport_diagnostics(business: dict, payload: dict, raw_data: pd.DataFrame, filtered_data: pd.DataFrame, month: int | None, available_months: list[int]) -> dict:
    source = payload.get("source") or ("warehouse" if warehouse_ready() else "file")
    scoped_raw = raw_data.copy() if isinstance(raw_data, pd.DataFrame) else pd.DataFrame()
    if month is not None and not scoped_raw.empty and "Thang" in scoped_raw.columns:
        scoped_raw = scoped_raw[scoped_raw["Thang"] == month].copy()
    total_rows_before_office = int(len(scoped_raw))
    filtered_row_count = int(len(filtered_data)) if isinstance(filtered_data, pd.DataFrame) else 0
    diagnostics = {
        "source": source,
        "source_file_count": _diagnostic_file_count(payload),
        "total_rows_before_office": total_rows_before_office,
        "filtered_row_count": filtered_row_count,
        "office_aliases": _safe_office_aliases(business, "transport_aliases"),
        "status": "ok",
        "message": "",
    }
    if month is not None and month not in set(available_months):
        diagnostics["status"] = "month_not_available"
        diagnostics["message"] = f"Khong co du lieu van chuyen cho {month_label(month)}."
    elif payload.get("error") and diagnostics["source_file_count"] == 0 and source == "file":
        diagnostics["status"] = "no_source_files"
        diagnostics["message"] = "Khong tim thay file nguon VCC2."
    elif source == "warehouse" and total_rows_before_office == 0:
        diagnostics["status"] = "warehouse_empty"
        diagnostics["message"] = "Bang warehouse ops.transport_detail dang rong cho bo loc hien tai."
    elif total_rows_before_office > 0 and filtered_row_count == 0:
        diagnostics["status"] = "office_alias_filtered_out"
        diagnostics["message"] = "Co du lieu van chuyen truoc khi loc, nhung khong khop alias cua buu cuc."
    elif filtered_row_count == 0:
        diagnostics["status"] = "no_data"
        diagnostics["message"] = f"Chua co du lieu van chuyen cho {business['name']}."
    return diagnostics


def _collection_diagnostics(office: dict, payload: dict, global_summary_df: pd.DataFrame, summary_df: pd.DataFrame, month: int | None, available_months: list[int]) -> dict:
    source = payload.get("source") or ("warehouse" if warehouse_ready() else "google_sheet")
    total_rows_before_office = int(len(global_summary_df)) if isinstance(global_summary_df, pd.DataFrame) else 0
    filtered_row_count = int(len(summary_df)) if isinstance(summary_df, pd.DataFrame) else 0
    diagnostics = {
        "source": source,
        "source_file_count": _diagnostic_file_count(payload),
        "total_rows_before_office": total_rows_before_office,
        "filtered_row_count": filtered_row_count,
        "office_aliases": _safe_office_aliases(office, "collection_aliases"),
        "status": "ok",
        "message": "",
    }
    if month is not None and month not in set(available_months):
        diagnostics["status"] = "month_not_available"
        diagnostics["message"] = f"Khong co du lieu Thu gom cho {month_label(month)}."
    elif payload.get("error") and diagnostics["source_file_count"] == 0 and source != "warehouse":
        diagnostics["status"] = "no_source_files"
        diagnostics["message"] = "Khong doc duoc nguon Thu gom hoac khong co sheet nguon."
    elif source == "warehouse" and total_rows_before_office == 0:
        diagnostics["status"] = "warehouse_empty"
        diagnostics["message"] = "Bang warehouse ops.collection_detail dang rong cho bo loc hien tai."
    elif total_rows_before_office > 0 and filtered_row_count == 0:
        diagnostics["status"] = "office_alias_filtered_out"
        diagnostics["message"] = "Co du lieu Thu gom truoc khi loc, nhung khong khop alias cua buu cuc."
    elif filtered_row_count == 0:
        diagnostics["status"] = "no_data"
        diagnostics["message"] = f"Chua co du lieu Thu gom cho {office['name']}."
    return diagnostics


def _delivery_diagnostics(business: dict, payload: dict, raw_data: pd.DataFrame, filtered_data: pd.DataFrame, month: int | None, available_months: list[int], warehouse_mode: bool) -> dict:
    source = payload.get("source") or ("warehouse" if warehouse_mode else "file")
    scoped_raw = raw_data.copy() if isinstance(raw_data, pd.DataFrame) else pd.DataFrame()
    if month is not None and not scoped_raw.empty and "Thang" in scoped_raw.columns:
        scoped_raw = scoped_raw[scoped_raw["Thang"] == month].copy()
    total_rows_before_office = int(len(scoped_raw))
    filtered_row_count = int(len(filtered_data)) if isinstance(filtered_data, pd.DataFrame) else 0
    diagnostics = {
        "source": source,
        "source_file_count": _diagnostic_file_count(payload),
        "total_rows_before_office": total_rows_before_office,
        "filtered_row_count": filtered_row_count,
        "office_aliases": [business["code"]],
        "status": "ok",
        "message": "",
    }
    if month is not None and month not in set(available_months):
        diagnostics["status"] = "month_not_available"
        diagnostics["message"] = f"Khong co du lieu Phat cho {month_label(month)}."
    elif payload.get("error") and diagnostics["source_file_count"] == 0 and source == "file":
        diagnostics["status"] = "no_source_files"
        diagnostics["message"] = "Khong tim thay file nguon cong doan Phat."
    elif source == "warehouse" and total_rows_before_office == 0:
        diagnostics["status"] = "warehouse_empty"
        diagnostics["message"] = "Bang warehouse ops.delivery_detail dang rong cho bo loc hien tai."
    elif filtered_row_count == 0:
        diagnostics["status"] = "no_data"
        diagnostics["message"] = f"Chua co du lieu cong doan Phat cho {business['name']}."
    return diagnostics

def build_transport(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    payload = cached_transport()
    raw_data = payload.get("data")
    if not isinstance(raw_data, pd.DataFrame):
        raw_data = pd.DataFrame()
    all_data = transport_data(office_code=business["code"])
    filtered = transport_data(month, office_code=business["code"])
    summary, by_unit, by_route, by_driver = transport_breakdowns(filtered)
    period_label = month_label(month) if month else "Tat ca thang"
    note = "Nguon VCC2 la file Excel tong hop lai xe van chuyen dung chung toan mang; bo loc ngay/ca khong ap dung cho module nay."
    available_months = transport_months_for_office(business["code"])
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "source_note": note,
        "rate_per_km": TRANSPORT_RATE_PER_KM,
        "rate_per_kg": TRANSPORT_RATE_PER_KG,
        "available_months": available_months,
        "files": payload.get("files", []),
        "summary": summary,
        "monthly_comparison": build_transport_monthly_comparison(business["code"]),
        "by_unit": by_unit,
        "by_route": by_route,
        "by_driver": by_driver,
        "diagnostics": _transport_diagnostics(business, payload, raw_data, filtered, month, available_months),
    }
    if payload.get("error"):
        response["error"] = payload["error"]
    if month is not None and month not in set(response["available_months"]):
        response["warning"] = f"Chua co file VCC2 cho {month_label(month)}"
    if all_data.empty:
        response.setdefault("warning", response["diagnostics"]["message"] or f"Chua co du lieu van chuyen VCC2 cho {business['name']}")
    return response

def build_delivery(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    if warehouse_ready():
        response = build_delivery_sql(business["code"], month)
        response.setdefault(
            "diagnostics",
            _delivery_diagnostics(
                business,
                {"source": "warehouse", "files": []},
                pd.DataFrame(),
                pd.DataFrame(),
                month,
                response.get("available_months", []),
                warehouse_mode=True,
            ),
        )
        if response.get("summary", {}).get("row_count", 0) == 0 and response.get("warning"):
            response["diagnostics"]["message"] = response["warning"]
        return response
    payload = cached_delivery()
    raw_data = payload.get("detail")
    if not isinstance(raw_data, pd.DataFrame):
        raw_data = pd.DataFrame()
    data = delivery_data(month=month, office_code=business["code"])
    period_label = month_label(month) if month else "Tat ca thang"
    available_months = delivery_months_for_office(business["code"])
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "available_months": available_months,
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
        "diagnostics": _delivery_diagnostics(business, payload, raw_data, data, month, available_months, warehouse_mode=False),
    }
    if "error" in payload:
        response["error"] = payload["error"]
    if month is not None and month not in set(response["available_months"]):
        response["warning"] = f"Chua co file cong doan Phat cho {month_label(month)}"
    if data.empty:
        response.setdefault("warning", response["diagnostics"]["message"] or f"Chua co du lieu cong doan Phat cho {business['name']}")
        return response

    positive = data[(data["quantity"] > 0) & (data["status_code"].fillna("").astype(str).str.strip().str.upper().eq("PTC"))].copy()
    negative = data[data["quantity"] < 0].copy()
    if positive.empty:
        response.setdefault("warning", f"Chua co dong QUANTITY = 1 cho {business['name']}")
        response["diagnostics"]["status"] = "no_positive_rows"
        response["diagnostics"]["message"] = response["warning"]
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
    response["details"] = positive.sort_values(["delivery_wage", "weight_kg"], ascending=False).head(300).to_dict(orient="records")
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
    response["diagnostics"] = _collection_diagnostics(office, payload, global_summary_df, summary_df, month, available_months)
    if payload.get("error"):
        response["error"] = payload["error"]
    if payload.get("pricing_error"):
        response["google_error"] = payload["pricing_error"]
    if month is not None and month not in set(available_months):
        response["warning"] = f"Chua co file Thu gom cho {month_label(month)}"
    if summary_df.empty:
        response.setdefault("warning", response["diagnostics"]["message"] or f"Chua co du lieu Thu gom cho {office['name']}")
    return response
