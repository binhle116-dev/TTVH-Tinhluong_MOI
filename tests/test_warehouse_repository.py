import pandas as pd

from webapp.repositories import warehouse_repository


def test_warehouse_repository_import_and_constants():
    assert "office_code" in warehouse_repository.WAREHOUSE_STATUS_COLUMNS
    assert warehouse_repository.WAREHOUSE_AUDIT_COLUMNS == ["dataset_name", "loaded_at"]


def test_normalize_month_list_ignores_invalid_values():
    assert warehouse_repository.normalize_month_list([1, "2", "bad", 13, None, 2]) == [1, 2]


def test_warehouse_status_rows_uses_fake_query_results(monkeypatch):
    status_df = pd.DataFrame(
        [
            {
                "office_code": "530100",
                "office_name": "Office A",
                "process_name": "Khai thac",
                "source_type": "warehouse",
                "dataset_name": "ops.production_item",
                "Thang": 1,
                "row_count": 10,
            },
            {
                "office_code": "530100",
                "office_name": "Office A",
                "process_name": "Khai thac",
                "source_type": "warehouse",
                "dataset_name": "ops.production_item",
                "Thang": 2,
                "row_count": 5,
            },
            {
                "office_code": "999999",
                "office_name": "Office X",
                "process_name": "Phat",
                "source_type": "warehouse",
                "dataset_name": "ops.delivery_detail",
                "Thang": 1,
                "row_count": 1,
            },
        ]
    )
    audit_df = pd.DataFrame([{"dataset_name": "ops.production_item", "loaded_at": "2026-06-04T08:00:00"}])

    def fake_run_local_sql(_db_name, sql, _columns, timeout=60):
        if "meta.load_audit" in sql:
            return audit_df
        return status_df

    monkeypatch.setattr(warehouse_repository, "warehouse_ready", lambda: True)
    monkeypatch.setattr(warehouse_repository, "run_local_sql", fake_run_local_sql)

    rows = warehouse_repository.warehouse_status_rows(["530100"])

    assert len(rows) == 1
    assert rows[0]["office_code"] == "530100"
    assert rows[0]["available_months"] == [1, 2]
    assert rows[0]["latest_month"] == 2
    assert rows[0]["row_count"] == 15
    assert rows[0]["last_loaded_at"] == "2026-06-04T08:00:00"
    assert rows[0]["status"] == "OK"


def test_warehouse_status_rows_returns_empty_when_not_ready(monkeypatch):
    monkeypatch.setattr(warehouse_repository, "warehouse_ready", lambda: False)
    assert warehouse_repository.warehouse_status_rows(["530100"]) == []
