from __future__ import annotations

import re
import time
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from ..config import DELIVERY_DATA_DIR, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..offices import BUSINESS_OFFICES
from ..utils.cache import CACHE_TTL_SECONDS, DELIVERY_CACHE
from ..utils.dataframe import clean_cell_text, clean_code_text, normalize_text, to_float_series, to_int_series


CURRENT_YEAR = date.today().year

_MONTH_LABEL_PROVIDER: Callable[[int], str] | None = None
_NORMALIZE_HRM_CODE: Callable[[object], str] | None = None
_NORMALIZE_POSTMAN_CODE: Callable[[object], str] | None = None
_APPLY_LABOR_IDENTITY_CROSSWALK: Callable[[pd.DataFrame], pd.DataFrame] | None = None


def register_delivery_repository_dependencies(
    *,
    month_label: Callable[[int], str],
    normalize_hrm_code: Callable[[object], str],
    normalize_postman_code: Callable[[object], str],
    apply_labor_identity_crosswalk: Callable[[pd.DataFrame], pd.DataFrame],
) -> None:
    global _MONTH_LABEL_PROVIDER, _NORMALIZE_HRM_CODE, _NORMALIZE_POSTMAN_CODE, _APPLY_LABOR_IDENTITY_CROSSWALK

    _MONTH_LABEL_PROVIDER = month_label
    _NORMALIZE_HRM_CODE = normalize_hrm_code
    _NORMALIZE_POSTMAN_CODE = normalize_postman_code
    _APPLY_LABOR_IDENTITY_CROSSWALK = apply_labor_identity_crosswalk


def _month_label(month: int) -> str:
    if _MONTH_LABEL_PROVIDER is not None:
        return _MONTH_LABEL_PROVIDER(month)
    return f"Thang {month:02d}/{CURRENT_YEAR}"


def _normalize_hrm_code(value) -> str:
    if _NORMALIZE_HRM_CODE is not None:
        return _NORMALIZE_HRM_CODE(value)
    return clean_cell_text(value)


def _normalize_postman_code(value) -> str:
    if _NORMALIZE_POSTMAN_CODE is not None:
        return _NORMALIZE_POSTMAN_CODE(value)
    return clean_cell_text(value)


def _apply_labor_identity_crosswalk(frame: pd.DataFrame) -> pd.DataFrame:
    if _APPLY_LABOR_IDENTITY_CROSSWALK is None:
        return frame
    return _APPLY_LABOR_IDENTITY_CROSSWALK(frame)


def _is_usable_excel_file(path: Path) -> bool:
    name = path.name.strip()
    if not name:
        return False
    if name.startswith("~$"):
        return False
    return path.is_file()


def delivery_source_files() -> list[Path]:
    results: list[Path] = []
    for path in sorted(DELIVERY_DATA_DIR.glob("*.xlsb")):
        if not _is_usable_excel_file(path):
            continue
        name = normalize_text(path.stem)
        if "phat" not in name:
            continue
        if any(token in name for token in ("co che", "tchc", "file chay data")):
            results.append(path)
    return results


def month_from_delivery_filename(path: Path) -> int | None:
    matched = re.search(r"\bt\s*0?(\d{1,2})(?:\D|$)", normalize_text(path.stem))
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def detect_sheet_header_row(raw: pd.DataFrame, required_tokens: set[str], max_rows: int = 12) -> int | None:
    limit = min(len(raw), max_rows)
    for idx in range(limit):
        tokens = {normalize_text(cell) for cell in raw.iloc[idx].tolist() if clean_cell_text(cell)}
        if required_tokens.issubset(tokens):
            return idx
    return None


