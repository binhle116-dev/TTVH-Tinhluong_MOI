from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.main import (  # noqa: E402
    WAREHOUSE_DB_NAME,
    cached_labor_directory,
    normalize_hrm_code,
    normalize_postman_code,
    normalize_text,
    run_local_sql,
    warehouse_ready,
)


def clean_postman_code(value) -> str:
    return normalize_postman_code(value)


def load_delivery_identity_rows() -> pd.DataFrame:
    if not warehouse_ready():
        return pd.DataFrame()
    return run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT office_code, postman_code, employee_hrm, employee_name,
               COUNT(*) AS row_count,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN 1 ELSE 0 END) AS ptc_count
        FROM ops.delivery_detail
        WHERE ISNULL(postman_code, '') <> '' OR ISNULL(employee_hrm, '') <> '' OR ISNULL(employee_name, '') <> ''
        GROUP BY office_code, postman_code, employee_hrm, employee_name;
        """,
        ["office_code", "postman_code", "employee_hrm", "employee_name", "row_count", "ptc_count"],
        timeout=180,
    )


def main() -> None:
    delivery = load_delivery_identity_rows()
    if delivery.empty:
        print("DELIVERY: no data")
        return

    delivery["postman_code"] = delivery["postman_code"].map(clean_postman_code)
    delivery["employee_hrm"] = delivery["employee_hrm"].map(normalize_hrm_code)
    delivery["name_norm"] = delivery["employee_name"].map(normalize_text)

    labor = pd.DataFrame(cached_labor_directory().get("rows", []))
    if not labor.empty:
        labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
        labor["name_norm"] = labor["employee_name"].map(normalize_text)

    postman_multi_hrm = (
        delivery[delivery["postman_code"].ne("")]
        .groupby(["office_code", "postman_code"])
        .agg(
            hrms=("employee_hrm", lambda s: sorted(set(x for x in s if x))),
            names=("employee_name", lambda s: sorted(set(str(x) for x in s if str(x).strip()))[:5]),
            row_count=("row_count", "sum"),
            ptc_count=("ptc_count", "sum"),
        )
        .reset_index()
    )
    postman_multi_hrm = postman_multi_hrm[postman_multi_hrm["hrms"].map(len) > 1]

    hrm_multi_postman = (
        delivery[delivery["employee_hrm"].ne("")]
        .groupby(["office_code", "employee_hrm"])
        .agg(
            postman_codes=("postman_code", lambda s: sorted(set(x for x in s if x))),
            names=("employee_name", lambda s: sorted(set(str(x) for x in s if str(x).strip()))[:5]),
            row_count=("row_count", "sum"),
            ptc_count=("ptc_count", "sum"),
        )
        .reset_index()
    )
    hrm_multi_postman = hrm_multi_postman[hrm_multi_postman["postman_codes"].map(len) > 1]

    name_multi_hrm = (
        delivery[delivery["name_norm"].ne("")]
        .groupby(["office_code", "name_norm"])
        .agg(
            names=("employee_name", "first"),
            hrms=("employee_hrm", lambda s: sorted(set(x for x in s if x))),
            postman_codes=("postman_code", lambda s: sorted(set(x for x in s if x))),
            row_count=("row_count", "sum"),
            ptc_count=("ptc_count", "sum"),
        )
        .reset_index()
    )
    name_multi_hrm = name_multi_hrm[name_multi_hrm["hrms"].map(len) > 1]

    labor_mismatch = pd.DataFrame()
    if not labor.empty:
        merged = delivery.merge(
            labor[["office_code", "employee_code", "employee_name", "name_norm"]].rename(
                columns={"employee_code": "labor_hrm", "employee_name": "labor_name"}
            ),
            on=["office_code", "name_norm"],
            how="left",
        )
        labor_mismatch = merged[
            merged["labor_hrm"].fillna("").ne("")
            & merged["employee_hrm"].fillna("").ne("")
            & merged["labor_hrm"].ne(merged["employee_hrm"])
        ][["office_code", "employee_name", "postman_code", "employee_hrm", "labor_hrm", "row_count", "ptc_count"]]

    print(f"DELIVERY identity rows={len(delivery)}")
    print(f"postman_multi_hrm={len(postman_multi_hrm)}")
    print(f"hrm_multi_postman={len(hrm_multi_postman)}")
    print(f"name_multi_hrm={len(name_multi_hrm)}")
    print(f"labor_mismatch={len(labor_mismatch)}")

    if len(postman_multi_hrm):
        print("\nPOSTMAN -> multiple HRM")
        print(postman_multi_hrm.head(50).to_string(index=False))
    if len(hrm_multi_postman):
        print("\nHRM -> multiple postman_code")
        print(hrm_multi_postman.head(50).to_string(index=False))
    if len(name_multi_hrm):
        print("\nNAME -> multiple HRM")
        print(name_multi_hrm.head(50).to_string(index=False))
    if len(labor_mismatch):
        print("\nDELIVERY HRM differs from labor directory")
        print(labor_mismatch.head(50).to_string(index=False))


if __name__ == "__main__":
    main()
