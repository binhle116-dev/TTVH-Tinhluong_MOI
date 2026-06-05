from __future__ import annotations

from datetime import date

import pandas as pd
from fastapi import HTTPException


CURRENT_DATE = date.today()
CURRENT_YEAR = CURRENT_DATE.year

SHIFT_ORDER = {"CA1": 1, "CA2": 2, "CA3": 3}
SHIFT_LABELS = {
    "CA1": "Ca 1 / 05:00-13:00",
    "CA2": "Ca 2 / 13:00-21:00",
    "CA3": "Ca 3 / 21:00-05:00",
}


def month_label(month: int) -> str:
    return f"Tháng {month:02d}/{CURRENT_YEAR}"


def normalize_month(month: int | None) -> int | None:
    if month is None:
        return None
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="month không hợp lệ")
    return month


def normalize_shift(shift: str | None) -> str | None:
    if not shift:
        return None
    shift = shift.strip().upper()
    if shift not in SHIFT_ORDER:
        raise HTTPException(status_code=400, detail="shift không hợp lệ")
    return shift


def month_window(month: int) -> tuple[date, date]:
    start = date(CURRENT_YEAR, month, 1)
    end = date(CURRENT_YEAR + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    return start, end


def analysis_window() -> tuple[date, date]:
    return date(CURRENT_YEAR, 1, 1), month_window(CURRENT_DATE.month)[1]


def apply_filters(df: pd.DataFrame, month: int | None = None, day: int | None = None, shift: str | None = None) -> pd.DataFrame:
    filtered = df
    if month is not None and "Thang" in filtered.columns:
        filtered = filtered[filtered["Thang"] == month]
    if day is not None and "Ngay" in filtered.columns:
        filtered = filtered[filtered["Ngay"] == day]
    if shift and "Ca" in filtered.columns:
        filtered = filtered[filtered["Ca"] == shift]
    return filtered.copy()
