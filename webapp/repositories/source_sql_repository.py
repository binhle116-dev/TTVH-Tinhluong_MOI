from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from ..db import run_sql
from ..offices import OfficeConfig


SHIFT_ORDER = {"CA1": 1, "CA2": 2, "CA3": 3}
CURRENT_YEAR = date.today().year


def sql_date(value: date) -> str:
    return value.strftime("%Y-%m-%d")


def sql_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def to_int_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0).astype(int)


def to_float_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0.0).astype(float)


def office_machine_filter_sql(alias: str, office: OfficeConfig) -> str:
    if not office.exclude_machine:
        return ""
    return f"AND ISNULL({alias}.TransferMachine, '') <> '{office.exclude_machine}'"

def fetch_item_detail_source_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    sql = f"""
WITH TraceBase AS (
    SELECT
        t.ItemCode,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE WHEN CAST(t.TraceDate AS time) < '05:00:00' THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date)) ELSE CAST(t.TraceDate AS date) END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00' AND CAST(t.TraceDate AS time) < '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00' AND CAST(t.TraceDate AS time) < '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = '{office.pos_code}'
      {office_machine_filter_sql('t', office)}
      AND t.TraceDate >= '{sql_datetime(start_dt)}'
      AND t.TraceDate <  '{sql_datetime(end_dt)}'
),
TraceFiltered AS (
    SELECT ItemCode, NgayCa, Ca
    FROM TraceBase
    WHERE rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'
    UNION
    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        tf.Ca,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'
            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
SELECT
    Loai,
    Ca,
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Weight,
    SoLuong = COUNT(*)
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY Loai, Ca, DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Weight
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    Loai, Weight;
"""
    frame = run_sql(office, sql, ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"])
    if frame.empty:
        return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
    frame["Ngay"] = to_int_series(frame["Ngay"])
    frame["Thang"] = to_int_series(frame["Thang"])
    frame["Nam"] = to_int_series(frame["Nam"])
    frame["SoLuong"] = to_int_series(frame["SoLuong"])
    frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
    frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
    return frame

def fetch_transit_service_source_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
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
      AND tp.TraceDate >= '{sql_datetime(start_dt)}'
      AND tp.TraceDate <  '{sql_datetime(end_dt)}'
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
    frame = run_sql(office, sql, ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"])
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

def fetch_transit_route_source(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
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
        tp.FromPOSCode,
        tp.ToPOSCode,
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
    FromPOSCode,
    ToPOSCode,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, FromPOSCode, ToPOSCode, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    FromPOSCode, ToPOSCode, ServiceCode;
"""
    frame = run_sql(
        office,
        sql,
        ["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
        timeout=240,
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
