import pandas as pd

from webapp.services import operations_service

from webapp.services.operations_service import build_labor_directory, normalize_operations_month


def test_operations_service_normalizes_month_and_labor_directory():
    operations_service.cached_labor_directory = lambda: {
        "rows": [
            {
                "office_code": "530100",
                "office_name": "Office A",
                "employee_code": "E001",
                "employee_name": "Worker A",
                "phone": " 0900000000 ",
                "job_title": "Staff",
                "contract_type": "HD",
                "process_guess": "Phat",
            },
            {
                "office_code": "535470",
                "office_name": "Office B",
                "employee_code": "E002",
                "employee_name": "Worker B",
            },
        ],
        "error": None,
    }

    assert normalize_operations_month(None) is None

    payload = build_labor_directory("530100")

    assert payload["office_code"] == "530100"
    assert payload["count"] == 1
    assert payload["rows"][0]["employee_code"] == "E001"
    assert payload["rows"][0]["phone"] == "0900000000"


def test_build_transport_returns_diagnostics_when_alias_filters_all_rows(monkeypatch):
    business = {
        "code": "530100",
        "name": "KTC1 Hue 1",
        "transport_aliases": ["KTC1 Hue 1"],
    }
    raw = pd.DataFrame(
        [
            {
                "DonVi": "Don vi khac",
                "TenTuyen": "T1",
                "TenLaiXe": "LX1",
                "SoChuyen": 1,
                "CuLyKm": 10.0,
                "KhoiLuongKg": 5.0,
                "TienKm": 100.0,
                "TienKg": 20.0,
                "TongTien": 120.0,
                "Thang": 6,
            }
        ]
    )
    monkeypatch.setattr(operations_service, "normalize_business_office", lambda office_code: business)
    monkeypatch.setattr(operations_service, "cached_transport", lambda: {"source": "file", "files": [{"name": "vcc2.xlsx", "month": 6}], "data": raw})
    monkeypatch.setattr(
        operations_service,
        "transport_data",
        lambda month=None, office_code=None: raw.copy() if office_code is None else pd.DataFrame(columns=raw.columns),
    )
    monkeypatch.setattr(
        operations_service,
        "transport_breakdowns",
        lambda frame: (
            {
                "row_count": int(len(frame)),
                "unit_count": 0,
                "route_count": 0,
                "driver_count": 0,
                "trip_count": 0,
                "total_km": 0.0,
                "total_weight_kg": 0.0,
                "km_wage": 0.0,
                "weight_wage": 0.0,
                "grand_total": 0.0,
                "top_unit": "",
                "top_route": "",
                "top_driver": "",
            },
            [],
            [],
            [],
        ),
    )
    monkeypatch.setattr(operations_service, "transport_months_for_office", lambda office_code: [])
    monkeypatch.setattr(operations_service, "build_transport_monthly_comparison", lambda office_code=None: [])

    payload = operations_service.build_transport("530100", None)

    assert payload["summary"]["row_count"] == 0
    assert payload["warning"]
    assert payload["diagnostics"]["status"] == "office_alias_filtered_out"
    assert payload["diagnostics"]["total_rows_before_office"] == 1
    assert payload["diagnostics"]["filtered_row_count"] == 0
