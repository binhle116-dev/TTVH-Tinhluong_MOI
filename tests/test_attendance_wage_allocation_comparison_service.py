from pathlib import Path

from openpyxl import load_workbook

from webapp.services import attendance_wage_allocation_comparison_service as comparison_service


def _preview_payload(method: str, *, month_status: str = "LOCKED", reconciliation_ready: bool = True) -> dict:
    rows_common = [
        {
            "employee_key": "HRM::0001",
            "employee_code": "0001",
            "employee_name": "Nguyen Van A",
            "shift_count": 3,
            "coefficient_sum": 2.9,
            "role_summary": "KTV",
            "preview_note": "note A",
        },
        {
            "employee_key": "HRM::0002",
            "employee_code": "0002",
            "employee_name": "Tran Van B",
            "shift_count": 2,
            "coefficient_sum": 2.1,
            "role_summary": "Ca truong",
            "preview_note": "note B",
        },
    ]
    if method == comparison_service.ALLOCATION_METHOD_A1:
        rows = [
            {
                **rows_common[0],
                "allocation_weight": 2.9,
                "allocation_ratio": 0.58,
                "allocated_preview_amount": 580,
                "allocation_note": "Preview A1",
            },
            {
                **rows_common[1],
                "allocation_weight": 2.1,
                "allocation_ratio": 0.42,
                "allocated_preview_amount": 420,
                "allocation_note": "Preview A1",
            },
        ]
    else:
        rows = [
            {
                **rows_common[0],
                "allocation_weight": 3,
                "allocation_ratio": 0.6,
                "allocated_preview_amount": 600,
                "allocation_note": "Preview A2",
            },
            {
                **rows_common[1],
                "allocation_weight": 2,
                "allocation_ratio": 0.4,
                "allocated_preview_amount": 400,
                "allocation_note": "Preview A2",
            },
        ]
    return {
        "month": "2026-06",
        "month_status": month_status,
        "allocation_method": method,
        "rows": rows,
        "warnings": ["warning common"],
        "reconciliation_reasons": [] if reconciliation_ready else ["need reconciliation"],
        "summary": {
            "allocation_total_amount": 1000,
            "allocation_allocated_total": 1000,
            "allocation_rounding_difference": 0,
            "reconciliation_ready": reconciliation_ready,
            "preview_formula_status": "PENDING_APPROVAL",
            "attendance_only_count": 0,
            "payroll_only_count": 0,
            "unallocated_count": 0,
            "payroll_only_needs_review_count": 0,
            "unallocated_needs_review_count": 0,
            "error_count": 0,
        },
    }


def test_build_allocation_comparison_totals_and_differences(monkeypatch):
    monkeypatch.setattr(
        comparison_service,
        "build_attendance_wage_preview",
        lambda month, allocation_method=None: _preview_payload(allocation_method),
    )

    payload = comparison_service.build_attendance_wage_allocation_comparison("2026-06")

    assert payload["summary"]["total_amount"] == 1000
    assert payload["summary"]["a1_total"] == 1000
    assert payload["summary"]["a2_total"] == 1000
    assert payload["summary"]["employees_changed_count"] == 2
    assert payload["summary"]["recommendation_status"] == "READY_FOR_REVIEW"
    assert payload["summary"]["ready_for_review"] is True
    first_row = payload["rows"][0]
    assert first_row["difference_a1_minus_a2"] == -20
    assert payload["rows"][1]["difference_a1_minus_a2"] == 20


def test_ready_for_review_false_when_month_unlocked(monkeypatch):
    monkeypatch.setattr(
        comparison_service,
        "build_attendance_wage_preview",
        lambda month, allocation_method=None: _preview_payload(
            allocation_method,
            month_status="DRAFT",
            reconciliation_ready=False,
        ),
    )

    payload = comparison_service.build_attendance_wage_allocation_comparison("2026-06")

    assert payload["recommendation"]["recommendation_status"] == "NOT_READY"
    assert payload["summary"]["recommendation_status"] == "NOT_READY"
    assert payload["summary"]["ready_for_review"] is False
    assert payload["summary"]["reconciliation_ready"] is False
    assert any("chua LOCKED" in item for item in payload["readiness"]["blocking_reasons"])


def test_ready_for_review_false_when_reconciliation_not_ready(monkeypatch):
    monkeypatch.setattr(
        comparison_service,
        "build_attendance_wage_preview",
        lambda month, allocation_method=None: _preview_payload(
            allocation_method,
            month_status="LOCKED",
            reconciliation_ready=False,
        ),
    )

    payload = comparison_service.build_attendance_wage_allocation_comparison("2026-06")

    assert payload["summary"]["ready_for_review"] is False
    assert payload["readiness"]["allocation_comparison_status"] == "NOT_READY"
    assert any("ReconciliationReady = False" in item for item in payload["readiness"]["blocking_reasons"])


def test_ready_for_review_true_when_locked_and_reconciliation_ready(monkeypatch):
    monkeypatch.setattr(
        comparison_service,
        "build_attendance_wage_preview",
        lambda month, allocation_method=None: _preview_payload(
            allocation_method,
            month_status="LOCKED",
            reconciliation_ready=True,
        ),
    )

    payload = comparison_service.build_attendance_wage_allocation_comparison("2026-06")

    assert payload["summary"]["ready_for_review"] is True
    assert payload["readiness"]["allocation_comparison_status"] == "READY_FOR_REVIEW"
    assert payload["readiness"]["blocking_reasons"] == []


def test_export_allocation_comparison_contains_expected_sheets(monkeypatch):
    monkeypatch.setattr(
        comparison_service,
        "build_attendance_wage_preview",
        lambda month, allocation_method=None: _preview_payload(allocation_method),
    )

    export_path = comparison_service.export_attendance_wage_allocation_comparison("2026-06")
    workbook = load_workbook(export_path)

    assert workbook.sheetnames == ["SoSanh_A1_A2", "TongHop", "KhuyenNghi", "CanhBao"]
    export_path.unlink(missing_ok=True)
    export_path.parent.rmdir()


def test_allocation_comparison_script_exists():
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "scripts" / "check_attendance_530100_allocation_comparison.ps1").exists()
    assert (repo_root / "scripts" / "check_attendance_530100_allocation_readiness.ps1").exists()
