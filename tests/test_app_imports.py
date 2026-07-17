from pathlib import Path

from fastapi import FastAPI


def test_import_webapp_main_and_app_exists():
    import webapp.main as main

    assert isinstance(main.app, FastAPI)


def test_main_routers_are_registered():
    import webapp.main as main

    route_modules = {
        getattr(route.endpoint, "__module__", "")
        for route in main.app.routes
        if hasattr(route, "endpoint")
    }

    expected_modules = {
        "webapp.routers.system",
        "webapp.routers.auth_routes",
        "webapp.routers.attendance_530100",
        "webapp.routers.reports",
        "webapp.routers.dashboard",
        "webapp.routers.operations",
        "webapp.routers.khl",
        "webapp.routers.wages",
    }
    assert expected_modules.issubset(route_modules)


def test_import_rebuild_warehouse_module():
    import scripts.rebuild_warehouse as rebuild_warehouse

    assert rebuild_warehouse is not None


def test_rebuild_operation_scripts_exist():
    repo_root = Path(__file__).resolve().parents[1]
    expected_scripts = [
        "scripts/run_rebuild_warehouse_logged.ps1",
        "scripts/check_rebuild_warehouse_logs.ps1",
        "scripts/register_rebuild_warehouse_task.ps1",
        "scripts/unregister_rebuild_warehouse_task.ps1",
        "scripts/check_rebuild_warehouse_task.ps1",
    ]

    for relative_path in expected_scripts:
        assert (repo_root / relative_path).exists(), relative_path


def test_operational_backup_scripts_and_docs_exist():
    repo_root = Path(__file__).resolve().parents[1]
    expected_paths = [
        "scripts/run_backup_operational_logged.ps1",
        "scripts/check_backup_operational_logs.ps1",
        "scripts/register_backup_operational_task.ps1",
        "scripts/unregister_backup_operational_task.ps1",
        "scripts/check_backup_operational_task.ps1",
        "docs/OPERATIONAL_BACKUP_RUNBOOK.md",
    ]

    for relative_path in expected_paths:
        assert (repo_root / relative_path).exists(), relative_path


def test_operations_health_cli_script_exists():
    repo_root = Path(__file__).resolve().parents[1]
    assert (repo_root / "scripts/check_operations_health_cli.ps1").exists()


def test_attendance_530100_scripts_and_docs_exist():
    repo_root = Path(__file__).resolve().parents[1]
    expected_paths = [
        "scripts/check_attendance_530100_data.ps1",
        "scripts/archive_legacy_attendance_530100.ps1",
        "scripts/check_attendance_530100_acceptance.ps1",
        "scripts/check_attendance_530100_wage_preview.ps1",
        "scripts/check_attendance_530100_allocation_comparison.ps1",
        "scripts/check_attendance_530100_allocation_readiness.ps1",
        "scripts/check_attendance_530100_wage_reconciliation.ps1",
        "scripts/check_attendance_530100_employee_matching.ps1",
        "scripts/check_payroll_source_530100.ps1",
        "scripts/check_payroll_source_530100_range.ps1",
        "scripts/init_attendance_530100_reconciliation_rules.ps1",
        "scripts/export_attendance_530100_reconciliation_template.ps1",
        "scripts/import_attendance_530100_reconciliation_rules.ps1",
        "scripts/validate_attendance_530100_reconciliation_rules.ps1",
        "docs/ATTENDANCE_530100_UI_ACCEPTANCE.md",
        "docs/ATTENDANCE_530100_ALLOCATION_COMPARISON.md",
        "docs/ATTENDANCE_530100_WAGE_PREVIEW_RECONCILIATION.md",
        "config/attendance_530100_reconciliation_rules.sample.json",
        "config/attendance_530100_employee_match_rules.sample.json",
        "config/attendance_530100_reconciliation_rules.json",
    ]

    for relative_path in expected_paths:
        assert (repo_root / relative_path).exists(), relative_path
