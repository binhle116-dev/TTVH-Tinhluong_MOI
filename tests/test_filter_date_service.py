from datetime import date

import pandas as pd
import pytest

from webapp.services.filter_date_service import (
    CURRENT_YEAR,
    SHIFT_LABELS,
    SHIFT_ORDER,
    analysis_window,
    apply_filters,
    month_label,
    month_window,
    normalize_month,
    normalize_shift,
)


def test_normalize_month_accepts_valid_values():
    assert normalize_month(None) is None
    assert normalize_month(1) == 1
    assert normalize_month(12) == 12


def test_normalize_month_rejects_invalid_values():
    with pytest.raises(Exception):
        normalize_month(0)
    with pytest.raises(Exception):
        normalize_month(13)


def test_normalize_shift_and_constants():
    assert {"CA1", "CA2", "CA3"} == set(SHIFT_ORDER)
    assert {"CA1", "CA2", "CA3"} == set(SHIFT_LABELS)
    assert normalize_shift(None) is None
    assert normalize_shift("ca2") == "CA2"


def test_month_label_and_windows():
    assert month_label(6) == f"Tháng 06/{CURRENT_YEAR}"
    start, end = month_window(6)
    assert start == date(CURRENT_YEAR, 6, 1)
    assert end == date(CURRENT_YEAR, 7, 1)
    analysis_start, analysis_end = analysis_window()
    assert analysis_start == date(CURRENT_YEAR, 1, 1)
    assert analysis_end >= analysis_start


def test_apply_filters_with_fake_dataframe():
    frame = pd.DataFrame(
        [
            {"Thang": 6, "Ngay": 1, "Ca": "CA1", "SoLuong": 10},
            {"Thang": 6, "Ngay": 2, "Ca": "CA2", "SoLuong": 20},
            {"Thang": 5, "Ngay": 1, "Ca": "CA1", "SoLuong": 30},
        ]
    )

    filtered = apply_filters(frame, month=6, day=1, shift="CA1")

    assert len(filtered) == 1
    assert filtered.iloc[0]["SoLuong"] == 10