def empty_delivery_detail_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "LadingCode",
            "office_code",
            "office_name",
            "route_code",
            "route_name",
            "route_group",
            "postman_code",
            "employee_hrm",
            "employee_name",
            "type_code_payroll",
            "type_name_payroll",
            "service_name_payroll",
            "status_code",
            "quantity",
            "weight_kg",
            "weight_kg_signed",
            "weight_under_2kg",
            "weight_2_15kg",
            "weight_over_15kg",
            "wage_under_2kg",
            "wage_2_15kg",
            "wage_over_15kg",
            "delivery_wage",
            "price_group",
            "reference_key",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def empty_delivery_payroll_ref_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "office_code",
            "office_name",
            "route_code",
            "route_name",
            "employee_hrm",
            "postman_code",
            "employee_name",
            "price_group",
            "unit_rate_core",
            "unit_rate_tct",
            "unit_rate_adjusted",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def empty_delivery_route_ref_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "route_code",
            "route_group",
            "price_group_code",
            "office_code",
            "office_name",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def read_delivery_ct_sheet(path: Path, month_value: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="CT", engine="pyxlsb", header=None).fillna("")
    header_idx = detect_sheet_header_row(raw, {"lading_code", "postman_code", "route_po_code", "quantity", "mabc_phat"})
    if header_idx is None or raw.shape[1] < 35:
        return empty_delivery_detail_df()

    data = raw.iloc[header_idx + 3 :].reset_index(drop=True)
    if data.empty:
        return empty_delivery_detail_df()

    detail = pd.DataFrame(
        {
            "LadingCode": data.iloc[:, 0].map(clean_code_text),
            "postman_code": data.iloc[:, 4].map(_normalize_postman_code),
            "route_code": data.iloc[:, 5].map(clean_code_text),
            "status_code": data.iloc[:, 6].map(clean_cell_text),
            "type_code_payroll": data.iloc[:, 7].map(clean_cell_text),
            "type_name_payroll": data.iloc[:, 8].map(clean_cell_text),
            "service_name_payroll": data.iloc[:, 9].map(clean_cell_text),
            "weight_raw": to_float_series(data.iloc[:, 11]),
            "quantity": to_int_series(data.iloc[:, 16]),
            "office_code": data.iloc[:, 19].map(clean_code_text),
            "price_group": data.iloc[:, 28].map(clean_cell_text),
            "weight_under_2kg": to_float_series(data.iloc[:, 29]),
            "weight_2_15kg": to_float_series(data.iloc[:, 30]),
            "weight_over_15kg": to_float_series(data.iloc[:, 31]),
            "wage_under_2kg": to_float_series(data.iloc[:, 32]),
            "wage_2_15kg": to_float_series(data.iloc[:, 33]),
            "wage_over_15kg": to_float_series(data.iloc[:, 34]),
            "reference_key": data.iloc[:, 39].map(clean_cell_text) if data.shape[1] > 39 else "",
        }
    )
    detail = detail[detail["LadingCode"].astype(str).str.contains(r"[A-Za-z].*VN$", regex=True, na=False)].copy()
    if detail.empty:
        return empty_delivery_detail_df()

    detail["weight_kg"] = (detail["weight_raw"] / 1000.0).round(3)
    detail["weight_kg_signed"] = (detail["weight_kg"] * detail["quantity"]).round(3)
    non_payable_mask = detail["status_code"].astype(str).str.strip().str.upper().ne("PTC") | detail["quantity"].le(0)
    detail.loc[non_payable_mask, ["wage_under_2kg", "wage_2_15kg", "wage_over_15kg"]] = 0.0
    detail["delivery_wage"] = (detail["wage_under_2kg"] + detail["wage_2_15kg"] + detail["wage_over_15kg"]).round(2)
    detail["office_name"] = detail["office_code"].map(lambda code: BUSINESS_OFFICES.get(str(code), {}).get("name", ""))
    detail["route_name"] = ""
    detail["route_group"] = ""
    detail["employee_hrm"] = ""
    detail["employee_name"] = ""
    detail["Thang"] = month_value
    detail["Nam"] = CURRENT_YEAR
    detail["FileName"] = path.name
    return detail[empty_delivery_detail_df().columns.tolist()]


