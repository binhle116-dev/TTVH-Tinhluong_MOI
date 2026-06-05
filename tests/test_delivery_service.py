import pandas as pd

from webapp.services import delivery_service


def test_delivery_service_imports():
    assert delivery_service.build_delivery_sql is not None


def test_build_delivery_sql_returns_warning_when_month_missing(monkeypatch):
    monkeypatch.setattr(
        delivery_service,
        "normalize_business_office",
        lambda office_code: {"code": office_code, "name": "Test Office"},
    )
    monkeypatch.setattr(delivery_service, "delivery_months_for_office_sql", lambda office_code: [5])
    monkeypatch.setattr(delivery_service, "build_delivery_monthly_comparison_sql", lambda office_code: [])

    payload = delivery_service.build_delivery_sql("535470", 6)

    assert payload["selected_office"] == "535470"
    assert payload["available_months"] == [5]
    assert "warning" in payload
    assert payload["by_service"] == []
    assert payload["details"] == []


def test_build_delivery_sql_response_shape_with_fake_sql(monkeypatch):
    monkeypatch.setattr(
        delivery_service,
        "normalize_business_office",
        lambda office_code: {"code": office_code, "name": "Test Office"},
    )
    monkeypatch.setattr(delivery_service, "delivery_months_for_office_sql", lambda office_code: [6])
    monkeypatch.setattr(delivery_service, "build_delivery_monthly_comparison_sql", lambda office_code: [{"Thang": 6}])
    monkeypatch.setattr(delivery_service, "delivery_sql_where", lambda office_code, month, positive_only=False: "1=1")

    summary_df = pd.DataFrame(
        [
            {
                "row_count": 5,
                "item_total": 5,
                "total_weight_kg": 12.5,
                "total_wage": 200.25,
                "employee_count": 2,
                "route_count": 1,
                "adjustment_count": 0,
            }
        ]
    )
    by_service = pd.DataFrame([{"type_name_payroll": "PTC", "item_total": 5, "total_weight_kg": 12.5, "total_wage": 200.25}])
    by_route = pd.DataFrame([{"route_name": "R1", "employee_count": 2, "item_total": 5, "total_weight_kg": 12.5, "total_wage": 200.25}])
    by_employee = pd.DataFrame([{"employee_name": "A", "route_count": 1, "item_total": 5, "total_weight_kg": 12.5, "total_wage": 200.25}])
    details = pd.DataFrame([{"LadingCode": "LD1", "quantity": 1, "delivery_wage": 50.0}])
    calls = {"count": 0}

    def fake_run_local_sql(*args, **kwargs):
        calls["count"] += 1
        return [summary_df, by_service, by_route, by_employee, details][calls["count"] - 1]

    monkeypatch.setattr(delivery_service, "run_local_sql", fake_run_local_sql)

    payload = delivery_service.build_delivery_sql("535470", 6)

    assert payload["selected_office"] == "535470"
    assert payload["summary"]["item_total"] == 5
    assert payload["summary"]["top_employee"] == "A"
    assert payload["summary"]["top_route"] == "R1"
    assert payload["summary"]["top_service"] == "PTC"
    assert payload["monthly_comparison"] == [{"Thang": 6}]
    assert len(payload["by_service"]) == 1
    assert len(payload["details"]) == 1
