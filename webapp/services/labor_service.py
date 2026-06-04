from __future__ import annotations

import re
import time

import pandas as pd

from ..config import LABOR_FILE, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..offices import BUSINESS_OFFICES
from ..utils.cache import CACHE_TTL_SECONDS, LABOR_CACHE
from ..utils.dataframe import clean_cell_text, clean_phone_text, normalize_text


LABOR_PROCESS_BY_TITLE_CODE = {
    "236": "Khai thac",
    "238": "Van chuyen",
    "1551": "Thu gom",
    "234": "Phat",
    "1527": "Phat",
    "1529": "Phat",
    "1553": "XLNV/PHBC",
    "1550": "XLNV/PHBC",
    "1426": "XLNV/PHBC",
}


def labor_office_aliases() -> dict[str, list[str]]:
    aliases: dict[str, list[str]] = {}
    for code, meta in BUSINESS_OFFICES.items():
        values = [meta["name"], *meta.get("collection_aliases", []), *meta.get("transport_aliases", [])]
        if code == "530100":
            values.extend(
                [
                    "Buu cuc Khai thac",
                    "Buu cuc Khai thac cap 1 Hue",
                    "Trung tam khai thac Hue",
                    "KTC1 Hue 1",
                ]
            )
        aliases[code] = list(dict.fromkeys(values))
    return aliases


def resolve_business_office_by_name(office_name: str) -> dict | None:
    office_norm = normalize_text(office_name)
    if not office_norm or office_norm in {"#ref!", "ref"}:
        return None
    for code, alias_values in labor_office_aliases().items():
        for alias in alias_values:
            alias_norm = normalize_text(alias)
            if office_norm == alias_norm or office_norm in alias_norm or alias_norm in office_norm:
                return BUSINESS_OFFICES[code]
    return None


def guess_labor_process(job_title: str) -> str:
    text = clean_cell_text(job_title)
    title_norm = normalize_text(text)
    matched = re.match(r"^(\d+)", text)
    if matched and matched.group(1) in LABOR_PROCESS_BY_TITLE_CODE:
        return LABOR_PROCESS_BY_TITLE_CODE[matched.group(1)]
    if "khai thac" in title_norm:
        return "Khai thac"
    if "van chuyen" in title_norm:
        return "Van chuyen"
    if "thu gom" in title_norm:
        return "Thu gom"
    if "phat" in title_norm or "buu ta" in title_norm:
        return "Phat"
    if "phbc" in title_norm or "xu ly" in title_norm:
        return "XLNV/PHBC"
    return "Chua phan loai"


def labor_employee_key(employee_code: str, employee_name: str, office_code: str) -> str:
    code = normalize_hrm_code(employee_code)
    if code:
        return f"HRM::{code}"
    return f"NAME::{office_code}::{normalize_text(employee_name)}"


def normalize_hrm_code(value) -> str:
    text = clean_cell_text(value).removesuffix(".0").strip()
    if not text or text.lower() in {"null", "none", "nan"}:
        return ""
    digits = re.sub(r"\D", "", text)
    if digits:
        return digits[-8:].zfill(8)
    return text.upper()


def normalize_postman_code(value) -> str:
    text = clean_cell_text(value).removesuffix(".0").strip()
    if not text or text.lower() in {"null", "none", "nan"}:
        return ""
    return re.sub(r"\s+", "", text).upper()


