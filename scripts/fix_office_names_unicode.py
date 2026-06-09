from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.config import (  # noqa: E402
    WAREHOUSE_DB_NAME,
    WAREHOUSE_SQL_PASSWORD,
    WAREHOUSE_SQL_SERVER,
    WAREHOUSE_SQL_TRUSTED_CONNECTION,
    WAREHOUSE_SQL_USERNAME,
)
from webapp.db import redact_text  # noqa: E402
from webapp.utils.office_names import CANONICAL_OFFICE_NAMES  # noqa: E402


TARGET_CODES = list(CANONICAL_OFFICE_NAMES.keys())

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def connect_warehouse():
    import pyodbc

    if not WAREHOUSE_SQL_SERVER:
        raise RuntimeError("Chua cau hinh WAREHOUSE_SQL_SERVER")
    if WAREHOUSE_SQL_TRUSTED_CONNECTION:
        connection_string = (
            f"DRIVER={{SQL Server}};SERVER={WAREHOUSE_SQL_SERVER};DATABASE={WAREHOUSE_DB_NAME};Trusted_Connection=yes;"
        )
    else:
        if not WAREHOUSE_SQL_USERNAME or not WAREHOUSE_SQL_PASSWORD:
            raise RuntimeError("Chua cau hinh WAREHOUSE_SQL_USERNAME/WAREHOUSE_SQL_PASSWORD")
        connection_string = (
            f"DRIVER={{SQL Server}};SERVER={WAREHOUSE_SQL_SERVER};DATABASE={WAREHOUSE_DB_NAME};"
            f"UID={WAREHOUSE_SQL_USERNAME};PWD={WAREHOUSE_SQL_PASSWORD};"
        )
    return pyodbc.connect(connection_string, timeout=30)


def fetch_rows(cursor) -> list[tuple[str, str]]:
    placeholders = ", ".join("?" for _ in TARGET_CODES)
    cursor.execute(
        f"""
        SELECT office_code, office_name
        FROM meta.office
        WHERE office_code IN ({placeholders})
        ORDER BY office_code;
        """,
        TARGET_CODES,
    )
    return [(str(row[0]).strip(), str(row[1]).strip() if row[1] is not None else "") for row in cursor.fetchall()]


def print_rows(title: str, rows: list[tuple[str, str]]) -> None:
    print(title)
    for office_code, office_name in rows:
        print(f"  {office_code} | {office_name}")


def update_rows(cursor) -> None:
    for office_code, office_name in CANONICAL_OFFICE_NAMES.items():
        cursor.execute(
            """
            UPDATE meta.office
            SET office_name = ?
            WHERE office_code = ?;
            """,
            office_name,
            office_code,
        )


def main() -> int:
    try:
        conn = connect_warehouse()
    except Exception as exc:
        print(f"Loi ket noi warehouse: {redact_text(str(exc), WAREHOUSE_SQL_PASSWORD, WAREHOUSE_SQL_USERNAME)}")
        return 1

    try:
        cursor = conn.cursor()
        before = fetch_rows(cursor)
        if not before:
            print("Khong doc duoc du lieu tu meta.office hoac bang dang rong.")
            return 1
        print_rows("Truoc khi sua:", before)
        update_rows(cursor)
        conn.commit()
        after = fetch_rows(cursor)
        print_rows("Sau khi sua:", after)
        print("Da cap nhat ten buu cuc Unicode trong meta.office.")
        return 0
    except Exception as exc:
        print(f"Loi sua meta.office: {redact_text(str(exc), WAREHOUSE_SQL_PASSWORD, WAREHOUSE_SQL_USERNAME)}")
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
