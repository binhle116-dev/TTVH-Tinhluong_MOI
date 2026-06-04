from pathlib import Path

import pandas as pd

from webapp.repositories import transport_repository


def test_transport_repository_import_and_month_helpers():
    assert callable(transport_repository.cached_transport)
    assert callable(transport_repository.transport_data)
    assert callable(transport_repository.transport_breakdowns)
    assert callable(transport_repository.transport_months_for_office)
    assert transport_repository.month_from_transport_filename(Path("Thong ke VCC2_T06_2026.xlsx")) == 6
    assert transport_repository.month_from_transport_compact_file(Path("Baocaochiphirutgon_06_2026.xlsx")) == 6


def test_transport_data_filters_by_month_and_alias(monkeypatch):
    frame = pd.DataFrame(
        [
            {"DonVi": "BCVH Hương Trà", "Thang": 6, "TenTuyen": "A", "TenLaiXe": "L1", "SoChuyen": 1, "CuLyKm": 10.0, "KhoiLuongKg": 20.0, "TienKm": 100.0, "TienKg": 50.0, "TongTien": 150.0},
            {"DonVi": "BCVH Phú Lộc", "Thang": 5, "TenTuyen": "B", "TenLaiXe": "L2", "SoChuyen": 2, "CuLyKm": 12.0, "KhoiLuongKg": 22.0, "TienKm": 120.0, "TienKg": 60.0, "TongTien": 180.0},
        ]
    )

    monkeypatch.setattr(transport_repository, "cached_transport", lambda: {"data": frame})
    monkeypatch.setattr(transport_repository, "office_aliases", lambda office_code, alias_key: {"bcvh huong tra"})

    filtered = transport_repository.transport_data(month=6, office_code="530100")

    assert len(filtered) == 1
    assert filtered.iloc[0]["Thang"] == 6


def test_transport_breakdowns_and_months(monkeypatch):
    frame = pd.DataFrame(
        [
            {"DonVi": "BCVH Hương Trà", "TenTuyen": "A", "TenLaiXe": "L1", "MaHRM": "00000001", "LoaiHDLD": "HD", "SoChuyen": 1, "CuLyKm": 10.0, "KhoiLuongKg": 20.0, "TienKm": 100.0, "TienKg": 50.0, "TongTien": 150.0, "Thang": 6},
            {"DonVi": "BCVH Hương Trà", "TenTuyen": "A", "TenLaiXe": "L2", "MaHRM": "00000002", "LoaiHDLD": "HD", "SoChuyen": 2, "CuLyKm": 30.0, "KhoiLuongKg": 40.0, "TienKm": 200.0, "TienKg": 80.0, "TongTien": 280.0, "Thang": 5},
        ]
    )

    monkeypatch.setattr(transport_repository, "cached_transport", lambda: {"data": frame})
    monkeypatch.setattr(transport_repository, "office_aliases", lambda office_code, alias_key: {"bcvh huong tra"})

    summary, by_unit, by_route, by_driver = transport_repository.transport_breakdowns(frame)
    months = transport_repository.transport_months_for_office("530100")
    comparison = transport_repository.build_transport_monthly_comparison("530100")

    assert summary["row_count"] == 2
    assert summary["trip_count"] == 3
    assert by_unit[0]["unit_name"] == "BCVH Hương Trà"
    assert by_route[0]["route_name"] == "A"
    assert by_driver[0]["driver_name"] in {"L1", "L2"}
    assert months == [5, 6]
    assert len(comparison) == 2
