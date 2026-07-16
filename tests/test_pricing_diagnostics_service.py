from pathlib import Path

from webapp.services import pricing_diagnostics_service


def test_build_pricing_diagnostics_table_empty(monkeypatch):
    monkeypatch.setattr(pricing_diagnostics_service, "warehouse_ready", lambda: True)
    monkeypatch.setattr(pricing_diagnostics_service, "PRICING_FILE", Path("missing.xlsx"))
    monkeypatch.setattr(
        pricing_diagnostics_service,
        "cached_pricing",
        lambda: {
            "rows": [],
            "warnings": [],
            "pricing_source_status": "TABLE_EMPTY",
            "source": "warehouse",
            "file": "warehouse",
        },
    )
    monkeypatch.setattr(pricing_diagnostics_service, "_table_exists", lambda table_name: True)
    monkeypatch.setattr(pricing_diagnostics_service, "_pricing_table_rows", lambda: [])
    monkeypatch.setattr(pricing_diagnostics_service, "_source_candidates", lambda: [])
    monkeypatch.setattr(pricing_diagnostics_service, "pricing_for_office", lambda office, payload: {})
    monkeypatch.setattr(pricing_diagnostics_service, "BUSINESS_OFFICES", {"530100": {"sql_code": "530100"}})
    monkeypatch.setattr(pricing_diagnostics_service, "OFFICES", {"530100": object()})

    payload = pricing_diagnostics_service.build_pricing_diagnostics("530100")

    assert payload["pricing_source_status"] == "TABLE_EMPTY"
    assert payload["pricing_row_count"] == 0
    assert any("dang rong" in item for item in payload["warnings"])


def test_build_pricing_diagnostics_ok_when_nonzero_price_exists(monkeypatch):
    monkeypatch.setattr(pricing_diagnostics_service, "warehouse_ready", lambda: True)
    monkeypatch.setattr(pricing_diagnostics_service, "PRICING_FILE", Path("pricing.xlsx"))
    monkeypatch.setattr(
        pricing_diagnostics_service,
        "cached_pricing",
        lambda: {
            "rows": [{"unit_code": "530100", "unit_name": "KTC Hue", "E": 1.5, "R": 0.0, "C": 0.0, "U": 0.0, "KT1": 0.0, "PHBC": 0.0, "TRANSIT": 0.0}],
            "warnings": [],
            "pricing_source_status": "OK",
            "source": "warehouse",
            "file": "warehouse",
        },
    )
    monkeypatch.setattr(pricing_diagnostics_service, "_table_exists", lambda table_name: True)
    monkeypatch.setattr(
        pricing_diagnostics_service,
        "_pricing_table_rows",
        lambda: [{"unit_code": "530100", "unit_name": "KTC Hue", "rate_e": 1.5, "rate_r": 0.0, "rate_c": 0.0, "rate_u": 0.0, "rate_kt1": 0.0, "rate_phbc": 0.0, "rate_transit": 0.0}],
    )
    monkeypatch.setattr(pricing_diagnostics_service, "_source_candidates", lambda: [])
    monkeypatch.setattr(pricing_diagnostics_service, "pricing_for_office", lambda office, payload: {"E": 1.5})
    monkeypatch.setattr(pricing_diagnostics_service, "BUSINESS_OFFICES", {"530100": {"sql_code": "530100"}})
    monkeypatch.setattr(pricing_diagnostics_service, "OFFICES", {"530100": object()})

    payload = pricing_diagnostics_service.build_pricing_diagnostics("530100")

    assert payload["pricing_source_status"] == "OK"
    assert payload["pricing_for_office_count"] == 1
    assert payload["nonzero_unit_price_count"] == 1


def test_pricing_diagnostic_script_exists():
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "scripts" / "check_pricing_khaithac.ps1").exists()
