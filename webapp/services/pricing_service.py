from __future__ import annotations

import time
from datetime import date

import pandas as pd

from ..config import PRICING_FILE, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..offices import OfficeConfig
from ..repositories.collection_repository import parse_collection_pricing_sheet
from ..utils.cache import CACHE_TTL_SECONDS, PRICING_CACHE
from ..utils.dataframe import normalize_text, safe_float


CURRENT_YEAR = date.today().year


def cached_pricing() -> dict:
    key = "pricing"
    now = time.time()
    if warehouse_ready():
        cached = PRICING_CACHE.get(key)
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == signature:
            return cached[1]
        khai_thac_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT unit_code, unit_name, rate_e, rate_r, rate_c, rate_u, rate_kt1, rate_phbc, rate_transit FROM meta.pricing_khaithac;",
            ["unit_code", "unit_name", "rate_e", "rate_r", "rate_c", "rate_u", "rate_kt1", "rate_phbc", "rate_transit"],
            timeout=60,
        )
        transport_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT vehicle_label, rate_value FROM meta.pricing_transport;",
            ["vehicle_label", "rate_value"],
            timeout=60,
        )
        xlnv_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT unit_name, rate_cod, rate_non_cod, rate_phbc FROM meta.pricing_xlnv;",
            ["unit_name", "rate_cod", "rate_non_cod", "rate_phbc"],
            timeout=60,
        )
        collection_pricing_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT office_group_key, vehicle_key, vehicle_label, weight_key, rate_value FROM meta.pricing_collection ORDER BY office_group_key, vehicle_key, weight_key;",
            ["office_group_key", "vehicle_key", "vehicle_label", "weight_key", "rate_value"],
            timeout=60,
        )
        rows = []
        for row in khai_thac_df.to_dict(orient="records"):
            rows.append(
                {
                    "unit_code": row.get("unit_code", ""),
                    "unit_name": row.get("unit_name", ""),
                    "E": float(row.get("rate_e") or 0.0),
                    "R": float(row.get("rate_r") or 0.0),
                    "C": float(row.get("rate_c") or 0.0),
                    "U": float(row.get("rate_u") or 0.0),
                    "KT1": float(row.get("rate_kt1") or 0.0),
                    "PHBC": float(row.get("rate_phbc") or 0.0),
                    "TRANSIT": float(row.get("rate_transit") or 0.0),
                }
            )
        collection_rows = collection_pricing_df.to_dict(orient="records") if not collection_pricing_df.empty else []
        if not collection_rows and PRICING_FILE.exists():
            try:
                workbook = pd.ExcelFile(PRICING_FILE)
                thu_gom_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "thu gom"), None)
                if thu_gom_sheet:
                    raw_collect = pd.read_excel(PRICING_FILE, sheet_name=thu_gom_sheet, header=None).fillna("")
                    collection_rows = parse_collection_pricing_sheet(raw_collect)
            except Exception:
                collection_rows = []

        pricing_payload = {
            "_mtime": signature,
            "file": WAREHOUSE_DB_NAME,
            "rows": rows,
            "sheets": ["warehouse"],
            "collection_rows": collection_rows,
            "transport_rows": [{"vehicle": row.get("vehicle_label", ""), "rate": float(row.get("rate_value") or 0.0)} for row in transport_df.to_dict(orient="records")],
            "xlnv_rows": [{"unit_name": row.get("unit_name", ""), "cod": float(row.get("rate_cod") or 0.0), "non_cod": float(row.get("rate_non_cod") or 0.0), "phbc": float(row.get("rate_phbc") or 0.0)} for row in xlnv_df.to_dict(orient="records")],
            "source": "warehouse",
        }
        PRICING_CACHE[key] = (now, pricing_payload)
        return pricing_payload

    cached = PRICING_CACHE.get(key)
    file_mtime = PRICING_FILE.stat().st_mtime if PRICING_FILE.exists() else 0.0
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == file_mtime:
        return cached[1]

    if not PRICING_FILE.exists():
        PRICING_CACHE[key] = (now, {"_mtime": file_mtime, "error": f"Khong tim thay file don gia: {PRICING_FILE}"})
        return PRICING_CACHE[key][1]

    workbook = pd.ExcelFile(PRICING_FILE)
    raw = pd.read_excel(PRICING_FILE, sheet_name=workbook.sheet_names[0], header=None)
    header_idx = None
    for idx in range(min(len(raw), 30)):
        row = raw.iloc[idx].astype(str).tolist()
        if any(normalize_text(cell) == "ma bc" for cell in row):
            header_idx = idx
            break
    if header_idx is None or header_idx + 2 >= len(raw):
        PRICING_CACHE[key] = (now, {"_mtime": file_mtime, "error": "Khong nhan dien duoc dong tieu de 'Ma BC' trong file don gia"})
        return PRICING_CACHE[key][1]

    service_row = raw.iloc[header_idx + 1].tolist()
    service_cols: dict[int, str] = {}
    for col_idx, cell in enumerate(service_row):
        label = normalize_text(cell)
        if label in {"e", "r", "c", "u", "kt1", "phbc"}:
            service_cols[col_idx] = label.upper()
        elif "qua giang" in label or label == "qua giang":
            service_cols[col_idx] = "TRANSIT"

    rows = []
    for idx in range(header_idx + 2, len(raw)):
        ma_bc = raw.iat[idx, 1] if raw.shape[1] > 1 else None
        don_vi = raw.iat[idx, 2] if raw.shape[1] > 2 else ""
        if pd.isna(ma_bc) and pd.isna(don_vi):
            continue
        if str(ma_bc).strip() == "" and str(don_vi).strip() == "":
            continue

        record = {"unit_code": str(ma_bc).strip(), "unit_name": str(don_vi).strip()}
        for col_idx, key_name in service_cols.items():
            try:
                value = raw.iat[idx, col_idx]
            except Exception:
                value = None
            numeric = pd.to_numeric(value, errors="coerce")
            if pd.isna(numeric):
                numeric = 0.0
            record[key_name] = float(numeric)
        rows.append(record)

    pricing_payload = {
        "_mtime": file_mtime,
        "file": str(PRICING_FILE),
        "rows": rows,
        "sheets": workbook.sheet_names,
    }

    thu_gom_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "thu gom"), None)
    if thu_gom_sheet:
        raw_collect = pd.read_excel(PRICING_FILE, sheet_name=thu_gom_sheet, header=None).fillna("")
        pricing_payload["collection_rows"] = parse_collection_pricing_sheet(raw_collect)

    van_chuyen_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "van chuyen"), None)
    if van_chuyen_sheet:
        raw_transport = pd.read_excel(PRICING_FILE, sheet_name=van_chuyen_sheet, header=0).fillna("")
        transport_rows = []
        for _, row in raw_transport.iterrows():
            vehicle = str(row.iloc[1]).strip() if len(row) > 1 else ""
            rate = pd.to_numeric(row.iloc[2], errors="coerce") if len(row) > 2 else None
            if vehicle and not pd.isna(rate):
                transport_rows.append({"vehicle": vehicle, "rate": float(rate)})
        pricing_payload["transport_rows"] = transport_rows

    xlnv_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "xlnv"), None)
    if xlnv_sheet:
        raw_xlnv = pd.read_excel(PRICING_FILE, sheet_name=xlnv_sheet, header=0).fillna("")
        xlnv_rows = []
        for _, row in raw_xlnv.iterrows():
            unit_name = str(row.iloc[1]).strip() if len(row) > 1 else ""
            if not unit_name:
                continue
            xlnv_rows.append(
                {
                    "unit_name": unit_name,
                    "cod": safe_float(row.iloc[2]) if len(row) > 2 else 0.0,
                    "non_cod": safe_float(row.iloc[3]) if len(row) > 3 else 0.0,
                    "phbc": safe_float(row.iloc[4]) if len(row) > 4 else 0.0,
                }
            )
        pricing_payload["xlnv_rows"] = xlnv_rows

    PRICING_CACHE[key] = (now, pricing_payload)
    return PRICING_CACHE[key][1]


def pricing_for_office(office: OfficeConfig, pricing: dict) -> dict[str, float]:
    rows = pricing.get("rows") or []
    if not rows:
        return {}

    office_key = normalize_text(office.name)
    best = None
    for row in rows:
        name = normalize_text(row.get("unit_name", ""))
        if not name:
            continue
        if ("huong tra" in office_key and "huong tra" in name) or ("hue" in office_key and "hue" in name):
            best = row
            break

    if not best:
        if len(rows) == 2:
            best = rows[0] if office.code == "530100" else rows[1]
        else:
            best = rows[0]

    result = {}
    for key in ["E", "R", "C", "KT1", "U", "PHBC", "TRANSIT"]:
        if key in best:
            result[key] = float(best.get(key) or 0.0)
    return result
