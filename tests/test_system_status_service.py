from webapp.services import system_status_service


def test_system_status_service_imports():
    assert system_status_service.build_system_info is not None
    assert system_status_service.build_data_status is not None


def test_build_system_info_response_shape(monkeypatch):
    monkeypatch.setattr(
        system_status_service,
        "normalize_business_office",
        lambda office_code: {"code": office_code, "name": "Test Office", "sql_code": "530100"},
    )
    monkeypatch.setattr(
        system_status_service,
        "OFFICES",
        {
            "530100": type(
                "Office",
                (),
                {"server": "TEST_SERVER", "database": "TEST_DB", "pos_code": "530100"},
            )()
        },
    )
    monkeypatch.setattr(
        system_status_service,
        "fetch_meta",
        lambda office: {
            "latest_item_relevant": "2026-06-01",
            "latest_item_any": "2026-06-02",
            "latest_transit_relevant": "2026-06-03",
            "latest_transit_any": "2026-06-04",
        },
    )
    monkeypatch.setattr(system_status_service, "months_for_office", lambda office: [5, 6])
    monkeypatch.setattr(system_status_service, "cached_transport", lambda: {"files": ["a.xlsx", "b.xlsx"]})
    monkeypatch.setattr(system_status_service, "cached_collection", lambda: {"files": ["sheet.xlsx"]})
    monkeypatch.setattr(system_status_service, "cached_delivery", lambda: {"files": ["delivery.xlsx"]})
    monkeypatch.setattr(system_status_service, "transport_months_for_office", lambda code: [5, 6])
    monkeypatch.setattr(system_status_service, "collection_months_for_office", lambda code: [6])
    monkeypatch.setattr(system_status_service, "delivery_months_for_office", lambda code: [4, 6])

    payload = system_status_service.build_system_info("530100")

    assert payload["office_code"] == "530100"
    assert payload["office_name"] == "Test Office"
    assert payload["database"] == "TEST_DB"
    assert payload["months"] == [5, 6]
    assert payload["transport_file_count"] == 2
    assert payload["collection_file_count"] == 1
    assert payload["delivery_file_count"] == 1


def test_build_data_status_prefers_warehouse_ok_rows(monkeypatch):
    user = {"allowed_offices": ["530100", "535470"]}
    warehouse_rows = [
        {
            "office_code": "530100",
            "process_name": "Van chuyen",
            "status": "OK",
            "source_type": "warehouse",
            "available_months": [6],
            "latest_month": 6,
            "row_count": 10,
            "last_loaded_at": None,
            "message": "ok",
        }
    ]
    fallback_rows = [
        {
            "office_code": "530100",
            "process_name": "Van chuyen",
            "status": "WARN",
            "source_type": "excel",
            "available_months": [5],
            "latest_month": 5,
            "row_count": None,
            "last_loaded_at": None,
            "message": "fallback",
        },
        {
            "office_code": "535470",
            "process_name": "Thu gom",
            "status": "WARN",
            "source_type": "google_sheet",
            "available_months": [],
            "latest_month": None,
            "row_count": None,
            "last_loaded_at": None,
            "message": "missing",
        },
    ]
    monkeypatch.setattr(system_status_service, "warehouse_status_rows", lambda allowed: warehouse_rows)
    monkeypatch.setattr(system_status_service, "fallback_data_status_rows", lambda current_user: fallback_rows)

    payload = system_status_service.build_data_status(user)

    assert len(payload["rows"]) == 2
    assert payload["rows"][0]["office_code"] == "530100"
    assert payload["rows"][0]["status"] == "OK"
    assert payload["rows"][1]["office_code"] == "535470"
    assert payload["rows"][1]["process_name"] == "Thu gom"