def read_delivery_payroll_sheet(path: Path, month_value: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="TH-TP", engine="pyxlsb", header=None).fillna("")
    header_idx = detect_sheet_header_row(raw, {"ma bc phat", "ma tuyen", "ma hrm", "ma buu ta"})
    if header_idx is None:
        return empty_delivery_payroll_ref_df()

    data = raw.iloc[header_idx + 1 :].reset_index(drop=True)
    if data.empty:
        return empty_delivery_payroll_ref_df()

    frame = pd.DataFrame(
        {
            "office_code": data.iloc[:, 0].map(clean_code_text),
            "office_name": data.iloc[:, 1].map(clean_cell_text),
            "route_code": data.iloc[:, 2].map(clean_code_text),
            "route_name": data.iloc[:, 3].map(clean_cell_text),
            "employee_hrm": data.iloc[:, 4].map(_normalize_hrm_code),
            "postman_code": data.iloc[:, 5].map(_normalize_postman_code),
            "employee_name": data.iloc[:, 6].map(clean_cell_text),
            "price_group": data.iloc[:, 7].map(clean_cell_text),
            "unit_rate_core": to_float_series(data.iloc[:, 8]),
            "unit_rate_tct": to_float_series(data.iloc[:, 9]),
            "unit_rate_adjusted": to_float_series(data.iloc[:, 10]),
        }
    )
    frame = frame[(frame["office_code"] != "") & ((frame["employee_name"] != "") | (frame["postman_code"] != ""))].copy()
    frame["Thang"] = month_value
    frame["Nam"] = CURRENT_YEAR
    frame["FileName"] = path.name
    return frame[empty_delivery_payroll_ref_df().columns.tolist()]


def read_delivery_route_sheet(path: Path, month_value: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="Tuyến", engine="pyxlsb", header=None).fillna("")
    header_idx = detect_sheet_header_row(raw, {"ma tuyen", "ma bc phat"})
    if header_idx is None:
        return empty_delivery_route_ref_df()

    data = raw.iloc[header_idx + 1 :].reset_index(drop=True)
    if data.empty:
        return empty_delivery_route_ref_df()

    frame = pd.DataFrame(
        {
            "route_code": data.iloc[:, 0].map(clean_code_text),
            "route_group": data.iloc[:, 1].map(clean_cell_text),
            "price_group_code": data.iloc[:, 2].map(clean_cell_text),
            "office_code": data.iloc[:, 4].map(clean_code_text),
            "office_name": data.iloc[:, 6].map(clean_cell_text),
        }
    )
    frame = frame[frame["route_code"] != ""].copy()
    frame["Thang"] = month_value
    frame["Nam"] = CURRENT_YEAR
    frame["FileName"] = path.name
    return frame[empty_delivery_route_ref_df().columns.tolist()]


