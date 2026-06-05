from __future__ import annotations

import csv
import json
import re
import time
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path

import pandas as pd
from fastapi import Depends, FastAPI, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .auth import (
    AUTH_SESSIONS,
    require_auth,
)
from .config import (
    COLLECTION_DATA_DIR,
    COLLECTION_GOOGLE_EXPORT_URL,
    COLLECTION_GOOGLE_GID,
    COLLECTION_GOOGLE_SHEET_ID,
    COLLECTION_GOOGLE_WORKBOOK_URL,
    DEFAULT_SQL_SERVER,
    DELIVERY_DATA_DIR,
    KTC1_SHIFT_SCHEDULE_FILE,
    LABOR_FILE,
    PRICING_FILE,
    ROOT_DIR,
    STATIC_DIR,
    TRANSPORT_DATA_DIR,
    USE_WAREHOUSE_DB,
    WAREHOUSE_DB_NAME,
    env_text,
)
from .db import run_local_sql, run_sql, warehouse_audit_token, warehouse_ready
from .offices import (
    BUSINESS_OFFICES,
    OFFICES,
    OfficeConfig,
    normalize_business_office,
    normalize_office,
    resolve_user_business_office,
)
from .repositories.production_repository import (
    analysis_data,
    fetch_item_detail,
    fetch_transit_route,
    fetch_transit_service,
    months_for_office,
)
from .repositories.metadata_repository import build_days_by_month, fetch_meta
from .repositories.dashboard_window_repository import (
    fetch_item_detail_window as repo_fetch_item_detail_window,
    fetch_transit_service_window as repo_fetch_transit_service_window,
)
from .repositories.collection_repository import (
    add_collection_wages,
    build_collection_monthly_comparison,
    cached_collection,
    collection_data,
    collection_month_from_filename,
    collection_month_from_text,
    collection_months_for_office,
    collection_price_lookup,
    collection_source_file_label,
    collection_vehicle_order,
    empty_collection_detail_df,
    empty_collection_summary_df,
    is_collection_known_office,
    parse_collection_google_sheet,
    parse_collection_pricing_sheet,
    read_collection_file,
    read_collection_google_workbook,
)
from .repositories.delivery_repository import (
    build_delivery_monthly_comparison,
    build_delivery_monthly_comparison_sql,
    cached_delivery,
    delivery_data,
    delivery_months_for_office,
    delivery_months_for_office_sql,
    delivery_source_files,
    delivery_sql_where,
    empty_delivery_detail_df,
    month_from_delivery_filename,
    read_delivery_ct_sheet,
    read_delivery_payroll_sheet,
    read_delivery_route_sheet,
)
from .repositories.warehouse_repository import data_status_row, warehouse_status_rows
from .repositories.transport_repository import (
    TRANSPORT_RATE_PER_KG,
    TRANSPORT_RATE_PER_KM,
    build_transport_monthly_comparison,
    cached_transport,
    transport_breakdowns,
    transport_data,
    transport_months_for_office,
)
from .utils.cache import (
    CACHE_TTL_SECONDS,
    COLLECTION_CACHE,
    DELIVERY_CACHE,
    LABOR_CACHE,
    META_CACHE,
    PRICING_CACHE,
    QUERY_CACHE,
    TRANSPORT_CACHE,
    cached_dataframe,
)
from .utils.dataframe import (
    clean_cell_text,
    clean_code_text,
    clean_phone_text,
    normalize_text,
    safe_float,
    to_float_series,
    to_int_series,
)
from .routers.auth_routes import router as auth_router
from .routers.dashboard import router as dashboard_router
from .routers.khl import router as khl_router
from .routers.operations import router as operations_router
from .routers.reports import router as reports_router
from .routers.system import register_system_dependencies, router as system_router
from .routers.wages import router as wages_router
from .services.availability import available_months_for_module
from .services.operations_service import (
    build_collection,
    build_delivery,
    build_labor_directory,
    build_transport,
    register_operations_service_dependencies,
)
from .services.labor_service import (
    apply_labor_identity_crosswalk,
    apply_labor_identity_crosswalk_to_transport,
    cached_labor_directory,
    guess_labor_process,
    labor_employee_key,
    labor_office_aliases,
    normalize_hrm_code,
    normalize_postman_code,
    resolve_business_office_by_name,
)
from .services.filter_date_service import (
    CURRENT_DATE,
    CURRENT_YEAR,
    SHIFT_LABELS,
    SHIFT_ORDER,
    analysis_window,
    apply_filters,
    month_label,
    month_window,
    normalize_month,
    normalize_shift,
)
from .services.pricing_service import cached_pricing, pricing_for_office
from .services.shift_allocation_service import allocate_office_wage_by_shift_schedule, read_ktc1_shift_schedule
from .services.report_service import register_report_service_dependencies
from .services.wages_service import (
    build_payroll_board,
    build_payroll_v2,
    build_wages_for_office,
    round_money,
)

