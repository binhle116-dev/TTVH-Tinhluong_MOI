import pandas as pd

from webapp.repositories import labor_repository


def test_labor_repository_import_and_fetch_warehouse_frame(monkeypatch):
    def fake_run_local_sql(_db_name, sql, columns, timeout=60):
        assert "meta.labor_directory" in sql
        assert "employee_code" in columns
        return pd.DataFrame(
            [
                {
                    "employee_key": "HRM::00000001",
                    "office_code": "530100",
                    "office_name": "Hue",
                    "employee_code": "1",
                    "employee_name": "A",
                    "phone": "0901",
                    "job_title": "Khai thac",
                    "contract_type": "HD",
                    "process_guess": "Khai thac",
                    "is_mapped": "1",
                }
            ]
        )

    monkeypatch.setattr(labor_repository, "run_local_sql", fake_run_local_sql)

    frame = labor_repository.fetch_labor_directory_warehouse_frame()

    assert len(frame) == 1
    assert frame.iloc[0]["office_code"] == "530100"


def test_cached_labor_directory_from_warehouse(monkeypatch):
    monkeypatch.setattr(labor_repository, "warehouse_ready", lambda: True)
    monkeypatch.setattr(labor_repository, "LABOR_CACHE", {})
    monkeypatch.setattr(
        labor_repository,
        "fetch_labor_directory_warehouse_frame",
        lambda: pd.DataFrame(
            [
                {
                    "employee_key": "HRM::1",
                    "office_code": "530100",
                    "office_name": "Hue",
                    "employee_code": "123",
                    "employee_name": "Nguyen Van A",
                    "phone": "0901",
                    "job_title": "Khai thac",
                    "contract_type": "HD",
                    "process_guess": "Khai thac",
                    "is_mapped": "1",
                }
            ]
        ),
    )

    payload = labor_repository.cached_labor_directory(
        normalize_hrm_code=lambda value: str(value).zfill(8),
        labor_employee_key=lambda employee_code, employee_name, office_code: f"HRM::{str(employee_code).zfill(8)}",
        resolve_business_office_by_name=lambda office_name: {"code": "530100", "name": office_name},
        guess_labor_process=lambda job_title: job_title,
    )

    assert payload["source"] == "warehouse"
    assert payload["rows"][0]["employee_code"] == "00000123"
    assert payload["offices"][0]["labor_count"] == 1
