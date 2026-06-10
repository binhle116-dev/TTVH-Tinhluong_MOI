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
