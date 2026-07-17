from __future__ import annotations

import csv
import math
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.offices import BUSINESS_OFFICES, OFFICES  # noqa: E402
from webapp.repositories.collection_repository import (  # noqa: E402
    add_collection_wages,
    cached_collection,
    collection_months_for_office,
)
from webapp.repositories.delivery_repository import (  # noqa: E402
    delivery_months_for_office,
    delivery_source_files,
    empty_delivery_detail_df,
    month_from_delivery_filename,
    read_delivery_ct_sheet,
    read_delivery_payroll_sheet,
    read_delivery_route_sheet,
)
from webapp.repositories.production_repository import analysis_data  # noqa: E402
from webapp.repositories.source_sql_repository import (  # noqa: E402
    fetch_item_detail_source_window,
    fetch_transit_service_source_window,
    fetch_transit_route_source,
)
from webapp.repositories.transport_repository import cached_transport, transport_months_for_office  # noqa: E402
from webapp.services.availability import available_months_for_module  # noqa: E402
from webapp.services.pricing_service import cached_pricing  # noqa: E402
from webapp.services.wages_service import build_payroll_board_for_office, build_payroll_v2  # noqa: E402
from webapp.services.filter_date_service import CURRENT_YEAR  # noqa: E402
from webapp.repositories.labor_repository import read_labor_source_frame  # noqa: E402
from webapp.services.labor_service import (  # noqa: E402
    guess_labor_process,
    labor_employee_key,
    normalize_hrm_code,
    normalize_postman_code,
    resolve_business_office_by_name,
)
from webapp.utils.dataframe import clean_cell_text, clean_code_text  # noqa: E402
from webapp.utils.office_names import get_canonical_office_name, normalize_office_name  # noqa: E402
from webapp.config import (  # noqa: E402
    BCP_PATH,
    DEFAULT_SQL_PASSWORD,
    DEFAULT_SQL_USERNAME,
    WAREHOUSE_DB_NAME,
    WAREHOUSE_SQL_PASSWORD,
    WAREHOUSE_SQL_SERVER,
    WAREHOUSE_SQL_TRUSTED_CONNECTION,
    WAREHOUSE_SQL_USERNAME,
)
from webapp.db import redact_text, resolve_sqlcmd_command  # noqa: E402

DB_NAME = WAREHOUSE_DB_NAME
SCHEMA_FILE = ROOT_DIR / "database" / "init_warehouse.sql"
LOAD_WARNINGS: list[str] = []
DELIVERY_SLP_DIR = ROOT_DIR / "database" / "delivery_slp_sync"
DELIVERY_SLP_PATTERN = "SanLuongChiTiet_*.xlsx"
LOAD_AUDIT_NOTE_LIMIT = 500

def warning_message(message: str) -> str:
    secrets = [DEFAULT_SQL_PASSWORD, DEFAULT_SQL_USERNAME, WAREHOUSE_SQL_PASSWORD, WAREHOUSE_SQL_USERNAME]
    for office in OFFICES.values():
        secrets.extend([office.password, office.username])
    return redact_text(str(message), *secrets)


def warn(message: str) -> None:
    safe_message = warning_message(message)
    LOAD_WARNINGS.append(safe_message)
    print(safe_message)


def sanitize_load_audit_note(message: str, limit: int = LOAD_AUDIT_NOTE_LIMIT) -> str:
    safe_message = warning_message(message)
    safe_message = safe_message.replace("\r\n", "\n").replace("\r", "\n")
    safe_message = safe_message.replace("\t", " ")
    safe_message = " | ".join(part.strip() for part in safe_message.split("\n") if part.strip())
    safe_message = re.sub(r"\s+", " ", safe_message).strip()
    if len(safe_message) <= limit:
        return safe_message
    suffix = "... [truncated]"
    truncated = safe_message[: max(0, limit - len(suffix))].rstrip()
    return f"{truncated}{suffix}"


def sql_nvarchar_literal(value: str) -> str:
    escaped = str(value or "").replace("'", "''")
    return f"N'{escaped}'"


def build_load_audit_statements(table_map: dict[str, pd.DataFrame], warnings: list[str]) -> list[str]:
    statements = ["TRUNCATE TABLE meta.load_audit;"]
    for table_name, frame in table_map.items():
        dataset_name_literal = sql_nvarchar_literal(table_name)
        note_literal = sql_nvarchar_literal("rebuild_warehouse.py")
        statements.append(
            f"INSERT INTO meta.load_audit(dataset_name, row_count, note) VALUES ({dataset_name_literal}, {len(frame)}, {note_literal});"
        )
    for warning in warnings:
        dataset_name_literal = sql_nvarchar_literal("warning")
        note_literal = sql_nvarchar_literal(sanitize_load_audit_note(warning))
        statements.append(
            f"INSERT INTO meta.load_audit(dataset_name, row_count, note) VALUES ({dataset_name_literal}, 0, {note_literal});"
        )
    return statements


def run_sql_statements_via_file(statements: list[str]) -> None:
    sql_body = "SET NOCOUNT ON;\n" + "\n".join(statements) + "\n"
    temp_dir = Path(tempfile.mkdtemp(prefix="warehouse_sql_"))
    try:
        sql_file = temp_dir / "load_audit.sql"
        sql_file.write_text(sql_body, encoding="utf-8")
        run_sql_file(sql_file)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def write_load_audit(table_map: dict[str, pd.DataFrame], warnings: list[str]) -> tuple[bool, str]:
    try:
        statements = build_load_audit_statements(table_map, warnings)
        run_sql_statements_via_file(statements)
        return True, ""
    except Exception as exc:
        safe_message = sanitize_load_audit_note(f"audit_write_failed: {exc}")
        print(safe_message)
        return False, safe_message


