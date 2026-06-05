from pathlib import Path

from webapp.services import report_service
from webapp.services.report_service import VALID_REPORT_KINDS, safe_payslip_name


def test_valid_report_kinds_are_unchanged():
    assert VALID_REPORT_KINDS == {
        "item",
        "transit",
        "transport",
        "collection",
        "delivery",
        "payroll",
        "payroll_v2",
        "bundle",
    }


def test_safe_payslip_name_replaces_unsafe_characters_and_limits_length():
    unsafe = "NV 001/Nguyen Van A:*?" + ("x" * 100)

    safe = safe_payslip_name(unsafe)

    assert safe.startswith("NV_001_Nguyen_Van_A_")
    assert "/" not in safe
    assert ":" not in safe
    assert "*" not in safe
    assert "?" not in safe
    assert len(safe) == 80


def test_report_service_imports():
    assert report_service.create_payroll_report is not None
    assert report_service.create_payroll_v2_report is not None


def test_create_payroll_v2_report_uses_direct_builder(monkeypatch):
    monkeypatch.setattr(
        report_service,
        "build_payroll_v2",
        lambda office_code, month, employee_key=None: {
            "office_name": "Test Office",
            "summary": {
                "total_labor": 2,
                "active_payroll_labor": 1,
                "grand_total_wage": 1000,
                "unallocated_total_wage": 0,
            },
            "labor_directory": [],
            "process_catalog": [{"name": "Khai thac", "order": 1}],
            "payroll_rows": [],
            "variance_rows": [],
            "selected_payslip": None,
        },
    )

    report_path = report_service.create_payroll_v2_report(6, "530100")

    assert isinstance(report_path, Path)
    assert report_path.exists()
    report_path.unlink(missing_ok=True)
