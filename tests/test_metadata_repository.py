import pandas as pd

from webapp.offices import OfficeConfig
from webapp.repositories import metadata_repository
from webapp.utils.cache import META_CACHE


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


def test_metadata_repository_import():
    assert callable(metadata_repository.fetch_meta)
    assert callable(metadata_repository.build_days_by_month)


def test_fetch_meta_uses_cached_mapping_without_real_connection(monkeypatch):
    META_CACHE.clear()
    calls: list[str] = []

    def fake_run_sql(office, sql, columns, timeout=120):
        calls.append(sql)
        if "TraceItem" in sql:
            return pd.DataFrame([{"LatestRelevant": "2026-06-04 08:00:00", "LatestAny": "2026-06-04 09:00:00"}])
        return pd.DataFrame([{"LatestRelevant": "2026-06-04 07:00:00", "LatestAny": "2026-06-04 10:00:00"}])

    monkeypatch.setattr(metadata_repository, "run_sql", fake_run_sql)

    data = metadata_repository.fetch_meta(_office())

    assert len(calls) == 2
    assert data == {
        "latest_item_relevant": "2026-06-04 08:00:00",
        "latest_item_any": "2026-06-04 09:00:00",
        "latest_transit_relevant": "2026-06-04 07:00:00",
        "latest_transit_any": "2026-06-04 10:00:00",
    }


def test_build_days_by_month_uses_repository_dependencies(monkeypatch):
    office = _office()

    monkeypatch.setattr(metadata_repository, "months_for_office", lambda _office: [2, 6])
    monkeypatch.setattr(
        metadata_repository,
        "fetch_item_detail",
        lambda _office, start, end: pd.DataFrame([{"Ngay": 1}, {"Ngay": 3}, {"Ngay": 99}]),
    )
    monkeypatch.setattr(
        metadata_repository,
        "fetch_transit_service",
        lambda _office, start, end: pd.DataFrame([{"Ngay": 2}, {"Ngay": 3}, {"Ngay": 0}]),
    )

    data = metadata_repository.build_days_by_month(office)

    assert data["2"] == [1, 2, 3]
    assert data["6"] == [1, 2, 3]
