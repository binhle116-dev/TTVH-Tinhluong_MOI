from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.main import (  # noqa: E402
    WAREHOUSE_DB_NAME,
    read_collection_google_workbook,
)


def connect():
    import pyodbc

    return pyodbc.connect(f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE={WAREHOUSE_DB_NAME};Trusted_Connection=yes;")


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh du lieu Thu gom tu Google Sheet vao warehouse theo thang.")
    parser.add_argument("--month", type=int, required=True)
    parser.add_argument("--year", type=int, required=True)
    args = parser.parse_args()

    summary_df, detail_df, _, _, _ = read_collection_google_workbook()
    if detail_df is None or not isinstance(detail_df, pd.DataFrame) or detail_df.empty:
        raise RuntimeError("Khong doc duoc du lieu Thu gom tu Google Sheet.")

    detail_df = detail_df.copy()
    detail_df["Thang"] = pd.to_numeric(detail_df.get("Thang"), errors="coerce")
    detail_df["Nam"] = pd.to_numeric(detail_df.get("Nam"), errors="coerce")
    filtered = detail_df[(detail_df["Thang"] == args.month) & (detail_df["Nam"] == args.year)].copy()

    cols = [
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
    for c in cols:
        if c not in filtered.columns:
            filtered[c] = "" if c not in {"Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong", "Thang", "Nam"} else 0
    filtered = filtered[cols].copy()

    with connect() as cn:
        cur = cn.cursor()
        cur.execute("DELETE FROM ops.collection_detail WHERE Nam=? AND Thang=?", args.year, args.month)
        if not filtered.empty:
            cur.fast_executemany = True
            placeholders = ",".join(["?"] * len(cols))
            cur.executemany(
                f"INSERT INTO ops.collection_detail ({','.join(cols)}) VALUES ({placeholders})",
                filtered.values.tolist(),
            )
        cur.execute(
            "INSERT INTO meta.load_audit(dataset_name, row_count, note) VALUES (N'ops.collection_detail', ?, ?);",
            int(len(filtered)),
            f"refresh_collection_month.py {args.year}-{args.month:02d}",
        )
        cn.commit()

    print(f"Loaded ops.collection_detail {args.year}-{args.month:02d}: {len(filtered)} rows")


if __name__ == "__main__":
    main()

