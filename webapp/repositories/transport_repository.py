from __future__ import annotations

import re
import time
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from ..config import TRANSPORT_DATA_DIR, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_audit_token, warehouse_ready
from ..offices import normalize_business_office
from ..utils.cache import CACHE_TTL_SECONDS, TRANSPORT_CACHE
from ..utils.dataframe import clean_cell_text, normalize_text, to_float_series, to_int_series


TRANSPORT_FILE_GLOB = "*Thong ke VCC2*.xlsx"
TRANSPORT_COMPACT_FILE_GLOB = "Baocaochiphirutgon*.xlsx"
TRANSPORT_RATE_PER_KM = 1693.0
TRANSPORT_RATE_PER_KG = 15.0
CURRENT_YEAR = date.today().year


_MONTH_LABEL_PROVIDER: Callable[[int], str] | None = None
_APPLY_LABOR_IDENTITY_CROSSWALK_TO_TRANSPORT: Callable[[pd.DataFrame], pd.DataFrame] | None = None
_NORMALIZE_HRM_CODE: Callable[[object], str] | None = None


def register_transport_repository_dependencies(
    *,
    month_label: Callable[[int], str],
    apply_labor_identity_crosswalk_to_transport: Callable[[pd.DataFrame], pd.DataFrame],
    normalize_hrm_code: Callable[[object], str],
) -> None:
    global _MONTH_LABEL_PROVIDER, _APPLY_LABOR_IDENTITY_CROSSWALK_TO_TRANSPORT, _NORMALIZE_HRM_CODE

    _MONTH_LABEL_PROVIDER = month_label
    _APPLY_LABOR_IDENTITY_CROSSWALK_TO_TRANSPORT = apply_labor_identity_crosswalk_to_transport
    _NORMALIZE_HRM_CODE = normalize_hrm_code


def _month_label(month: int) -> str:
    if _MONTH_LABEL_PROVIDER is not None:
        return _MONTH_LABEL_PROVIDER(month)
    return f"Thang {month:02d}/{CURRENT_YEAR}"


def _normalize_hrm_code(value) -> str:
    if _NORMALIZE_HRM_CODE is not None:
        return _NORMALIZE_HRM_CODE(value)
    text = clean_cell_text(value).removesuffix(".0").strip()
    if not text or text.lower() in {"null", "none", "nan"}:
        return ""
    digits = re.sub(r"\D", "", text)
    if digits:
        return digits[-8:].zfill(8)
    return text.upper()


def _apply_transport_crosswalk(frame: pd.DataFrame) -> pd.DataFrame:
    if _APPLY_LABOR_IDENTITY_CROSSWALK_TO_TRANSPORT is None:
        return frame
    return _APPLY_LABOR_IDENTITY_CROSSWALK_TO_TRANSPORT(frame)


def _is_usable_excel_file(path: Path) -> bool:
    name = path.name.strip()
    if not name:
        return False
    if name.startswith("~$"):
        return False
    return path.is_file()


def empty_transport_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "TT",
            "MaTinh",
            "MaDuongThu",
            "DonVi",
            "TenTuyen",
            "TenLaiXe",
            "MaHRM",
            "LoaiHDLD",
            "SoKmDuongThu",
            "SoChuyen",
            "CuLyKm",
            "KhoiLuongKg",
            "GhiChu",
            "Thang",
            "Nam",
            "FileName",
            "TienKm",
            "TienKg",
            "TongTien",
        ]
    )


def month_from_transport_filename(path: Path) -> int | None:
    matched = re.search(r"_T(\d{2})(?:$|[^0-9])", path.stem, flags=re.IGNORECASE)
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def transport_source_files() -> list[Path]:
    files: list[Path] = []
    for pattern in (TRANSPORT_FILE_GLOB, TRANSPORT_COMPACT_FILE_GLOB):
        files.extend(path for path in sorted(TRANSPORT_DATA_DIR.glob(pattern)) if _is_usable_excel_file(path))
    return list(dict.fromkeys(files))