csv.field_size_limit(10_000_000)


COLLECTION_FILE_GLOB = "*.xlsx"

def is_usable_excel_file(path: Path) -> bool:
    name = path.name.strip()
    if not name:
        return False
    if name.startswith("~$"):
        return False
    return path.is_file()


def sql_date(value: date) -> str:
    return value.strftime("%Y-%m-%d")


def sql_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def build_delivery_sql(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    available_months = delivery_months_for_office_sql(business["code"])
    period_label = month_label(month) if month else "Tat ca thang"
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "available_months": available_months,
        "source_note": "Nguon cong doan Phat doc tu SQL warehouse; dashboard dung truy van tong hop truc tiep de tang toc.",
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
        "monthly_comparison": build_delivery_monthly_comparison_sql(business["code"]),
        "by_service": [],
        "by_route": [],
        "by_employee": [],
        "details": [],
    }
    if month is not None and month not in set(available_months):
        response["warning"] = f"Chua co file cong doan Phat cho {month_label(month)}"
        return response

    where_all = delivery_sql_where(business["code"], month)
    where_positive = delivery_sql_where(business["code"], month, positive_only=True)
    summary_df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT COUNT(*) AS row_count,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN 1 ELSE 0 END) AS item_total,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN CAST(weight_kg AS float) ELSE 0 END) AS total_weight_kg,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN CAST(delivery_wage AS float) ELSE 0 END) AS total_wage,
               COUNT(DISTINCT CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN employee_name END) AS employee_count,
               COUNT(DISTINCT CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN route_code END) AS route_count,
               SUM(CASE WHEN quantity < 0 THEN 1 ELSE 0 END) AS adjustment_count
        FROM ops.delivery_detail
        WHERE {where_all};
        """,
        ["row_count", "item_total", "total_weight_kg", "total_wage", "employee_count", "route_count", "adjustment_count"],
        timeout=120,
    )
    if summary_df.empty or int(float(summary_df.iloc[0]["item_total"] or 0)) == 0:
        response.setdefault("warning", f"Chua co du lieu cong doan Phat cho {business['name']}")
        return response

    by_service = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 50 type_code_payroll, type_name_payroll, service_name_payroll,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY type_code_payroll, type_name_payroll, service_name_payroll
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["type_code_payroll", "type_name_payroll", "service_name_payroll", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    )
    by_route = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 100 route_code, route_name, route_group,
               COUNT(DISTINCT employee_name) AS employee_count,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY route_code, route_name, route_group
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["route_code", "route_name", "route_group", "employee_count", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    )
    by_employee = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT employee_hrm, employee_name, postman_code,
               COUNT(DISTINCT route_code) AS route_count,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY employee_hrm, employee_name, postman_code
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["employee_hrm", "employee_name", "postman_code", "route_count", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    )
    details = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 300 LadingCode, office_code, office_name, route_code, route_name, route_group, postman_code, employee_hrm, employee_name,
               type_code_payroll, type_name_payroll, service_name_payroll, status_code, quantity, CAST(weight_kg AS float) AS weight_kg,
               CAST(weight_kg_signed AS float) AS weight_kg_signed, CAST(weight_under_2kg AS float) AS weight_under_2kg,
               CAST(weight_2_15kg AS float) AS weight_2_15kg, CAST(weight_over_15kg AS float) AS weight_over_15kg,
               CAST(wage_under_2kg AS float) AS wage_under_2kg, CAST(wage_2_15kg AS float) AS wage_2_15kg,
               CAST(wage_over_15kg AS float) AS wage_over_15kg, CAST(delivery_wage AS float) AS delivery_wage,
               price_group, reference_key, Thang, Nam, FileName
        FROM ops.delivery_detail
        WHERE {where_positive}
        ORDER BY delivery_wage DESC, weight_kg DESC;
        """,
        ["LadingCode", "office_code", "office_name", "route_code", "route_name", "route_group", "postman_code", "employee_hrm", "employee_name", "type_code_payroll", "type_name_payroll", "service_name_payroll", "status_code", "quantity", "weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage", "price_group", "reference_key", "Thang", "Nam", "FileName"],
        timeout=120,
    )

    for frame in [by_service, by_route, by_employee, details]:
        for column in ["item_total", "employee_count", "route_count", "quantity", "Thang", "Nam"]:
            if column in frame.columns:
                frame[column] = to_int_series(frame[column])
        for column in ["total_weight_kg", "total_wage", "weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage"]:
            if column in frame.columns:
                frame[column] = to_float_series(frame[column]).round(3 if "weight" in column else 2)

    summary = summary_df.iloc[0]
    response["summary"] = {
        "row_count": int(float(summary["item_total"] or 0)),
        "item_total": int(float(summary["item_total"] or 0)),
        "total_weight_kg": round(float(summary["total_weight_kg"] or 0), 3),
        "total_wage": round(float(summary["total_wage"] or 0), 2),
        "employee_count": int(float(summary["employee_count"] or 0)),
        "route_count": int(float(summary["route_count"] or 0)),
        "adjustment_count": int(float(summary["adjustment_count"] or 0)),
        "top_employee": str(by_employee.iloc[0]["employee_name"]) if not by_employee.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_service": str(by_service.iloc[0]["type_name_payroll"]) if not by_service.empty else "",
    }
    response["by_service"] = by_service.to_dict(orient="records")
    response["by_route"] = by_route.to_dict(orient="records")
    response["by_employee"] = by_employee.to_dict(orient="records")
    response["details"] = details.to_dict(orient="records")
    return response
