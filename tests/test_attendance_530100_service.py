from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook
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


def _payload_store():
    return {
        "value": {
            "version": 2,
            "office_code": "530100",
            "months": {},
            "updated_at": None,
            "migrated_from_legacy": False,
        }
    }


def _patch_store(monkeypatch, store):
    monkeypatch.setattr(attendance_530100_service, "load_attendance_530100_payload", lambda: store["value"])
    monkeypatch.setattr(attendance_530100_service, "save_attendance_530100_payload", lambda payload: store.__setitem__("value", payload))


def _row(employee_key: str, role: str, coefficient: float, date_text: str = "2026-06-01", shift_code: str = "CA1"):
    return {
        "date": date_text,
        "shift_code": shift_code,
        "employee_key": employee_key,
        "role": role,
        "quality_coefficient": coefficient,
    }


def test_get_attendance_530100_labor_filters_only_530100(monkeypatch):
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())

    payload = attendance_530100_service.get_attendance_530100_labor()

    assert payload["count"] == 2
    assert all(row["employee_key"] != "HRM::99999999" for row in payload["rows"])


def test_save_attendance_530100_validates_role_coefficients(monkeypatch):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)

    valid_payload = attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            _row("HRM::00000001", "KTV", 1.0),
            _row("HRM::00000002", "CA_TRUONG", 1.2),
        ],
        user={"username": "bcktc1", "allowed_offices": ["530100"], "is_admin": False},
    )

    assert valid_payload["status"] == "DRAFT"
    assert valid_payload["rows"][0]["valid_status"] in {"VALID", "WARNING"}
    assert "2026-06" in store["value"]["months"]


def test_save_attendance_530100_creates_new_month_when_missing(monkeypatch):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)

    payload = attendance_530100_service.save_attendance_530100(
        None,
        "2026-07",
        [
            _row("HRM::00000001", "KTV", 1.0, date_text="2026-07-01"),
            _row("HRM::00000002", "CA_TRUONG", 1.2, date_text="2026-07-01"),
        ],
        user={"username": "bcktc1", "allowed_offices": ["530100"], "is_admin": False},
    )

    assert payload["status"] == "DRAFT"
    assert "2026-07" in store["value"]["months"]


def test_save_attendance_530100_normalizes_month_text(monkeypatch):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)

    payload = attendance_530100_service.save_attendance_530100(
        None,
        "2026-6",
        [
            _row("HRM::00000001", "KTV", 1.0, date_text="2026-06-01"),
            _row("HRM::00000002", "CA_TRUONG", 1.2, date_text="2026-06-01"),
        ],
        user={"username": "bcktc1", "allowed_offices": ["530100"], "is_admin": False},
    )

    assert payload["month"] == 6
    assert "2026-06" in store["value"]["months"]


def test_save_attendance_530100_rejects_invalid_coefficients(monkeypatch):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)

    for row in [
        _row("HRM::00000002", "CA_TRUONG", 1.3),
        _row("HRM::00000001", "KTV", 0.6),
        _row("HRM::00000001", "KTV", 1.1),
    ]:
        with pytest.raises(Exception) as exc:
            attendance_530100_service.save_attendance_530100(2026, 6, [row], user={"username": "u"})
        assert "khong hop le" in str(exc.value).lower() or "detail" in str(exc.value).lower()