def enrich_delivery_detail(detail: pd.DataFrame, payroll_ref: pd.DataFrame, route_ref: pd.DataFrame) -> pd.DataFrame:
    if detail.empty:
        return empty_delivery_detail_df()

    enriched = detail.copy()
    if not payroll_ref.empty:
        route_lookup = payroll_ref.drop_duplicates(["office_code", "route_code", "postman_code"])
        enriched = enriched.merge(
            route_lookup[
                [
                    "office_code",
                    "route_code",
                    "postman_code",
                    "employee_hrm",
                    "employee_name",
                    "route_name",
                    "price_group",
                ]
            ],
            on=["office_code", "route_code", "postman_code"],
            how="left",
            suffixes=("", "_ref"),
        )
        postman_lookup = (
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
            postman_lookup[
                [
                    "office_code",
                    "postman_code",
                    "employee_hrm_fb",
                    "employee_name_fb",
                    "route_name_fb",
                    "price_group_fb",
                ]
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
            enriched = enriched.merge(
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
                enriched[target] = enriched[target].where(enriched[target].astype(str).str.strip() != "", enriched[fallback].fillna("").astype(str))
            enriched = enriched.drop(columns=["employee_hrm_postman", "employee_name_postman", "route_name_postman", "price_group_postman"], errors="ignore")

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
    enriched["office_name"] = enriched["office_name"].where(
        enriched["office_name"].str.strip() != "",
        enriched["office_code"].map(lambda code: BUSINESS_OFFICES.get(str(code), {}).get("name", "")),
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


def cached_delivery() -> dict:
    key = "delivery"
    now = time.time()
    if warehouse_ready():
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        cached = DELIVERY_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
            return cached[1]
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT LadingCode, office_code, office_name, route_code, route_name, route_group, postman_code, employee_hrm, employee_name,
                   type_code_payroll, type_name_payroll, service_name_payroll, status_code, quantity, weight_kg, weight_kg_signed,
                   weight_under_2kg, weight_2_15kg, weight_over_15kg, wage_under_2kg, wage_2_15kg, wage_over_15kg,
                   delivery_wage, price_group, reference_key, Thang, Nam, FileName
            FROM ops.delivery_detail
            ORDER BY Nam, Thang, office_code, postman_code, LadingCode;
            """,
            ["LadingCode", "office_code", "office_name", "route_code", "route_name", "route_group", "postman_code", "employee_hrm", "employee_name", "type_code_payroll", "type_name_payroll", "service_name_payroll", "status_code", "quantity", "weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage", "price_group", "reference_key", "Thang", "Nam", "FileName"],
            timeout=300,
        )
        if not frame.empty:
            frame["postman_code"] = frame["postman_code"].map(_normalize_postman_code)
            frame["employee_hrm"] = frame["employee_hrm"].map(_normalize_hrm_code)
            frame = _apply_labor_identity_crosswalk(frame)
            frame["quantity"] = to_int_series(frame["quantity"])
            for column in ["weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage"]:
                frame[column] = to_float_series(frame[column])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            file_rows = (
                frame.groupby(["FileName", "Thang"], as_index=False)
                .agg(row_count=("LadingCode", "size"))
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
                    for row in file_rows.to_dict(orient="records")
                ],
                "months": sorted(int(month) for month in frame["Thang"].dropna().unique().tolist()),
                "detail": frame,
                "payroll_ref": empty_delivery_payroll_ref_df(),
                "route_ref": empty_delivery_route_ref_df(),
                "source": "warehouse",
            }
        else:
            payload = {
                "_signature": signature,
                "files": [],
                "months": [],
                "detail": empty_delivery_detail_df(),
                "payroll_ref": empty_delivery_payroll_ref_df(),
                "route_ref": empty_delivery_route_ref_df(),
                "source": "warehouse",
            }
        DELIVERY_CACHE[key] = (now, payload)
        return payload

    files = delivery_source_files()
    signature = tuple((path.name, path.stat().st_mtime, path.stat().st_size) for path in files if path.exists())
    cached = DELIVERY_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
        return cached[1]

    if not files:
        payload = {
            "_signature": signature,
            "error": f"Khong tim thay file cong doan Phat trong thu muc: {DELIVERY_DATA_DIR}",
            "files": [],
            "months": [],
            "detail": empty_delivery_detail_df(),
            "payroll_ref": empty_delivery_payroll_ref_df(),
            "route_ref": empty_delivery_route_ref_df(),
        }
        DELIVERY_CACHE[key] = (now, payload)
        return payload

    detail_frames: list[pd.DataFrame] = []
    payroll_frames: list[pd.DataFrame] = []
    route_frames: list[pd.DataFrame] = []
    file_rows: list[dict] = []
    months: set[int] = set()
    for path in files:
        month_value = month_from_delivery_filename(path)
        if month_value is None:
            continue
        try:
            ct_df = read_delivery_ct_sheet(path, month_value)
            payroll_df = read_delivery_payroll_sheet(path, month_value)
            route_df = read_delivery_route_sheet(path, month_value)
        except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError, KeyError):
            continue
        detail_frames.append(enrich_delivery_detail(ct_df, payroll_df, route_df))
        if not payroll_df.empty:
            payroll_frames.append(payroll_df)
        if not route_df.empty:
            route_frames.append(route_df)
        months.add(month_value)
        file_rows.append(
            {
                "name": path.name,
                "path": str(path),
                "month": month_value,
                "period_label": _month_label(month_value),
                "row_count": int(len(ct_df)),
                "updated_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
            }
        )

    detail_payload = _apply_labor_identity_crosswalk(pd.concat(detail_frames, ignore_index=True)) if detail_frames else empty_delivery_detail_df()
    payload = {
        "_signature": signature,
        "files": sorted(file_rows, key=lambda item: item.get("month") or 0),
        "months": sorted(months),
        "detail": detail_payload,
        "payroll_ref": pd.concat(payroll_frames, ignore_index=True) if payroll_frames else empty_delivery_payroll_ref_df(),
        "route_ref": pd.concat(route_frames, ignore_index=True) if route_frames else empty_delivery_route_ref_df(),
    }
    DELIVERY_CACHE[key] = (now, payload)
    return payload


def delivery_data(month: int | None = None, office_code: str | None = None) -> pd.DataFrame:
    data = cached_delivery().get("detail")
    if not isinstance(data, pd.DataFrame) or data.empty:
        return empty_delivery_detail_df()
    result = data.copy()
    if month is not None:
        result = result[result["Thang"] == month].copy()
    if office_code:
        result = result[result["office_code"].astype(str) == str(office_code)].copy()
    return result


def delivery_sql_where(office_code: str, month: int | None = None, positive_only: bool = False) -> str:
    office_safe = str(office_code).replace("'", "''")
    clauses = [f"office_code = '{office_safe}'", "Nam = 2026"]
    if month is not None:
        clauses.append(f"Thang = {int(month)}")
    if positive_only:
        clauses.append("quantity > 0")
        clauses.append("UPPER(LTRIM(RTRIM(status_code))) = 'PTC'")
    return " AND ".join(clauses)


def delivery_months_for_office_sql(office_code: str) -> list[int]:
    df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"SELECT DISTINCT Thang FROM ops.delivery_detail WHERE {delivery_sql_where(office_code)} ORDER BY Thang;",
        ["Thang"],
        timeout=60,
    )
    if df.empty:
        return []
    return [int(month) for month in pd.to_numeric(df["Thang"], errors="coerce").dropna().tolist()]


def build_delivery_monthly_comparison_sql(office_code: str) -> list[dict]:
    df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT Thang,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage,
               COUNT(DISTINCT employee_name) AS employee_count,
               COUNT(DISTINCT route_code) AS route_count
        FROM ops.delivery_detail
        WHERE {delivery_sql_where(office_code, positive_only=True)}
        GROUP BY Thang
        ORDER BY Thang;
        """,
        ["Thang", "item_total", "total_weight_kg", "total_wage", "employee_count", "route_count"],
        timeout=120,
    )
    if df.empty:
        return []
    for column in ["Thang", "item_total", "employee_count", "route_count"]:
        df[column] = to_int_series(df[column])
    for column in ["total_weight_kg", "total_wage"]:
        df[column] = to_float_series(df[column])
    df["item_change_pct"] = df["item_total"].pct_change().fillna(0) * 100
    df["wage_change_pct"] = df["total_wage"].pct_change().fillna(0) * 100
    df["total_weight_kg"] = df["total_weight_kg"].round(3)
    df["total_wage"] = df["total_wage"].round(2)
    df["item_change_pct"] = df["item_change_pct"].round(1)
    df["wage_change_pct"] = df["wage_change_pct"].round(1)
    return df.to_dict(orient="records")


def delivery_months_for_office(office_code: str) -> list[int]:
    if warehouse_ready():
        return delivery_months_for_office_sql(office_code)
    data = delivery_data(office_code=office_code)
    if data.empty:
        return []
    return sorted(int(month) for month in data["Thang"].dropna().unique().tolist() if int(month) > 0)


def build_delivery_monthly_comparison(office_code: str) -> list[dict]:
    if warehouse_ready():
        return build_delivery_monthly_comparison_sql(office_code)
    data = delivery_data(office_code=office_code)
    if data.empty:
        return []
    positive = data[data["quantity"] > 0].copy()
    if positive.empty:
        return []
    grouped = (
        positive.groupby("Thang", as_index=False)
        .agg(
            item_total=("LadingCode", "count"),
            total_weight_kg=("weight_kg", "sum"),
            total_wage=("delivery_wage", "sum"),
            employee_count=("employee_name", "nunique"),
            route_count=("route_code", "nunique"),
        )
        .sort_values("Thang")
    )
    grouped["item_change_pct"] = grouped["item_total"].pct_change().fillna(0) * 100
    grouped["wage_change_pct"] = grouped["total_wage"].pct_change().fillna(0) * 100
    grouped["total_weight_kg"] = grouped["total_weight_kg"].round(3)
    grouped["total_wage"] = grouped["total_wage"].round(2)
    grouped["item_change_pct"] = grouped["item_change_pct"].round(1)
    grouped["wage_change_pct"] = grouped["wage_change_pct"].round(1)
    return grouped.to_dict(orient="records")
