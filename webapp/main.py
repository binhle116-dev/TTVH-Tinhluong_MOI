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
from .routers.system import router as system_router
from .routers.wages import router as wages_router
from .services.availability import available_months_for_module
from .services.system_status_service import (
    build_data_status as service_build_data_status,
    build_system_info as service_build_system_info,
)
from .services.operations_service import (
    build_collection,
    build_delivery,
    build_labor_directory,
    build_transport,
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
from .services.delivery_service import build_delivery_sql as service_build_delivery_sql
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
    return service_build_delivery_sql(office_code, month)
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
    return service_build_system_info(office_code)


def build_data_status(user: dict) -> dict:
    return service_build_data_status(user)



app = FastAPI(title="Web app san luong theo ca", default_response_class=JSONResponse)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.state.sessions = AUTH_SESSIONS
register_report_service_dependencies(
    build_payroll_board=build_payroll_board,
    build_payroll_v2=build_payroll_v2,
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



