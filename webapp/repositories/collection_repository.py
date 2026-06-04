from __future__ import annotations

import re
import time
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from ..config import COLLECTION_GOOGLE_WORKBOOK_URL, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..offices import BUSINESS_OFFICES, normalize_business_office
from ..utils.cache import CACHE_TTL_SECONDS, COLLECTION_CACHE
from ..utils.dataframe import clean_cell_text, normalize_text, safe_float, to_float_series, to_int_series


CURRENT_DATE = date.today()
CURRENT_YEAR = CURRENT_DATE.year


_MONTH_LABEL_PROVIDER: Callable[[int], str] | None = None
_NORMALIZE_HRM_CODE: Callable[[object], str] | None = None
_CACHED_PRICING: Callable[[], dict] | None = None


def register_collection_repository_dependencies(
    *,
    month_label: Callable[[int], str],
    normalize_hrm_code: Callable[[object], str],
    cached_pricing: Callable[[], dict],
) -> None:
    global _MONTH_LABEL_PROVIDER, _NORMALIZE_HRM_CODE, _CACHED_PRICING

    _MONTH_LABEL_PROVIDER = month_label
    _NORMALIZE_HRM_CODE = normalize_hrm_code
    _CACHED_PRICING = cached_pricing


def _month_label(month: int) -> str:
    if _MONTH_LABEL_PROVIDER is not None:
        return _MONTH_LABEL_PROVIDER(month)
    return f"Thang {month:02d}/{CURRENT_YEAR}"


def _normalize_hrm_code(value) -> str:
    if _NORMALIZE_HRM_CODE is not None:
        return _NORMALIZE_HRM_CODE(value)
    return clean_cell_text(value)


def _cached_pricing() -> dict:
    if _CACHED_PRICING is None:
        return {}
    return _CACHED_PRICING()


def collection_month_from_text(value: str) -> int | None:
    text = normalize_text(value)
    matched = re.search(r"thang\s*(\d{1,2})\s*[/\.]\s*(\d{4})", text)
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def collection_month_from_filename(path: Path) -> int | None:
    text = normalize_text(path.stem)
    matched = re.search(r"thang\s*(\d{1,2})[._/](\d{4})", text)
    if matched:
        month_value = int(matched.group(1))
        return month_value if 1 <= month_value <= 12 else None
    matched = re.search(r"(\d{4})\D+(\d{1,2})", text)
    if not matched:
        return None
    month_value = int(matched.group(2))
    return month_value if 1 <= month_value <= 12 else None


def collection_google_month() -> int:
    return CURRENT_DATE.month


def collection_source_file_label(label: str, month_value: int | None = None) -> str:
    if month_value:
        return f"{label} - {CURRENT_YEAR}-{month_value:02d}"
    return label


def collection_known_aliases() -> set[str]:
    aliases: set[str] = set()
    for meta in BUSINESS_OFFICES.values():
        aliases.add(normalize_text(meta.get("name", "")))
        for alias in meta.get("collection_aliases", []):
            aliases.add(normalize_text(alias))
    return {alias for alias in aliases if alias}


def is_collection_known_office(office_name: str) -> bool:
    office_norm = normalize_text(office_name)
    if not office_norm:
        return False
    for alias in collection_known_aliases():
        if office_norm == alias or office_norm in alias or alias in office_norm:
            return True
    return False


def collection_office_bucket(office_name: str) -> str:
    office_norm = normalize_text(office_name)
    if "thuan hoa" in office_norm:
        return "bcvh thuan hoa"
    return "bcvh con lai"


