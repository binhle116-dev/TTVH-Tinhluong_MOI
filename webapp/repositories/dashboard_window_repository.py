from __future__ import annotations

from datetime import datetime

import pandas as pd

from ..config import WAREHOUSE_DB_NAME
from ..db import run_local_sql, warehouse_ready
from ..offices import OfficeConfig
from ..repositories.source_sql_repository import (
    fetch_item_detail_source_window,
    fetch_transit_service_source_window,
    sql_date,
)
from ..services.filter_date_service import CURRENT_YEAR, SHIFT_ORDER
from ..utils.cache import cached_dataframe
from ..utils.dataframe import to_float_series, to_int_series


def fetch_item_detail_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    cache_key = ("item_detail_dt", office.code, start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds"))

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Loai, Ca, Ngay, Thang, Nam, Weight, SoLuong
                FROM ops.production_item
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start_dt.date())}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end_dt.date())}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, Loai, Weight;
                """,
                ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoLuong"] = to_int_series(frame["SoLuong"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        return fetch_item_detail_source_window(office, start_dt, end_dt)

    return cached_dataframe(cache_key, loader)


def fetch_transit_service_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    cache_key = ("transit_service_dt", office.code, start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds"))

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_service
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start_dt.date())}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end_dt.date())}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, ServiceCode;
                """,
                ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoTui"] = to_int_series(frame["SoTui"])
            frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
            frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        return fetch_transit_service_source_window(office, start_dt, end_dt)

    return cached_dataframe(cache_key, loader)
