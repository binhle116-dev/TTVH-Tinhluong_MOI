from datetime import date

import pandas as pd

from webapp.offices import OfficeConfig
from webapp.repositories import production_repository
from webapp.utils.cache import QUERY_CACHE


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


def test_production_repository_import():
    assert callable(production_repository.fetch_item_detail)
    assert callable(production_repository.fetch_transit_service)
    assert callable(production_repository.fetch_transit_route)
    assert callable(production_repository.analysis_data)
    assert callable(production_repository.months_for_office)


def test_fetch_item_detail_uses_warehouse_without_real_connection(monkeypatch):
    QUERY_CACHE.clear()

    def fake_warehouse_ready():
        return True

    def fake_run_local_sql(database, sql, columns, timeout=120):
        assert database == production_repository.WAREHOUSE_DB_NAME
        assert "ops.production_item" in sql
        assert columns == ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"]
        return pd.DataFrame(
            [
                {
                    "Loai": "KT1",
                    "Ca": "CA1",
                    "Ngay": "4",
                    "Thang": "6",
                    "Nam": str(production_repository.CURRENT_YEAR),
                    "Weight": "<=2kg",
                    "SoLuong": "5",
                }
            ]
        )

    monkeypatch.setattr(production_repository, "warehouse_ready", fake_warehouse_ready)
    monkeypatch.setattr(production_repository, "run_local_sql", fake_run_local_sql)

    frame = production_repository.fetch_item_detail(_office(), date(2026, 6, 1), date(2026, 7, 1))

    assert frame.iloc[0]["SoLuong"] == 5
    assert frame.iloc[0]["CaSort"] == 1


def test_analysis_data_and_months_for_office_use_wrappers(monkeypatch):
    QUERY_CACHE.clear()

    office = _office()

    monkeypatch.setattr(
        production_repository,
        "fetch_item_detail",
        lambda office, start, end: pd.DataFrame([{"Thang": 2, "Ngay": 3, "SoLuong": 10}]),
    )
    monkeypatch.setattr(
        production_repository,
        "fetch_transit_service",
        lambda office, start, end: pd.DataFrame([{"Thang": 1, "Ngay": 5, "SoTui": 7}]),
    )
    monkeypatch.setattr(
        production_repository,
        "fetch_transit_route",
        lambda office, start, end: pd.DataFrame([{"Tuyen": "A -> B"}]),
    )

    item, transit, route = production_repository.analysis_data(office)
    months = production_repository.months_for_office(office)

    assert item.iloc[0]["SoLuong"] == 10
    assert transit.iloc[0]["SoTui"] == 7
    assert route.iloc[0]["Tuyen"] == "A -> B"
    assert months == [1, 2]


def test_fetch_transit_route_uses_source_fallback_without_real_connection(monkeypatch):
    QUERY_CACHE.clear()

    office = _office()

    monkeypatch.setattr(production_repository, "warehouse_ready", lambda: False)
    monkeypatch.setattr(
        production_repository,
        "fetch_transit_route_source",
        lambda office, start, end: pd.DataFrame([{"Tuyen": "X -> Y", "CaSort": 2}]),
    )

    frame = production_repository.fetch_transit_route(office, date(2026, 6, 1), date(2026, 7, 1))

    assert frame.iloc[0]["Tuyen"] == "X -> Y"
    assert frame.iloc[0]["CaSort"] == 2
