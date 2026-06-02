from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.main import (  # noqa: E402
    OFFICES,
    WAREHOUSE_DB_NAME,
    fetch_item_detail_source_window,
    fetch_transit_route_source,
    fetch_transit_service_source_window,
    month_window,
)


def connect():
    import pyodbc

    return pyodbc.connect(f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE={WAREHOUSE_DB_NAME};Trusted_Connection=yes;")


def load_table_month(table: str, frame: pd.DataFrame, where_sql: str, params: list) -> int:
    with connect() as cn:
        cur = cn.cursor()
        cur.execute(f"DELETE FROM {table} WHERE {where_sql}", params)
        if frame.empty:
            cn.commit()
            return 0
        cur.fast_executemany = True
        cols = list(frame.columns)
        placeholders = ",".join(["?"] * len(cols))
        cur.executemany(
            f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})",
            frame.values.tolist(),
        )
        cn.commit()
        return int(len(frame))


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh khai thac + qua giang tu SQL nguon vao warehouse theo thang.")
    parser.add_argument("--month", type=int, required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--offices", nargs="+", required=True, help="Danh sach office code (vd 530100 535470)")
    args = parser.parse_args()

    start, end = month_window(args.month)
    start_dt = datetime(start.year, start.month, start.day, 0, 0, 0)
    end_dt = datetime(end.year, end.month, end.day, 0, 0, 0)

    prod_rows: list[pd.DataFrame] = []
    transit_rows: list[pd.DataFrame] = []
    route_rows: list[pd.DataFrame] = []

    for code in args.offices:
        office = OFFICES.get(str(code))
        if not office:
            raise RuntimeError(f"Khong tim thay office config cho {code}")
        print(f"Fetching source SQL for {code} {args.month:02d}/{args.year} ...")
        prod = fetch_item_detail_source_window(office, start_dt, end_dt)
        transit = fetch_transit_service_source_window(office, start_dt, end_dt)
        route = fetch_transit_route_source(office, start, end)

        if not prod.empty:
            prod = prod.copy()
            prod["office_code"] = office.code
            prod["office_name"] = office.name
            prod_rows.append(prod[["office_code", "office_name", "Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"]])
        if not transit.empty:
            transit = transit.copy()
            transit["office_code"] = office.code
            transit["office_name"] = office.name
            transit_rows.append(
                transit[["office_code", "office_name", "Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]]
            )
        if not route.empty:
            route = route.copy()
            route["office_code"] = office.code
            route["office_name"] = office.name
            route_rows.append(
                route[["office_code", "office_name", "Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "Tuyen"]]
            )

    prod_all = pd.concat(prod_rows, ignore_index=True) if prod_rows else pd.DataFrame(
        columns=["office_code", "office_name", "Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"]
    )
    transit_all = pd.concat(transit_rows, ignore_index=True) if transit_rows else pd.DataFrame(
        columns=["office_code", "office_name", "Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]
    )
    route_all = pd.concat(route_rows, ignore_index=True) if route_rows else pd.DataFrame(
        columns=["office_code", "office_name", "Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "Tuyen"]
    )

    # Load back to warehouse: delete only selected offices + month/year.
    office_list = [str(code) for code in args.offices]
    in_params = ",".join(["?"] * len(office_list))
    where_common = f"Nam=? AND Thang=? AND office_code IN ({in_params})"
    params = [args.year, args.month, *office_list]

    prod_count = load_table_month("ops.production_item", prod_all, where_common, params)
    transit_count = load_table_month("ops.transit_service", transit_all, where_common, params)
    route_count = load_table_month("ops.transit_route", route_all, where_common, params)

    print(f"Loaded ops.production_item: {prod_count} rows")
    print(f"Loaded ops.transit_service: {transit_count} rows")
    print(f"Loaded ops.transit_route: {route_count} rows")


if __name__ == "__main__":
    main()

