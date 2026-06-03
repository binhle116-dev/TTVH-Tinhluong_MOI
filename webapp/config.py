from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = Path(__file__).resolve().parent


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file(ROOT_DIR / ".env")


def env_text(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def env_path(name: str, default: Path) -> Path:
    value = env_text(name)
    return Path(value) if value else default


def env_configured(name: str) -> bool:
    return bool(env_text(name))


def env_bool(name: str, default: bool = False) -> bool:
    value = env_text(name)
    if not value:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


APP_HOST = env_text("APP_HOST", "127.0.0.1")
APP_PORT = env_text("APP_PORT", "8501")
APP_COOKIE_SECURE = env_bool("APP_COOKIE_SECURE", False)

STATIC_DIR = BASE_DIR / "static"
CONFIG_FILE = BASE_DIR / "config.json"
SQLCMD_PATH = env_path("SQLCMD_PATH", Path("sqlcmd"))
BCP_PATH = env_path("BCP_PATH", Path("bcp"))
KHL_DEFAULT_FILE = env_path("KHL_FILE_PATH", BASE_DIR / "data" / "KHL.xlsx")
WAREHOUSE_DB_NAME = env_text("WAREHOUSE_DB_NAME", "TTVH_OPERATION_WAREHOUSE")
USE_WAREHOUSE_DB = env_bool("USE_WAREHOUSE_DB", True)
DEFAULT_SQL_SERVER = env_text("DEFAULT_SQL_SERVER", env_text("SQL_SERVER"))
DEFAULT_SQL_USERNAME = env_text("DEFAULT_SQL_USERNAME", env_text("SQL_USERNAME"))
DEFAULT_SQL_PASSWORD = env_text("DEFAULT_SQL_PASSWORD", env_text("SQL_PASSWORD"))
SQL_TRUSTED_CONNECTION = env_bool("SQL_TRUSTED_CONNECTION", False)
WAREHOUSE_SQL_SERVER = env_text("WAREHOUSE_SQL_SERVER", DEFAULT_SQL_SERVER)
WAREHOUSE_SQL_USERNAME = env_text("WAREHOUSE_SQL_USERNAME", DEFAULT_SQL_USERNAME)
WAREHOUSE_SQL_PASSWORD = env_text("WAREHOUSE_SQL_PASSWORD", DEFAULT_SQL_PASSWORD)
WAREHOUSE_SQL_TRUSTED_CONNECTION = env_bool("WAREHOUSE_SQL_TRUSTED_CONNECTION", SQL_TRUSTED_CONNECTION)
WAREHOUSE_OFFICE_CODES = tuple(
    code.strip()
    for code in env_text("WAREHOUSE_OFFICE_CODES", "530100,535470,536250,537220").split(",")
    if code.strip()
)
PRICING_FILE = env_path("PRICING_FILE", ROOT_DIR / "data" / "pricing.xlsx")
LABOR_FILE = env_path("LABOR_FILE", ROOT_DIR / "data" / "labor.xlsx")
KTC1_SHIFT_SCHEDULE_FILE = env_path("KTC1_SHIFT_SCHEDULE_FILE", ROOT_DIR / "data" / "ktc1_shift_schedule.xlsx")
TRANSPORT_DATA_DIR = env_path("TRANSPORT_DATA_DIR", ROOT_DIR / "data" / "transport")
DELIVERY_DATA_DIR = env_path("DELIVERY_DATA_DIR", TRANSPORT_DATA_DIR)
COLLECTION_DATA_DIR = env_path("COLLECTION_DATA_DIR", ROOT_DIR / "data" / "collection")
COLLECTION_GOOGLE_SHEET_ID = env_text("COLLECTION_GOOGLE_SHEET_ID")
COLLECTION_GOOGLE_GID = env_text("COLLECTION_GOOGLE_GID", "0")
COLLECTION_GOOGLE_EXPORT_URL = f"https://docs.google.com/spreadsheets/d/{COLLECTION_GOOGLE_SHEET_ID}/export?format=csv&gid={COLLECTION_GOOGLE_GID}"
COLLECTION_GOOGLE_WORKBOOK_URL = f"https://docs.google.com/spreadsheets/d/{COLLECTION_GOOGLE_SHEET_ID}/export?format=xlsx"


def office_sql_config(office_code: str, default_database: str) -> dict:
    prefix = f"OFFICE_{office_code}_SQL"
    return {
        "server": env_text(f"{prefix}_SERVER", DEFAULT_SQL_SERVER),
        "database": env_text(f"{prefix}_DATABASE", default_database),
        "username": env_text(f"{prefix}_USERNAME", DEFAULT_SQL_USERNAME),
        "password": env_text(f"{prefix}_PASSWORD", DEFAULT_SQL_PASSWORD),
        "trusted_connection": env_bool(f"{prefix}_TRUSTED_CONNECTION", SQL_TRUSTED_CONNECTION),
    }


def office_sql_configured(office_code: str) -> dict:
    prefix = f"OFFICE_{office_code}_SQL"
    uses_trusted = env_bool(f"{prefix}_TRUSTED_CONNECTION", SQL_TRUSTED_CONNECTION)
    has_server = bool(env_text(f"{prefix}_SERVER", DEFAULT_SQL_SERVER))
    has_database = bool(env_text(f"{prefix}_DATABASE"))
    has_auth = uses_trusted or bool(env_text(f"{prefix}_USERNAME", DEFAULT_SQL_USERNAME) and env_text(f"{prefix}_PASSWORD", DEFAULT_SQL_PASSWORD))
    return {"server": has_server, "database": has_database, "auth": has_auth, "trusted_connection": uses_trusted}
