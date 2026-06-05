from datetime import datetime

import pandas as pd

from webapp.offices import OfficeConfig
from webapp.repositories import dashboard_window_repository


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


def test_dashboard_window_repository_imports():
    assert dashboard_window_repository.fetch_item_detail_window is not None
    assert dashboard_window_repository.fetch_transit_service_window is not None


def test_fetch_item_detail_window_uses_source_fallback(monkeypatch):
    expected = pd.DataFrame([{"Loai": "A", "Ca": "CA1", "Ngay": 1, "Thang": 6, "Nam": 2026, "Weight": "<=2kg", "SoLuong": 5}])
    monkeypatch.setattr(dashboard_window_repository, "warehouse_ready", lambda: False)
    monkeypatch.setattr(
        dashboard_window_repository,
        "fetch_item_detail_source_window",
        lambda office, start_dt, end_dt: expected,
    )

    frame = dashboard_window_repository.fetch_item_detail_window(
        _office(),
        datetime(2026, 6, 1, 5, 0, 0),
        datetime(2026, 6, 2, 5, 0, 0),
    )

    assert frame.equals(expected)


def test_fetch_transit_service_window_uses_source_fallback(monkeypatch):
    expected = pd.DataFrame(
        [
            {
                "Ngay": 1,
                "Thang": 6,
                "Nam": 2026,
                "Ca": "CA1",
                "ServiceCode": "S1",
                "SoTui": 3,
                "TongSoLuongBuuGui": 30,
                "TongKhoiLuongKg": 1.5,
            }
        ]
    )
    monkeypatch.setattr(dashboard_window_repository, "warehouse_ready", lambda: False)
    monkeypatch.setattr(
        dashboard_window_repository,
        "fetch_transit_service_source_window",
        lambda office, start_dt, end_dt: expected,
    )

    frame = dashboard_window_repository.fetch_transit_service_window(
        _office(),
        datetime(2026, 6, 1, 5, 0, 0),
        datetime(2026, 6, 2, 5, 0, 0),
    )

    assert frame.equals(expected)
