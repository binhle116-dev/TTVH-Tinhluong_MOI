import json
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


def _write_rules(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def test_validate_reconciliation_rules_payload_accepts_valid_classification():
    payload = {
        "payroll_only_classification": {
            "HRM::00000003": {
                "classification": "POSSIBLE_NON_SHIFT_WORK",
                "note": "ok",
                "exclude_from_formula_preview": True,
            }
        },
        "unallocated_classification": {
            "KHAI_THAC": {
                "classification": "AGGREGATE_PROCESS",
                "note": "ok",
                "exclude_from_formula_preview": False,
            }
        },
    }
    result = attendance_wage_preview_service.validate_reconciliation_rules_payload(payload)
    assert result["valid"] is True
    assert result["errors"] == []


def test_validate_reconciliation_rules_payload_rejects_invalid_classification():
    payload = {
        "payroll_only_classification": {
            "HRM::00000003": {
                "classification": "BAD_VALUE",
                "note": "x",
                "exclude_from_formula_preview": True,
            }
        },
        "unallocated_classification": {},
    }
    result = attendance_wage_preview_service.validate_reconciliation_rules_payload(payload)
    assert result["valid"] is False
    assert any("classification khong hop le" in item for item in result["errors"])


def test_build_rules_payload_from_template_rows_dry_shape():
    payload = attendance_wage_preview_service.build_rules_payload_from_template_rows(
        [
            {
                "employee_key": "HRM::00000003",
                "manual_classification": "POSSIBLE_NON_SHIFT_WORK",
                "manual_note": "manual",
                "exclude_from_formula_preview": "true",
            }
        ],
        [
            {
                "process_key": "KHAI_THAC",
                "manual_classification": "AGGREGATE_PROCESS",
                "manual_note": "manual",
                "exclude_from_formula_preview": "false",
            }
        ],
    )
    assert payload["payroll_only_classification"]["HRM::00000003"]["exclude_from_formula_preview"] is True
    assert payload["unallocated_classification"]["KHAI_THAC"]["classification"] == "AGGREGATE_PROCESS"


def test_build_reconciliation_template_returns_expected_columns(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_reconciliation_template("2026-06")

    assert payload["payroll_only_rows"][0]["auto_classification"]
    assert "manual_classification" in payload["payroll_only_rows"][0]
    assert "process_key" in payload["unallocated_rows"][0]


def test_build_attendance_wage_preview_returns_rows(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("DRAFT"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["office_code"] == "530100"
    assert payload["month"] == "2026-06"
    assert payload["summary"]["attendance_employee_count"] == 2
    assert payload["summary"]["payroll_employee_count"] == 2
    assert payload["summary"]["matched_employee_count"] == 1
    assert len(payload["rows"]) == 3
    assert payload["summary"]["preview_formula_status"] == "PENDING_APPROVAL"
    assert payload["summary"]["reconciliation_ready"] is False
    assert payload["payroll_only_employees"][0]["classification_source"] == "AUTO"
    assert payload["unallocated_rows"][0]["process_key"] == "KHAI_THAC"


def test_build_attendance_wage_preview_summary_matches_detail_lists(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    summary = payload["summary"]

    assert summary["attendance_only_count"] == len(payload["attendance_only_employees"])
    assert summary["payroll_only_count"] == len(payload["payroll_only_employees"])
    assert summary["unallocated_count"] == len(payload["unallocated_rows"])
    assert summary["payroll_only_needs_review_count"] == 1
    assert summary["unallocated_needs_review_count"] == 1


def test_build_attendance_wage_preview_applies_manual_payroll_only_rule(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    _write_rules(
        rules_path,
        {
            "payroll_only_classification": {
                "HRM::00000003": {
                    "classification": "POSSIBLE_NON_SHIFT_WORK",
                    "note": "Manual payroll note",
                    "exclude_from_formula_preview": True,
                }
            },
            "unallocated_classification": {},
        },
    )
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    row = payload["payroll_only_employees"][0]

    assert row["classification"] == "POSSIBLE_NON_SHIFT_WORK"
    assert row["manual_classification"] == "POSSIBLE_NON_SHIFT_WORK"
    assert row["manual_note"] == "Manual payroll note"
    assert row["exclude_from_formula_preview"] is True
    assert row["classification_source"] == "MANUAL"
    assert payload["summary"]["payroll_only_excluded_count"] == 1
    assert payload["summary"]["payroll_only_needs_review_count"] == 0


def test_build_attendance_wage_preview_applies_manual_unallocated_rule(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    _write_rules(
        rules_path,
        {
            "payroll_only_classification": {},
            "unallocated_classification": {
                "KHAI_THAC": {
                    "classification": "AGGREGATE_PROCESS",
                    "note": "Manual unallocated note",
                    "exclude_from_formula_preview": True,
                }
            },
        },
    )
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    row = payload["unallocated_rows"][0]

    assert row["classification"] == "AGGREGATE_PROCESS"
    assert row["manual_classification"] == "AGGREGATE_PROCESS"
    assert row["manual_note"] == "Manual unallocated note"
    assert row["exclude_from_formula_preview"] is True
    assert row["classification_source"] == "MANUAL"
    assert payload["summary"]["unallocated_excluded_count"] == 1
    assert payload["summary"]["unallocated_needs_review_count"] == 0


def test_build_attendance_wage_preview_reconciliation_ready_false_when_unknown(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    _write_rules(
        rules_path,
        {
            "payroll_only_classification": {
                "HRM::00000003": {
                    "classification": "UNKNOWN",
                    "note": "",
                    "exclude_from_formula_preview": False,
                }
            },
            "unallocated_classification": {
                "KHAI_THAC": {
                    "classification": "UNKNOWN",
                    "note": "",
                    "exclude_from_formula_preview": False,
                }
            },
        },
    )
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["reconciliation_ready"] is False
    assert payload["summary"]["payroll_only_needs_review_count"] == 1
    assert payload["summary"]["unallocated_needs_review_count"] == 1


def test_export_attendance_wage_preview_contains_expected_sheets_and_columns(monkeypatch, tmp_path):
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    _write_rules(
        rules_path,
        {
            "payroll_only_classification": {
                "HRM::00000003": {
                    "classification": "POSSIBLE_NON_SHIFT_WORK",
                    "note": "Manual payroll note",
                    "exclude_from_formula_preview": True,
                }
            },
            "unallocated_classification": {
                "KHAI_THAC": {
                    "classification": "AGGREGATE_PROCESS",
                    "note": "Manual unallocated note",
                    "exclude_from_formula_preview": True,
                }
            },
        },
    )
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", rules_path)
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
        payroll_headers = [cell.value for cell in workbook["PayrollOnly"][1]]
        unallocated_headers = [cell.value for cell in workbook["Unallocated"][1]]
        assert "auto_classification" in payroll_headers
        assert "manual_classification" in payroll_headers
        assert "classification_source" in payroll_headers
        assert "process_key" in unallocated_headers
        assert "auto_classification" in unallocated_headers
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


def test_wage_preview_scripts_exist():
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "scripts" / "check_attendance_530100_wage_preview.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_wage_reconciliation.ps1").exists()
    assert (repo_root / "scripts" / "init_attendance_530100_reconciliation_rules.ps1").exists()
    assert (repo_root / "scripts" / "export_attendance_530100_reconciliation_template.ps1").exists()
    assert (repo_root / "scripts" / "import_attendance_530100_reconciliation_rules.ps1").exists()
    assert (repo_root / "scripts" / "validate_attendance_530100_reconciliation_rules.ps1").exists()