def office_machine_filter(office: OfficeConfig) -> str:
    if not office.exclude_machine:
        return ""
    return f"AND ISNULL(t.TransferMachine, '') <> '{office.exclude_machine}'"


def office_machine_filter_sql(alias: str, office: OfficeConfig) -> str:
    if not office.exclude_machine:
        return ""
    return f"AND ISNULL({alias}.TransferMachine, '') <> '{office.exclude_machine}'"


def fetch_transit_service_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    return repo_fetch_transit_service_window(office, start_dt, end_dt)


def fetch_item_detail_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    return repo_fetch_item_detail_window(office, start_dt, end_dt)


def build_system_info(office_code: str) -> dict:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    office = OFFICES[sql_code] if sql_code and sql_code in OFFICES else None
    meta = fetch_meta(office) if office else {"latest_item_relevant": "", "latest_item_any": "", "latest_transit_relevant": "", "latest_transit_any": ""}
    transport = cached_transport()
    collection = cached_collection()
    delivery = cached_delivery()
    return {
        "server": office.server if office else DEFAULT_SQL_SERVER,
        "office_code": business["code"],
        "office_name": business["name"],
        "database": office.database if office else "Chưa có Database",
        "pos_code": office.pos_code if office else business["code"],
        "months": months_for_office(office) if office else [],
        "latest_item_relevant": meta["latest_item_relevant"],
        "latest_item_any": meta["latest_item_any"],
        "latest_transit_relevant": meta["latest_transit_relevant"],
        "latest_transit_any": meta["latest_transit_any"],
        "transport_months": transport_months_for_office(business["code"]),
        "transport_file_count": len(transport.get("files", [])),
        "collection_months": collection_months_for_office(business["code"]),
        "collection_file_count": len(collection.get("files", [])),
        "delivery_months": delivery_months_for_office(business["code"]),
        "delivery_file_count": len(delivery.get("files", [])),
        "transport_note": "VCC2 đọc từ file Excel lái xe vận chuyển, tính tiền theo km/kg.",
        "collection_note": "Thu gom đọc trực tiếp từ Google Sheets và chỉ lấy dòng có mã tuyến/tên tuyến.",
        "delivery_note": "Phát đọc từ file XLSB cơ chế phát; sản lượng theo QUANTITY, lương theo các cột công thức cuối sheet CT.",
        "source_note": "Dữ liệu SQL áp dụng cho công đoạn đã có Database; các công đoạn còn lại dùng Excel hoặc chờ bổ sung.",
    }








