from fastapi.testclient import TestClient
import pytest

from webapp.main import app
from webapp.services import attendance_530100_service


client = TestClient(app)


def _labor_rows():
    return {
        "rows": [
            {
                "employee_key": "HRM::00000001",
                "office_code": "530100",
                "employee_code": "00000001",
                "employee_name": "Nguyen Van A",
                "phone": "",
                "job_title": "Khai thac vien",
                "contract_type": "HDLD",
                "process_guess": "Khai thac",
            },
            {
                "employee_key": "HRM::00000002",
                "office_code": "530100",
                "employee_code": "00000002",
                "employee_name": "Tran Van B",
                "phone": "",
                "job_title": "Ca truong",
                "contract_type": "HDLD",
                "process_guess": "Khai thac",
            },
            {
                "employee_key": "HRM::99999999",
                "office_code": "535470",
                "employee_code": "99999999",
                "employee_name": "Ngoai Buu Cuc",
                "phone": "",
                "job_title": "Khac",
                "contract_type": "HDLD",
                "process_guess": "Khac",
            },
        ]
    }


def test_get_attendance_530100_labor_filters_only_530100(monkeypatch):
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())

    payload = attendance_530100_service.get_attendance_530100_labor()

    assert payload["count"] == 2
    assert all(row["employee_key"] != "HRM::99999999" for row in payload["rows"])


def test_save_attendance_530100_validates_role_coefficients(monkeypatch):
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    monkeypatch.setattr(attendance_530100_service, "load_attendance_530100_payload", lambda: {"office_code": "530100", "rows": [], "updated_at": None})
    monkeypatch.setattr(attendance_530100_service, "save_attendance_530100_payload", lambda payload: None)

    valid_ca_truong = attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            {
                "date": "2026-06-01",
                "shift_code": "CA1",
                "employee_key": "HRM::00000002",
                "role": "CA_TRUONG",
                "quality_coefficient": 1.2,
            }
        ],
    )
    assert valid_ca_truong["rows"][0]["valid_status"] in {"VALID", "WARNING"}

    valid_ktv_min = attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            {
                "date": "2026-06-01",
                "shift_code": "CA1",
                "employee_key": "HRM::00000001",
                "role": "KTV",
                "quality_coefficient": 0.7,
            },
            {
                "date": "2026-06-01",
                "shift_code": "CA1",
                "employee_key": "HRM::00000002",
                "role": "CA_TRUONG",
                "quality_coefficient": 1.2,
            },
        ],
    )
    assert valid_ktv_min["rows"][0]["valid_status"] in {"VALID", "WARNING"}

    valid_ktv_max = attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            {
                "date": "2026-06-02",
                "shift_code": "CA2",
                "employee_key": "HRM::00000001",
                "role": "KTV",
                "quality_coefficient": 1.0,
            },
            {
                "date": "2026-06-02",
                "shift_code": "CA2",
                "employee_key": "HRM::00000002",
                "role": "CA_TRUONG",
                "quality_coefficient": 1.2,
            },
        ],
    )
    assert valid_ktv_max["rows"][0]["valid_status"] in {"VALID", "WARNING"}


def test_save_attendance_530100_rejects_invalid_coefficients(monkeypatch):
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    monkeypatch.setattr(attendance_530100_service, "load_attendance_530100_payload", lambda: {"office_code": "530100", "rows": [], "updated_at": None})
    monkeypatch.setattr(attendance_530100_service, "save_attendance_530100_payload", lambda payload: None)

    for row in [
        {"date": "2026-06-01", "shift_code": "CA1", "employee_key": "HRM::00000002", "role": "CA_TRUONG", "quality_coefficient": 1.3},
        {"date": "2026-06-01", "shift_code": "CA1", "employee_key": "HRM::00000001", "role": "KTV", "quality_coefficient": 0.6},
        {"date": "2026-06-01", "shift_code": "CA1", "employee_key": "HRM::00000001", "role": "KTV", "quality_coefficient": 1.1},
    ]:
        with pytest.raises(Exception) as exc:
            attendance_530100_service.save_attendance_530100(2026, 6, [row])
        assert "khong hop le" in str(exc.value).lower() or "detail" in str(exc.value).lower()


def test_attendance_530100_api_rejects_other_office_code_when_logged_in():
    from webapp import auth

    token = "attendance-test-token"
    auth.AUTH_SESSIONS[token] = {
        "username": "bcktc1",
        "allowed_offices": ["530100"],
        "default_office": "530100",
        "is_admin": False,
    }
    try:
        response = client.post(
            "/api/attendance/530100",
            cookies={"auth_token": token},
            json={"office_code": "535470", "year": 2026, "month": 6, "rows": []},
        )
        assert response.status_code == 400
        assert response.json()["detail"] == "office_code phai la 530100"
    finally:
        auth.AUTH_SESSIONS.pop(token, None)
