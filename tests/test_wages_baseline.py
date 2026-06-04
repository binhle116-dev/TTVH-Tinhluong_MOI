from fastapi.testclient import TestClient

from webapp import main
from webapp.auth import require_auth
from webapp.routers import wages
from webapp.services import wages_service


client = TestClient(main.app)


def test_wages_route_without_login_returns_401_not_404():
    response = client.get("/api/wages")

    assert response.status_code == 401
    assert response.status_code != 404


def test_wages_router_import_and_registration():
    route_modules = {
        getattr(route.endpoint, "__module__", "")
        for route in main.app.routes
        if hasattr(route, "endpoint")
    }

    assert wages.router is not None
    assert "webapp.routers.wages" in route_modules
    assert wages_service.build_wages_response is not None


def test_wages_constants_and_normalizers_are_available():
    assert {"CA1", "CA2", "CA3"}.issubset(main.SHIFT_LABELS)
    assert main.normalize_month(None) is None
    assert main.normalize_month(6) == 6
    assert main.normalize_shift(None) is None
    assert main.normalize_shift("ca1") == "CA1"


def test_wages_response_shape_with_fake_dependencies(monkeypatch):
    fake_user = {
        "username": "tester",
        "role": "viewer",
        "allowed_offices": ["535470"],
        "default_office": "535470",
    }

    def fake_build_wages_for_office(office, month, day, shift):
        return {
            "office_code": office.code,
            "office_name": office.name,
            "totals": {"grand_total": 1000},
            "by_shift": [],
            "by_day": [],
        }

    def fake_build_payroll_board(target_codes, month, day, shift):
        return {
            "summary_rows": [{"office_code": target_codes[0], "grand_total": 1000}],
            "detail_rows": [{"employee_key": "E001", "grand_total": 1000}],
            "employee_count": 1,
            "grand_total": 1000,
        }

    def fake_build_payroll_v2(office_code, month, employee_key=None):
        return {
            "office_code": office_code,
            "month": month,
            "employee_key": employee_key,
            "rows": [],
        }

    monkeypatch.setattr(wages_service, "build_wages_for_office", fake_build_wages_for_office)
    monkeypatch.setattr(wages_service, "build_payroll_board", fake_build_payroll_board)
    monkeypatch.setattr(wages_service, "build_payroll_v2", fake_build_payroll_v2)

    main.app.dependency_overrides[require_auth] = lambda: fake_user
    wages_service.register_wages_service_dependencies(
        cached_labor_directory=main.cached_labor_directory,
        clean_cell_text=main.clean_cell_text,
        normalize_hrm_code=main.normalize_hrm_code,
        labor_employee_key=main.labor_employee_key,
        normalize_text=main.normalize_text,
        cached_pricing=main.cached_pricing,
        pricing_for_office=main.pricing_for_office,
        analysis_data=main.analysis_data,
        apply_filters=main.apply_filters,
        to_float_series=main.to_float_series,
        read_ktc1_shift_schedule=main.read_ktc1_shift_schedule,
        allocate_office_wage_by_shift_schedule=main.allocate_office_wage_by_shift_schedule,
        build_collection=main.build_collection,
        build_transport=main.build_transport,
        build_delivery=main.build_delivery,
        normalize_month=lambda month: month,
        normalize_shift=lambda shift: shift.upper() if shift else None,
        month_label=lambda month: f"Month {month}",
        shift_labels_provider=lambda: {"CA1": "Ca 1", "CA2": "Ca 2", "CA3": "Ca 3"},
    )

    try:
        response = client.get("/api/wages?office=535470&month=6&shift=ca1&employee_key=E001")
        assert response.status_code == 200
        payload = response.json()
        assert {
            "scope_label",
            "selected_office",
            "currency",
            "offices",
            "payroll_summary",
            "payroll_rows",
            "payroll_employee_count",
            "payroll_grand_total",
            "payroll_v2",
        }.issubset(payload)
        assert payload["selected_office"] == "535470"
        assert payload["currency"] == "VND"
        assert payload["payroll_employee_count"] == 1
        assert payload["payroll_v2"]["employee_key"] == "E001"
    finally:
        main.app.dependency_overrides.pop(require_auth, None)
        wages_service.register_wages_service_dependencies(
            cached_labor_directory=main.cached_labor_directory,
            clean_cell_text=main.clean_cell_text,
            normalize_hrm_code=main.normalize_hrm_code,
            labor_employee_key=main.labor_employee_key,
            normalize_text=main.normalize_text,
            cached_pricing=main.cached_pricing,
            pricing_for_office=main.pricing_for_office,
            analysis_data=main.analysis_data,
            apply_filters=main.apply_filters,
            to_float_series=main.to_float_series,
            read_ktc1_shift_schedule=main.read_ktc1_shift_schedule,
            allocate_office_wage_by_shift_schedule=main.allocate_office_wage_by_shift_schedule,
            build_collection=main.build_collection,
            build_transport=main.build_transport,
            build_delivery=main.build_delivery,
            normalize_month=main.normalize_month,
            normalize_shift=main.normalize_shift,
            month_label=main.month_label,
            shift_labels_provider=lambda: main.SHIFT_LABELS,
        )
