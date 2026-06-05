from __future__ import annotations

import csv
import json
import re
import time
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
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
    register_collection_repository_dependencies,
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
    register_delivery_repository_dependencies,
)
from .repositories.warehouse_repository import data_status_row, warehouse_status_rows
from .repositories.transport_repository import (
    TRANSPORT_RATE_PER_KG,
    TRANSPORT_RATE_PER_KM,
    build_transport_monthly_comparison,
    cached_transport,
    register_transport_repository_dependencies,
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
from .services.availability import (
    available_months_for_module,
    register_availability_dependencies,
)
from .services.dashboard_service import register_dashboard_service_dependencies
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
from .services.pricing_service import cached_pricing, pricing_for_office
from .services.shift_allocation_service import allocate_office_wage_by_shift_schedule, read_ktc1_shift_schedule
from .services.report_service import register_report_service_dependencies
from .services.wages_service import (
    build_payroll_board,
    build_payroll_v2,
    build_wages_for_office,
    register_wages_service_dependencies,
    round_money,
)

csv.field_size_limit(10_000_000)


COLLECTION_FILE_GLOB = "*.xlsx"
CURRENT_DATE = date.today()
CURRENT_YEAR = CURRENT_DATE.year

SHIFT_ORDER = {"CA1": 1, "CA2": 2, "CA3": 3}
SHIFT_LABELS = {
    "CA1": "Ca 1 / 05:00-13:00",
    "CA2": "Ca 2 / 13:00-21:00",
    "CA3": "Ca 3 / 21:00-05:00",
}

def is_usable_excel_file(path: Path) -> bool:
    name = path.name.strip()
    if not name:
        return False
    if name.startswith("~$"):
        return False
    return path.is_file()


def month_label(month: int) -> str:
    return f"Tháng {month:02d}/{CURRENT_YEAR}"


def normalize_month(month: int | None) -> int | None:
    if month is None:
        return None
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="month không hợp lệ")
    return month


def normalize_shift(shift: str | None) -> str | None:
    if not shift:
        return None
    shift = shift.strip().upper()
    if shift not in SHIFT_ORDER:
        raise HTTPException(status_code=400, detail="shift không hợp lệ")
    return shift


def sql_date(value: date) -> str:
    return value.strftime("%Y-%m-%d")


def sql_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def month_window(month: int) -> tuple[date, date]:
    start = date(CURRENT_YEAR, month, 1)
    end = date(CURRENT_YEAR + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    return start, end


def analysis_window() -> tuple[date, date]:
    return date(CURRENT_YEAR, 1, 1), month_window(CURRENT_DATE.month)[1]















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


def fetch_item_detail_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    cache_key = ("item_detail_dt", office.code, start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds"))

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Loai, Ca, Ngay, Thang, Nam, Weight, SoLuong
                FROM ops.production_item
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start_dt.date())}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end_dt.date())}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, Loai, Weight;
                """,
                ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoLuong"] = to_int_series(frame["SoLuong"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        sql = f"""
WITH TraceBase AS (
    SELECT
        t.ItemCode,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE WHEN CAST(t.TraceDate AS time) < '05:00:00' THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date)) ELSE CAST(t.TraceDate AS date) END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00' AND CAST(t.TraceDate AS time) < '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00' AND CAST(t.TraceDate AS time) < '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = '{office.pos_code}'
      {office_machine_filter_sql('t', office)}
      AND t.TraceDate >= '{sql_datetime(start_dt)}'
      AND t.TraceDate <  '{sql_datetime(end_dt)}'
),
TraceFiltered AS (
    SELECT ItemCode, NgayCa, Ca
    FROM TraceBase
    WHERE rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'
    UNION
    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        tf.Ca,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'
            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
SELECT
    Loai,
    Ca,
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Weight,
    SoLuong = COUNT(*)
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY Loai, Ca, DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Weight
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    Loai, Weight;
"""
        frame = run_sql(office, sql, ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"])
        if frame.empty:
            return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoLuong"] = to_int_series(frame["SoLuong"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        return frame

    return cached_dataframe(cache_key, loader)








def fetch_transit_service_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    cache_key = ("transit_service_dt", office.code, start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds"))

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_service
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start_dt.date())}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end_dt.date())}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, ServiceCode;
                """,
                ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoTui"] = to_int_series(frame["SoTui"])
            frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
            frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_datetime(start_dt)}'
      AND tp.TraceDate <  '{sql_datetime(end_dt)}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    ServiceCode;
