from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
SYNC_SCRIPT = ROOT_DIR / "scripts" / "sync_sftp_delivery_slp.py"
REBUILD_SCRIPT = ROOT_DIR / "scripts" / "rebuild_warehouse.py"


def run_step(script_path: Path) -> None:
    command = [sys.executable, str(script_path)]
    result = subprocess.run(command, cwd=ROOT_DIR, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Loi khi chay {script_path.name}")


def main() -> int:
    run_step(SYNC_SCRIPT)
    run_step(REBUILD_SCRIPT)
    print("Da cap nhat SLP Phat tu SFTP va refresh kho du lieu Khai thac/Phat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