def test_lock_and_unlock_attendance_530100_month(monkeypatch):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)

    attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            _row("HRM::00000001", "KTV", 1.0),
            _row("HRM::00000002", "CA_TRUONG", 1.2),
        ],
        user={"username": "bcktc1", "allowed_offices": ["530100"], "is_admin": False},
    )
    locked = attendance_530100_service.lock_attendance_530100_month("2026-06", {"username": "admin", "allowed_offices": ["530100"], "is_admin": True})
    assert locked["status"] == "LOCKED"

    with pytest.raises(Exception) as exc:
        attendance_530100_service.save_attendance_530100(2026, 6, [_row("HRM::00000001", "KTV", 1.0)], user={"username": "bcktc1"})
    assert "không được sửa" in str(exc.value).lower() or "khong duoc sua" in str(exc.value).lower()

    unlocked = attendance_530100_service.unlock_attendance_530100_month("2026-06", "Mo khoa de sua", {"username": "admin", "allowed_offices": ["530100"], "is_admin": True})
    assert unlocked["status"] == "UNLOCKED"

    history = attendance_530100_service.get_attendance_530100_history("2026-06")
    assert history["count"] >= 3
    assert {row["action"] for row in history["rows"]}.issuperset({"SAVE", "LOCK", "UNLOCK"})


def test_unlock_attendance_530100_requires_reason(monkeypatch):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)

    attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            _row("HRM::00000001", "KTV", 1.0),
            _row("HRM::00000002", "CA_TRUONG", 1.2),
        ],
        user={"username": "bcktc1", "allowed_offices": ["530100"], "is_admin": False},
    )
    attendance_530100_service.lock_attendance_530100_month("2026-06", {"username": "admin", "allowed_offices": ["530100"], "is_admin": True})

    with pytest.raises(Exception) as exc:
        attendance_530100_service.unlock_attendance_530100_month("2026-06", "", {"username": "admin", "allowed_offices": ["530100"], "is_admin": True})
    assert "ly do" in str(exc.value).lower() or "lý do" in str(exc.value).lower()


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


def test_attendance_530100_api_save_accepts_month_text(monkeypatch):
    from webapp import auth

    token = "attendance-save-token"
    auth.AUTH_SESSIONS[token] = {
        "username": "bcktc1",
        "allowed_offices": ["530100"],
        "default_office": "530100",
        "is_admin": False,
    }
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    store = _payload_store()
    _patch_store(monkeypatch, store)
    try:
        response = client.post(
            "/api/attendance/530100",
            cookies={"auth_token": token},
            json={
                "office_code": "530100",
                "month": "2026-6",
                "rows": [
                    _row("HRM::00000001", "KTV", 1.0),
                    _row("HRM::00000002", "CA_TRUONG", 1.2),
                ],
            },
        )
        assert response.status_code == 200
        assert response.json()["month"] == 6
    finally:
        auth.AUTH_SESSIONS.pop(token, None)


def test_export_attendance_530100_workbook_contains_expected_sheets(monkeypatch, tmp_path):
    store = _payload_store()
    monkeypatch.setattr(attendance_530100_service, "cached_labor_directory", lambda: _labor_rows())
    _patch_store(monkeypatch, store)
    monkeypatch.setattr(attendance_530100_service, "tempfile", __import__("tempfile"))

    attendance_530100_service.save_attendance_530100(
        2026,
        6,
        [
            _row("HRM::00000001", "KTV", 1.0),
            _row("HRM::00000002", "CA_TRUONG", 1.2),
        ],
        user={"username": "bcktc1", "allowed_offices": ["530100"], "is_admin": False},
    )

    export_path = attendance_530100_service.export_attendance_530100(2026, 6)
    try:
        workbook = load_workbook(export_path)
        assert {"ChamCong_530100", "DanhSach_LaoDong_530100", "QuyDinh_HeSo", "TongHop", "TrangThaiThang"}.issubset(set(workbook.sheetnames))

        detail_sheet = workbook["ChamCong_530100"]
        meta_sheet = workbook["TrangThaiThang"]
        assert detail_sheet.max_row >= 2
        assert detail_sheet["A2"].value == "2026-06-01"
        assert meta_sheet["A2"].value == "530100"
        assert meta_sheet["C2"].value == "2026-06"
        assert meta_sheet["D2"].value in {"DRAFT", "UNLOCKED", "LOCKED"}
    finally:
        Path(export_path).unlink(missing_ok=True)
