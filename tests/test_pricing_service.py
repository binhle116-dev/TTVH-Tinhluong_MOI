from pathlib import Path

import pandas as pd

from webapp.offices import OFFICES
from webapp.services import pricing_service


def test_pricing_service_import_and_office_mapping():
    office = OFFICES["530100"]
    payload = {
        "rows": [
            {"unit_name": "KTC Hue", "E": 1, "R": 2, "C": 3, "KT1": 4, "U": 5, "PHBC": 6, "TRANSIT": 7},
            {"unit_name": "Huong Tra", "E": 11, "R": 12, "C": 13, "KT1": 14, "U": 15, "PHBC": 16, "TRANSIT": 17},
        ]
    }

    result = pricing_service.pricing_for_office(office, payload)

    assert result["E"] == 1.0
    assert result["TRANSIT"] == 7.0


def test_cached_pricing_returns_error_when_file_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(pricing_service, "warehouse_ready", lambda: False)
    monkeypatch.setattr(pricing_service, "PRICING_FILE", tmp_path / "missing.xlsx")
    monkeypatch.setattr(pricing_service, "PRICING_CACHE", {})

    payload = pricing_service.cached_pricing()

    assert "error" in payload
    assert "Khong tim thay file don gia" in payload["error"]


def test_cached_pricing_warehouse_payload(monkeypatch):
    monkeypatch.setattr(pricing_service, "warehouse_ready", lambda: True)
    monkeypatch.setattr(pricing_service, "PRICING_CACHE", {})

    def fake_run_local_sql(database, query, columns, timeout=60):
        if "meta.pricing_khaithac" in query:
            return __import__("pandas").DataFrame([{"unit_code": "530100", "unit_name": "KTC Hue", "rate_e": 1, "rate_r": 2, "rate_c": 3, "rate_u": 4, "rate_kt1": 5, "rate_phbc": 6, "rate_transit": 7}])
        if "meta.pricing_transport" in query:
            return __import__("pandas").DataFrame([{"vehicle_label": "Xe tai", "rate_value": 100}])
        if "meta.pricing_xlnv" in query:
            return __import__("pandas").DataFrame([{"unit_name": "KTC Hue", "rate_cod": 10, "rate_non_cod": 20, "rate_phbc": 30}])
        if "meta.pricing_collection" in query:
            return __import__("pandas").DataFrame([{"office_group_key": "bcvh thuan hoa", "vehicle_key": "xe may", "vehicle_label": "Xe máy", "weight_key": "den 2kg", "rate_value": 1000}])
        raise AssertionError(query)

    monkeypatch.setattr(pricing_service, "run_local_sql", fake_run_local_sql)

    payload = pricing_service.cached_pricing()

    assert payload["source"] == "warehouse"
    assert payload["rows"][0]["E"] == 1.0
    assert payload["transport_rows"][0]["rate"] == 100.0


def test_cached_pricing_warehouse_fallback_to_file(monkeypatch, tmp_path):
    monkeypatch.setattr(pricing_service, "warehouse_ready", lambda: True)
    monkeypatch.setattr(pricing_service, "PRICING_CACHE", {})
    pricing_file = tmp_path / "pricing.xlsx"
    monkeypatch.setattr(pricing_service, "PRICING_FILE", pricing_file)

    def fake_run_local_sql(database, query, columns, timeout=60):
        if "meta.pricing_khaithac" in query:
            return pd.DataFrame(columns=columns)
        if "meta.pricing_transport" in query:
            return pd.DataFrame(columns=columns)
        if "meta.pricing_xlnv" in query:
            return pd.DataFrame(columns=columns)
        if "meta.pricing_collection" in query:
            return pd.DataFrame(columns=columns)
        raise AssertionError(query)

    monkeypatch.setattr(pricing_service, "run_local_sql", fake_run_local_sql)
    monkeypatch.setattr(
        pricing_service,
        "_file_pricing_payload",
        lambda file_mtime: {
            "_mtime": file_mtime,
            "file": str(pricing_file),
            "rows": [{"unit_code": "530100", "unit_name": "KTC Hue", "E": 2.5, "R": 0.0, "C": 0.0, "U": 0.0, "KT1": 0.0, "PHBC": 0.0, "TRANSIT": 1.0}],
            "collection_rows": [],
            "transport_rows": [],
            "xlnv_rows": [],
            "source": "file",
            "warnings": [],
            "pricing_source_status": "OK",
        },
    )
    pricing_file.write_text("placeholder", encoding="utf-8")

    payload = pricing_service.cached_pricing()

    assert payload["source"] == "warehouse+file_fallback"
    assert payload["rows"][0]["E"] == 2.5
    assert any("fallback" in item.lower() for item in payload["warnings"])


def test_pricing_for_office_appends_warning_when_rows_missing():
    office = OFFICES["530100"]
    payload = {"rows": [], "warnings": []}

    result = pricing_service.pricing_for_office(office, payload)

    assert result == {}
    assert any("pricing_for_office" in item for item in payload["warnings"])