def fallback_data_status_rows(user: dict) -> list[dict]:
    rows = []
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    labor_payload = None
    warehouse_is_ready = warehouse_ready()
    for code in allowed:
        business = BUSINESS_OFFICES[code]
        office_name = business["name"]
        sql_code = business.get("sql_code")
        if sql_code and sql_code in OFFICES:
            try:
                months = months_for_office(OFFICES[sql_code])
                rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", months))
            except Exception as exc:
                rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", [], None, None, "ERROR", f"Loi kiem tra SQL: {str(exc)[:160]}"))
        else:
            rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", [], None, None, "WARN", "Buu cuc chua cau hinh SQL"))

        checks = [
            ("Van chuyen", "excel", transport_months_for_office),
            ("Thu gom", "google_sheet", collection_months_for_office),
            ("Phat", "warehouse" if warehouse_is_ready else "excel", delivery_months_for_office),
        ]
        for process_name, source_type, loader in checks:
            try:
                months = loader(code)
                rows.append(data_status_row(code, office_name, process_name, source_type, months))
            except Exception as exc:
                rows.append(data_status_row(code, office_name, process_name, source_type, [], None, None, "ERROR", f"Loi kiem tra nguon: {str(exc)[:160]}"))

        try:
            if labor_payload is None:
                labor_payload = cached_labor_directory()
            labor_rows = [row for row in labor_payload.get("rows", []) if str(row.get("office_code")) == code]
            rows.append(data_status_row(code, office_name, "Lao dong", "warehouse" if warehouse_is_ready else "excel", [], len(labor_rows), None, "OK" if labor_rows else "WARN", "Co danh muc lao dong" if labor_rows else "Chua thay danh muc lao dong"))
        except Exception as exc:
            rows.append(data_status_row(code, office_name, "Lao dong", "config", [], None, None, "ERROR", f"Loi kiem tra lao dong: {str(exc)[:160]}"))
    return rows


def build_data_status(user: dict) -> dict:
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    try:
        warehouse_rows = warehouse_status_rows(allowed)
    except Exception:
        warehouse_rows = []
    fallback_rows = fallback_data_status_rows(user)
    seen = {(row["office_code"], row["process_name"]) for row in warehouse_rows if row["status"] == "OK"}
    merged = warehouse_rows + [row for row in fallback_rows if (row["office_code"], row["process_name"]) not in seen]
    order = {code: index for index, code in enumerate(allowed)}
    merged.sort(key=lambda row: (order.get(row["office_code"], 999), row["process_name"]))
    return {"rows": merged}


app = FastAPI(title="Web app san luong theo ca", default_response_class=JSONResponse)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.state.sessions = AUTH_SESSIONS
register_system_dependencies(
    build_system_info=build_system_info,
    build_data_status=build_data_status,
)
register_report_service_dependencies(
    build_payroll_board=build_payroll_board,
    build_payroll_v2=build_payroll_v2,
)
register_operations_service_dependencies(
    build_delivery_sql=build_delivery_sql,
)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(khl_router)
app.include_router(operations_router)
app.include_router(reports_router)
app.include_router(system_router)
app.include_router(wages_router)


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )



