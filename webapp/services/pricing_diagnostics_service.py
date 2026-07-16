from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from ..config import PRICING_FILE, ROOT_DIR, WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..offices import BUSINESS_OFFICES, OFFICES
from .pricing_service import cached_pricing, pricing_for_office


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _safe_relative_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT_DIR.resolve()))
    except Exception:
        return path.name


def _table_exists(table_name: str) -> bool:
    schema_name, object_name = table_name.split(".", 1)
    try:
        probe = run_local_sql(
            WAREHOUSE_DB_NAME,
            f"""
            SELECT TOP 1 1 AS exists_flag
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_SCHEMA = N'{schema_name}'
              AND TABLE_NAME = N'{object_name}';
            """,
            ["exists_flag"],
            timeout=30,
        )
        return not probe.empty
    except HTTPException:
        return False


def _pricing_table_rows() -> list[dict[str, Any]]:
    try:
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT
                unit_code,
                unit_name,
                rate_e,
                rate_r,
                rate_c,
                rate_u,
                rate_kt1,
                rate_phbc,
                rate_transit
            FROM meta.pricing_khaithac
            ORDER BY unit_code, unit_name;
            """,
            ["unit_code", "unit_name", "rate_e", "rate_r", "rate_c", "rate_u", "rate_kt1", "rate_phbc", "rate_transit"],
            timeout=60,
        )
    except HTTPException:
        return []
    rows: list[dict[str, Any]] = []
    for row in frame.to_dict(orient="records"):
        rows.append(
            {
                "unit_code": str(row.get("unit_code") or "").strip(),
                "unit_name": str(row.get("unit_name") or "").strip(),
                "rate_e": float(row.get("rate_e") or 0.0),
                "rate_r": float(row.get("rate_r") or 0.0),
                "rate_c": float(row.get("rate_c") or 0.0),
                "rate_u": float(row.get("rate_u") or 0.0),
                "rate_kt1": float(row.get("rate_kt1") or 0.0),
                "rate_phbc": float(row.get("rate_phbc") or 0.0),
                "rate_transit": float(row.get("rate_transit") or 0.0),
            }
        )
    return rows


def _source_candidates() -> list[dict[str, Any]]:
    return [
        {
            "kind": "warehouse_table",
            "name": "meta.pricing_khaithac",
            "exists": _table_exists("meta.pricing_khaithac") if warehouse_ready() else False,
        },
        {
            "kind": "configured_file",
            "name": "PRICING_FILE",
            "exists": PRICING_FILE.exists(),
            "path": _safe_relative_path(PRICING_FILE),
        },
    ]


def _sample_rows(rows: list[dict[str, Any]], limit: int = 5) -> list[dict[str, Any]]:
    return rows[:limit]


def _count_nonzero_value_rows(rows: list[dict[str, Any]]) -> tuple[int, int]:
    zero_count = 0
    nonzero_count = 0
    for row in rows:
        numeric_values = [
            float(row.get("rate_e", row.get("E", 0.0)) or 0.0),
            float(row.get("rate_r", row.get("R", 0.0)) or 0.0),
            float(row.get("rate_c", row.get("C", 0.0)) or 0.0),
            float(row.get("rate_u", row.get("U", 0.0)) or 0.0),
            float(row.get("rate_kt1", row.get("KT1", 0.0)) or 0.0),
            float(row.get("rate_phbc", row.get("PHBC", 0.0)) or 0.0),
            float(row.get("rate_transit", row.get("TRANSIT", 0.0)) or 0.0),
        ]
        if any(value != 0.0 for value in numeric_values):
            nonzero_count += 1
        else:
            zero_count += 1
    return zero_count, nonzero_count


def _pricing_status(
    *,
    warehouse_enabled: bool,
    pricing_table_exists: bool,
    pricing_row_count: int,
    pricing_for_office_count: int,
    nonzero_unit_price_count: int,
    file_exists: bool,
    file_error: bool,
) -> str:
    if warehouse_enabled and not pricing_table_exists:
        return "TABLE_MISSING"
    if pricing_row_count == 0:
        return "TABLE_EMPTY"
    if file_error:
        return "SOURCE_MAPPING_ERROR"
    if not file_exists and not warehouse_enabled:
        return "SOURCE_FILE_MISSING"
    if pricing_for_office_count == 0:
        return "OFFICE_MISSING"
    if nonzero_unit_price_count == 0:
        return "ONLY_ZERO_UNIT_PRICE"
    return "OK"


def build_pricing_diagnostics(office_code: str = "530100") -> dict[str, Any]:
    warehouse_enabled = bool(warehouse_ready())
    pricing_payload = cached_pricing()
    table_exists = _table_exists("meta.pricing_khaithac") if warehouse_enabled else False
    warehouse_rows = _pricing_table_rows() if table_exists else []
    effective_rows = pricing_payload.get("rows") or []
    zero_count, nonzero_count = _count_nonzero_value_rows(effective_rows)

    office_meta = BUSINESS_OFFICES.get(office_code, {})
    office_obj = OFFICES.get(office_meta.get("sql_code") or office_code) or OFFICES.get(office_code)
    office_prices = pricing_for_office(office_obj, pricing_payload) if office_obj is not None else {}

    office_codes = {
        str(row.get("unit_code") or "").strip()
        for row in effective_rows
        if str(row.get("unit_code") or "").strip()
    }
    process_names = set()
    for row in effective_rows:
        for key in ("E", "R", "C", "U", "KT1", "PHBC", "TRANSIT"):
            if key in row:
                process_names.add(key)

    warnings = list(pricing_payload.get("warnings") or [])
    if warehouse_enabled and table_exists and not warehouse_rows:
        warnings.append("meta.pricing_khaithac ton tai nhung dang rong.")
    if warehouse_enabled and table_exists and not warehouse_rows and effective_rows:
        warnings.append("Dang su dung fallback PRICING_FILE cho pricing khai thac; warehouse chua duoc nap lai.")
    if not office_prices and effective_rows:
        warnings.append(f"Khong tim thay pricing mapping cho office {office_code}.")
    if effective_rows and nonzero_count == 0:
        warnings.append("Tat ca pricing rows hien tai deu co don gia = 0.")

    file_exists = PRICING_FILE.exists()
    file_error = pricing_payload.get("pricing_source_status") == "SOURCE_MAPPING_ERROR"
    status = _pricing_status(
        warehouse_enabled=warehouse_enabled,
        pricing_table_exists=table_exists,
        pricing_row_count=len(effective_rows),
        pricing_for_office_count=len(office_prices),
        nonzero_unit_price_count=nonzero_count,
        file_exists=file_exists,
        file_error=file_error,
    )

    return {
        "generated_at": _now_iso(),
        "office_code": office_code,
        "warehouse_enabled": warehouse_enabled,
        "pricing_table_exists": table_exists,
        "pricing_row_count": len(effective_rows),
        "warehouse_pricing_row_count": len(warehouse_rows),
        "pricing_office_count": len(office_codes),
        "pricing_process_count": len(process_names),
        "pricing_for_530100_count": len(office_prices) if office_code == "530100" else 0,
        "pricing_for_office_count": len(office_prices),
        "zero_unit_price_count": zero_count,
        "nonzero_unit_price_count": nonzero_count,
        "sample_pricing_rows": _sample_rows(effective_rows),
        "pricing_rows": effective_rows,
        "pricing_for_office": office_prices,
        "source_candidates": _source_candidates(),
        "warnings": warnings,
        "pricing_source_status": status,
        "pricing_payload_source": pricing_payload.get("source"),
        "pricing_payload_file": pricing_payload.get("file"),
        "official_source_found": file_exists,
        "official_source_relative_path": _safe_relative_path(PRICING_FILE),
    }
