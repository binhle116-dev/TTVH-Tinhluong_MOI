import json
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from webapp.main import app
from webapp.services import attendance_wage_allocation_comparison_service
from webapp.services import attendance_wage_preview_service


client = TestClient(app)


def _attendance_payload(status: str = "DRAFT", rows: list[dict] | None = None) -> dict:
    return {
        "office_code": "530100",
        "office_name": "KTC1 Hue 1",
        "year": 2026,
        "month": 6,
        "count": len(rows or []),
        "status": status,
        "rows": rows
        or [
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
                "employee_code": "",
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


def _payroll_payload(rows: list[dict] | None = None) -> dict:
    payroll_rows = rows or [
        {
            "employee_key": "HRM::00000001",
            "employee_code": " 00000001 ",
            "employee_name": "Nguyen Van A",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 1200000.0,
            "is_unallocated": False,
        },
        {
            "employee_key": "HRM::00000003",
            "employee_code": "00000003",
            "employee_name": "Le Van C",
            "office_code": "530100",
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
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 555000.0,
            "is_unallocated": True,
            "process_summary": {
                "Khai thac": {"wage": 555000.0},
            },
        },
    ]
    return {
        "selected_month": 6,
        "payroll_rows": payroll_rows,
        "summary": {
            "grand_total_wage": round(sum(float(row.get("total_wage", 0.0) or 0.0) for row in payroll_rows), 2),
        },
    }


def _payroll_unallocated_only_payload(amount: float = 555000.0) -> dict:
    return _payroll_payload(
        rows=[
            {
                "employee_key": "UNALLOCATED::530100::Khai thac",
                "employee_code": "",
                "employee_name": "Chua phan bo",
                "office_code": "530100",
                "office_name": "KTC1 Hue 1",
                "total_wage": amount,
                "is_unallocated": True,
                "process_summary": {
                    "Khai thac": {"wage": amount},
                },
            }
        ]
    )


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _patch_rule_paths(monkeypatch, tmp_path):
    reconciliation_path = tmp_path / "attendance_530100_reconciliation_rules.json"
    employee_match_path = tmp_path / "attendance_530100_employee_match_rules.json"
    monkeypatch.setattr(attendance_wage_preview_service, "RECONCILIATION_RULES_PATH", reconciliation_path)
    monkeypatch.setattr(attendance_wage_preview_service, "EMPLOYEE_MATCH_RULES_PATH", employee_match_path)
    return reconciliation_path, employee_match_path


def test_normalize_employee_helpers_are_stable():
    assert attendance_wage_preview_service.normalize_employee_code(" 00 01 ") == "0001"
    assert attendance_wage_preview_service.normalize_employee_name("  Nguyen   Van A  ") == "nguyen van a"
    assert attendance_wage_preview_service.build_employee_key(" 0001 ", " Nguyen Van A ", "530100") == "HRM::0001"
    assert attendance_wage_preview_service.build_employee_key("", " Nguyen   Van A ", "530100") == "NAME::530100::nguyen van a"


def test_validate_reconciliation_rules_payload_accepts_valid_classification():
    payload = {
        "attendance_only_classification": {
            "HRM::00000002": {
                "classification": "MISSING_PAYROLL_ENTRY",
                "note": "ok",
                "exclude_from_formula_preview": False,
            }
        },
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


def test_validate_reconciliation_rules_payload_accepts_manual_classification_without_legacy_fields():
    payload = {
        "attendance_only_classification": {
            "HRM::00073099": {
                "manual_classification": "VALID_ATTENDANCE_ONLY_FOR_ALLOCATION",
                "manual_note": "confirmed",
                "exclude_from_formula_preview": False,
            }
        },
        "payroll_only_classification": {},
        "unallocated_classification": {},
    }
    result = attendance_wage_preview_service.validate_reconciliation_rules_payload(payload)
    assert result["valid"] is True
    assert result["errors"] == []


def test_build_attendance_wage_preview_applies_manual_attendance_only_rule(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
        {
            "attendance_only_classification": {
                "NAME::530100::tran van b": {
                    "classification": "VALID_ATTENDANCE_ONLY_FOR_ALLOCATION",
                    "note": "Manual attendance note",
                    "exclude_from_formula_preview": True,
                }
            },
            "payroll_only_classification": {},
            "unallocated_classification": {},
        },
    )
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    row = payload["attendance_only_employees"][0]

    assert row["classification_source"] == "MANUAL"
    assert row["manual_note"] == "Manual attendance note"
    assert payload["summary"]["attendance_only_excluded_count"] == 1


def test_build_attendance_wage_preview_matches_attendance_only_rule_by_hrm_employee_code(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
        {
            "attendance_only_classification": {
                "HRM::00073099": {
                    "classification": "VALID_ATTENDANCE_ONLY_FOR_ALLOCATION",
                    "note": "Confirmed by HRM key",
                    "exclude_from_formula_preview": False,
                }
            },
            "payroll_only_classification": {},
            "unallocated_classification": {},
        },
    )
    attendance_rows = [
        {
            "date": "2026-06-01",
            "employee_key": "",
            "employee_code": "00073099",
            "employee_name": "Nguyen Van D",
            "role_label": "KTV",
            "shift_code": "CA1",
            "quality_coefficient": 1.0,
            "valid_status": "VALID",
            "validation_message": "",
        }
    ]
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "get_attendance_530100",
        lambda **_: _attendance_payload("LOCKED", rows=attendance_rows),
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_payload(rows=[]),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    row = payload["attendance_only_employees"][0]
    assert row["rule_key_matched"] == "HRM::00073099"
    assert row["classification"] == "VALID_ATTENDANCE_ONLY_FOR_ALLOCATION"
    assert row["needs_review"] is False


def test_reconciliation_ready_false_when_attendance_only_unknown(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
        {
            "attendance_only_classification": {
                "NAME::530100::tran van b": {
                    "classification": "UNKNOWN",
                    "note": "Need review",
                    "exclude_from_formula_preview": False,
                }
            },
            "payroll_only_classification": {},
            "unallocated_classification": {},
        },
    )
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(555000.0),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["attendance_only_needs_review_count"] == 2
    assert payload["summary"]["reconciliation_ready"] is False


def test_build_attendance_wage_preview_matches_by_same_employee_code(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["matched_employee_count"] == 1
    assert payload["summary"]["attendance_only_count"] == 1
    assert payload["summary"]["payroll_only_count"] == 1
    assert payload["summary"]["payroll_source_status"] == "PERSONAL_AND_UNALLOCATED"
    assert payload["matched_keys"][0]["reason"] == "MATCHED_BY_NORMALIZED_EMPLOYEE_KEY"


def test_build_attendance_wage_preview_does_not_auto_match_similar_name_only(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    attendance_rows = [
        {
            "date": "2026-06-01",
            "employee_key": "",
            "employee_code": "",
            "employee_name": "Tran Van B",
            "role_label": "KTV",
            "shift_code": "CA1",
            "quality_coefficient": 1.0,
            "valid_status": "VALID",
            "validation_message": "",
        }
    ]
    payroll_rows = [
        {
            "employee_key": "HRM::999",
            "employee_code": "999",
            "employee_name": " tran  van   b ",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 500000.0,
            "is_unallocated": False,
            "process_summary": {"Khai thac": {"wage": 500000.0}},
        }
    ]
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "get_attendance_530100",
        lambda **_: _attendance_payload("LOCKED", rows=attendance_rows),
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_payload(rows=payroll_rows),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["matched_employee_count"] == 0
    assert payload["summary"]["attendance_only_count"] == 1
    assert payload["summary"]["payroll_only_count"] == 1
    assert payload["summary"]["possible_match_count"] == 1
    assert payload["possible_matches"][0]["reason"] == "SAME_NORMALIZED_NAME_DIFFERENT_KEY"


def test_build_attendance_wage_preview_applies_manual_employee_match_rule(monkeypatch, tmp_path):
    _, employee_match_path = _patch_rule_paths(monkeypatch, tmp_path)
    attendance_rows = [
        {
            "date": "2026-06-01",
            "employee_key": "",
            "employee_code": "",
            "employee_name": "Tran Van B",
            "role_label": "KTV",
            "shift_code": "CA1",
            "quality_coefficient": 1.0,
            "valid_status": "VALID",
            "validation_message": "",
        }
    ]
    payroll_rows = [
        {
            "employee_key": "HRM::999",
            "employee_code": "999",
            "employee_name": "tran van b",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 500000.0,
            "is_unallocated": False,
            "process_summary": {"Khai thac": {"wage": 500000.0}},
        }
    ]
    _write_json(
        employee_match_path,
        {
            "manual_employee_matches": {
                "NAME::530100::tran van b": {
                    "payroll_employee_key": "HRM::999",
                    "note": "Confirmed by business",
                }
            }
        },
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "get_attendance_530100",
        lambda **_: _attendance_payload("LOCKED", rows=attendance_rows),
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_payload(rows=payroll_rows),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["matched_employee_count"] == 1
    assert payload["summary"]["manual_matches_applied_count"] == 1
    assert payload["matched_keys"][0]["reason"] == "MATCHED_BY_MANUAL_RULE"
    assert payload["matched_keys"][0]["manual_match_note"] == "Confirmed by business"


def test_build_attendance_wage_preview_warns_when_payroll_has_amount_but_no_employee_rows(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    payroll_rows = [
        {
            "employee_key": "UNALLOCATED::530100::Khai thac",
            "employee_code": "",
            "employee_name": "Chua phan bo",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 555000.0,
            "is_unallocated": True,
            "process_summary": {"Khai thac": {"wage": 555000.0}},
        }
    ]
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_payload(rows=payroll_rows),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["payroll_source_status"] == "ONLY_UNALLOCATED"
    assert payload["summary"]["payroll_employee_row_count"] == 0
    assert payload["summary"]["payroll_unallocated_row_count"] == 1
    assert any(item["type"] == "PAYROLL_HAS_AMOUNT_BUT_NO_EMPLOYEE_ROWS" for item in payload["warning_items"])


def test_build_attendance_wage_preview_allocates_only_unallocated_by_coefficient(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(555001.0),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview(
        "2026-06",
        allocation_method=attendance_wage_preview_service.ALLOCATION_METHOD_A1,
    )

    assert payload["summary"]["payroll_source_status"] == "ONLY_UNALLOCATED"
    assert payload["summary"]["allocation_status"] == "PREVIEW_ONLY"
    assert payload["summary"]["allocation_method"] == attendance_wage_preview_service.ALLOCATION_METHOD_A1
    assert payload["summary"]["allocation_total_amount"] == 555001
    assert payload["summary"]["allocation_allocated_total"] == 555001
    assert payload["summary"]["allocation_rounding_difference"] == 0
    assert payload["summary"]["allocation_employee_count"] == 2
    assert payload["summary"]["preview_wage_total"] == 555001

    rows = {row["employee_name"]: row for row in payload["rows"]}
    assert rows["Nguyen Van A"]["allocated_preview_amount"] > rows["Tran Van B"]["allocated_preview_amount"]
    assert rows["Tran Van B"]["allocation_weight"] == 1.2
    assert rows["Nguyen Van A"]["allocation_weight"] == 1.9
    assert sum(int(row.get("allocated_preview_amount") or 0) for row in payload["rows"]) == 555001


def test_build_attendance_wage_preview_allocates_only_unallocated_by_shift_count(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(300000.0),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview(
        "2026-06",
        allocation_method=attendance_wage_preview_service.ALLOCATION_METHOD_A2,
    )

    rows = {row["employee_name"]: row for row in payload["rows"]}
    assert payload["summary"]["allocation_status"] == "PREVIEW_ONLY"
    assert payload["summary"]["allocation_method"] == attendance_wage_preview_service.ALLOCATION_METHOD_A2
    assert rows["Nguyen Van A"]["allocated_preview_amount"] == 200000
    assert rows["Tran Van B"]["allocated_preview_amount"] == 100000
    assert rows["Nguyen Van A"]["allocation_weight"] == 2.0
    assert rows["Tran Van B"]["allocation_weight"] == 1.0


def test_build_attendance_wage_preview_cannot_allocate_zero_weight(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    attendance_rows = [
        {
            "date": "2026-06-01",
            "employee_key": "HRM::00000001",
            "employee_code": "00000001",
            "employee_name": "Nguyen Van A",
            "role_label": "KTV",
            "shift_code": "CA1",
            "quality_coefficient": 0,
            "valid_status": "VALID",
            "validation_message": "",
        }
    ]
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "get_attendance_530100",
        lambda **_: _attendance_payload("LOCKED", rows=attendance_rows),
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(300000.0),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview(
        "2026-06",
        allocation_method=attendance_wage_preview_service.ALLOCATION_METHOD_A1,
    )

    assert payload["summary"]["allocation_status"] == "CANNOT_ALLOCATE_ZERO_WEIGHT"
    assert payload["summary"]["allocation_allocated_total"] == 0
    assert all(row["allocated_preview_amount"] is None for row in payload["rows"])


def test_build_attendance_wage_preview_warns_when_month_unlocked_for_allocation(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("DRAFT"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(300000.0),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["allocation_status"] == "PREVIEW_ONLY"
    assert "Du lieu cham cong chua chot, chi xem thu." in (payload["warnings"] or [])
    assert payload["summary"]["allocation_warning_count"] >= 1


def test_build_attendance_wage_preview_applies_manual_payroll_only_rule(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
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
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    row = payload["payroll_only_employees"][0]

    assert row["classification_source"] == "MANUAL"
    assert row["manual_note"] == "Manual payroll note"
    assert payload["summary"]["payroll_only_excluded_count"] == 1


def test_build_attendance_wage_preview_applies_manual_unallocated_rule(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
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
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    row = payload["unallocated_rows"][0]

    assert row["classification_source"] == "MANUAL"
    assert row["manual_note"] == "Manual unallocated note"
    assert payload["summary"]["unallocated_excluded_count"] == 1


def test_build_attendance_wage_preview_applies_unallocated_rule_to_multiple_rows_same_process(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
        {
            "payroll_only_classification": {},
            "unallocated_classification": {
                "KHAI_THAC": {
                    "manual_classification": "AGGREGATE_PROCESS",
                    "manual_note": "Resolved aggregate",
                    "exclude_from_formula_preview": False,
                }
            },
        },
    )
    unallocated_rows = [
        {
            "employee_key": "UNALLOCATED::530100::Khai thac::1",
            "employee_code": "",
            "employee_name": "Tong hop 1",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 300000.0,
            "is_unallocated": True,
            "process_summary": {"Khai thác": {"wage": 300000.0}},
        },
        {
            "employee_key": "UNALLOCATED::530100::Khai thac::2",
            "employee_code": "",
            "employee_name": "Tong hop 2",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 255000.0,
            "is_unallocated": True,
            "process_summary": {"KHAI_THÁC": {"wage": 255000.0}},
        },
    ]
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "get_attendance_530100",
        lambda **_: _attendance_payload("LOCKED", rows=[]),
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_payload(rows=unallocated_rows),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")

    assert payload["summary"]["unallocated_rule_matched_count"] == 2
    assert payload["summary"]["unallocated_needs_review_count"] == 0
    assert all(row["rule_key_matched"] == "KHAI_THAC" for row in payload["unallocated_rows"])
    assert all(row["needs_review"] is False for row in payload["unallocated_rows"])


def test_build_attendance_wage_preview_reconciliation_ready_when_locked_and_rules_resolved(monkeypatch, tmp_path):
    reconciliation_path, _ = _patch_rule_paths(monkeypatch, tmp_path)
    _write_json(
        reconciliation_path,
        {
            "attendance_only_classification": {
                "HRM::00073099": {
                    "manual_classification": "MISSING_PAYROLL_ENTRY",
                    "manual_note": "Confirmed waiting payroll mapping",
                    "exclude_from_formula_preview": False,
                }
            },
            "payroll_only_classification": {},
            "unallocated_classification": {
                "KHAI_THAC": {
                    "manual_classification": "AGGREGATE_PROCESS",
                    "manual_note": "Tong hop theo quy trinh",
                    "exclude_from_formula_preview": False,
                }
            },
        },
    )
    attendance_rows = [
        {
            "date": "2026-06-01",
            "employee_key": "",
            "employee_code": "00073099",
            "employee_name": "Nguyen Van D",
            "role_label": "KTV",
            "shift_code": "CA1",
            "quality_coefficient": 1.0,
            "valid_status": "VALID",
            "validation_message": "",
        }
    ]
    payroll_rows = [
        {
            "employee_key": "UNALLOCATED::530100::Khai thac",
            "employee_code": "",
            "employee_name": "Chua phan bo",
            "office_code": "530100",
            "office_name": "KTC1 Hue 1",
            "total_wage": 555000.0,
            "is_unallocated": True,
            "process_summary": {"Khai thac": {"wage": 555000.0}},
        }
    ]
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "get_attendance_530100",
        lambda **_: _attendance_payload("LOCKED", rows=attendance_rows),
    )
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_payload(rows=payroll_rows),
    )
    monkeypatch.setattr(
        attendance_wage_allocation_comparison_service,
        "build_attendance_wage_preview",
        lambda month, allocation_method=None: attendance_wage_preview_service.build_attendance_wage_preview(month, allocation_method=allocation_method),
    )

    payload = attendance_wage_preview_service.build_attendance_wage_preview("2026-06")
    comparison = attendance_wage_allocation_comparison_service.build_attendance_wage_allocation_comparison("2026-06")

    assert payload["summary"]["attendance_only_needs_review_count"] == 0
    assert payload["summary"]["unallocated_needs_review_count"] == 0
    assert payload["summary"]["reconciliation_ready"] is True
    assert comparison["readiness"]["ready_for_review"] is True


def test_build_reconciliation_template_returns_expected_columns(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(attendance_wage_preview_service, "build_payroll_v2", lambda office_code, month: _payroll_payload())

    payload = attendance_wage_preview_service.build_reconciliation_template("2026-06")

    assert payload["attendance_only_rows"][0]["auto_classification"]
    assert "manual_classification" in payload["attendance_only_rows"][0]
    assert payload["payroll_only_rows"][0]["auto_classification"]
    assert "manual_classification" in payload["payroll_only_rows"][0]
    assert "process_key" in payload["unallocated_rows"][0]


def test_build_rules_payload_from_template_rows_dry_shape():
    payload = attendance_wage_preview_service.build_rules_payload_from_template_rows(
        [
            {
                "employee_key": "NAME::530100::tran van b",
                "manual_classification": "MISSING_PAYROLL_ENTRY",
                "manual_note": "manual",
                "exclude_from_formula_preview": "false",
            }
        ],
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
    assert payload["attendance_only_classification"]["NAME::530100::tran van b"]["classification"] == "MISSING_PAYROLL_ENTRY"
    assert payload["payroll_only_classification"]["HRM::00000003"]["exclude_from_formula_preview"] is True
    assert payload["unallocated_classification"]["KHAI_THAC"]["classification"] == "AGGREGATE_PROCESS"


def test_export_attendance_wage_preview_contains_expected_sheets_and_columns(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(555000.0),
    )

    export_path = attendance_wage_preview_service.export_attendance_wage_preview("2026-06")
    try:
        workbook = load_workbook(export_path)
        assert {
            "Preview_Luong_530100",
            "ChamCong_Summary",
            "CanhBao",
            "GhiChu_CongThuc",
            "DoiSoat",
            "AttendanceOnly",
            "PayrollOnly",
            "Unallocated",
            "KeyDiagnostics",
            "PossibleMatches",
            "Allocation_Detail",
        }.issubset(set(workbook.sheetnames))
        key_headers = [cell.value for cell in workbook["KeyDiagnostics"][1]]
        preview_headers = [cell.value for cell in workbook["Preview_Luong_530100"][1]]
        attendance_only_headers = [cell.value for cell in workbook["AttendanceOnly"][1]]
        allocation_headers = [cell.value for cell in workbook["Allocation_Detail"][1]]
        summary_metrics = [workbook["DoiSoat"][f"A{row}"].value for row in range(2, 40)]
        assert "normalized_employee_code" in key_headers
        assert "reason" in key_headers
        assert "allocation_method" in preview_headers
        assert "allocation_weight" in preview_headers
        assert "allocation_ratio" in preview_headers
        assert "allocated_preview_amount" in preview_headers
        assert "allocation_note" in preview_headers
        assert "manual_classification" in attendance_only_headers
        assert "classification_source" in attendance_only_headers
        assert "allocated_preview_amount" in allocation_headers
        assert "attendance_only_excluded_count" in summary_metrics
        assert "attendance_only_needs_review_count" in summary_metrics
        assert "allocation_status" in summary_metrics
        assert "allocation_total_amount" in summary_metrics
    finally:
        Path(export_path).unlink(missing_ok=True)


def test_export_attendance_wage_preview_reflects_selected_allocation_method(monkeypatch, tmp_path):
    _patch_rule_paths(monkeypatch, tmp_path)
    monkeypatch.setattr(attendance_wage_preview_service, "get_attendance_530100", lambda **_: _attendance_payload("LOCKED"))
    monkeypatch.setattr(
        attendance_wage_preview_service,
        "build_payroll_v2",
        lambda office_code, month: _payroll_unallocated_only_payload(555000.0),
    )

    export_path = attendance_wage_preview_service.export_attendance_wage_preview(
        "2026-06",
        allocation_method=attendance_wage_preview_service.ALLOCATION_METHOD_A2,
    )
    try:
        workbook = load_workbook(export_path)
        preview_headers = [cell.value for cell in workbook["Preview_Luong_530100"][1]]
        method_col = preview_headers.index("allocation_method") + 1
        method_values = {
            workbook["Preview_Luong_530100"].cell(row=row_idx, column=method_col).value
            for row_idx in range(2, workbook["Preview_Luong_530100"].max_row + 1)
            if workbook["Preview_Luong_530100"].cell(row=row_idx, column=method_col).value
        }
        assert attendance_wage_preview_service.ALLOCATION_METHOD_A2 in method_values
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
    assert (repo_root / "scripts" / "check_attendance_530100_allocation_preview.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_wage_preview.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_wage_reconciliation.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_employee_matching.ps1").exists()
    assert (repo_root / "scripts" / "init_attendance_530100_reconciliation_rules.ps1").exists()
    assert (repo_root / "scripts" / "export_attendance_530100_reconciliation_template.ps1").exists()
    assert (repo_root / "scripts" / "import_attendance_530100_reconciliation_rules.ps1").exists()
    assert (repo_root / "scripts" / "validate_attendance_530100_reconciliation_rules.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_reconciliation_rule_application.ps1").exists()