"""
        frame = run_sql(office, sql, ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"])
        if frame.empty:
            return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoTui"] = to_int_series(frame["SoTui"])
        frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
        frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        return frame

    return cached_dataframe(cache_key, loader)


def apply_filters(df: pd.DataFrame, month: int | None = None, day: int | None = None, shift: str | None = None) -> pd.DataFrame:
    filtered = df
    if month is not None and "Thang" in filtered.columns:
        filtered = filtered[filtered["Thang"] == month]
    if day is not None and "Ngay" in filtered.columns:
        filtered = filtered[filtered["Ngay"] == day]
    if shift and "Ca" in filtered.columns:
        filtered = filtered[filtered["Ca"] == shift]
    return filtered.copy()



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
register_availability_dependencies(
    months_for_office=months_for_office,
    build_days_by_month=build_days_by_month,
)
register_transport_repository_dependencies(
    month_label=month_label,
)
register_collection_repository_dependencies(
    month_label=month_label,
    cached_pricing=cached_pricing,
)
register_delivery_repository_dependencies(
    month_label=month_label,
)
register_system_dependencies(
    current_date_provider=lambda: CURRENT_DATE,
    build_system_info=build_system_info,
    build_data_status=build_data_status,
)
register_report_service_dependencies(
    current_date_provider=lambda: CURRENT_DATE,
    current_year_provider=lambda: CURRENT_YEAR,
    normalize_month=normalize_month,
    month_label_provider=month_label,
    month_window_provider=month_window,
    months_for_office=months_for_office,
    fetch_item_detail=fetch_item_detail,
    fetch_transit_service=fetch_transit_service,
    fetch_transit_route=fetch_transit_route,
    build_delivery=build_delivery,
    build_payroll_board=build_payroll_board,
    build_payroll_v2=build_payroll_v2,
    build_labor_directory=build_labor_directory,
    clean_phone_text=clean_phone_text,
    shift_order_provider=lambda: SHIFT_ORDER,
    transport_rate_per_km_provider=lambda: TRANSPORT_RATE_PER_KM,
    transport_rate_per_kg_provider=lambda: TRANSPORT_RATE_PER_KG,
)
register_dashboard_service_dependencies(
    current_date_provider=lambda: CURRENT_DATE,
    shift_labels_provider=lambda: SHIFT_LABELS,
    analysis_data=analysis_data,
    apply_filters=apply_filters,
    fetch_meta=fetch_meta,
    month_label=month_label,
    fetch_item_detail_window=fetch_item_detail_window,
    fetch_transit_service_window=fetch_transit_service_window,
    normalize_month=normalize_month,
    normalize_shift=normalize_shift,
)
register_operations_service_dependencies(
    normalize_month=normalize_month,
    clean_phone_text=clean_phone_text,
    month_label=month_label,
    warehouse_ready=warehouse_ready,
    build_delivery_sql=build_delivery_sql,
    transport_rate_per_km=TRANSPORT_RATE_PER_KM,
    transport_rate_per_kg=TRANSPORT_RATE_PER_KG,
)
register_wages_service_dependencies(
    clean_cell_text=clean_cell_text,
    normalize_text=normalize_text,
    cached_pricing=cached_pricing,
    pricing_for_office=pricing_for_office,
    analysis_data=analysis_data,
    apply_filters=apply_filters,
    to_float_series=to_float_series,
    build_collection=build_collection,
    build_transport=build_transport,
    build_delivery=build_delivery,
    normalize_month=normalize_month,
    normalize_shift=normalize_shift,
    month_label=month_label,
    shift_labels_provider=lambda: SHIFT_LABELS,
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



