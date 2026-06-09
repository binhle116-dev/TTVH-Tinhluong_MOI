from __future__ import annotations

import pandas as pd

from ..config import WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..utils.office_names import normalize_office_name


WAREHOUSE_STATUS_COLUMNS = ["office_code", "office_name", "process_name", "source_type", "dataset_name", "Thang", "row_count"]
WAREHOUSE_AUDIT_COLUMNS = ["dataset_name", "loaded_at"]


def normalize_month_list(values) -> list[int]:
    months: list[int] = []
    for value in values or []:
        try:
            month = int(value)
        except (TypeError, ValueError):
            continue
        if 1 <= month <= 12 and month not in months:
            months.append(month)
    return sorted(months)


def data_status_row(
    office_code: str,
    office_name: str,
    process_name: str,
    source_type: str,
    available_months=None,
    row_count=None,
    last_loaded_at: str | None = None,
    status: str | None = None,
    message: str | None = None,
) -> dict:
    months = normalize_month_list(available_months)
    computed_status = status or ("OK" if months or (row_count and int(row_count) > 0) else "WARN")
    computed_message = message or ("Co du lieu" if computed_status == "OK" else "Chua thay du lieu")
    return {
        "office_code": str(office_code),
        "office_name": normalize_office_name(str(office_code), office_name),
        "process_name": process_name,
        "source_type": source_type,
        "available_months": months,
        "latest_month": months[-1] if months else None,
        "row_count": int(row_count) if row_count not in (None, "") else None,
        "last_loaded_at": last_loaded_at or None,
        "status": computed_status,
        "message": computed_message,
    }


def warehouse_data_status_frame() -> pd.DataFrame:
    return run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT office_code, office_name, process_name, source_type, dataset_name, Thang, COUNT(*) AS row_count
        FROM (
            SELECT office_code, office_name, N'Khai thac' AS process_name, 'warehouse' AS source_type, 'ops.production_item' AS dataset_name, Thang
            FROM ops.production_item
            UNION ALL
            SELECT office_code, office_name, N'Qua giang' AS process_name, 'warehouse' AS source_type, 'ops.transit_service' AS dataset_name, Thang
            FROM ops.transit_service
            UNION ALL
            SELECT office_code, office_name, N'Phat' AS process_name, 'warehouse' AS source_type, 'ops.delivery_detail' AS dataset_name, Thang
            FROM ops.delivery_detail
            UNION ALL
            SELECT office_code, office_name, N'Phat SLP' AS process_name, 'warehouse' AS source_type, 'ops.delivery_slp_detail' AS dataset_name, Thang
            FROM ops.delivery_slp_detail
            UNION ALL
            SELECT office_code, office_name, process_name, 'warehouse' AS source_type, 'mart.process_wage_month' AS dataset_name, Thang
            FROM mart.process_wage_month
            UNION ALL
            SELECT office_code, office_name, N'Lao dong' AS process_name, 'warehouse' AS source_type, 'meta.labor_directory' AS dataset_name, NULL AS Thang
            FROM meta.labor_directory
        ) src
        GROUP BY office_code, office_name, process_name, source_type, dataset_name, Thang;
        """,
        WAREHOUSE_STATUS_COLUMNS,
        timeout=60,
    )


def warehouse_load_audit_frame() -> pd.DataFrame:
    return run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT dataset_name, CONVERT(varchar(30), MAX(loaded_at), 126) AS loaded_at
        FROM meta.load_audit
        GROUP BY dataset_name;
        """,
        WAREHOUSE_AUDIT_COLUMNS,
        timeout=30,
    )


def warehouse_load_audit_map() -> dict[str, str]:
    audit = warehouse_load_audit_frame()
    if audit.empty:
        return {}
    return {str(row["dataset_name"]): str(row["loaded_at"]) for _, row in audit.iterrows()}


def warehouse_status_rows(allowed_codes: list[str]) -> list[dict]:
    if not warehouse_ready():
        return []
    allowed = {str(code) for code in allowed_codes}
    df = warehouse_data_status_frame()
    if df.empty:
        return []

    audit_map = warehouse_load_audit_map()
    rows = []
    grouped = df.groupby(["office_code", "office_name", "process_name", "source_type", "dataset_name"], dropna=False)
    for (office_code, office_name, process_name, source_type, dataset_name), group in grouped:
        code = str(office_code)
        if code not in allowed:
            continue
        row_count = pd.to_numeric(group["row_count"], errors="coerce").fillna(0).sum()
        rows.append(
            data_status_row(
                code,
                normalize_office_name(code, str(office_name)),
                str(process_name),
                str(source_type),
                group["Thang"].tolist(),
                int(row_count),
                audit_map.get(str(dataset_name)),
                "OK" if row_count else "WARN",
                "Warehouse co du lieu" if row_count else "Warehouse chua co dong du lieu",
            )
        )
    return rows