def cached_labor_directory() -> dict:
    key = "labor_directory"
    now = time.time()
    if warehouse_ready():
        cached = LABOR_CACHE.get(key)
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == signature:
            return cached[1]
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT employee_key, office_code, office_name, employee_code, employee_name, phone, job_title, contract_type, process_guess, is_mapped
            FROM meta.labor_directory
            ORDER BY office_name, employee_name, employee_code;
            """,
            ["employee_key", "office_code", "office_name", "employee_code", "employee_name", "phone", "job_title", "contract_type", "process_guess", "is_mapped"],
            timeout=60,
        )
        if not frame.empty:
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
        if frame.empty:
            office_rows = []
        else:
            office_rows = (
                frame.groupby(["office_code", "office_name"], dropna=False, as_index=False)
                .agg(labor_count=("employee_key", "nunique"), mapped_count=("is_mapped", "sum"))
                .sort_values(["office_name", "office_code"])
                .to_dict(orient="records")
            )
        payload = {"_mtime": signature, "rows": rows, "offices": office_rows, "source": "warehouse"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    file_mtime = LABOR_FILE.stat().st_mtime if LABOR_FILE.exists() else 0.0
    cached = LABOR_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == file_mtime:
        return cached[1]

    if not LABOR_FILE.exists():
        payload = {"_mtime": file_mtime, "rows": [], "offices": [], "error": f"Khong tim thay file lao dong: {LABOR_FILE}"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    raw = pd.read_excel(LABOR_FILE).dropna(how="all")
    if raw.empty:
        payload = {"_mtime": file_mtime, "rows": [], "offices": [], "error": "File lao dong khong co du lieu"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    columns = list(raw.columns)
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
    if offices_df.empty:
        office_rows: list[dict] = []
    else:
        office_rows = (
            offices_df.groupby(["office_code", "office_name"], dropna=False, as_index=False)
            .agg(labor_count=("employee_key", "nunique"), mapped_count=("is_mapped", "sum"))
            .sort_values(["office_name", "office_code"])
            .to_dict(orient="records")
        )

    payload = {"_mtime": file_mtime, "rows": rows, "offices": office_rows, "source_columns": [str(col) for col in columns]}
    LABOR_CACHE[key] = (now, payload)
    return payload


def apply_labor_identity_crosswalk(frame: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or frame.empty or not {"office_code", "employee_hrm", "employee_name"}.issubset(frame.columns):
        return frame
    labor_rows = cached_labor_directory().get("rows", [])
    if not labor_rows:
        return frame
    labor = pd.DataFrame(labor_rows)
    if labor.empty or not {"office_code", "employee_code", "employee_name"}.issubset(labor.columns):
        return frame
    labor["office_code"] = labor["office_code"].astype(str)
    labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
    labor["name_norm"] = labor["employee_name"].map(normalize_text)
    unique_labor = (
        labor[labor["employee_code"].ne("") & labor["name_norm"].ne("")].drop_duplicates(["office_code", "name_norm"], keep=False)[["office_code", "name_norm", "employee_code", "employee_name"]].rename(
            columns={"employee_code": "employee_hrm_labor", "employee_name": "employee_name_labor"}
        )
    )
    if unique_labor.empty:
        return frame
    result = frame.copy()
    result["office_code"] = result["office_code"].astype(str)
    result["employee_hrm"] = result["employee_hrm"].map(normalize_hrm_code)
    result["postman_code"] = result["postman_code"].map(normalize_postman_code) if "postman_code" in result.columns else ""
    result["name_norm"] = result["employee_name"].map(normalize_text)
    result = result.merge(unique_labor, on=["office_code", "name_norm"], how="left")
    has_labor = result["employee_hrm_labor"].fillna("").ne("")
    result.loc[has_labor, "employee_hrm"] = result.loc[has_labor, "employee_hrm_labor"]
    result.loc[has_labor & result["employee_name_labor"].fillna("").ne(""), "employee_name"] = result.loc[
        has_labor & result["employee_name_labor"].fillna("").ne(""), "employee_name_labor"
    ]
    return result.drop(columns=["name_norm", "employee_hrm_labor", "employee_name_labor"], errors="ignore")


def apply_labor_identity_crosswalk_to_transport(frame: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or frame.empty or not {"DonVi", "TenLaiXe", "MaHRM"}.issubset(frame.columns):
        return frame
    labor_rows = cached_labor_directory().get("rows", [])
    if not labor_rows:
        result = frame.copy()
        result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
        return result
    labor = pd.DataFrame(labor_rows)
    if labor.empty or not {"office_code", "employee_code", "employee_name"}.issubset(labor.columns):
        result = frame.copy()
        result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
        return result

    labor["office_code"] = labor["office_code"].astype(str)
    labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
    labor["name_norm"] = labor["employee_name"].map(normalize_text)
    unique_labor = (
        labor[labor["employee_code"].ne("") & labor["name_norm"].ne("")].drop_duplicates(["office_code", "name_norm"], keep=False)[["office_code", "name_norm", "employee_code", "employee_name"]].rename(
            columns={"employee_code": "MaHRM_labor", "employee_name": "TenLaiXe_labor"}
        )
    )
    if unique_labor.empty:
        result = frame.copy()
        result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
        return result

    result = frame.copy()
    result["MaHRM_raw_digits"] = result["MaHRM"].map(lambda value: re.sub(r"\D", "", clean_cell_text(value)))
    result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
    result["office_code"] = result["DonVi"].map(lambda value: (resolve_business_office_by_name(value) or {}).get("code", ""))
    result["name_norm"] = result["TenLaiXe"].map(normalize_text)
    result = result.merge(unique_labor, on=["office_code", "name_norm"], how="left")
    has_labor = result["MaHRM_labor"].fillna("").ne("")
    result.loc[has_labor, "MaHRM"] = result.loc[has_labor, "MaHRM_labor"]
    result.loc[has_labor & result["TenLaiXe_labor"].fillna("").ne(""), "TenLaiXe"] = result.loc[
        has_labor & result["TenLaiXe_labor"].fillna("").ne(""), "TenLaiXe_labor"
    ]

    labor_by_office = {
        office_code: group[["employee_code", "employee_name"]].drop_duplicates().to_dict(orient="records")
        for office_code, group in labor[labor["employee_code"].ne("")].groupby("office_code")
    }
    unresolved = result["MaHRM_labor"].fillna("").eq("") & result["MaHRM_raw_digits"].str.len().between(5, 7)
    for idx, row in result[unresolved].iterrows():
        raw_digits = row.get("MaHRM_raw_digits", "")
        candidates = [
            item
            for item in labor_by_office.get(str(row.get("office_code", "")), [])
            if item["employee_code"].startswith(raw_digits) or item["employee_code"].endswith(raw_digits)
        ]
        if len(candidates) == 1:
            result.at[idx, "MaHRM"] = candidates[0]["employee_code"]
            result.at[idx, "TenLaiXe"] = candidates[0]["employee_name"]

    return result.drop(columns=["office_code", "name_norm", "MaHRM_labor", "TenLaiXe_labor", "MaHRM_raw_digits"], errors="ignore")
