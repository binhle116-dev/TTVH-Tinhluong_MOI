from pathlib import Path
import shutil
import subprocess


SCRIPT_PATHS = [
    "scripts/run_webapp_lan.ps1",
    "scripts/stop_webapp_port_8501.ps1",
    "scripts/register_webapp_lan_task.ps1",
    "scripts/unregister_webapp_lan_task.ps1",
    "scripts/check_webapp_lan_task.ps1",
    "scripts/ensure_webapp_lan_running.ps1",
    "scripts/check_webapp_lan_runtime.ps1",
    "scripts/export_attendance_530100_reconciliation_template.ps1",
    "scripts/import_attendance_530100_reconciliation_rules.ps1",
    "scripts/validate_attendance_530100_reconciliation_rules.ps1",
    "scripts/check_attendance_530100_reconciliation_rule_application.ps1",
    "scripts/check_attendance_530100_wage_reconciliation.ps1",
    "scripts/check_attendance_530100_allocation_readiness.ps1",
]


def test_required_lan_scripts_exist():
    repo_root = Path(__file__).resolve().parents[1]
    for relative_path in SCRIPT_PATHS:
        assert (repo_root / relative_path).exists(), relative_path


def test_lan_scripts_parse_in_powershell_if_available():
    powershell = shutil.which("powershell")
    if not powershell:
        return

    repo_root = Path(__file__).resolve().parents[1]
    for relative_path in SCRIPT_PATHS:
        script_path = repo_root / relative_path
        command = (
            "[void][System.Management.Automation.Language.Parser]::ParseFile("
            f"'{script_path}', [ref]$null, [ref]$null)"
        )
        completed = subprocess.run(
            [powershell, "-NoProfile", "-Command", command],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        assert completed.returncode == 0, f"{relative_path}\nSTDOUT:\n{completed.stdout}\nSTDERR:\n{completed.stderr}"


def test_reconciliation_import_dry_run_does_not_write_rules(tmp_path):
    powershell = shutil.which("powershell")
    if not powershell:
        return

    repo_root = Path(__file__).resolve().parents[1]
    attendance_csv = tmp_path / "attendance_only_to_classify.csv"
    unallocated_csv = tmp_path / "unallocated_to_classify.csv"
    rules_path = tmp_path / "attendance_530100_reconciliation_rules.json"

    attendance_csv.write_text(
        "employee_key,manual_classification,manual_note,exclude_from_formula_preview\n"
        "NAME::530100::tran van b,MISSING_PAYROLL_ENTRY,manual note,false\n",
        encoding="utf-8-sig",
    )
    unallocated_csv.write_text(
        "process_key,manual_classification,manual_note,exclude_from_formula_preview\n"
        "KHAI_THAC,AGGREGATE_PROCESS,manual note,false\n",
        encoding="utf-8-sig",
    )

    completed = subprocess.run(
        [
            powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(repo_root / "scripts" / "import_attendance_530100_reconciliation_rules.ps1"),
            "-AttendanceOnlyCsv",
            str(attendance_csv),
            "-UnallocatedCsv",
            str(unallocated_csv),
            "-RulesPath",
            str(rules_path),
            "-DryRun",
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0, f"STDOUT:\n{completed.stdout}\nSTDERR:\n{completed.stderr}"
    assert "DRY_RUN_OK" in completed.stdout
    assert not rules_path.exists()
