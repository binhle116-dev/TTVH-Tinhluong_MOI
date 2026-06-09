from __future__ import annotations

import time
from collections.abc import Callable

import pandas as pd

from ..config import LABOR_FILE, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..utils.cache import CACHE_TTL_SECONDS, LABOR_CACHE
from ..utils.dataframe import clean_cell_text, clean_phone_text
from ..utils.office_names import normalize_office_name


def fetch_labor_directory_warehouse_frame() -> pd.DataFrame:
    return run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT employee_key, office_code, office_name, employee_code, employee_name, phone, job_title, contract_type, process_guess, is_mapped
        FROM meta.labor_directory
        ORDER BY office_name, employee_name, employee_code;
        """,
        ["employee_key", "office_code", "office_name", "employee_code", "employee_name", "phone", "job_title", "contract_type", "process_guess", "is_mapped"],
        timeout=60,
    )


def read_labor_source_frame() -> tuple[pd.DataFrame, list[str], float, str | None]:
    file_mtime = LABOR_FILE.stat().st_mtime if LABOR_FILE.exists() else 0.0
    if not LABOR_FILE.exists():
        return pd.DataFrame(), [], file_mtime, f"Khong tim thay file lao dong: {LABOR_FILE}"

    raw = pd.read_excel(LABOR_FILE).dropna(how="all")
    if raw.empty:
        return pd.DataFrame(), [str(col) for col in raw.columns], file_mtime, "File lao dong khong co du lieu"

    selected = pd.DataFrame(
        {
            "employee_code": raw.iloc[:, 1].fillna("").astype(str).str.strip(),
            "employee_name": raw.iloc[:, 2].fillna("").astype(str).str.strip(),
            "office_raw_name": raw.iloc[:, 3].fillna("").astype(str).str.strip(),
            "phone": raw.iloc[:, 4].fillna("").astype(str).str.strip(),
            "job_title": raw.iloc[:, 5].fillna("").astype(str).str.strip(),
            "contract_type": raw.iloc[:, 8].fillna("").astype(str).str.strip(),
        }
    )
    return selected, [str(col) for col in raw.columns], file_mtime, None


def cached_labor_directory(
    *,
    normalize_hrm_code: Callable[[object], str],
    labor_employee_key: Callable[[str, str, str], str],
    resolve_business_office_by_name: Callable[[str], dict | None],
    guess_labor_process: Callable[[str], str],
) -> dict:
    key = "labor_directory"
    now = time.time()
    if warehouse_ready():
        cached = LABOR_CACHE.get(key)
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == signature:
            return cached[1]

        frame = fetch_labor_directory_warehouse_frame()
        if not frame.empty:
            frame["office_code"] = frame["office_code"].fillna("").astype(str).str.strip()
            frame["office_name"] = frame.apply(
                lambda row: normalize_office_name(row.get("office_code", ""), row.get("office_name", "")),
                axis=1,
            )
            frame["employee_code"] = frame["employee_code"].map(normalize_hrm_code)
            frame["employee_key"] = frame.apply(
                lambda row: labor_employee_key(row.get("employee_code", ""), row.get("employee_name", ""), row.get("office_code", "")),
                axis=1,
            )
            frame["is_mapped"] = frame["is_mapped"].astype(str).isin({"1", "True", "true"})
            frame = (
                frame.sort_values(["office_code", "employee_code", "employee_name"])
                .drop_duplicates(subset=["employee_key", "office_code"], keep="first")
                .reset_index(drop=True)
            )
        rows = frame.to_dict(orient="records") if not frame.empty else []
        office_rows = (
            frame.groupby(["office_code", "office_name"], dropna=False, as_index=False)
            .agg(labor_count=("employee_key", "nunique"), mapped_count=("is_mapped", "sum"))
            .sort_values(["office_name", "office_code"])
            .to_dict(orient="records")
            if not frame.empty
            else []
        )
        payload = {"_mtime": signature, "rows": rows, "offices": office_rows, "source": "warehouse"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    selected, source_columns, file_mtime, error = read_labor_source_frame()
    cached = LABOR_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == file_mtime:
        return cached[1]

    if error:
        payload = {"_mtime": file_mtime, "rows": [], "offices": [], "error": error}
        LABOR_CACHE[key] = (now, payload)
        return payload

    rows: list[dict] = []
    for row in selected.to_dict(orient="records"):
        if not row["employee_name"] and not row["employee_code"]:
            continue
        office_meta = resolve_business_office_by_name(row["office_raw_name"])
        office_code = office_meta["code"] if office_meta else ""
        office_name = office_meta["name"] if office_meta else clean_cell_text(row["office_raw_name"])
        rows.append(
            {
                "employee_key": labor_employee_key(row["employee_code"], row["employee_name"], office_code or "unknown"),
                "employee_code": normalize_hrm_code(row["employee_code"]),
                "employee_name": clean_cell_text(row["employee_name"]),
                "office_code": office_code,
                "office_name": office_name,
                "office_raw_name": clean_cell_text(row["office_raw_name"]),
                "phone": clean_phone_text(row["phone"]),
                "job_title": clean_cell_text(row["job_title"]),
                "contract_type": clean_cell_text(row["contract_type"]),
                "process_guess": guess_labor_process(row["job_title"]),
                "is_mapped": bool(office_code),
            }
        )

    offices_df = pd.DataFrame(rows)
    office_rows = (
        offices_df.groupby(["office_code", "office_name"], dropna=False, as_index=False)
        .agg(labor_count=("employee_key", "nunique"), mapped_count=("is_mapped", "sum"))
        .sort_values(["office_name", "office_code"])
        .to_dict(orient="records")
        if not offices_df.empty
        else []
    )

    payload = {"_mtime": file_mtime, "rows": rows, "offices": office_rows, "source_columns": source_columns}
    LABOR_CACHE[key] = (now, payload)
    return payload
