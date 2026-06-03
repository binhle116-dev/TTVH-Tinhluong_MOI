from __future__ import annotations

import csv
import io
import shutil
import subprocess
from pathlib import Path

import pandas as pd
from fastapi import HTTPException

from .config import (
    SQLCMD_PATH,
    USE_WAREHOUSE_DB,
    WAREHOUSE_DB_NAME,
    WAREHOUSE_SQL_PASSWORD,
    WAREHOUSE_SQL_SERVER,
    WAREHOUSE_SQL_TRUSTED_CONNECTION,
    WAREHOUSE_SQL_USERNAME,
)
from .offices import OfficeConfig


def decode_sqlcmd_bytes(data: bytes) -> str:
    if not data:
        return ""
    for encoding in ("utf-8-sig", "utf-8", "utf-16le", "cp1258", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="ignore")


def resolve_sqlcmd_command() -> str | None:
    configured = str(SQLCMD_PATH)
    if configured and configured.lower() != "sqlcmd":
        return configured if Path(configured).exists() else None
    return shutil.which("sqlcmd")


def redact_secret(value: str | None) -> str:
    if not value:
        return ""
    return "***REDACTED***"


def redact_text(text: str, *secrets: str | None) -> str:
    safe_text = str(text or "")
    for secret in secrets:
        if secret:
            safe_text = safe_text.replace(secret, redact_secret(secret))
    return safe_text


def build_sqlcmd_command(sqlcmd: str, office: OfficeConfig, sql: str) -> tuple[list[str], list[str]]:
    command = [
        sqlcmd,
        "-S",
        office.server,
        "-d",
        office.database,
        "-u",
        "-W",
        "-s",
        "|",
        "-h",
        "-1",
        "-Q",
        f"SET NOCOUNT ON; {sql}",
    ]
    if office.trusted_connection:
        auth_args = ["-E"]
        safe_auth_args = ["-E"]
    else:
        auth_args = ["-U", office.username, "-P", office.password]
        safe_auth_args = ["-U", office.username, "-P", redact_secret(office.password)]
    command[3:3] = auth_args
    safe_command = command.copy()
    safe_command[3 : 3 + len(auth_args)] = safe_auth_args
    return command, safe_command


def safe_command_for_log(command: list[str]) -> list[str]:
    safe_command = command.copy()
    for index, value in enumerate(safe_command[:-1]):
        if value.upper() == "-P":
            safe_command[index + 1] = redact_secret(safe_command[index + 1])
    return safe_command


def run_sql(office: OfficeConfig, sql: str, columns: list[str], timeout: int = 180) -> pd.DataFrame:
    sqlcmd = resolve_sqlcmd_command()
    if not sqlcmd:
        raise HTTPException(status_code=500, detail="Khong tim thay sqlcmd tren may")
    if not office.server:
        raise HTTPException(status_code=500, detail=f"Chua cau hinh SQL cho buu cuc {office.code}")
    if not office.trusted_connection and (not office.username or not office.password):
        raise HTTPException(status_code=500, detail=f"Chua cau hinh SQL cho buu cuc {office.code}")

    command, _safe_command = build_sqlcmd_command(sqlcmd, office, sql)

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail=f"{office.code}: Loi truy van SQL Server qua thoi gian cho phep")

    stdout = decode_sqlcmd_bytes(result.stdout).strip()
    stderr = decode_sqlcmd_bytes(result.stderr).strip()
    error_lines = [line for line in stdout.splitlines() if line.lstrip().startswith("Msg ")]
    if result.returncode != 0 or stderr or error_lines:
        message = stderr or "\n".join(error_lines) or "Loi truy van SQL Server"
        message = redact_text(message, office.password, office.username)
        raise HTTPException(status_code=500, detail=f"{office.code}: {message[:400]}")

    lines = [line for line in stdout.splitlines() if line.strip()]
    if not lines:
        return pd.DataFrame(columns=columns)

    csv.field_size_limit(10_000_000)
    reader = csv.reader(io.StringIO("\n".join(lines)), delimiter="|")
    rows = []
    for row in reader:
        normalized = [cell.strip() for cell in row]
        if len(normalized) < len(columns):
            normalized.extend([""] * (len(columns) - len(normalized)))
        rows.append(normalized[: len(columns)])

    return pd.DataFrame(rows, columns=columns)


def run_local_sql(database: str, sql: str, columns: list[str], timeout: int = 180) -> pd.DataFrame:
    try:
        import pyodbc

        if not WAREHOUSE_SQL_SERVER:
            raise RuntimeError("Chua cau hinh WAREHOUSE_SQL_SERVER")
        if WAREHOUSE_SQL_TRUSTED_CONNECTION:
            connection_string = f"DRIVER={{SQL Server}};SERVER={WAREHOUSE_SQL_SERVER};DATABASE={database};Trusted_Connection=yes;"
        else:
            if not WAREHOUSE_SQL_USERNAME or not WAREHOUSE_SQL_PASSWORD:
                raise RuntimeError("Chua cau hinh WAREHOUSE_SQL_USERNAME/WAREHOUSE_SQL_PASSWORD")
            connection_string = f"DRIVER={{SQL Server}};SERVER={WAREHOUSE_SQL_SERVER};DATABASE={database};UID={WAREHOUSE_SQL_USERNAME};PWD={WAREHOUSE_SQL_PASSWORD};"
        conn = pyodbc.connect(connection_string, timeout=timeout)
        try:
            cursor = conn.cursor()
            cursor.execute(f"SET NOCOUNT ON; {sql}")
            rows = cursor.fetchall()
            if not rows:
                return pd.DataFrame(columns=columns)
            normalized_rows = []
            for row in rows:
                normalized = []
                for value in row:
                    if value is None:
                        normalized.append("")
                    else:
                        normalized.append(str(value).strip())
                if len(normalized) < len(columns):
                    normalized.extend([""] * (len(columns) - len(normalized)))
                normalized_rows.append(normalized[: len(columns)])
            return pd.DataFrame(normalized_rows, columns=columns)
        finally:
            conn.close()
    except Exception as exc:
        message = redact_text(str(exc), WAREHOUSE_SQL_PASSWORD, WAREHOUSE_SQL_USERNAME)
        raise HTTPException(status_code=500, detail=f"Loi truy van SQL Server warehouse: {message[:300]}")


def warehouse_ready() -> bool:
    if not USE_WAREHOUSE_DB:
        return False
    try:
        probe = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT TOP 1 office_code FROM meta.office ORDER BY office_code;",
            ["office_code"],
            timeout=30,
        )
        return not probe.empty
    except Exception:
        return False


def warehouse_audit_token(dataset_name: str) -> str:
    """Return a small token that changes whenever a warehouse dataset is reloaded.

    This is used to invalidate in-memory caches immediately after ETL jobs write into
    `meta.load_audit`, instead of waiting for CACHE_TTL_SECONDS.
    """
    if not warehouse_ready():
        return ""
    safe_name = (dataset_name or "").replace("'", "''")
    try:
        df = run_local_sql(
            WAREHOUSE_DB_NAME,
            f"""
            SELECT TOP 1 audit_id, loaded_at
            FROM meta.load_audit
            WHERE dataset_name = N'{safe_name}'
            ORDER BY audit_id DESC;
            """,
            ["audit_id", "loaded_at"],
            timeout=15,
        )
    except Exception:
        return ""
    if df.empty:
        return ""
    return f"{df.iloc[0]['audit_id']}|{df.iloc[0]['loaded_at']}"
