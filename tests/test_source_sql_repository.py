from datetime import datetime

import pandas as pd

from webapp.offices import OfficeConfig
from webapp.repositories import source_sql_repository


def _office() -> OfficeConfig:
    return OfficeConfig(
        code="999999",
        name="Test Office",
        database="BCCP999999",
        pos_code="999999",
        server="TEST_SERVER",
        username="test_user",
        password="sample-secret",
        trusted_connection=False,
        exclude_machine="TEST-MACHINE",
    )


def test_source_sql_repository_import_and_helpers():
    assert source_sql_repository.sql_date(datetime(2026, 6, 4).date()) == "2026-06-04"
    assert source_sql_repository.sql_datetime(datetime(2026, 6, 4, 8, 30, 15)) == "2026-06-04 08:30:15"
    assert "TEST-MACHINE" in source_sql_repository.office_machine_filter_sql("t", _office())


def test_fetch_item_detail_source_window_uses_run_sql_without_real_connection(monkeypatch):
    captured = {}

    def fake_run_sql(office, sql, columns, timeout=120):
        captured["office"] = office
        captured["sql"] = sql
        captured["columns"] = columns
        return pd.DataFrame(
            [
                {
                    "Loai": "KT1",
                    "Ca": "CA1",
                    "Ngay": "4",
                    "Thang": "6",
                    "Nam": str(source_sql_repository.CURRENT_YEAR),
                    "Weight": "<=2kg",
                    "SoLuong": "7",
                }
            ]
        )

    monkeypatch.setattr(source_sql_repository, "run_sql", fake_run_sql)

    frame = source_sql_repository.fetch_item_detail_source_window(
        _office(),
        datetime(2026, 6, 4, 5, 0, 0),
        datetime(2026, 6, 5, 5, 0, 0),
    )

    assert captured["office"].code == "999999"
    assert "dbo.TraceItem" in captured["sql"]
    assert "TEST-MACHINE" in captured["sql"]
    assert captured["columns"] == ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"]
    assert frame.iloc[0]["SoLuong"] == 7
    assert frame.iloc[0]["CaSort"] == 1


def test_fetch_transit_route_source_adds_route_label(monkeypatch):
    def fake_run_sql(office, sql, columns, timeout=240):
        return pd.DataFrame(
            [
                {
                    "Ngay": "4",
                    "Thang": "6",
                    "Nam": str(source_sql_repository.CURRENT_YEAR),
                    "Ca": "CA2",
                    "FromPOSCode": "A",
                    "ToPOSCode": "B",
                    "ServiceCode": "E",
                    "SoTui": "2",
                    "TongSoLuongBuuGui": "20",
                    "TongKhoiLuongKg": "3.5",
                }
            ]
        )

    monkeypatch.setattr(source_sql_repository, "run_sql", fake_run_sql)

    frame = source_sql_repository.fetch_transit_route_source(
        _office(),
        datetime(2026, 6, 1).date(),
        datetime(2026, 7, 1).date(),
    )

    assert frame.iloc[0]["Tuyen"] == "A -> B"
    assert frame.iloc[0]["SoTui"] == 2
    assert frame.iloc[0]["TongKhoiLuongKg"] == 3.5
    assert frame.iloc[0]["CaSort"] == 2
