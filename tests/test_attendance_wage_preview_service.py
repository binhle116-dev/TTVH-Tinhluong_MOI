from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from webapp.main import app
from webapp.services import attendance_wage_preview_service


client = TestClient(app)


def _attendance_payload(status: str = "DRAFT") -> dict:
    return {
        "office_code": "530100",
        "office_name": "KTC1 Hue 1",
        "year": 2026,
        "month": 6,
        "count": 3,
        "status": status,
        "rows": [
            {
                "date": "2026-06-01",
                "employee_key": "HRM::00000001",
                "employee_code": "00000001",
                "employee_name": "Nguyen Van A",
                "role_label": "KTV",
                "shift_code": "CA1",
                "quality_coefficient": 1.0,
                "valid_status": "VALID",
                "validation_message": "",
            },
            {
                "date": "2026-06-02",
                "employee_key": "HRM::00000001",
                "employee_code": "00000001",
                "employee_name": "Nguyen Van A",
                "role_label": "KTV",
                "shift_code": "CA2",
                "quality_coefficient": 0.9,
                "valid_status": "WARNING",
                "validation_message": "Mot nguoi nhieu ca cung ngay.",
            },
            {
                "date": "2026-06-01",
                "employee_key": "HRM::00000002",
                "employee_code": "00000002",
                "employee_name": "Tran Van B",
                "role_label": "Ca truong",
                "shift_code": "CA1",
                "quality_coefficient": 1.2,
                "valid_status": "VALID",
                "validation_message": "",
            },
        ],
        "warnings": ["Mot nguoi nhieu ca cung ngay."],
    }


def _payroll_payload() -> dict:
    return {
        "selected_month": 6,
        "payroll_rows": [
            {
                "employee_key": "HRM::00000001",
                "employee_code": "00000001",
                "employee_name": "Nguyen Van A",
                "office_name": "KTC1 Hue 1",
                "total_wage": 1200000.0,
                "is_unallocated": False,
            },
            {
                "employee_key": "HRM::00000003",
                "employee_code": "00000003",
                "employee_name": "Le Van C",
                "office_name": "KTC1 Hue 1",
                "total_wage": 980000.0,
                "is_unallocated": False,
                "process_summary": {
                    "Khai thac": {"wage": 980000.0},
                },
            },
            {
                "employee_key": "UNALLOCATED::530100::Khai thac",
                "employee_code": "",
                "employee_name": "Chua phan bo",
                "office_name": "KTC1 Hue 1",
                "total_wage": 555000.0,
                "is_unallocated": True,
                "process_summary": {
                    "Khai thac": {"wage": 555000.0},
                },
            },
        ],
        "summary": {"grand_total_wage": 2735000.0},
    }


def test_build_attendance_wage_preview_returns_rows(monkeypatch):
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("DRAFT"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["office_code"] == "530100"
    assert payload["month"] == "2026-06"
    assert payload["summary"]["attendance_employee_count"] == 2
    assert payload["summary"]["payroll_employee_count"] == 2
    assert payload["summary"]["matched_employee_count"] == 1
    assert len(payload["rows"]) == 3
    assert any(row["employee_key"] == "HRM::00000001" and row["wage_current_amount"] == 1200000.0 for row in payload["rows"])
    assert payload["summary"]["preview_formula_status"] == "PENDING_APPROVAL"
    assert payload["summary"]["preview_wage_total"] is None
    assert payload["summary"]["difference_total"] is None
    assert payload["summary"]["unallocated_count"] == 1
    assert payload["summary"]["error_count"] == 0
    assert len(payload["attendance_only_employees"]) == 1
    assert len(payload["payroll_only_employees"]) == 1
    assert len(payload["unallocated_rows"]) == 1
    assert payload["unallocated_rows"][0]["process_name"] == "Khai thac"
    assert payload["payroll_only_employees"][0]["classification"] in {
        "NO_ATTENDANCE_BUT_HAS_WAGE",
        "POSSIBLE_OFFICE_SUPPORT",
        "POSSIBLE_NON_SHIFT_WORK",
        "MISSING_ATTENDANCE_ENTRY",
        "UNKNOWN",
    }


def test_build_attendance_wage_preview_summary_matches_detail_lists(monkeypatch):
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    summary = payload["summary"]

    assert summary["attendance_only_count"] == len(payload["attendance_only_employees"])
    assert summary["payroll_only_count"] == len(payload["payroll_only_employees"])
    assert summary["unallocated_count"] == len(payload["unallocated_rows"])


def test_build_attendance_wage_preview_warns_when_month_not_locked(monkeypatch):
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("DRAFT"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert any("chua chot" in warning.lower() for warning in payload["warnings"])


def test_build_attendance_wage_preview_no_unlocked_warning_when_locked(monkeypatch):
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["month_status"] == "LOCKED"
    assert not any("chua chot" in warning.lower() for warning in payload["warnings"])


def test_build_attendance_wage_preview_warns_for_mismatched_labor(monkeypatch):
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["attendance_only_count"] == 1
    assert payload["summary"]["payroll_only_count"] == 1
    assert any("cham cong nhung chua co trong luong" in warning.lower() for warning in payload["warnings"])
    assert any("luong hien co nhung khong co trong cham cong" in warning.lower() for warning in payload["warnings"])


def test_export_attendance_wage_preview_contains_expected_sheets(monkeypatch):
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    export_path = attendance_wage_preview_service.export_attendance_wage_preview("2026-06")
    try:
        workbook = load_workbook(export_path)
        assert {
            "Preview_Luong_530100",
            "ChamCong_Summary",
            "CanhBao",
            "GhiChu_CongThuc",
            "DoiSoat",
            "PayrollOnly",
            "Unallocated",
        }.issubset(set(workbook.sheetnames))
        formula_sheet = workbook["GhiChu_CongThuc"]
        warning_sheet = workbook["CanhBao"]
        reconciliation_sheet = workbook["DoiSoat"]
        formula_values = [cell for row in formula_sheet.iter_rows(values_only=True) for cell in row if cell]
        warning_values = [cell for row in warning_sheet.iter_rows(values_only=True) for cell in row if cell]
        reconciliation_values = [cell for row in reconciliation_sheet.iter_rows(values_only=True) for cell in row if cell]
        assert any("PENDING_APPROVAL" in str(value) for value in formula_values)
        assert any("PHUONG_AN_A" in str(value) for value in formula_values)
        assert any("PHUONG_AN_B" in str(value) for value in formula_values)
        assert any("PHUONG_AN_C" in str(value) for value in formula_values)
        assert any("ATTENDANCE_ONLY" in str(value) or "PAYROLL_ONLY" in str(value) or "UNALLOCATED" in str(value) for value in warning_values)
        assert any("payroll_only_count" in str(value) for value in reconciliation_values)
        assert any("unallocated_count" in str(value) for value in reconciliation_values)
    finally:
        Path(export_path).unlink(missing_ok=True)


def test_wage_preview_api_exists_and_requires_auth():
    for path in [
        "/api/attendance/530100/wage-preview?month=2026-06",
        "/api/attendance/530100/wage-preview/export?month=2026-06",
    ]:
        response = client.get(path)
        assert response.status_code == 401
        assert response.status_code != 404


def test_wage_preview_check_scripts_exist():
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "scripts" / "check_attendance_530100_wage_preview.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_wage_reconciliation.ps1").exists()