def canonical_collection_vehicle(value: str) -> str:
    text = normalize_text(value)
    if not text:
        return ""
    text = re.sub(r"[\-_/]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    has_motorbike = any(token in text for token in ["xe may", "xemay"])
    has_car = any(token in text for token in ["o to", "oto", "xe oto"])
    if has_motorbike and has_car:
        return "xe may + o to"
    if has_motorbike:
        return "xe may"
    if has_car:
        return "o to"
    return text


def collection_vehicle_label(value: str) -> str:
    key = canonical_collection_vehicle(value)
    if key == "xe may":
        return "Xe máy"
    if key == "o to":
        return "Ô tô"
    if key == "xe may + o to":
        return "Xe máy + Ô tô"
    return clean_cell_text(value)


def collection_vehicle_order(value: str) -> int:
    key = canonical_collection_vehicle(value)
    return {
        "xe may": 1,
        "o to": 2,
        "xe may + o to": 3,
    }.get(key, 99)


def collection_weight_bands() -> list[tuple[str, str]]:
    return [
        ("Den2kgTong", "den 2kg"),
        ("Tren2Den5kg", "tren 2kg den 5kg"),
        ("Tren5Den10kg", "tren 5kg den 10kg"),
        ("Tren10kg", "tren 10kg"),
    ]


def collection_month_from_sheet_name(sheet_name: str) -> int | None:
    matched = re.search(r"\bt\s*(\d{1,2})\b", normalize_text(sheet_name))
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def parse_collection_pricing_sheet(raw_collect: pd.DataFrame) -> list[dict]:
    raw_collect = raw_collect.fillna("")
    collection_rows: list[dict] = []
    if len(raw_collect) < 3:
        return collection_rows

    office_headers = raw_collect.iloc[0].tolist()
    weight_headers = raw_collect.iloc[1].tolist()
    current_group = ""
    normalized_groups: list[str] = []
    for header in office_headers:
        text = str(header).strip()
        if text:
            current_group = text
        normalized_groups.append(current_group)

    for row_idx in range(2, len(raw_collect)):
        vehicle = str(raw_collect.iat[row_idx, 1]).strip()
        vehicle_key = canonical_collection_vehicle(vehicle)
        if not vehicle_key:
            continue
        record = {"vehicle": collection_vehicle_label(vehicle), "vehicle_key": vehicle_key}
        for col_idx in range(2, raw_collect.shape[1]):
            office_group = str(normalized_groups[col_idx]).strip() if col_idx < len(normalized_groups) else ""
            weight_band = str(weight_headers[col_idx]).strip()
            if not office_group or not weight_band:
                continue
            numeric = pd.to_numeric(raw_collect.iat[row_idx, col_idx], errors="coerce")
            if pd.isna(numeric):
                continue
            if 0 < float(numeric) < 10:
                numeric = float(numeric) * 1000
            record[f"{normalize_text(office_group)}|{normalize_text(weight_band)}"] = float(numeric)
        collection_rows.append(record)
    return collection_rows


def empty_collection_summary_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "SourceCode",
            "OfficeName",
            "OfficeNameNorm",
            "Den2kgCoSo",
            "Den2kgKhongSo",
            "Den2kgTong",
            "Tren2Den5kg",
            "Tren5Den10kg",
            "Tren10kg",
            "TongSanLuong",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def empty_collection_detail_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "SourceCode",
            "OfficeName",
            "OfficeNameNorm",
            "RowType",
            "LoaiHopDong",
            "PhuongTien",
            "EmployeeId",
            "EmployeeName",
            "EmployeeHRM",
            "AcceptedOfficeCode",
            "AcceptedOfficeName",
            "RouteCode",
            "RouteName",
            "CompletionRate",
            "Den2kgCoSo",
            "Den2kgKhongSo",
            "Den2kgTong",
            "Tren2Den5kg",
            "Tren5Den10kg",
            "Tren10kg",
            "TongSanLuong",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def parse_collection_google_sheet(raw: pd.DataFrame, month_value: int, file_label: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = raw.fillna("")
    details: list[dict] = []
    current_employee = {
        "id": "",
        "name": "",
        "hrm": "",
        "contract": "",
        "accepted_code": "",
        "accepted_name": "",
        "completion_rate": "",
        "source_code": "",
        "office_name": "",
    }

    for row_idx in range(12, len(raw)):
        row = raw.iloc[row_idx]
        source_code = clean_cell_text(row.iloc[0] if len(row) > 0 else "")
        office_name = clean_cell_text(row.iloc[1] if len(row) > 1 else "")
        stt = clean_cell_text(row.iloc[2] if len(row) > 2 else "")
        employee_id = clean_cell_text(row.iloc[3] if len(row) > 3 else "")
        employee_name = clean_cell_text(row.iloc[4] if len(row) > 4 else "")
        employee_hrm = _normalize_hrm_code(row.iloc[5] if len(row) > 5 else "")
        contract_type = clean_cell_text(row.iloc[6] if len(row) > 6 else "")
        header_accept_code = clean_cell_text(row.iloc[7] if len(row) > 7 else "")
        header_accept_name = clean_cell_text(row.iloc[8] if len(row) > 8 else "")
        route_code = clean_cell_text(row.iloc[9] if len(row) > 9 else "")
        route_name = clean_cell_text(row.iloc[10] if len(row) > 10 else "")
        vehicle = clean_cell_text(row.iloc[11] if len(row) > 11 else "")
        metrics = {
            "Den2kgCoSo": safe_float(row.iloc[14] if len(row) > 14 else 0),
            "Den2kgKhongSo": safe_float(row.iloc[15] if len(row) > 15 else 0),
            "Den2kgTong": safe_float(row.iloc[16] if len(row) > 16 else 0),
            "Tren2Den5kg": safe_float(row.iloc[17] if len(row) > 17 else 0),
            "Tren5Den10kg": safe_float(row.iloc[18] if len(row) > 18 else 0),
            "Tren10kg": safe_float(row.iloc[19] if len(row) > 19 else 0),
            "TongSanLuong": safe_float(row.iloc[20] if len(row) > 20 else 0),
        }
        completion_rate = clean_cell_text(row.iloc[21] if len(row) > 21 else "")

        if stt.isdigit() and office_name:
            current_employee = {
                "id": employee_id,
                "name": employee_name,
                "hrm": employee_hrm,
                "contract": contract_type,
                "accepted_code": header_accept_code,
                "accepted_name": header_accept_name,
                "completion_rate": completion_rate,
                "source_code": source_code,
                "office_name": office_name,
            }
            continue

        if not route_code or not route_name:
            continue

        effective_source_code = source_code or current_employee["source_code"]
        effective_office_name = office_name or current_employee["office_name"]
        effective_contract = contract_type or current_employee["contract"]
        effective_completion_rate = completion_rate or current_employee["completion_rate"]

        details.append(
            {
                "SourceCode": effective_source_code,
                "OfficeName": effective_office_name,
                "OfficeNameNorm": normalize_text(effective_office_name),
                "RowType": "route",
                "LoaiHopDong": effective_contract,
                "PhuongTien": vehicle,
                "EmployeeId": current_employee["id"],
                "EmployeeName": current_employee["name"],
                "EmployeeHRM": current_employee["hrm"],
                "AcceptedOfficeCode": current_employee["accepted_code"],
                "AcceptedOfficeName": current_employee["accepted_name"],
                "RouteCode": route_code,
                "RouteName": route_name,
                "CompletionRate": effective_completion_rate,
                **metrics,
                "Thang": month_value,
                "Nam": CURRENT_YEAR,
                "FileName": file_label,
            }
        )

    detail_df = pd.DataFrame(details) if details else empty_collection_detail_df()
    if detail_df.empty:
        return empty_collection_summary_df(), detail_df

    summary_df = (
        detail_df.groupby(["SourceCode", "OfficeName", "OfficeNameNorm"], as_index=False)
        .agg(
            Den2kgCoSo=("Den2kgCoSo", "sum"),
            Den2kgKhongSo=("Den2kgKhongSo", "sum"),
            Den2kgTong=("Den2kgTong", "sum"),
            Tren2Den5kg=("Tren2Den5kg", "sum"),
            Tren5Den10kg=("Tren5Den10kg", "sum"),
            Tren10kg=("Tren10kg", "sum"),
            TongSanLuong=("TongSanLuong", "sum"),
        )
    )
    summary_df["Thang"] = month_value
    summary_df["Nam"] = CURRENT_YEAR
    summary_df["FileName"] = file_label
    summary_df = summary_df[empty_collection_summary_df().columns.tolist()]
    return summary_df, detail_df


def read_collection_google_workbook() -> tuple[pd.DataFrame, pd.DataFrame, list[int], list[dict], list[dict]]:
    workbook = pd.ExcelFile(COLLECTION_GOOGLE_WORKBOOK_URL)
    summary_frames: list[pd.DataFrame] = []
    detail_frames: list[pd.DataFrame] = []
    file_rows: list[dict] = []
    months: set[int] = set()
    pricing_rows: list[dict] = []

    for sheet_name in workbook.sheet_names:
        normalized_name = normalize_text(sheet_name)
        if normalized_name.startswith("sltg t"):
            month_value = collection_month_from_sheet_name(sheet_name)
            if not month_value:
                continue
            raw = pd.read_excel(COLLECTION_GOOGLE_WORKBOOK_URL, sheet_name=sheet_name, header=None).fillna("")
            summary_df, detail_df = parse_collection_google_sheet(raw, month_value, collection_source_file_label(sheet_name, month_value))
            if not summary_df.empty:
                summary_frames.append(summary_df)
            if not detail_df.empty:
                detail_frames.append(detail_df)
            months.add(month_value)
            file_rows.append(
                {
                    "name": f"Google Sheets - {sheet_name}",
                    "path": COLLECTION_GOOGLE_WORKBOOK_URL,
                    "month": month_value,
                    "period_label": _month_label(month_value),
                    "summary_rows": int(len(summary_df)),
                    "detail_rows": int(len(detail_df)),
                    "updated_at": datetime.now().isoformat(timespec="seconds"),
                    "source": "google_sheets",
                }
            )
        elif normalized_name == "don gia":
            raw_pricing = pd.read_excel(COLLECTION_GOOGLE_WORKBOOK_URL, sheet_name=sheet_name, header=None).fillna("")
            pricing_rows = parse_collection_pricing_sheet(raw_pricing)

    summary_df = pd.concat(summary_frames, ignore_index=True) if summary_frames else empty_collection_summary_df()
    detail_df = pd.concat(detail_frames, ignore_index=True) if detail_frames else empty_collection_detail_df()
    return summary_df, detail_df, sorted(months), file_rows, pricing_rows


def read_collection_file(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, int | None]:
    book = pd.ExcelFile(path)
    sheet_name = next((name for name in book.sheet_names if normalize_text(name).startswith("tong hop")), book.sheet_names[0])
    raw = pd.read_excel(path, sheet_name=sheet_name, header=None).dropna(how="all")
    if raw.empty:
        return empty_collection_summary_df(), empty_collection_detail_df(), collection_month_from_filename(path)

    month_value = None
    for idx in range(min(len(raw), 12)):
        row_text = " ".join(clean_cell_text(cell) for cell in raw.iloc[idx].tolist())
        month_value = collection_month_from_text(row_text)
        if month_value:
            break
    if month_value is None:
        month_value = collection_month_from_filename(path)

    summaries: list[dict] = []
    details: list[dict] = []
    current_office_name = ""
    current_office_code = ""
    current_office_norm = ""

    for _, row in raw.iterrows():
        first = clean_cell_text(row.iloc[0] if len(row) > 0 else "")
        if "chi tiet" in normalize_text(first):
            continue

        source_code = clean_cell_text(row.iloc[1] if len(row) > 1 else "")
        office_name = clean_cell_text(row.iloc[2] if len(row) > 2 else "")
        contract_type = clean_cell_text(row.iloc[3] if len(row) > 3 else "")
        vehicle = clean_cell_text(row.iloc[6] if len(row) > 6 else "")
        metrics = {
            "Den2kgCoSo": safe_float(row.iloc[9] if len(row) > 9 else 0),
            "Den2kgKhongSo": safe_float(row.iloc[10] if len(row) > 10 else 0),
            "Den2kgTong": safe_float(row.iloc[11] if len(row) > 11 else 0),
            "Tren2Den5kg": safe_float(row.iloc[12] if len(row) > 12 else 0),
            "Tren5Den10kg": safe_float(row.iloc[13] if len(row) > 13 else 0),
            "Tren10kg": safe_float(row.iloc[14] if len(row) > 14 else 0),
            "TongSanLuong": safe_float(row.iloc[15] if len(row) > 15 else 0),
        }

        is_summary = first.isdigit() and office_name not in {"", "Tong cong", "Tổng cộng"}
        if is_summary:
            current_office_code = source_code
            current_office_name = office_name
            current_office_norm = normalize_text(office_name)
            summaries.append(
                {
                    "SourceCode": current_office_code,
                    "OfficeName": current_office_name,
                    "OfficeNameNorm": current_office_norm,
                    **metrics,
                    "Thang": month_value,
                    "Nam": CURRENT_YEAR,
                    "FileName": path.name,
                }
            )
            continue

        has_detail = current_office_name and (contract_type or vehicle or metrics["TongSanLuong"] > 0)
        if has_detail:
            details.append(
                {
                    "SourceCode": current_office_code,
                    "OfficeName": current_office_name,
                    "OfficeNameNorm": current_office_norm,
                    "RowType": "route",
                    "LoaiHopDong": contract_type,
                    "PhuongTien": vehicle,
                    "EmployeeId": "",
                    "EmployeeName": "",
                    "EmployeeHRM": "",
                    "AcceptedOfficeCode": "",
                    "AcceptedOfficeName": "",
                    "RouteCode": "",
                    "RouteName": "",
                    "CompletionRate": "",
                    **metrics,
                    "Thang": month_value,
                    "Nam": CURRENT_YEAR,
                    "FileName": path.name,
                }
            )

    summary_df = pd.DataFrame(summaries) if summaries else empty_collection_summary_df()
    detail_df = pd.DataFrame(details) if details else empty_collection_detail_df()
    return summary_df, detail_df, month_value


def cached_collection() -> dict:
    key = "collection"
    now = time.time()
    if warehouse_ready():
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        cached = COLLECTION_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
            return cached[1]
        detail_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT SourceCode, OfficeName, OfficeNameNorm, RowType, LoaiHopDong, PhuongTien, EmployeeId, EmployeeName, EmployeeHRM,
                   AcceptedOfficeCode, AcceptedOfficeName, RouteCode, RouteName, CompletionRate, Den2kgCoSo, Den2kgKhongSo,
                   Den2kgTong, Tren2Den5kg, Tren5Den10kg, Tren10kg, TongSanLuong, Thang, Nam, FileName
            FROM ops.collection_detail
            ORDER BY Nam, Thang, OfficeName, RouteCode, EmployeeName;
            """,
            ["SourceCode", "OfficeName", "OfficeNameNorm", "RowType", "LoaiHopDong", "PhuongTien", "EmployeeId", "EmployeeName", "EmployeeHRM", "AcceptedOfficeCode", "AcceptedOfficeName", "RouteCode", "RouteName", "CompletionRate", "Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong", "Thang", "Nam", "FileName"],
            timeout=120,
        )
        pricing_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT office_group_key, vehicle_key, vehicle_label, weight_key, rate_value FROM meta.pricing_collection ORDER BY office_group_key, vehicle_key, weight_key;",
            ["office_group_key", "vehicle_key", "vehicle_label", "weight_key", "rate_value"],
            timeout=60,
        )
        if not detail_df.empty:
            for column in ["Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong"]:
                detail_df[column] = to_float_series(detail_df[column])
            detail_df["Thang"] = to_int_series(detail_df["Thang"])
            detail_df["Nam"] = to_int_series(detail_df["Nam"])
        if not pricing_df.empty:
            pricing_df["rate_value"] = to_float_series(pricing_df["rate_value"])
        pricing_rows = pricing_df.to_dict(orient="records") if not pricing_df.empty else []
        if not pricing_rows:
            local_pricing = _cached_pricing()
            pricing_rows = local_pricing.get("collection_rows") or local_pricing.get("pricing_rows") or []
        summary_df = empty_collection_summary_df()
        file_rows: list[dict] = []
        months: list[int] = []
        if not detail_df.empty:
            summary_df = (
                detail_df.groupby(["SourceCode", "OfficeName", "OfficeNameNorm", "Thang", "Nam", "FileName"], as_index=False)
                .agg(
                    Den2kgCoSo=("Den2kgCoSo", "sum"),
                    Den2kgKhongSo=("Den2kgKhongSo", "sum"),
                    Den2kgTong=("Den2kgTong", "sum"),
                    Tren2Den5kg=("Tren2Den5kg", "sum"),
                    Tren5Den10kg=("Tren5Den10kg", "sum"),
                    Tren10kg=("Tren10kg", "sum"),
                    TongSanLuong=("TongSanLuong", "sum"),
                )
                [["SourceCode", "OfficeName", "OfficeNameNorm", "Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong", "Thang", "Nam", "FileName"]]
            )
            files_df = (
                detail_df.groupby(["FileName", "Thang"], as_index=False)
                .agg(row_count=("SourceCode", "size"))
                .sort_values(["Thang", "FileName"])
            )
            file_rows = [
                {
                    "name": row["FileName"],
                    "path": row["FileName"],
                    "month": int(row["Thang"]),
                    "period_label": _month_label(int(row["Thang"])),
                    "row_count": int(row["row_count"]),
                    "updated_at": "",
                }
                for row in files_df.to_dict(orient="records")
            ]
            months = sorted(int(month) for month in detail_df["Thang"].dropna().unique().tolist())
        payload = {
            "_signature": signature,
            "files": file_rows,
            "months": months,
            "summaries": summary_df,
            "details": detail_df if not detail_df.empty else empty_collection_detail_df(),
            "pricing_rows": pricing_rows,
            "source": "warehouse",
        }
        COLLECTION_CACHE[key] = (now, payload)
        return payload

    signature = (COLLECTION_GOOGLE_WORKBOOK_URL, CURRENT_YEAR)
    cached = COLLECTION_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
        return cached[1]

    try:
        summary_df, detail_df, months, file_rows, pricing_rows = read_collection_google_workbook()
        payload = {
            "_signature": signature,
            "files": sorted(file_rows, key=lambda item: item.get("month") or 0),
            "months": months,
            "summaries": summary_df,
            "details": detail_df,
            "pricing_rows": pricing_rows,
        }
        if not file_rows:
            payload["error"] = f"Khong tim thay sheet SLTG trong Google Sheets: {COLLECTION_GOOGLE_WORKBOOK_URL}"
        if not pricing_rows:
            payload["pricing_error"] = "Khong tim thay sheet Don gia trong Google Sheets"
    except Exception as exc:
        payload = {
            "_signature": signature,
            "files": [],
            "months": [],
            "summaries": empty_collection_summary_df(),
            "details": empty_collection_detail_df(),
            "pricing_rows": [],
            "error": f"Khong doc duoc Google Sheets Thu gom: {exc}",
        }
    COLLECTION_CACHE[key] = (now, payload)
    return payload


def office_aliases(office_code: str, alias_key: str) -> set[str]:
    meta = normalize_business_office(office_code)
    return {normalize_text(alias) for alias in meta.get(alias_key, []) if str(alias).strip()}


def filter_dataframe_by_aliases(df: pd.DataFrame, column: str, aliases: set[str]) -> pd.DataFrame:
    if df.empty or column not in df.columns or not aliases:
        return df.copy()
    normalized_series = df[column].fillna("").astype(str).map(normalize_text)
    mask = normalized_series.apply(lambda value: any(value == alias or value in alias or alias in value for alias in aliases if value))
    return df.loc[mask].copy()


def collection_data(office_code: str, month: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    payload = cached_collection()
    summaries = payload.get("summaries")
    details = payload.get("details")
    summary_df = summaries.copy() if isinstance(summaries, pd.DataFrame) else empty_collection_summary_df()
    detail_df = details.copy() if isinstance(details, pd.DataFrame) else empty_collection_detail_df()
    aliases = office_aliases(office_code, "collection_aliases")
    summary_df = filter_dataframe_by_aliases(summary_df, "OfficeName", aliases)
    detail_df = filter_dataframe_by_aliases(detail_df, "OfficeName", aliases)
    if month is not None:
        summary_df = summary_df[summary_df["Thang"] == month].copy()
        detail_df = detail_df[detail_df["Thang"] == month].copy()
    return summary_df, detail_df


def collection_months_for_office(office_code: str) -> list[int]:
    summary_df, _ = collection_data(office_code)
    if summary_df.empty:
        return []
    return sorted(int(month) for month in summary_df["Thang"].dropna().unique().tolist() if int(month) > 0)


def build_collection_monthly_comparison(office_code: str) -> list[dict]:
    _, detail_df = collection_data(office_code)
    if detail_df.empty:
        return []
    priced_df = add_collection_wages(detail_df)
    if not priced_df.empty and "RowType" in priced_df.columns:
        priced_df = priced_df[priced_df["RowType"].fillna("").eq("route")].copy()
    if priced_df.empty:
        return []
    grouped = (
        priced_df.groupby("Thang", as_index=False)
        .agg(total_items=("TongSanLuong", "sum"), total_wage=("TongTienCong", "sum"))
        .sort_values("Thang")
    )
    grouped["change_pct"] = grouped["total_items"].pct_change().fillna(0) * 100
    grouped["wage_change_pct"] = grouped["total_wage"].pct_change().fillna(0) * 100
    grouped["total_items"] = grouped["total_items"].round(0).astype(int)
    grouped["total_wage"] = grouped["total_wage"].round(2)
    grouped["change_pct"] = grouped["change_pct"].round(1)
    grouped["wage_change_pct"] = grouped["wage_change_pct"].round(1)
    return grouped.to_dict(orient="records")


def collection_price_lookup(pricing: dict) -> dict[tuple[str, str, str], float]:
    lookup: dict[tuple[str, str, str], float] = {}
    rows = pricing.get("collection_rows") or pricing.get("pricing_rows") or []
    for row in rows:
        if {"office_group_key", "vehicle_key", "weight_key", "rate_value"}.issubset(set(row.keys())):
            vehicle = canonical_collection_vehicle(row.get("vehicle_key", ""))
            if vehicle:
                lookup[
                    (
                        normalize_text(row.get("office_group_key", "")),
                        vehicle,
                        normalize_text(row.get("weight_key", "")),
                    )
                ] = float(row.get("rate_value") or 0.0)
            continue
        vehicle = canonical_collection_vehicle(row.get("vehicle_key") or row.get("vehicle", ""))
        if not vehicle:
            continue
        for key, value in row.items():
            if key in {"vehicle", "vehicle_key"} or "|" not in key:
                continue
            office_group, weight_band = key.split("|", 1)
            lookup[(normalize_text(office_group), vehicle, normalize_text(weight_band))] = float(value or 0.0)
    return lookup


def add_collection_wages(detail_df: pd.DataFrame) -> pd.DataFrame:
    base = detail_df.copy() if isinstance(detail_df, pd.DataFrame) else empty_collection_detail_df()
    if base.empty:
        return base

    pricing = cached_collection()
    lookup = collection_price_lookup(pricing)
    if not lookup:
        base["OfficeBucket"] = ""
        base["PhuongTien"] = base.get("PhuongTien", pd.Series(dtype=str)).map(collection_vehicle_label)
        base["WageDen2kg"] = 0.0
        base["WageTren2Den5kg"] = 0.0
        base["WageTren5Den10kg"] = 0.0
        base["WageTren10kg"] = 0.0
        base["TongTienCong"] = 0.0
        return base

    base["OfficeBucket"] = base.get("OfficeName", pd.Series(dtype=str)).map(collection_office_bucket)
    base["VehicleKey"] = base.get("PhuongTien", pd.Series(dtype=str)).map(canonical_collection_vehicle)
    base["PhuongTien"] = base.get("PhuongTien", pd.Series(dtype=str)).map(collection_vehicle_label)
    for metric_col in ["Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg"]:
        if metric_col not in base.columns:
            base[metric_col] = 0.0
        base[metric_col] = to_float_series(base[metric_col])

    for metric_col, weight_band in collection_weight_bands():
        price_col = f"Price_{metric_col}"
        wage_col = f"Wage_{metric_col}"
        base[price_col] = base.apply(
            lambda row: lookup.get(
                (
                    normalize_text(row.get("OfficeBucket", "")),
                    normalize_text(row.get("VehicleKey", "")),
                    normalize_text(weight_band),
                ),
                0.0,
            ),
            axis=1,
        )
        base[wage_col] = to_float_series(base[metric_col]) * to_float_series(base[price_col])

    base["WageDen2kg"] = base.get("Wage_Den2kgTong", 0.0)
    base["WageTren2Den5kg"] = base.get("Wage_Tren2Den5kg", 0.0)
    base["WageTren5Den10kg"] = base.get("Wage_Tren5Den10kg", 0.0)
    base["WageTren10kg"] = base.get("Wage_Tren10kg", 0.0)
    base["TongTienCong"] = base[["WageDen2kg", "WageTren2Den5kg", "WageTren5Den10kg", "WageTren10kg"]].sum(axis=1)
    base.drop(columns=[col for col in base.columns if col.startswith("Price_") or col.startswith("Wage_") or col == "VehicleKey"], inplace=True, errors="ignore")
    return base
