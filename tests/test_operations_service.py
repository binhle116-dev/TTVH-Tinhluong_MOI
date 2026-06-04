import pandas as pd

from webapp.services.operations_service import build_labor_directory, normalize_operations_month, register_operations_service_dependencies


def test_operations_service_normalizes_month_and_labor_directory():
    register_operations_service_dependencies(
        normalize_month=lambda month: 12 if month is None else month,
        cached_labor_directory=lambda: {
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
        },
        clean_phone_text=lambda value: str(value).strip(),
        month_label=lambda month: f"Thang {month}",
        warehouse_ready=lambda: False,
        build_delivery_sql=lambda office_code, month: {},
        cached_delivery=lambda: {},
        delivery_data=lambda *args, **kwargs: pd.DataFrame(),
        delivery_months_for_office=lambda office_code: [],
        build_delivery_monthly_comparison=lambda office_code: [],
        transport_rate_per_km=1693.0,
        transport_rate_per_kg=15.0,
    )

    assert normalize_operations_month(None) == 12

    payload = build_labor_directory("530100")

    assert payload["office_code"] == "530100"
    assert payload["count"] == 1
    assert payload["rows"][0]["employee_code"] == "E001"
    assert payload["rows"][0]["phone"] == "0900000000"
