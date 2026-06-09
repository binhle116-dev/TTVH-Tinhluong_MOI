from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.config import WAREHOUSE_DB_NAME  # noqa: E402
from webapp.db import run_local_sql  # noqa: E402
from webapp.utils.office_names import CANONICAL_OFFICE_NAMES, contains_mojibake  # noqa: E402


ERROR_MARKERS = ("Ãƒ", "Ã†", "Ã¡Âº", "Ã¡Â»", "ï¿½")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def main() -> int:
    frame = run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT office_code, office_name
        FROM meta.office
        ORDER BY office_code;
        """,
        ["office_code", "office_name"],
        timeout=30,
    )
    if frame.empty:
        print("meta.office khong co du lieu.")
        return 1

    has_error = False
    for _, row in frame.iterrows():
        office_code = str(row.get("office_code", "")).strip()
        office_name = str(row.get("office_name", "")).strip()
        print(f"{office_code} | {office_name}")

        if any(marker in office_name for marker in ERROR_MARKERS) or contains_mojibake(office_name):
            print(f"WARNING: office_name co dau hieu mojibake: {office_code}")
            has_error = True
            continue

        canonical = CANONICAL_OFFICE_NAMES.get(office_code)
        if canonical and office_name != canonical:
            print(f"WARNING: office_name khong khop mapping chuan: {office_code} -> {office_name}")
            has_error = True

    if has_error:
        return 1
    print("Office names Unicode: CLEAN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