def month_from_transport_compact_file(path: Path) -> int | None:
    stem = path.stem
    matched = re.search(r"_(\d{6})\d{6,}", stem)
    if matched:
        month_value = int(matched.group(1)[2:4])
        return month_value if 1 <= month_value <= 12 else None
    matched = re.search(r"(?:^|[^0-9])(\d{2})[.\-_ ]?(\d{4})(?:$|[^0-9])", stem)
    if matched:
        month_value = int(matched.group(1))
        return month_value if 1 <= month_value <= 12 else None
    return None


TRANSPORT_COMPACT_UNIT_NAMES = {
    "53_VC HTA": "BCVH HÆ°Æ¡ng TrÃ ",
    "53_VC HTY": "BCVH HÆ°Æ¡ng Thá»§y",
    "53_VC PLC": "BCVH PhÃº Lá»™c",
    "53_VC THA": "BCVH Thuáº­n HÃ³a",
    "53_VC HUE": "Äá»™i váº­n chuyá»ƒn - BÄ TP Huáº¿",
}


def read_transport_compact_report_file(path: Path, month: int, year: int | None = None) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="Bao cao", header=17).dropna(how="all")
    if raw.empty:
        return empty_transport_df()

    required_indexes = [3, 4, 6, 7, 8, 9, 19, 20, 22, 29]
    if len(raw.columns) <= max(required_indexes):
        return empty_transport_df()

    frame = pd.DataFrame(
        {
            "MaTinh": raw.iloc[:, 2],
            "MaDonViQuanLy": raw.iloc[:, 3],
            "MaDuongThu": raw.iloc[:, 4],
            "DonVi": raw.iloc[:, 3].map(lambda value: TRANSPORT_COMPACT_UNIT_NAMES.get(clean_cell_text(value), clean_cell_text(value))),
            "TenTuyen": raw.iloc[:, 6],
            "TenLaiXe": raw.iloc[:, 7],
            "MaHRM": raw.iloc[:, 8],
            "LoaiHDLD": raw.iloc[:, 9],
            "SoKmDuongThu": raw.iloc[:, 20],
            "SoChuyen": raw.iloc[:, 19],
            "CuLyKm": raw.iloc[:, 22],
            "KhoiLuongKg": raw.iloc[:, 29],
            "GhiChu": raw.iloc[:, 17] if len(raw.columns) > 17 else "",
        }
    )

    for column in ["MaTinh", "MaDonViQuanLy", "MaDuongThu", "DonVi", "TenTuyen", "TenLaiXe", "MaHRM", "LoaiHDLD", "GhiChu"]:
        frame[column] = frame[column].fillna("").map(clean_cell_text)
        frame.loc[frame[column].isin({"(blank)", "nan", "None"}), column] = ""

    for column in ["SoKmDuongThu", "SoChuyen", "CuLyKm", "KhoiLuongKg"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame = frame[
        frame["DonVi"].ne("")
        & frame["TenTuyen"].ne("")
        & frame["TenLaiXe"].ne("")
        & (frame["SoChuyen"].fillna(0) > 0)
        & ((frame["CuLyKm"].fillna(0) > 0) | (frame["KhoiLuongKg"].fillna(0) > 0))
    ].copy()
    if frame.empty:
        return empty_transport_df()

    frame["TT"] = range(1, len(frame) + 1)
    frame["SoKmDuongThu"] = to_float_series(frame["SoKmDuongThu"])
    frame["SoChuyen"] = to_int_series(frame["SoChuyen"])
    frame["CuLyKm"] = to_float_series(frame["CuLyKm"])
    frame["KhoiLuongKg"] = to_float_series(frame["KhoiLuongKg"])
    frame["Thang"] = int(month)
    frame["Nam"] = int(year or CURRENT_YEAR)
    frame["FileName"] = path.name
    frame["TienKm"] = frame["CuLyKm"] * TRANSPORT_RATE_PER_KM
    frame["TienKg"] = frame["KhoiLuongKg"] * TRANSPORT_RATE_PER_KG
    frame["TongTien"] = frame["TienKm"] + frame["TienKg"]
    frame = _apply_transport_crosswalk(frame)
    return frame[empty_transport_df().columns.tolist()]


def read_transport_file(path: Path, month: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=0, header=7).dropna(how="all")
    if raw.empty:
        return empty_transport_df()

    columns = [
        "TT",
        "MaTinh",
        "MaDuongThu",
        "DonVi",
        "TenTuyen",
        "TenLaiXe",
        "MaHRM",
        "LoaiHDLD",
        "SoKmDuongThu",
        "SoChuyen",
        "CuLyKm",
        "KhoiLuongKg",
        "GhiChu",
    ]
    frame = pd.DataFrame(raw.iloc[:, : len(columns)].values, columns=columns)

    for column in ["TT", "SoKmDuongThu", "SoChuyen", "CuLyKm", "KhoiLuongKg"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    for column in ["MaTinh", "MaDuongThu", "DonVi", "TenTuyen", "TenLaiXe", "MaHRM", "LoaiHDLD", "GhiChu"]:
        frame[column] = frame[column].fillna("").astype(str).str.strip()
        frame.loc[frame[column].isin({"nan", "None"}), column] = ""

    frame = frame[
        frame["CuLyKm"].notna()
        & frame["KhoiLuongKg"].notna()
        & frame["DonVi"].ne("")
        & frame["TenTuyen"].ne("")
        & frame["TenLaiXe"].ne("")
    ].copy()
    if frame.empty:
        return empty_transport_df()

    frame["TT"] = to_int_series(frame["TT"])
    frame["SoKmDuongThu"] = to_float_series(frame["SoKmDuongThu"])
    frame["SoChuyen"] = to_int_series(frame["SoChuyen"])
    frame["CuLyKm"] = to_float_series(frame["CuLyKm"])
    frame["KhoiLuongKg"] = to_float_series(frame["KhoiLuongKg"])
    frame["Thang"] = int(month)
    frame["Nam"] = CURRENT_YEAR
    frame["FileName"] = path.name
    frame["MaHRM"] = frame["MaHRM"].map(_normalize_hrm_code)
    frame["TienKm"] = frame["CuLyKm"] * TRANSPORT_RATE_PER_KM
    frame["TienKg"] = frame["KhoiLuongKg"] * TRANSPORT_RATE_PER_KG
    frame["TongTien"] = frame["TienKm"] + frame["TienKg"]
    return _apply_transport_crosswalk(frame)


def cached_transport() -> dict:
    key = "transport"
    now = time.time()
    if warehouse_ready():
        signature = ("warehouse", WAREHOUSE_DB_NAME, warehouse_audit_token("ops.transport_detail"))
        cached = TRANSPORT_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
            return cached[1]
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT DonVi, TenTuyen, TenLaiXe, MaHRM, LoaiHDLD, SoChuyen, CuLyKm, KhoiLuongKg, FileName, Thang, Nam, TienKm, TienKg, TongTien
            FROM ops.transport_detail
            ORDER BY Nam, Thang, DonVi, TenTuyen, TenLaiXe;
            """,
            ["DonVi", "TenTuyen", "TenLaiXe", "MaHRM", "LoaiHDLD", "SoChuyen", "CuLyKm", "KhoiLuongKg", "FileName", "Thang", "Nam", "TienKm", "TienKg", "TongTien"],
            timeout=120,
        )
        if frame.empty:
            payload = {"_signature": signature, "files": [], "months": [], "data": empty_transport_df(), "source": "warehouse"}
        else:
            frame["SoChuyen"] = to_int_series(frame["SoChuyen"])
            for column in ["CuLyKm", "KhoiLuongKg", "TienKm", "TienKg", "TongTien"]:
                frame[column] = to_float_series(frame[column])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            files_df = (
                frame.groupby(["FileName", "Thang"], as_index=False)
                .agg(row_count=("DonVi", "size"))
                .sort_values(["Thang", "FileName"])
            )
            payload = {
                "_signature": signature,
                "files": [
                    {
                        "name": row["FileName"],
                        "path": row["FileName"],
                        "month": int(row["Thang"]),
                        "period_label": _month_label(int(row["Thang"])),
                        "row_count": int(row["row_count"]),
                        "updated_at": "",
                    }
                    for row in files_df.to_dict(orient="records")
                ],
                "months": sorted(int(month) for month in frame["Thang"].dropna().unique().tolist()),
                "data": frame,
                "source": "warehouse",
            }
        TRANSPORT_CACHE[key] = (now, payload)
        return payload

    files = transport_source_files()
    signature = tuple((path.name, path.stat().st_mtime, path.stat().st_size) for path in files if path.exists())
    cached = TRANSPORT_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
        return cached[1]

    if not files:
        payload = {
            "_signature": signature,
            "error": f"Khong tim thay file VCC2 trong thu muc: {TRANSPORT_DATA_DIR}",
            "files": [],
            "months": [],
            "data": empty_transport_df(),
        }
        TRANSPORT_CACHE[key] = (now, payload)
        return payload

    frames: list[pd.DataFrame] = []
    file_rows: list[dict] = []
    months: set[int] = set()
    for path in files:
        is_compact_report = path.name.lower().startswith("baocaochiphirutgon")
        month_value = month_from_transport_compact_file(path) if is_compact_report else month_from_transport_filename(path)
        if month_value is None:
            continue
        try:
            frame = read_transport_compact_report_file(path, month_value) if is_compact_report else read_transport_file(path, month_value)
        except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError):
            continue
        if not frame.empty:
            frames.append(frame)
            months.add(month_value)
        file_rows.append(
            {
                "name": path.name,
                "path": str(path),
                "month": month_value,
                "period_label": _month_label(month_value),
                "row_count": int(len(frame)),
                "updated_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
            }
        )

    payload = {
        "_signature": signature,
        "files": sorted(file_rows, key=lambda item: item.get("month") or 0),
        "months": sorted(months),
        "data": pd.concat(frames, ignore_index=True) if frames else empty_transport_df(),
    }
    TRANSPORT_CACHE[key] = (now, payload)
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


def transport_data(month: int | None = None, office_code: str | None = None) -> pd.DataFrame:
    data = cached_transport().get("data")
    if not isinstance(data, pd.DataFrame) or data.empty:
        return empty_transport_df()
    result = data.copy()
    if month is not None:
        result = result[result["Thang"] == month].copy()
    if office_code:
        result = filter_dataframe_by_aliases(result, "DonVi", office_aliases(office_code, "transport_aliases"))
    return result


def round_records(frame: pd.DataFrame, km_columns: list[str] | None = None, money_columns: list[str] | None = None) -> pd.DataFrame:
    if frame.empty:
        return frame
    rounded = frame.copy()
    for column in km_columns or []:
        if column in rounded.columns:
            rounded[column] = rounded[column].round(3)
    for column in money_columns or []:
        if column in rounded.columns:
            rounded[column] = rounded[column].round(2)
    return rounded


def transport_breakdowns(df: pd.DataFrame) -> tuple[dict, list[dict], list[dict], list[dict]]:
    if df.empty:
        return (
            {
                "row_count": 0,
                "unit_count": 0,
                "route_count": 0,
                "driver_count": 0,
                "trip_count": 0,
                "total_km": 0.0,
                "total_weight_kg": 0.0,
                "km_wage": 0.0,
                "weight_wage": 0.0,
                "grand_total": 0.0,
                "top_unit": "",
                "top_route": "",
                "top_driver": "",
            },
            [],
            [],
            [],
        )

    working = df.copy()
    working["SoChuyen"] = to_int_series(working["SoChuyen"])
    working["CuLyKm"] = to_float_series(working["CuLyKm"])
    working["KhoiLuongKg"] = to_float_series(working["KhoiLuongKg"])
    working["TienKm"] = to_float_series(working["TienKm"])
    working["TienKg"] = to_float_series(working["TienKg"])
    working["TongTien"] = to_float_series(working["TongTien"])

    by_unit = (
        working.groupby("DonVi", as_index=False)
        .agg(
            route_count=("TenTuyen", "nunique"),
            driver_count=("TenLaiXe", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            km_wage=("TienKm", "sum"),
            weight_wage=("TienKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .rename(columns={"DonVi": "unit_name"})
        .sort_values(["grand_total", "total_km", "total_weight_kg"], ascending=False)
    )

    by_route = (
        working.groupby(["TenTuyen", "DonVi"], as_index=False)
        .agg(
            driver_count=("TenLaiXe", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            km_wage=("TienKm", "sum"),
            weight_wage=("TienKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .rename(columns={"TenTuyen": "route_name", "DonVi": "unit_name"})
        .sort_values(["grand_total", "total_km", "total_weight_kg"], ascending=False)
    )

    driver_units = (
        working.groupby(["TenLaiXe", "DonVi"], as_index=False)["CuLyKm"]
        .sum()
        .sort_values(["TenLaiXe", "CuLyKm"], ascending=[True, False])
        .drop_duplicates("TenLaiXe")
        .rename(columns={"TenLaiXe": "driver_name", "DonVi": "primary_unit"})
    )
    driver_profiles = (
        working.groupby(["TenLaiXe", "MaHRM", "LoaiHDLD", "DonVi"], as_index=False)["CuLyKm"]
        .sum()
        .sort_values(["TenLaiXe", "CuLyKm"], ascending=[True, False])
        .drop_duplicates("TenLaiXe")
        .rename(
            columns={
                "TenLaiXe": "driver_name",
                "MaHRM": "driver_hrm",
                "LoaiHDLD": "contract_type",
                "DonVi": "primary_unit",
            }
        )
    )
    by_driver = (
        working.groupby("TenLaiXe", as_index=False)
        .agg(
            unit_count=("DonVi", "nunique"),
            route_count=("TenTuyen", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            km_wage=("TienKm", "sum"),
            weight_wage=("TienKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .rename(columns={"TenLaiXe": "driver_name"})
        .merge(driver_units[["driver_name", "primary_unit"]], on="driver_name", how="left")
        .merge(driver_profiles[["driver_name", "driver_hrm", "contract_type"]], on="driver_name", how="left")
        .sort_values(["grand_total", "total_km", "total_weight_kg"], ascending=False)
    )

    summary = {
        "row_count": int(len(working)),
        "unit_count": int(working["DonVi"].nunique()),
        "route_count": int(working["TenTuyen"].nunique()),
        "driver_count": int(working["TenLaiXe"].nunique()),
        "trip_count": int(working["SoChuyen"].sum()),
        "total_km": round(float(working["CuLyKm"].sum()), 3),
        "total_weight_kg": round(float(working["KhoiLuongKg"].sum()), 3),
        "km_wage": round(float(working["TienKm"].sum()), 2),
        "weight_wage": round(float(working["TienKg"].sum()), 2),
        "grand_total": round(float(working["TongTien"].sum()), 2),
        "top_unit": str(by_unit.iloc[0]["unit_name"]) if not by_unit.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_driver": str(by_driver.iloc[0]["driver_name"]) if not by_driver.empty else "",
    }

    km_fields = ["total_km", "total_weight_kg"]
    money_fields = ["km_wage", "weight_wage", "grand_total"]
    by_unit = round_records(by_unit, km_fields, money_fields)
    by_route = round_records(by_route, km_fields, money_fields)
    by_driver = round_records(by_driver, km_fields, money_fields)
    return (
        summary,
        by_unit.to_dict(orient="records"),
        by_route.to_dict(orient="records"),
        by_driver.to_dict(orient="records"),
    )


def transport_months_for_office(office_code: str) -> list[int]:
    data = transport_data(office_code=office_code)
    if data.empty:
        return []
    return sorted(int(month) for month in data["Thang"].dropna().unique().tolist() if int(month) > 0)


def build_transport_monthly_comparison(office_code: str | None = None) -> list[dict]:
    data = transport_data(office_code=office_code)
    if data.empty:
        return []
    grouped = (
        data.groupby("Thang", as_index=False)
        .agg(
            row_count=("TenTuyen", "size"),
            unit_count=("DonVi", "nunique"),
            route_count=("TenTuyen", "nunique"),
            driver_count=("TenLaiXe", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .sort_values("Thang")
    )
    grouped["km_change_pct"] = grouped["total_km"].pct_change().fillna(0) * 100
    grouped["wage_change_pct"] = grouped["grand_total"].pct_change().fillna(0) * 100
    grouped = round_records(grouped, ["total_km", "total_weight_kg"], ["grand_total"])
    grouped["km_change_pct"] = grouped["km_change_pct"].round(1)
    grouped["wage_change_pct"] = grouped["wage_change_pct"].round(1)
    return grouped.to_dict(orient="records")
