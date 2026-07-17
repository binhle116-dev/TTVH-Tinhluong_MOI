from fastapi.testclient import TestClient

from webapp.main import app


client = TestClient(app)


def assert_status(path: str, expected: int):
    response = client.get(path)
    assert response.status_code == expected
    assert response.status_code != 404


def test_public_routes_without_login():
    assert_status("/", 200)
    assert_status("/api/health", 200)


def test_protected_routes_without_login_return_401_not_404():
    protected_paths = [
        "/api/session",
        "/api/filters",
        "/api/overview",
        "/api/transport",
        "/api/collection",
        "/api/delivery",
        "/api/downloads",
        "/api/download-report?kind=bundle&month=1",
        "/api/download-payslip?month=1&employee_key=test",
        "/api/wages",
        "/api/system/operations-health",
        "/api/attendance/530100",
        "/api/attendance/530100/wage-preview?month=2026-06",
        "/api/attendance/530100/wage-preview/export?month=2026-06",
        "/api/attendance/530100/allocation-comparison?month=2026-06",
        "/api/attendance/530100/allocation-comparison/export?month=2026-06",
    ]
    for path in protected_paths:
        assert_status(path, 401)


def test_attendance_save_routes_without_login_are_registered():
    for path in ["/api/attendance/530100", "/api/attendance/530100/save"]:
        response = client.post(path, json={"rows": []})
        assert response.status_code == 401
        assert response.status_code != 404


def test_khl_page_without_login_is_registered():
    response = client.get("/khl")
    assert response.status_code in {401, 200}
    assert response.status_code != 404
