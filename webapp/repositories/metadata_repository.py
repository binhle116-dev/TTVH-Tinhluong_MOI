from __future__ import annotations

import calendar

import pandas as pd

from ..db import run_sql
from ..offices import OfficeConfig
from ..utils.cache import cached_mapping
from ..services.filter_date_service import CURRENT_YEAR, month_window
from .production_repository import fetch_item_detail, fetch_transit_service, months_for_office


def fetch_meta(office: OfficeConfig) -> dict:
    cache_key = ("meta", office.code)

    def loader() -> dict:
        item_sql = f"""
SELECT
    LatestRelevant = CONVERT(VARCHAR(19), MAX(CASE WHEN Status = 2 AND POSCode = '{office.pos_code}' THEN TraceDate END), 120),
    LatestAny = CONVERT(VARCHAR(19), MAX(CASE WHEN POSCode = '{office.pos_code}' THEN TraceDate END), 120)
FROM dbo.TraceItem;
"""
        transit_sql = f"""
SELECT
    LatestRelevant = CONVERT(VARCHAR(19), MAX(CASE WHEN Status = 4 AND POSCode = '{office.pos_code}' THEN TraceDate END), 120),
    LatestAny = CONVERT(VARCHAR(19), MAX(CASE WHEN POSCode = '{office.pos_code}' THEN TraceDate END), 120)
FROM dbo.TracePostBag;
"""
        item_meta = run_sql(office, item_sql, ["LatestRelevant", "LatestAny"])
        transit_meta = run_sql(office, transit_sql, ["LatestRelevant", "LatestAny"])
        return {
            "latest_item_relevant": item_meta.iloc[0]["LatestRelevant"] if not item_meta.empty else "",
            "latest_item_any": item_meta.iloc[0]["LatestAny"] if not item_meta.empty else "",
            "latest_transit_relevant": transit_meta.iloc[0]["LatestRelevant"] if not transit_meta.empty else "",
            "latest_transit_any": transit_meta.iloc[0]["LatestAny"] if not transit_meta.empty else "",
        }

    return cached_mapping(cache_key, loader)


def build_days_by_month(office: OfficeConfig) -> dict[str, list[int]]:
    result: dict[str, list[int]] = {}
    for month in months_for_office(office):
        start, end = month_window(month)
        item = fetch_item_detail(office, start, end)
        transit = fetch_transit_service(office, start, end)
        days = sorted(set(item.get("Ngay", pd.Series(dtype=int)).tolist()) | set(transit.get("Ngay", pd.Series(dtype=int)).tolist()))
        max_day = calendar.monthrange(CURRENT_YEAR, month)[1]
        result[str(month)] = [int(day) for day in days if 1 <= int(day) <= max_day]
    return result
