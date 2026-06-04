from __future__ import annotations

from datetime import date, datetime, time as dtime

import pandas as pd

from ..config import WAREHOUSE_DB_NAME
from ..db import run_local_sql, run_sql, warehouse_ready
from ..offices import OfficeConfig
from ..utils.cache import cached_dataframe
from ..utils.dataframe import to_float_series, to_int_series
from .source_sql_repository import (
    fetch_item_detail_source_window,
    fetch_transit_route_source,
    sql_date,
)


SHIFT_ORDER = {"CA1": 1, "CA2": 2, "CA3": 3}
CURRENT_DATE = date.today()
CURRENT_YEAR = CURRENT_DATE.year


def month_window(month: int) -> tuple[date, date]:
    start = date(CURRENT_YEAR, month, 1)
    end = date(CURRENT_YEAR + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    return start, end


def analysis_window() -> tuple[date, date]:
    return date(CURRENT_YEAR, 1, 1), month_window(CURRENT_DATE.month)[1]


def fetch_item_detail(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    cache_key = ("item_detail", office.code, start.isoformat(), end.isoformat())

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Loai, Ca, Ngay, Thang, Nam, Weight, SoLuong
                FROM ops.production_item
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start)}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end)}'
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

        start_dt = datetime.combine(start, dtime.min)
        end_dt = datetime.combine(end, dtime.min)
        return fetch_item_detail_source_window(office, start_dt, end_dt)

    return cached_dataframe(cache_key, loader)


def fetch_transit_service(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    cache_key = ("transit_service", office.code, start.isoformat(), end.isoformat())

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_service
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start)}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end)}'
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

        sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_date(start)}'
      AND tp.TraceDate <  '{sql_date(end)}'
      AND tp.FromPOSCode <> '{office.pos_code}'
      AND tp.ToPOSCode   <> '{office.pos_code}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    ServiceCode;
"""
        frame = run_sql(
            office,
            sql,
            ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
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

    return cached_dataframe(cache_key, loader)


def fetch_transit_route(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    cache_key = ("transit_route", office.code, start.isoformat(), end.isoformat())

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, FromPOSCode, ToPOSCode, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_route
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start)}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end)}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, FromPOSCode, ToPOSCode, ServiceCode;
                """,
                ["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
                timeout=180,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort", "Tuyen"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoTui"] = to_int_series(frame["SoTui"])
            frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
            frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            frame["Tuyen"] = frame["FromPOSCode"].astype(str) + " -> " + frame["ToPOSCode"].astype(str)
            return frame

        return fetch_transit_route_source(office, start, end)

    return cached_dataframe(cache_key, loader)


def analysis_data(office: OfficeConfig) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    start, end = analysis_window()
    return (
        fetch_item_detail(office, start, end),
        fetch_transit_service(office, start, end),
        fetch_transit_route(office, start, end),
    )


def months_for_office(office: OfficeConfig) -> list[int]:
    item, transit, _ = analysis_data(office)
    months = sorted(set(item.get("Thang", pd.Series(dtype=int)).tolist()) | set(transit.get("Thang", pd.Series(dtype=int)).tolist()))
    return [int(month) for month in months if int(month) > 0]
