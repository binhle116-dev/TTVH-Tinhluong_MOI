from pathlib import Path

from webapp.services import payroll_source_diagnostics_service


def _patch_common(monkeypatch):
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "normalize_business_office",
        lambda office_code: {"code": "530100", "name": "KTC1 Hue 1", "sql_code": "530100"},
    )
    monkeypatch.setattr(payroll_source_diagnostics_service, "available_months_for_module", lambda office_code, module: [5, 6, 7])
    monkeypatch.setattr(payroll_source_diagnostics_service, "warehouse_ready", lambda: True)
    monkeypatch.setattr(payroll_source_diagnostics_service, "cached_pricing", lambda: {"rows": [], "file": "warehouse", "source": "warehouse"})
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "build_transport",
        lambda office_code, month: {"summary": {"grand_total": 0.0}, "diagnostics": {"status": "warehouse_empty"}},
    )
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "build_collection",
        lambda office_code, month: {"summary": {"total_wage": 0.0}, "diagnostics": {"status": "warehouse_empty"}},
    )
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "build_delivery",
        lambda office_code, month: {"summary": {"total_wage": 0.0}, "diagnostics": {"status": "warehouse_empty"}},
    )
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "build_payroll_v2",
        lambda office_code, month: {"summary": {"grand_total_wage": 0.0}, "selected_month": month},
    )
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "build_wages_for_office",
        lambda office, month, day, shift: {
            "totals": {
                "items_count": 10,
                "items_wage": 0.0,
                "transit_bags": 5,
                "transit_weight_kg": 100.0,
                "transit_wage": 0.0,
                "grand_total": 0.0,
            }
        },
    )
    monkeypatch.setattr(payroll_source_diagnostics_service, "OFFICES", {"530100": object()})


def test_classify_payroll_source_status_no_rows():
    status = payroll_source_diagnostics_service.classify_payroll_source_status(
        raw_row_count=0,
        employee_row_count=0,
        unallocated_row_count=0,
        zero_amount_row_count=0,
        nonzero_amount_row_count=0,
        total_amount=0.0,
        employee_total_amount=0.0,
        unallocated_total_amount=0.0,
        warehouse_enabled=False,
        available_months=[6],
        requested_month=6,
        pricing_row_count=0,
    )
    assert status == "NO_ROWS"


def test_classify_payroll_source_status_only_unallocated():
    status = payroll_source_diagnostics_service.classify_payroll_source_status(
        raw_row_count=2,
        employee_row_count=0,
        unallocated_row_count=2,
        zero_amount_row_count=0,
        nonzero_amount_row_count=2,
        total_amount=100.0,
        employee_total_amount=0.0,
        unallocated_total_amount=100.0,
        warehouse_enabled=True,
        available_months=[6],
        requested_month=6,
        pricing_row_count=1,
    )
    assert status == "ONLY_UNALLOCATED"


def test_classify_payroll_source_status_no_employee_rows():
    status = payroll_source_diagnostics_service.classify_payroll_source_status(
        raw_row_count=2,
        employee_row_count=0,
        unallocated_row_count=0,
        zero_amount_row_count=0,
        nonzero_amount_row_count=2,
        total_amount=100.0,
        employee_total_amount=0.0,
        unallocated_total_amount=0.0,
        warehouse_enabled=True,
        available_months=[6],
        requested_month=6,
        pricing_row_count=1,
    )
    assert status == "NO_EMPLOYEE_ROWS"


def test_classify_payroll_source_status_no_active_amount():
    status = payroll_source_diagnostics_service.classify_payroll_source_status(
        raw_row_count=2,
        employee_row_count=0,
        unallocated_row_count=2,
        zero_amount_row_count=2,
        nonzero_amount_row_count=0,
        total_amount=0.0,
        employee_total_amount=0.0,
        unallocated_total_amount=0.0,
        warehouse_enabled=True,
        available_months=[6],
        requested_month=6,
        pricing_row_count=0,
    )
    assert status == "NO_ACTIVE_AMOUNT"


def test_build_payroll_source_diagnostics_runs_when_payroll_zero(monkeypatch):
    _patch_common(monkeypatch)
    monkeypatch.setattr(
        payroll_source_diagnostics_service,
        "build_payroll_board_for_office",
        lambda office_code, month, day, shift: (
            [{"process_name": "Khai thac", "total_wage": 0.0}],
            [
                {
                    "office_code": "530100",
                    "office_name": "KTC1 Hue 1",
                    "process_name": "Khai thac",
                    "employee_name": "Chua phan bo ca nhan",
                    "employee_code": "",
                    "wage": 0.0,
                    "output_count": 10,
                    "weight_kg": 0.0,
                    "trip_count": 0,
                    "granularity": "office",
                    "note": "Tong tien khai thac theo buu cuc.",
                }
            ],
        ),
    )

    payload = payroll_source_diagnostics_service.build_payroll_source_diagnostics("530100", 2026, 6)

    assert payload["status"] == "NO_ACTIVE_AMOUNT"
    assert payload["raw_row_count"] == 1
    assert payload["employee_row_count"] == 0
    assert payload["nonzero_amount_row_count"] == 0
    assert any("pricing_khaithac" in item for item in payload["warnings"])


def test_payroll_diagnostic_scripts_exist():
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "scripts" / "check_payroll_source_530100.ps1").exists()
    assert (repo_root / "scripts" / "check_payroll_source_530100_range.ps1").exists()
