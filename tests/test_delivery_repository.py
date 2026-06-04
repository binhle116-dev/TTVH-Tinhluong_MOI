from pathlib import Path

import pandas as pd

from webapp.repositories import delivery_repository


def test_delivery_repository_import_and_month_helpers():
    assert callable(delivery_repository.cached_delivery)
    assert callable(delivery_repository.delivery_data)
    assert callable(delivery_repository.delivery_months_for_office)
    assert callable(delivery_repository.build_delivery_monthly_comparison)
    assert delivery_repository.month_from_delivery_filename(Path("co che phat T06_2026.xlsb")) == 6


def test_delivery_data_filters_by_month_and_office(monkeypatch):
    frame = pd.DataFrame(
        [
            {"office_code": "530100", "Thang": 6, "quantity": 1, "LadingCode": "AA1VN"},
            {"office_code": "535470", "Thang": 5, "quantity": 1, "LadingCode": "AA2VN"},
        ]
    )
    monkeypatch.setattr(delivery_repository, "cached_delivery", lambda: {"detail": frame})

    filtered = delivery_repository.delivery_data(month=6, office_code="530100")

    assert len(filtered) == 1
    assert filtered.iloc[0]["office_code"] == "530100"


def test_delivery_months_and_sql_where(monkeypatch):
    frame = pd.DataFrame(
        [
            {"office_code": "530100", "Thang": 6, "quantity": 1, "LadingCode": "AA1VN", "weight_kg": 1.0, "delivery_wage": 10.0, "employee_name": "A", "route_code": "R1"},
            {"office_code": "530100", "Thang": 5, "quantity": 1, "LadingCode": "AA2VN", "weight_kg": 2.0, "delivery_wage": 20.0, "employee_name": "B", "route_code": "R2"},
        ]
    )
    monkeypatch.setattr(delivery_repository, "warehouse_ready", lambda: False)
    monkeypatch.setattr(delivery_repository, "cached_delivery", lambda: {"detail": frame})

    months = delivery_repository.delivery_months_for_office("530100")
    comparison = delivery_repository.build_delivery_monthly_comparison("530100")
    where_clause = delivery_repository.delivery_sql_where("530100", 6, positive_only=True)

    assert months == [5, 6]
    assert len(comparison) == 2
    assert "office_code = '530100'" in where_clause
    assert "Thang = 6" in where_clause
    assert "quantity > 0" in where_clause
