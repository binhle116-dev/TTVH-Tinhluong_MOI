from datetime import date

import pandas as pd

from webapp.offices import OfficeConfig
from webapp.services.filter_date_service import CURRENT_DATE, SHIFT_LABELS
from webapp.services import dashboard_service
from webapp.services.dashboard_service import build_daily, build_summary, normalize_dashboard_month, register_dashboard_service_dependencies


def _office() -> OfficeConfig:
    return OfficeConfig(
        code="999999",
        name="Test Office",
        database="TEST_DB",
        pos_code="999999",
        server="TEST_SERVER",
        username="test_user",
        password="sample-secret",
        trusted_connection=False,
    )


def _fake_analysis_data(_office: OfficeConfig):
    item = pd.DataFrame(
        [
            {"Thang": 1, "Ngay": 1, "Ca": "CA1", "Loai": "A", "SoLuong": 10},
            {"Thang": 1, "Ngay": 1, "Ca": "CA2", "Loai": "B", "SoLuong": 5},
        ]
    )
    transit = pd.DataFrame(
        [
            {"Thang": 1, "Ngay": 1, "Ca": "CA1", "ServiceCode": "S1", "SoTui": 3, "TongSoLuongBuuGui": 30, "TongKhoiLuongKg": 1.5},
            {"Thang": 1, "Ngay": 1, "Ca": "CA2", "ServiceCode": "S2", "SoTui": 2, "TongSoLuongBuuGui": 20, "TongKhoiLuongKg": 2.0},
        ]
    )
    routes = pd.DataFrame()
    return item, transit, routes


def _fake_apply_filters(df: pd.DataFrame, month=None, day=None, shift=None) -> pd.DataFrame:
    filtered = df
    if month is not None and "Thang" in filtered.columns:
        filtered = filtered[filtered["Thang"] == month]
    if day is not None and "Ngay" in filtered.columns:
        filtered = filtered[filtered["Ngay"] == day]
    if shift and "Ca" in filtered.columns:
        filtered = filtered[filtered["Ca"] == shift]
    return filtered.copy()


def test_dashboard_service_wiring_and_summary_shape():
    dashboard_service.analysis_data = _fake_analysis_data
    dashboard_service.fetch_meta = lambda _office: {
        "latest_item_relevant": "",
        "latest_item_any": "",
        "latest_transit_relevant": "",
        "latest_transit_any": "",
    }
    dashboard_service.CURRENT_DATE = date(2026, 6, 3)
    dashboard_service.SHIFT_LABELS = {"CA1": "Ca 1", "CA2": "Ca 2", "CA3": "Ca 3"}

    register_dashboard_service_dependencies(
        fetch_item_detail_window=lambda *args, **kwargs: pd.DataFrame(),
        fetch_transit_service_window=lambda *args, **kwargs: pd.DataFrame(),
    )
    try:
        assert normalize_dashboard_month(None) is None

        summary = build_summary(_office(), 1, None, None)
        assert summary["office_name"] == "Test Office"
        assert summary["item_total"] == 15
        assert summary["transit_bags"] == 5
        assert summary["transit_items"] == 50
        assert summary["top_item_type"] == {"label": "A", "value": 10}
        assert summary["top_transit_service"] == {"label": "S1", "value": 3}

        daily = build_daily(_office(), 1)
        assert daily == [
            {
                "day": 1,
                "item_total": 15,
                "transit_bags_total": 5,
                "CA1_item": 10,
                "CA1_transit_bags": 3,
                "CA2_item": 5,
                "CA2_transit_bags": 2,
                "CA3_item": 0,
                "CA3_transit_bags": 0,
            }
        ]
    finally:
        dashboard_service.CURRENT_DATE = CURRENT_DATE
        dashboard_service.SHIFT_LABELS = SHIFT_LABELS