def safe_call(label: str, fallback, func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except Exception as exc:
        warn(f"{label}: {exc}")
        return fallback


def resolve_bcp_command() -> str | None:
    configured = str(BCP_PATH)
    if configured and configured.lower() != "bcp":
        return configured if Path(configured).exists() else None
    return shutil.which("bcp")


def ensure_tools() -> None:
    if not resolve_sqlcmd_command():
        raise RuntimeError("Khong tim thay sqlcmd. Hay cau hinh SQLCMD_PATH hoac them sqlcmd vao PATH")
    if not resolve_bcp_command():
        raise RuntimeError("Khong tim thay bcp. Hay cau hinh BCP_PATH hoac them bcp vao PATH")
    if not WAREHOUSE_SQL_SERVER:
        raise RuntimeError("Chua cau hinh WAREHOUSE_SQL_SERVER cho warehouse")
    if not WAREHOUSE_SQL_TRUSTED_CONNECTION and (not WAREHOUSE_SQL_USERNAME or not WAREHOUSE_SQL_PASSWORD):
        raise RuntimeError("Chua cau hinh WAREHOUSE_SQL_USERNAME/WAREHOUSE_SQL_PASSWORD cho SQL auth")
    if not SCHEMA_FILE.exists():
        raise RuntimeError(f"Khong tim thay file schema: {SCHEMA_FILE}")


def sql_auth_args() -> tuple[list[str], list[str]]:
    if WAREHOUSE_SQL_TRUSTED_CONNECTION:
        return ["-E"], ["-E"]
    return ["-U", WAREHOUSE_SQL_USERNAME, "-P", WAREHOUSE_SQL_PASSWORD], ["-U", WAREHOUSE_SQL_USERNAME, "-P", "***REDACTED***"]


def bcp_auth_args() -> tuple[list[str], list[str]]:
    if WAREHOUSE_SQL_TRUSTED_CONNECTION:
        return ["-T"], ["-T"]
    return ["-U", WAREHOUSE_SQL_USERNAME, "-P", WAREHOUSE_SQL_PASSWORD], ["-U", WAREHOUSE_SQL_USERNAME, "-P", "***REDACTED***"]


def command_error_message(result: subprocess.CompletedProcess[str], fallback: str) -> str:
    message = result.stderr.strip() or result.stdout.strip() or fallback
    return redact_text(message, WAREHOUSE_SQL_PASSWORD, WAREHOUSE_SQL_USERNAME)


def build_sqlcmd_command(query: str, database: str = "master") -> tuple[list[str], list[str]]:
    sqlcmd = resolve_sqlcmd_command()
    if not sqlcmd:
        raise RuntimeError("Khong tim thay sqlcmd. Hay cau hinh SQLCMD_PATH hoac them sqlcmd vao PATH")
    auth_args, safe_auth_args = sql_auth_args()
    command = [
        sqlcmd,
        "-S",
        WAREHOUSE_SQL_SERVER,
        "-d",
        database,
        "-Q",
        f"SET NOCOUNT ON; {query}",
    ]
    command[3:3] = auth_args
    safe_command = command.copy()
    safe_command[3 : 3 + len(auth_args)] = safe_auth_args
    return command, safe_command


def build_sql_file_command(path: Path) -> tuple[list[str], list[str]]:
    sqlcmd = resolve_sqlcmd_command()
    if not sqlcmd:
        raise RuntimeError("Khong tim thay sqlcmd. Hay cau hinh SQLCMD_PATH hoac them sqlcmd vao PATH")
    auth_args, safe_auth_args = sql_auth_args()
    command = [
        sqlcmd,
        "-S",
        WAREHOUSE_SQL_SERVER,
        "-i",
        str(path),
    ]
    command[3:3] = auth_args
    safe_command = command.copy()
    safe_command[3 : 3 + len(auth_args)] = safe_auth_args
    return command, safe_command


def build_bcp_command(table_name: str, file_path: Path) -> tuple[list[str], list[str]]:
    bcp = resolve_bcp_command()
    if not bcp:
        raise RuntimeError("Khong tim thay bcp. Hay cau hinh BCP_PATH hoac them bcp vao PATH")
    auth_args, safe_auth_args = bcp_auth_args()
    command = [
        bcp,
        table_name,
        "in",
        str(file_path),
        "-S",
        WAREHOUSE_SQL_SERVER,
        "-d",
        DB_NAME,
        "-w",
        "-t",
        "\t",
        "-r",
        "\n",
    ]
    command[6:6] = auth_args
    safe_command = command.copy()
    safe_command[6 : 6 + len(auth_args)] = safe_auth_args
    return command, safe_command


def run_sqlcmd(query: str, database: str = "master") -> None:
    command, _safe_command = build_sqlcmd_command(query, database)
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if result.returncode != 0 or result.stderr.strip():
        raise RuntimeError(command_error_message(result, f"Loi chay sqlcmd: {query[:200]}"))


def run_sql_file(path: Path) -> None:
    command, _safe_command = build_sql_file_command(path)
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if result.returncode != 0 or result.stderr.strip():
        raise RuntimeError(command_error_message(result, f"Loi chay file SQL: {path}"))


def normalize_scalar(value):
    if pd.isna(value):
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        if pd.isna(value):
            return ""
        return format(value, ".15g")
    text = str(value)
    return text.replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()


def write_bcp_file(frame: pd.DataFrame, path: Path) -> None:
    with path.open("w", encoding="utf-16le", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        for row in frame.itertuples(index=False, name=None):
            writer.writerow([normalize_scalar(value) for value in row])


def prepare_frame_for_bcp(frame: pd.DataFrame) -> pd.DataFrame:
    prepared = frame.copy()
    if {"office_code", "office_name"}.issubset(prepared.columns):
        prepared["office_code"] = prepared["office_code"].fillna("").astype(str).str.strip()
        prepared["office_name"] = prepared.apply(
            lambda row: normalize_office_name(row.get("office_code", ""), row.get("office_name", "")),
            axis=1,
        )
    for column in prepared.columns:
        series = prepared[column]
        if is_bool_dtype(series):
            prepared[column] = series.fillna(False)
        elif is_numeric_dtype(series):
            prepared[column] = series.fillna(0)
        else:
            prepared[column] = series.fillna("").astype(str)
    return prepared


def truncate_table(table_name: str) -> None:
    run_sqlcmd(f"TRUNCATE TABLE {table_name};", DB_NAME)


def load_table(table_name: str, frame: pd.DataFrame) -> int:
    prepared = prepare_frame_for_bcp(frame)
    truncate_table(table_name)
    if prepared.empty:
        print(f"{table_name}: 0 rows")
        return 0
    temp_dir = Path(tempfile.mkdtemp(prefix="warehouse_bcp_"))
    try:
        file_path = temp_dir / f"{table_name.replace('.', '_')}.txt"
        write_bcp_file(prepared, file_path)
        command, _safe_command = build_bcp_command(table_name, file_path)
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if result.returncode != 0:
            raise RuntimeError(command_error_message(result, f"BCP loi cho {table_name}"))
        if "rows copied" not in (result.stdout or "").lower():
            raise RuntimeError(command_error_message(result, f"BCP khong xac nhan so dong da nap cho {table_name}"))
        print(f"{table_name}: {len(prepared)} rows")
        return len(prepared)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def office_catalog_frame() -> pd.DataFrame:
    timestamp = datetime.now(UTC).isoformat(sep=" ", timespec="seconds")
    rows = []
    for code, meta in BUSINESS_OFFICES.items():
        transport_months = safe_call(f"office_catalog transport_months office {code}", [], transport_months_for_office, code)
        collection_months = safe_call(f"office_catalog collection_months office {code}", [], collection_months_for_office, code)
        delivery_months = safe_call(f"office_catalog delivery_months office {code}", [], delivery_months_for_office, code)
        rows.append(
            {
                "office_code": meta["code"],
                "office_name": get_canonical_office_name(meta["code"], meta["name"]),
                "sql_code": meta.get("sql_code") or "",
                "pos_code": OFFICES[meta["sql_code"]].pos_code if meta.get("sql_code") in OFFICES else meta["code"],
                "has_sql": 1 if meta.get("sql_code") in OFFICES else 0,
                "has_transport": 1 if transport_months else 0,
                "has_collection": 1 if collection_months else 0,
                "has_delivery": 1 if delivery_months else 0,
                "has_labor": 0,
                "updated_at": timestamp,
            }
        )
    return pd.DataFrame(rows)


def labor_frame() -> pd.DataFrame:
    selected, _source_columns, _file_mtime, error = read_labor_source_frame()
    columns = [
        "employee_key",
        "office_code",
        "office_name",
        "employee_code",
        "employee_name",
        "phone",
        "job_title",
        "contract_type",
        "process_guess",
        "is_mapped",
        "updated_at",
    ]
    if error:
        warn(f"labor_source: {error}")
        return pd.DataFrame(columns=columns)
    if selected.empty:
        return pd.DataFrame(columns=columns)

    rows: list[dict] = []
    for row in selected.to_dict(orient="records"):
        employee_name = clean_cell_text(row.get("employee_name", ""))
        employee_code = normalize_hrm_code(row.get("employee_code", ""))
        office_raw_name = clean_cell_text(row.get("office_raw_name", ""))
        if not employee_name and not employee_code:
            continue
        office_meta = resolve_business_office_by_name(office_raw_name)
        office_code = clean_code_text((office_meta or {}).get("code", ""))
        office_name = get_canonical_office_name(office_code, (office_meta or {}).get("name", "")) if office_code else clean_cell_text(office_raw_name)
        rows.append(
            {
                "employee_key": labor_employee_key(employee_code, employee_name, office_code or "unknown"),
                "office_code": office_code or "UNMAPPED",
                "office_name": office_name or "Chua xac dinh",
                "employee_code": employee_code,
                "employee_name": employee_name,
                "phone": clean_cell_text(row.get("phone", "")),
                "job_title": clean_cell_text(row.get("job_title", "")),
                "contract_type": clean_cell_text(row.get("contract_type", "")),
                "process_guess": guess_labor_process(row.get("job_title", "")),
                "is_mapped": bool(office_code),
            }
        )

    if not rows:
        return pd.DataFrame(columns=columns)

    frame = pd.DataFrame(rows)
    frame["office_code"] = frame["office_code"].fillna("").astype(str).str.strip()
    frame["office_name"] = frame.apply(
        lambda record: normalize_office_name(record.get("office_code", ""), record.get("office_name", "")),
        axis=1,
    )
    frame.loc[frame["office_code"].eq(""), "office_code"] = "UNMAPPED"
    frame.loc[frame["office_name"].eq(""), "office_name"] = "Chua xac dinh"
    frame = frame.drop_duplicates(subset=["employee_key", "office_code"], keep="first").reset_index(drop=True)
    frame["updated_at"] = datetime.now(UTC).isoformat(sep=" ", timespec="seconds")
    return frame[columns]


def pricing_frames() -> dict[str, pd.DataFrame]:
    pricing = cached_pricing()
    collection = cached_collection()

    khai_thac_rows = []
    for row in pricing.get("rows", []):
        khai_thac_rows.append(
            {
                "unit_code": row.get("unit_code", ""),
                "unit_name": row.get("unit_name", ""),
                "rate_e": row.get("E", 0.0),
                "rate_r": row.get("R", 0.0),
                "rate_c": row.get("C", 0.0),
                "rate_u": row.get("U", 0.0),
                "rate_kt1": row.get("KT1", 0.0),
                "rate_phbc": row.get("PHBC", 0.0),
                "rate_transit": row.get("TRANSIT", 0.0),
            }
        )

    collection_rows = []
    for row in pricing.get("collection_rows", []) or collection.get("pricing_rows", []):
        if {"office_group_key", "vehicle_key", "weight_key", "rate_value"}.issubset(set(row.keys())):
            collection_rows.append(
                {
                    "office_group_key": row.get("office_group_key", ""),
                    "vehicle_key": row.get("vehicle_key", ""),
                    "vehicle_label": row.get("vehicle_label", row.get("vehicle", "")),
                    "weight_key": row.get("weight_key", ""),
                    "rate_value": row.get("rate_value", 0.0),
                }
            )
            continue
        office_group_keys = [key for key in row.keys() if "|" in key]
        for full_key in office_group_keys:
            office_group_key, weight_key = full_key.split("|", 1)
            collection_rows.append(
                {
                    "office_group_key": office_group_key,
                    "vehicle_key": row.get("vehicle_key", ""),
                    "vehicle_label": row.get("vehicle", row.get("vehicle_label", "")),
                    "weight_key": weight_key,
                    "rate_value": row.get(full_key, 0.0),
                }
            )

    transport_rows = [
        {"vehicle_label": row.get("vehicle", ""), "rate_value": row.get("rate", 0.0)}
        for row in pricing.get("transport_rows", [])
    ]
    xlnv_rows = [
        {
            "unit_name": row.get("unit_name", ""),
            "rate_cod": row.get("cod", 0.0),
            "rate_non_cod": row.get("non_cod", 0.0),
            "rate_phbc": row.get("phbc", 0.0),
        }
        for row in pricing.get("xlnv_rows", [])
    ]
    return {
        "meta.pricing_khaithac": pd.DataFrame(khai_thac_rows),
        "meta.pricing_collection": pd.DataFrame(collection_rows),
        "meta.pricing_transport": pd.DataFrame(transport_rows),
        "meta.pricing_xlnv": pd.DataFrame(xlnv_rows),
    }


def production_and_transit_frames() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    production_rows: list[pd.DataFrame] = []
    transit_service_rows: list[pd.DataFrame] = []
    transit_route_rows: list[pd.DataFrame] = []
    for code, office in OFFICES.items():
        try:
            # NOTE: Force pulling from source SQL to avoid self-referencing warehouse during rebuild.
            start, end = (date(CURRENT_YEAR, 1, 1), date(CURRENT_YEAR + 1, 1, 1))
            start_dt = datetime(start.year, start.month, start.day, 0, 0, 0)
            end_dt = datetime(end.year, end.month, end.day, 0, 0, 0)
            item_df = fetch_item_detail_source_window(office, start_dt, end_dt)
            transit_df = fetch_transit_service_source_window(office, start_dt, end_dt)
            route_df = fetch_transit_route_source(office, start, end)
        except Exception as exc:
            warn(f"Bo qua office {code} ({getattr(office, 'name', code)}) do loi nguon SQL: {exc}")
            continue
        office_name = BUSINESS_OFFICES.get(code, {}).get("name", office.name)
        if not item_df.empty:
            temp = item_df.copy()
            temp["office_code"] = code
            temp["office_name"] = office_name
            production_rows.append(temp[["office_code", "office_name", "Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"]])
        if not transit_df.empty:
            temp = transit_df.copy()
            temp["office_code"] = code
            temp["office_name"] = office_name
            transit_service_rows.append(temp[["office_code", "office_name", "Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]])
        if not route_df.empty:
            temp = route_df.copy()
            temp["office_code"] = code
            temp["office_name"] = office_name
            transit_route_rows.append(temp[["office_code", "office_name", "Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "Tuyen"]])
    return (
        pd.concat(production_rows, ignore_index=True) if production_rows else pd.DataFrame(),
        pd.concat(transit_service_rows, ignore_index=True) if transit_service_rows else pd.DataFrame(),
        pd.concat(transit_route_rows, ignore_index=True) if transit_route_rows else pd.DataFrame(),
    )


def transport_frame() -> pd.DataFrame:
    payload = cached_transport()
    data = payload.get("data")
    if not isinstance(data, pd.DataFrame) or data.empty:
        return pd.DataFrame()
    expected_columns = [
        "DonVi",
        "TenTuyen",
        "TenLaiXe",
        "MaHRM",
        "LoaiHDLD",
        "SoChuyen",
        "CuLyKm",
        "KhoiLuongKg",
        "TienKm",
        "TienKg",
        "TongTien",
        "Thang",
        "Nam",
        "FileName",
    ]
    for column in expected_columns:
        if column not in data.columns:
            data[column] = 0 if column in {"SoChuyen", "CuLyKm", "KhoiLuongKg", "TienKm", "TienKg", "TongTien", "Thang", "Nam"} else ""
    return data[expected_columns].copy()


def collection_frame() -> pd.DataFrame:
    payload = cached_collection()
    detail_df = payload.get("details")
    if not isinstance(detail_df, pd.DataFrame) or detail_df.empty:
        return pd.DataFrame()
    priced = add_collection_wages(detail_df)
    expected_columns = [
        "SourceCode", "OfficeName", "OfficeNameNorm", "RowType", "LoaiHopDong", "PhuongTien",
        "EmployeeId", "EmployeeName", "EmployeeHRM", "AcceptedOfficeCode", "AcceptedOfficeName",
        "RouteCode", "RouteName", "CompletionRate", "Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong",
        "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong", "DonGiaDen2kg",
        "DonGiaTren2Den5kg", "DonGiaTren5Den10kg", "DonGiaTren10kg", "TongTienCong",
        "Thang", "Nam", "FileName"
    ]
    for col in expected_columns:
        if col not in priced.columns:
            priced[col] = 0 if col.startswith("DonGia") or col.startswith("TongTien") or col in {"Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong"} else ""
    return priced[expected_columns].copy()


def empty_delivery_slp_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "LadingCode",
            "province_code",
            "district_code",
            "office_code",
            "office_name",
            "route_code",
            "route_name",
            "route_group",
            "postman_code",
            "employee_hrm",
            "employee_name",
            "status_code",
            "type_code_payroll",
            "type_name_payroll",
            "service_name_payroll",
            "region_code",
            "area_code",
            "service_code",
            "item_type_code",
            "status_date",
            "quantity",
            "service_pro",
            "mabc_cn",
            "mabc_phat",
            "collection_amount",
            "customer_code",
            "latitude",
            "longitude",
            "status_time",
            "gtgt",
            "confirmed_at_bcp",
            "batch_code",
            "price_group",
            "reference_key",
            "weight_gram",
            "weight_kg",
            "weight_kg_signed",
            "weight_under_2kg",
            "weight_2_15kg",
            "weight_over_15kg",
            "wage_under_2kg",
            "wage_2_15kg",
            "wage_over_15kg",
            "delivery_wage",
            "source_day",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def delivery_slp_files() -> list[Path]:
    candidates_by_day: dict[object, list[Path]] = {}
    for path in sorted(DELIVERY_SLP_DIR.glob(DELIVERY_SLP_PATTERN)):
        if not path.is_file() or path.name.startswith("~$"):
            continue
        source_day = slp_date_from_filename(path)
        if source_day is None:
            continue
        candidates_by_day.setdefault(source_day, []).append(path)

    def priority(path: Path) -> tuple[int, float, str]:
        name = path.stem.lower()
        has_001_suffix = bool(re.search(r"(?:[_-]?001)$", name))
        return (1 if has_001_suffix else 0, path.stat().st_mtime, path.name)

    return [sorted(paths, key=priority, reverse=True)[0] for _, paths in sorted(candidates_by_day.items())]


def slp_date_from_filename(path: Path):
    matched = re.search(r"(\d{2})(\d{2})(\d{4})", path.stem)
    if not matched:
        return None
    day_value = int(matched.group(1))
    month_value = int(matched.group(2))
    year_value = int(matched.group(3))
    if year_value != 2026 or month_value < 4:
        return None
    try:
        return datetime(year_value, month_value, day_value).date()
    except ValueError:
        return None


def enrich_delivery_source_detail(detail: pd.DataFrame, payroll_ref: pd.DataFrame, route_ref: pd.DataFrame) -> pd.DataFrame:
    if detail.empty:
        return empty_delivery_detail_df()
    enriched = detail.copy()
    if not payroll_ref.empty:
        route_lookup = payroll_ref.drop_duplicates(["office_code", "route_code", "postman_code"])
        enriched = enriched.merge(
            route_lookup[
                ["office_code", "route_code", "postman_code", "employee_hrm", "employee_name", "route_name", "price_group"]
            ],
            on=["office_code", "route_code", "postman_code"],
            how="left",
            suffixes=("", "_ref"),
        )
        fallback_lookup = (
            payroll_ref.sort_values(["office_code", "postman_code", "route_code"])
            .drop_duplicates(["office_code", "postman_code"])
            .rename(
                columns={
                    "employee_hrm": "employee_hrm_fb",
                    "employee_name": "employee_name_fb",
                    "route_name": "route_name_fb",
                    "price_group": "price_group_fb",
                }
            )
        )
        enriched = enriched.merge(
            fallback_lookup[
                ["office_code", "postman_code", "employee_hrm_fb", "employee_name_fb", "route_name_fb", "price_group_fb"]
            ],
            on=["office_code", "postman_code"],
            how="left",
        )
        for target, fallback in (
            ("employee_hrm", "employee_hrm_fb"),
            ("employee_name", "employee_name_fb"),
            ("route_name", "route_name_fb"),
            ("price_group", "price_group_fb"),
        ):
            enriched[target] = enriched[target].fillna("").astype(str)
            enriched[target] = enriched[target].where(enriched[target].str.strip() != "", enriched[fallback].fillna("").astype(str))
        enriched = enriched.drop(columns=[column for column in enriched.columns if column.endswith("_fb")], errors="ignore")

    if not route_ref.empty:
        route_lookup = route_ref.drop_duplicates(["office_code", "route_code"])
        enriched = enriched.merge(
            route_lookup[["office_code", "route_code", "route_group", "office_name"]],
            on=["office_code", "route_code"],
            how="left",
            suffixes=("", "_route"),
        )
        enriched["route_group"] = enriched["route_group"].fillna("").astype(str)
        enriched["office_name"] = enriched["office_name"].fillna("").astype(str)
        enriched["office_name"] = enriched["office_name"].where(
            enriched["office_name"].str.strip() != "",
            enriched["office_name_route"].fillna("").astype(str),
        )
        enriched = enriched.drop(columns=["office_name_route"], errors="ignore")

    enriched["office_name"] = enriched["office_name"].fillna("").astype(str)
    enriched["office_name"] = enriched.apply(
        lambda row: row["office_name"] if row["office_name"].strip() else BUSINESS_OFFICES.get(row["office_code"], {}).get("name", f"Office {row['office_code']}"),
        axis=1,
    )
    enriched["employee_name"] = enriched["employee_name"].fillna("").astype(str)
    enriched["employee_name"] = enriched["employee_name"].where(
        enriched["employee_name"].str.strip() != "",
        enriched["postman_code"].map(lambda code: f"Bưu tá {code}" if clean_cell_text(code) else "Chưa rõ"),
    )
    enriched["route_name"] = enriched["route_name"].fillna("").astype(str)
    enriched["route_name"] = enriched["route_name"].where(
        enriched["route_name"].str.strip() != "",
        enriched["route_code"].map(lambda code: code or "Chưa rõ tuyến"),
    )
    enriched["route_group"] = enriched["route_group"].fillna("").astype(str)
    return enriched[empty_delivery_detail_df().columns.tolist()]


def load_delivery_reference_sources() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[tuple[str, str], float], set[int]]:
    detail_frames: list[pd.DataFrame] = []
    payroll_frames: list[pd.DataFrame] = []
    route_frames: list[pd.DataFrame] = []
    months_from_xlsb: set[int] = set()
    latest_reference: Path | None = None
    latest_reference_month = -1
    for path in delivery_source_files():
        month_value = month_from_delivery_filename(path)
        if month_value is None:
            continue
        months_from_xlsb.add(month_value)
        detail_frames.append(read_delivery_ct_sheet(path, month_value))
        payroll_frames.append(read_delivery_payroll_sheet(path, month_value))
        route_frames.append(read_delivery_route_sheet(path, month_value))
        if month_value > latest_reference_month:
            latest_reference = path
            latest_reference_month = month_value

    pricing_map: dict[tuple[str, str], float] = {}
    if latest_reference is not None:
        raw = pd.read_excel(latest_reference, sheet_name="DB-Dongia", engine="pyxlsb", header=None).fillna("")
        adjusted_columns = {"1": 37, "2": 38, "3": 39, "4": 40, "5": 41, "6": 42, "7": 43, "9": 44, "10": 45, "12": 46}
        for _, row in raw.iterrows():
            reference_key = clean_cell_text(row.iloc[11] if len(row) > 11 else "")
            if not reference_key or reference_key == "Tham chiếu":
                continue
            for price_group, col_idx in adjusted_columns.items():
                if col_idx < len(row):
                    parsed = pd.to_numeric(row.iloc[col_idx], errors="coerce")
                    pricing_map[(reference_key, price_group)] = 0.0 if pd.isna(parsed) else float(parsed)

    detail_df = pd.concat(detail_frames, ignore_index=True) if detail_frames else empty_delivery_detail_df()
    payroll_df = pd.concat(payroll_frames, ignore_index=True) if payroll_frames else pd.DataFrame()
    route_df = pd.concat(route_frames, ignore_index=True) if route_frames else pd.DataFrame()
    return detail_df, payroll_df, route_df, pricing_map, months_from_xlsb


def read_delivery_slp_file(path: Path, pricing_map: dict[tuple[str, str], float], payroll_ref: pd.DataFrame, route_ref: pd.DataFrame) -> pd.DataFrame:
    source_day = slp_date_from_filename(path)
    if source_day is None:
        return empty_delivery_slp_df()

    raw = pd.read_excel(path).fillna("")
    if raw.empty:
        return empty_delivery_slp_df()

    def raw_series(name: str, default=""):
        if name in raw.columns:
            return raw[name]
        return pd.Series([default] * len(raw))

    frame = pd.DataFrame(
        {
            "LadingCode": raw_series("LADING_CODE").map(clean_code_text),
            "province_code": raw_series("Mã Tỉnh").map(clean_code_text),
            "district_code": raw_series("Mã huyện").map(clean_code_text),
            "office_code": raw_series("MABC_PHAT").map(clean_code_text),
            "route_code": raw_series("ROUTE_PO_CODE").map(clean_code_text),
            "postman_code": raw_series("POSTMAN_CODE").map(normalize_postman_code),
            "status_code": raw_series("STATUS_CODE").map(clean_cell_text),
            "type_code_payroll": raw_series("TYPE_CODE_PAYROLL").map(clean_cell_text),
            "type_name_payroll": raw_series("TYPE_NAME_PAYROLL").map(clean_cell_text),
            "service_name_payroll": raw_series("SERVICE_NAME_PAYROLL").map(clean_cell_text),
            "region_code": raw_series("REGION_CODE").map(clean_code_text),
            "weight_gram": pd.to_numeric(raw_series("KG"), errors="coerce").fillna(0.0).astype(float),
            "area_code": raw_series("AREA_CODE").map(clean_cell_text),
            "service_code": raw_series("SERVICE_CODE").map(clean_cell_text),
            "item_type_code": raw_series("ITEM_TYPE_CODE").map(clean_cell_text),
            "status_date": raw_series("STATUS_DATE").map(clean_cell_text),
            "quantity": pd.to_numeric(raw_series("QUANTITY"), errors="coerce").fillna(0).astype(int),
            "service_pro": raw_series("SERVICE_PRO").map(clean_cell_text),
            "mabc_cn": raw_series("MABC_CN").map(clean_code_text),
            "mabc_phat": raw_series("MABC_PHAT").map(clean_code_text),
            "collection_amount": pd.to_numeric(raw_series("SO_TIEN_THU_HO"), errors="coerce").fillna(0.0).astype(float),
            "customer_code": raw_series("CUSTOMER_CODE").map(clean_cell_text),
            "latitude": pd.to_numeric(raw_series("LAT"), errors="coerce").fillna(0.0).astype(float),
            "longitude": pd.to_numeric(raw_series("LON"), errors="coerce").fillna(0.0).astype(float),
            "status_time": raw_series("STATUS_TIME").map(clean_cell_text),
            "gtgt": raw_series("GTGT").map(clean_cell_text),
            "confirmed_at_bcp": raw_series("Xác nhận đến BCP").map(clean_cell_text),
            "batch_code": raw_series("Mã lô").map(clean_cell_text),
        }
    )
    frame = frame[frame["LadingCode"].astype(str).str.contains(r"[A-Za-z].*VN$", regex=True, na=False)].copy()
    if frame.empty:
        return empty_delivery_slp_df()

    frame["price_group"] = ""
    frame["route_name"] = ""
    frame["route_group"] = ""
    frame["employee_hrm"] = ""
    frame["employee_name"] = ""
    frame["office_name"] = frame["office_code"].map(lambda code: BUSINESS_OFFICES.get(str(code), {}).get("name", ""))
    if not route_ref.empty:
        route_lookup = (
            route_ref.sort_values(["route_code", "office_code"])
            .drop_duplicates(["route_code"])
            .rename(columns={"price_group_code": "price_group", "office_name": "office_name_ref"})
        )
        frame = frame.merge(route_lookup[["route_code", "route_group", "price_group", "office_code", "office_name_ref"]], on="route_code", how="left", suffixes=("", "_route"))
        frame["office_code"] = frame["office_code"].where(frame["office_code"].astype(str).str.strip() != "", frame["office_code_route"].fillna("").astype(str))
        frame["office_name"] = frame["office_name"].where(frame["office_name"].astype(str).str.strip() != "", frame["office_name_ref"].fillna("").astype(str))
        frame = frame.drop(columns=["office_code_route", "office_name_ref"], errors="ignore")

    if not payroll_ref.empty:
        route_postman = payroll_ref.drop_duplicates(["office_code", "route_code", "postman_code"])
        frame = frame.merge(
            route_postman[["office_code", "route_code", "postman_code", "employee_hrm", "employee_name", "route_name", "price_group"]],
            on=["office_code", "route_code", "postman_code"],
            how="left",
            suffixes=("", "_pay"),
        )
        for target, fallback in (
            ("employee_hrm", "employee_hrm_pay"),
            ("employee_name", "employee_name_pay"),
            ("route_name", "route_name_pay"),
            ("price_group", "price_group_pay"),
        ):
            frame[target] = frame[target].where(frame[target].astype(str).str.strip() != "", frame[fallback].fillna("").astype(str))
        frame = frame.drop(columns=["employee_hrm_pay", "employee_name_pay", "route_name_pay", "price_group_pay"], errors="ignore")

        postman_lookup = (
            payroll_ref[payroll_ref["employee_hrm"].fillna("").astype(str).str.strip().ne("")]
            .sort_values(["office_code", "postman_code", "route_code"])
            .drop_duplicates(["office_code", "postman_code"])
            .rename(
                columns={
                    "employee_hrm": "employee_hrm_postman",
                    "employee_name": "employee_name_postman",
                    "route_name": "route_name_postman",
                    "price_group": "price_group_postman",
                }
            )
        )
        if not postman_lookup.empty:
            frame = frame.merge(
                postman_lookup[["office_code", "postman_code", "employee_hrm_postman", "employee_name_postman", "route_name_postman", "price_group_postman"]],
                on=["office_code", "postman_code"],
                how="left",
            )
            for target, fallback in (
                ("employee_hrm", "employee_hrm_postman"),
                ("employee_name", "employee_name_postman"),
                ("route_name", "route_name_postman"),
                ("price_group", "price_group_postman"),
            ):
                frame[target] = frame[target].where(frame[target].astype(str).str.strip() != "", frame[fallback].fillna("").astype(str))
            frame = frame.drop(columns=["employee_hrm_postman", "employee_name_postman", "route_name_postman", "price_group_postman"], errors="ignore")

    frame["reference_key"] = frame["service_code"].astype(str) + frame["type_code_payroll"].astype(str) + frame["service_name_payroll"].astype(str) + frame["area_code"].astype(str)
    frame["weight_kg"] = (frame["weight_gram"] / 1000.0).round(3)
    frame["weight_kg_signed"] = (frame["weight_kg"] * frame["quantity"]).round(3)
    frame["weight_under_2kg"] = frame["weight_gram"].clip(lower=0, upper=2000).round(3)
    frame["weight_2_15kg"] = frame["weight_gram"].map(lambda value: 13000.0 if value > 15000 else (0.0 if value < 2000 else float(math.ceil(value / 1000.0) * 1000 - 2000))).round(3)
    frame["weight_over_15kg"] = frame["weight_gram"].map(lambda value: float(math.ceil(value / 1000.0) * 1000 - 15000) if value > 15000 else 0.0).round(3)
    frame["wage_under_2kg"] = frame.apply(lambda row: pricing_map.get((row["reference_key"], str(row["price_group"]).strip()), 0.0), axis=1).round(6)
    frame["wage_2_15kg"] = frame.apply(lambda row: (row["weight_2_15kg"] * 675.0 / 1000.0) if row["service_code"] in {"C", "E"} and row["area_code"] != "QT" else 0.0, axis=1).round(6)
    frame["wage_over_15kg"] = frame.apply(lambda row: (row["weight_over_15kg"] * 675.0 / 1000.0) if row["service_code"] in {"C", "E"} and row["area_code"] != "QT" else 0.0, axis=1).round(6)
    non_payable_mask = frame["status_code"].astype(str).str.strip().str.upper().ne("PTC") | frame["quantity"].le(0)
    frame.loc[non_payable_mask, ["wage_under_2kg", "wage_2_15kg", "wage_over_15kg"]] = 0.0
    frame["delivery_wage"] = (frame["wage_under_2kg"] + frame["wage_2_15kg"] + frame["wage_over_15kg"]).round(6)
    frame["source_day"] = source_day.isoformat()
    frame["Thang"] = int(source_day.month)
    frame["Nam"] = int(source_day.year)
    frame["FileName"] = path.name
    frame["employee_name"] = frame["employee_name"].where(frame["employee_name"].astype(str).str.strip() != "", frame["postman_code"].map(lambda code: f"Bưu tá {code}" if code else "Chưa rõ"))
    frame["route_name"] = frame["route_name"].where(frame["route_name"].astype(str).str.strip() != "", frame["route_code"].map(lambda code: code or "Chưa rõ tuyến"))
    frame["office_name"] = frame["office_name"].where(frame["office_name"].astype(str).str.strip() != "", frame["office_code"].map(lambda code: BUSINESS_OFFICES.get(str(code), {}).get("name", f"Office {code}")))
    return frame[empty_delivery_slp_df().columns.tolist()]


def delivery_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    historical_detail, payroll_ref, route_ref, pricing_map, historical_months = load_delivery_reference_sources()
    historical_enriched = enrich_delivery_source_detail(historical_detail, payroll_ref, route_ref)

    slp_frames: list[pd.DataFrame] = []
    for path in delivery_slp_files():
        source_day = slp_date_from_filename(path)
        if source_day is None or source_day.month in historical_months:
            continue
        try:
            slp_frames.append(read_delivery_slp_file(path, pricing_map, payroll_ref, route_ref))
        except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError, KeyError) as exc:
            warn(f"Bo qua file SLP {path.name} do loi: {exc}")

    slp_detail = pd.concat([frame for frame in slp_frames if not frame.empty], ignore_index=True) if slp_frames else empty_delivery_slp_df()
    processed_slp = pd.DataFrame()
    if not slp_detail.empty:
        processed_slp = slp_detail[
            [
                "LadingCode", "office_code", "office_name", "route_code", "route_name", "route_group",
                "postman_code", "employee_hrm", "employee_name", "type_code_payroll", "type_name_payroll",
                "service_name_payroll", "status_code", "quantity", "weight_kg", "weight_kg_signed",
                "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg",
                "wage_2_15kg", "wage_over_15kg", "delivery_wage", "price_group", "reference_key",
                "Thang", "Nam", "FileName",
            ]
        ].copy()

    delivery_detail = pd.concat(
        [frame for frame in (historical_enriched, processed_slp) if isinstance(frame, pd.DataFrame) and not frame.empty],
        ignore_index=True,
    ) if (not historical_enriched.empty or not processed_slp.empty) else empty_delivery_detail_df()
    return delivery_detail, slp_detail


def apply_labor_crosswalk_to_delivery(delivery_df: pd.DataFrame, labor_df: pd.DataFrame) -> pd.DataFrame:
    if delivery_df.empty or labor_df.empty:
        return delivery_df
    if not {"office_code", "employee_hrm", "employee_name"}.issubset(delivery_df.columns):
        return delivery_df
    result = delivery_df.copy()
    result["employee_hrm"] = result["employee_hrm"].map(normalize_hrm_code)
    if "postman_code" in result.columns:
        result["postman_code"] = result["postman_code"].map(normalize_postman_code)

    labor = labor_df.copy()
    labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
    labor["name_norm"] = labor["employee_name"].map(lambda value: re.sub(r"\s+", " ", str(value or "").strip()).upper())
    result["name_norm"] = result["employee_name"].map(lambda value: re.sub(r"\s+", " ", str(value or "").strip()).upper())
    unique_labor = (
        labor[labor["employee_code"].astype(str).ne("") & labor["name_norm"].astype(str).ne("")]
        .drop_duplicates(["office_code", "name_norm"], keep=False)
        [["office_code", "name_norm", "employee_code", "employee_name"]]
        .rename(columns={"employee_code": "employee_hrm_labor", "employee_name": "employee_name_labor"})
    )
    if unique_labor.empty:
        return result.drop(columns=["name_norm"], errors="ignore")
    result = result.merge(unique_labor, on=["office_code", "name_norm"], how="left")
    has_labor = result["employee_hrm_labor"].fillna("").astype(str).ne("")
    result.loc[has_labor, "employee_hrm"] = result.loc[has_labor, "employee_hrm_labor"]
    result.loc[has_labor & result["employee_name_labor"].fillna("").astype(str).ne(""), "employee_name"] = result.loc[
        has_labor & result["employee_name_labor"].fillna("").astype(str).ne(""), "employee_name_labor"
    ]
    return result.drop(columns=["name_norm", "employee_hrm_labor", "employee_name_labor"], errors="ignore")


def mart_frames() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    process_rows = []
    employee_rows = []
    process_detail_rows = []
    for office_code in BUSINESS_OFFICES:
        months = safe_call(f"mart_frames available_months office {office_code}", [], available_months_for_module, office_code, "wages")
        for month in months:
            try:
                summary_rows, _ = build_payroll_board_for_office(office_code, month, None, None)
                payroll_v2 = build_payroll_v2(office_code, month)
            except Exception as exc:
                warn(f"Bo qua bang luong office {office_code} thang {month} do loi nguon: {exc}")
                continue
            for row in summary_rows:
                process_rows.append(
                    {
                        "office_code": row.get("office_code", ""),
                        "office_name": row.get("office_name", ""),
                        "process_name": row.get("process_name", ""),
                        "Thang": month,
                        "Nam": CURRENT_YEAR,
                        "employee_count": row.get("employee_count", 0),
                        "total_output": row.get("total_output", 0),
                        "total_weight_kg": row.get("total_weight_kg", 0.0),
                        "total_trips": row.get("total_trips", 0),
                        "total_wage": row.get("total_wage", 0.0),
                        "note": row.get("note", ""),
                    }
                )

            for row in payroll_v2.get("payroll_rows", []):
                employee_rows.append(
                    {
                        "employee_key": row.get("employee_key", ""),
                        "office_code": row.get("office_code", ""),
                        "office_name": row.get("office_name", ""),
                        "employee_code": row.get("employee_code", ""),
                        "employee_name": row.get("employee_name", ""),
                        "phone": row.get("phone", ""),
                        "job_title": row.get("job_title", ""),
                        "contract_type": row.get("contract_type", ""),
                        "process_guess": row.get("process_guess", ""),
                        "is_unallocated": 1 if row.get("is_unallocated") else 0,
                        "Thang": month,
                        "Nam": CURRENT_YEAR,
                        "total_wage": row.get("total_wage", 0.0),
                        "previous_total_wage": row.get("previous_total_wage", 0.0),
                        "delta_wage": row.get("delta_wage", 0.0),
                        "delta_pct": row.get("delta_pct", 0.0),
                        "explanation": row.get("explanation", ""),
                    }
                )
                for process_name, detail in (row.get("process_summary") or {}).items():
                    process_detail_rows.append(
                        {
                            "employee_key": row.get("employee_key", ""),
                            "office_code": row.get("office_code", ""),
                            "office_name": row.get("office_name", ""),
                            "employee_code": row.get("employee_code", ""),
                            "employee_name": row.get("employee_name", ""),
                            "process_name": process_name,
                            "Thang": month,
                            "Nam": CURRENT_YEAR,
                            "output_count": detail.get("output_count", 0),
                            "total_weight_kg": detail.get("total_weight_kg", 0.0),
                            "total_trips": detail.get("total_trips", 0),
                            "wage": detail.get("wage", 0.0),
                            "previous_wage": 0.0,
                            "delta_wage": detail.get("wage", 0.0),
                            "note": "",
                        }
                    )
    return pd.DataFrame(process_rows), pd.DataFrame(employee_rows), pd.DataFrame(process_detail_rows)


def update_office_capabilities(office_df: pd.DataFrame, labor_df: pd.DataFrame) -> pd.DataFrame:
    result = office_df.copy()
    result["has_collection"] = result["office_code"].isin(set(labor_df.get("office_code", pd.Series(dtype=str)).dropna().astype(str))).astype(int)
    result["has_labor"] = result["office_code"].isin(set(labor_df.get("office_code", pd.Series(dtype=str)).dropna().astype(str))).astype(int)
    return result


def main() -> None:
    ensure_tools()
    print(f"Creating or updating database {DB_NAME}...")
    run_sql_file(SCHEMA_FILE)

    print("Building datasets from current sources...")
    office_df = office_catalog_frame()
    labor_df = labor_frame()
    pricing_map = pricing_frames()
    production_df, transit_service_df, transit_route_df = production_and_transit_frames()
    transport_df = transport_frame()
    collection_df = collection_frame()
    delivery_df, delivery_slp_df = delivery_frames()
    delivery_df = apply_labor_crosswalk_to_delivery(delivery_df, labor_df)
    delivery_slp_df = apply_labor_crosswalk_to_delivery(delivery_slp_df, labor_df)
    mart_process_df, mart_employee_df, mart_employee_process_df = mart_frames()
    office_df = update_office_capabilities(office_df, labor_df)

    table_map = {
        "meta.office": office_df,
        "meta.labor_directory": labor_df,
        "meta.pricing_khaithac": pricing_map["meta.pricing_khaithac"],
        "meta.pricing_collection": pricing_map["meta.pricing_collection"],
        "meta.pricing_transport": pricing_map["meta.pricing_transport"],
        "meta.pricing_xlnv": pricing_map["meta.pricing_xlnv"],
        "ops.production_item": production_df,
        "ops.transit_service": transit_service_df,
        "ops.transit_route": transit_route_df,
        "ops.transport_detail": transport_df,
        "ops.collection_detail": collection_df,
        "ops.delivery_detail": delivery_df,
        "ops.delivery_slp_detail": delivery_slp_df,
        "mart.process_wage_month": mart_process_df,
        "mart.employee_wage_month": mart_employee_df,
        "mart.employee_wage_process_month": mart_employee_process_df,
    }

    print("Loading tables...")
    for table_name, frame in table_map.items():
        load_table(table_name, frame)

    audit_ok, _audit_message = write_load_audit(table_map, LOAD_WARNINGS)
    if not audit_ok:
        print("load_audit status: WARNING")
    else:
        print("load_audit status: SUCCESS")
    print("Done.")


if __name__ == "__main__":
    main()
