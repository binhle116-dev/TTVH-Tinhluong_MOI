from __future__ import annotations

import base64
import csv
import calendar
import hashlib
import hmac
import io
import os
import json
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import Cookie, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.background import BackgroundTask

csv.field_size_limit(10_000_000)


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


STATIC_DIR = BASE_DIR / "static"
CONFIG_FILE = BASE_DIR / "config.json"
SQLCMD_PATH = env_path("SQLCMD_PATH", Path("sqlcmd"))
KHL_DEFAULT_FILE = env_path("KHL_FILE_PATH", BASE_DIR / "data" / "KHL.xlsx")
WAREHOUSE_DB_NAME = env_text("WAREHOUSE_DB_NAME", "TTVH_OPERATION_WAREHOUSE")
USE_WAREHOUSE_DB = env_bool("USE_WAREHOUSE_DB", True)
APP_COOKIE_SECURE = env_bool("APP_COOKIE_SECURE", False)
DEFAULT_SQL_SERVER = env_text("DEFAULT_SQL_SERVER", env_text("SQL_SERVER"))
DEFAULT_SQL_USERNAME = env_text("DEFAULT_SQL_USERNAME", env_text("SQL_USERNAME"))
DEFAULT_SQL_PASSWORD = env_text("DEFAULT_SQL_PASSWORD", env_text("SQL_PASSWORD"))
PRICING_FILE = env_path("PRICING_FILE", ROOT_DIR / "data" / "pricing.xlsx")
LABOR_FILE = env_path("LABOR_FILE", ROOT_DIR / "data" / "labor.xlsx")
KTC1_SHIFT_SCHEDULE_FILE = env_path("KTC1_SHIFT_SCHEDULE_FILE", ROOT_DIR / "data" / "ktc1_shift_schedule.xlsx")
TRANSPORT_DATA_DIR = env_path("TRANSPORT_DATA_DIR", ROOT_DIR / "data" / "transport")
TRANSPORT_FILE_GLOB = "*Thong ke VCC2*.xlsx"
TRANSPORT_COMPACT_FILE_GLOB = "Baocaochiphirutgon*.xlsx"
DELIVERY_DATA_DIR = env_path("DELIVERY_DATA_DIR", TRANSPORT_DATA_DIR)
COLLECTION_DATA_DIR = env_path("COLLECTION_DATA_DIR", ROOT_DIR / "data" / "collection")
COLLECTION_FILE_GLOB = "*.xlsx"
COLLECTION_GOOGLE_SHEET_ID = env_text("COLLECTION_GOOGLE_SHEET_ID")
COLLECTION_GOOGLE_GID = env_text("COLLECTION_GOOGLE_GID", "0")
COLLECTION_GOOGLE_EXPORT_URL = f"https://docs.google.com/spreadsheets/d/{COLLECTION_GOOGLE_SHEET_ID}/export?format=csv&gid={COLLECTION_GOOGLE_GID}"
COLLECTION_GOOGLE_WORKBOOK_URL = f"https://docs.google.com/spreadsheets/d/{COLLECTION_GOOGLE_SHEET_ID}/export?format=xlsx"
TRANSPORT_RATE_PER_KM = 1693.0
TRANSPORT_RATE_PER_KG = 15.0
CURRENT_DATE = date.today()
CURRENT_YEAR = CURRENT_DATE.year
CACHE_TTL_SECONDS = 120

SHIFT_ORDER = {"CA1": 1, "CA2": 2, "CA3": 3}
SHIFT_LABELS = {
    "CA1": "Ca 1 / 05:00-13:00",
    "CA2": "Ca 2 / 13:00-21:00",
    "CA3": "Ca 3 / 21:00-05:00",
}

DEFAULT_CONFIG = {
    "auth": {
        "users": [
            {
                "username": "admin",
                "password_hash": "pbkdf2_sha256$260000$e5eb0b26513768ae6731fb79d0169824$03kT4srJkhHd8U8aR/K+gIAUwrHRRLFSDaESg6xhCY0=",
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["530100", "535470"],
                "default_office": "530100",
            },
            {
                "username": "bcktc1",
                "password_hash": "pbkdf2_sha256$260000$e5eb0b26513768ae6731fb79d0169824$03kT4srJkhHd8U8aR/K+gIAUwrHRRLFSDaESg6xhCY0=",
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["530100"],
                "default_office": "530100",
            },
            {
                "username": "bcvhhuongtra",
                "password_hash": "pbkdf2_sha256$260000$e5eb0b26513768ae6731fb79d0169824$03kT4srJkhHd8U8aR/K+gIAUwrHRRLFSDaESg6xhCY0=",
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["535470"],
                "default_office": "535470",
            },
        ],
    }
}


@dataclass(frozen=True)
class OfficeConfig:
    code: str
    name: str
    database: str
    pos_code: str
    server: str = DEFAULT_SQL_SERVER
    username: str = DEFAULT_SQL_USERNAME
    password: str = DEFAULT_SQL_PASSWORD
    exclude_machine: str | None = None


OFFICES = {
    "530100": OfficeConfig(
        code="530100",
        name="Bưu cục Khai thác cấp 1 Huế",
        database="BCCP530100_2024",
        pos_code="530100",
        exclude_machine="530100-HUE",
    ),
    "535470": OfficeConfig(
        code="535470",
        name="Bưu cục vận hành Hương Trà",
        database="BCCP535470",
        pos_code="535470",
        exclude_machine=None,
    ),
    "536250": OfficeConfig(
        code="536250",
        name="BCVH Hương Thủy",
        database="BCCP536250",
        pos_code="536250",
        exclude_machine=None,
    ),
    "537220": OfficeConfig(
        code="537220",
        name="BCVH Phú Lộc",
        database="BCCP.537220",
        pos_code="537220",
        exclude_machine=None,
    ),
}

BUSINESS_OFFICES = {
    "533140": {
        "code": "533140",
        "name": "BCVH Thuận Hóa",
        "sql_code": None,
        "collection_aliases": ["BCVH Thuận Hóa"],
        "transport_aliases": ["BCVH Thuận Hóa", "Bưu cục Vận hành Thuận Hóa", "Bưu cục Vận hành Thuận Hoá"],
    },
    "535470": {
        "code": "535470",
        "name": "BCVH Hương Trà",
        "sql_code": "535470",
        "collection_aliases": ["BCVH Hương Trà"],
        "transport_aliases": ["BCVH Hương Trà", "Bưu cục Vận hành Hương Trà", "Bưu cục vận hành Hương Trà"],
    },
    "535790": {
        "code": "535790",
        "name": "BCVH A Lưới",
        "sql_code": None,
        "collection_aliases": ["BCVH A Lưới", "BCVH A Lưới"],
        "transport_aliases": ["BCVH A Lưới", "BCVH A Lưới"],
    },
    "536250": {
        "code": "536250",
        "name": "BCVH Hương Thủy",
        "sql_code": None,
        "collection_aliases": ["BCVH Hương Thủy", "BCVH Hương Thuỷ"],
        "transport_aliases": ["BCVH Hương Thủy", "BCVH Hương Thuỷ", "Bưu cục Vận hành Hương Thủy", "Bưu cục Vận hành Hương Thuỷ"],
    },
    "537015": {
        "code": "537015",
        "name": "BCVH Thuận An",
        "sql_code": None,
        "collection_aliases": ["BCVH Thuận An"],
        "transport_aliases": ["BCVH Thuận An"],
    },
    "537220": {
        "code": "537220",
        "name": "BCVH Phú Lộc",
        "sql_code": None,
        "collection_aliases": ["BCVH Phú Lộc"],
        "transport_aliases": ["BCVH Phú Lộc", "Bưu cục Vận hành Phú Lộc", "Bưu cục Vận hành Phú Lộc"],
    },
    "530100": {
        "code": "530100",
        "name": "KTC1 Huế 1",
        "sql_code": "530100",
        "collection_aliases": ["KTC1 Huế 1"],
        "transport_aliases": ["KTC1 Huế 1", "BC KTC1 Huế", "Bưu cục Khai thác cấp 1 Huế", "Đội vận chuyển - BĐ TP Huế"],
    },
}

BUSINESS_OFFICES["536250"]["sql_code"] = "536250"
BUSINESS_OFFICES["537220"]["sql_code"] = "537220"

QUERY_CACHE: dict[tuple, tuple[float, pd.DataFrame]] = {}
META_CACHE: dict[tuple, tuple[float, dict]] = {}
PRICING_CACHE: dict[str, tuple[float, dict]] = {}
TRANSPORT_CACHE: dict[str, tuple[float, dict]] = {}
COLLECTION_CACHE: dict[str, tuple[float, dict]] = {}
DELIVERY_CACHE: dict[str, tuple[float, dict]] = {}
LABOR_CACHE: dict[str, tuple[float, dict]] = {}


class LoginPayload(BaseModel):
    username: str
    password: str


class UserUpsertPayload(BaseModel):
    username: str
    password: str | None = None
    allowed_offices: list[str]
    default_office: str


PASSWORD_HASH_PREFIX = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 260_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PASSWORD_HASH_ITERATIONS)
    return f"{PASSWORD_HASH_PREFIX}${PASSWORD_HASH_ITERATIONS}${salt}${base64.b64encode(digest).decode('ascii')}"


def verify_password(password: str, user: dict) -> bool:
    stored_hash = str(user.get("password_hash") or "")
    if stored_hash.startswith(f"{PASSWORD_HASH_PREFIX}$"):
        try:
            _, iterations, salt, expected = stored_hash.split("$", 3)
            digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations))
            actual = base64.b64encode(digest).decode("ascii")
            return hmac.compare_digest(actual, expected)
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(password, str(user.get("password") or ""))


def ensure_app_files() -> None:
    if not CONFIG_FILE.exists():
        example_file = BASE_DIR / "config.example.json"
        if example_file.exists():
            CONFIG_FILE.write_text(example_file.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False), encoding="utf-8")


def load_config() -> dict:
    ensure_app_files()
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    auth = config.get("auth", {})
    if "users" not in auth:
        username = auth.get("username", "admin")
        password = auth.get("password", "admin123")
        auth["users"] = [
            {
                "username": username,
                "password_hash": hash_password(password),
                "allowed_offices": list(OFFICES.keys()),
                "default_office": "530100",
            },
            {
                "username": "bcktc1",
                "password_hash": hash_password("change_me_now"),
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["530100"],
                "default_office": "530100",
            },
            {
                "username": "bcvhhuongtra",
                "password_hash": hash_password("change_me_now"),
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["535470"],
                "default_office": "535470",
            },
        ]
        config["auth"] = auth
        CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    return config


def is_usable_excel_file(path: Path) -> bool:
    name = path.name.strip()
    if not name:
        return False
    if name.startswith("~$"):
        return False
    return path.is_file()


def get_auth_users() -> list[dict]:
    users = load_config().get("auth", {}).get("users", [])
    all_offices = business_office_codes()
    normalized_users: list[dict] = []
    changed = False

    for raw in users:
        user = dict(raw)
        username = str(user.get("username") or "").strip()
        allowed = [str(code) for code in user.get("allowed_offices", []) if str(code) in BUSINESS_OFFICES]

        if user.get("password") and not user.get("password_hash"):
            user["password_hash"] = hash_password(str(user.get("password")))
            user.pop("password", None)
            changed = True

        if username == "admin":
            if set(allowed) != set(all_offices):
                allowed = all_offices.copy()
                changed = True
            default_office = user.get("default_office")
            if default_office not in allowed:
                default_office = "530100"
                changed = True
        else:
            if not allowed:
                fallback = str(user.get("default_office") or "")
                allowed = [fallback] if fallback in BUSINESS_OFFICES else ["530100"]
                changed = True
            default_office = str(user.get("default_office") or "")
            if default_office not in allowed:
                default_office = allowed[0]
                changed = True

        if username != user.get("username"):
            user["username"] = username
            changed = True
        if user.get("allowed_offices") != allowed:
            user["allowed_offices"] = allowed
            changed = True
        if user.get("default_office") != default_office:
            user["default_office"] = default_office
            changed = True

        normalized_users.append(user)

    if changed:
        save_auth_users(normalized_users)

    return normalized_users


def save_auth_users(users: list[dict]) -> None:
    config = load_config()
    config.setdefault("auth", {})["users"] = users
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


def business_office_codes() -> list[str]:
    return list(BUSINESS_OFFICES.keys())


def process_flags_for_office(office_code: str) -> dict[str, bool]:
    meta = BUSINESS_OFFICES.get(str(office_code), {})
    has_sql = bool(meta.get("sql_code"))
    collection_available = collection_months_for_office(str(office_code)) != []
    transport_available = transport_months_for_office(str(office_code)) != []
    delivery_available = delivery_months_for_office(str(office_code)) != []
    labor_available = LABOR_FILE.exists()
    wages_available = has_sql or collection_available or transport_available or delivery_available or LABOR_FILE.exists()
    return {
        "overview": has_sql,
        "production": has_sql,
        "transit": has_sql,
        "transport": transport_available,
        "collection": collection_available,
        "delivery": delivery_available,
        "today": has_sql,
        "wages": wages_available,
        "labor": labor_available,
    }


def normalize_business_office(office_code: str | None) -> dict:
    if not office_code:
        return BUSINESS_OFFICES["530100"]
    office = BUSINESS_OFFICES.get(str(office_code))
    if not office:
        raise HTTPException(status_code=400, detail="office khong hop le")
    return office


def public_offices_for_user(user: dict) -> list[dict]:
    allowed = user.get("allowed_offices", [])
    results = []
    for code in allowed:
        meta = BUSINESS_OFFICES.get(str(code))
        if not meta:
            continue
        results.append(
            {
                "code": meta["code"],
                "name": meta["name"],
                "sql_code": meta.get("sql_code"),
                "processes": process_flags_for_office(meta["code"]),
            }
        )
    return results


def is_admin_user(user: dict) -> bool:
    return bool(user.get("is_admin"))


def require_admin(user: dict) -> dict:
    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail="Ban khong co quyen quan tri nguoi dung")
    return user


def resolve_user_business_office(user: dict, office_code: str | None) -> dict:
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    requested = office_code or user.get("default_office") or (allowed[0] if allowed else "530100")
    if requested not in allowed:
        raise HTTPException(status_code=403, detail="Ban khong duoc phep xem buu cuc nay")
    return normalize_business_office(requested)


def resolve_user_sql_office(user: dict, office_code: str | None, process_name: str = "cong doan nay") -> tuple[dict, OfficeConfig]:
    business = resolve_user_business_office(user, office_code)
    sql_code = business.get("sql_code")
    if not sql_code or sql_code not in OFFICES:
        raise HTTPException(status_code=400, detail=f"{business['name']} chua co Database cho {process_name}")
    return business, OFFICES[sql_code]


def resolve_user_office(user: dict, office_code: str | None) -> OfficeConfig:
    return resolve_user_sql_office(user, office_code, "cong doan SQL")[1]


def sanitize_user_record(user: dict) -> dict:
    return {
        "username": user.get("username"),
        "allowed_offices": [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES],
        "default_office": user.get("default_office"),
        "is_admin": user.get("username") == "admin",
    }


def month_label(month: int) -> str:
    return f"Tháng {month:02d}/{CURRENT_YEAR}"


def normalize_office(office_code: str | None) -> OfficeConfig:
    if not office_code:
        return OFFICES["530100"]
    office = OFFICES.get(str(office_code))
    if not office:
        raise HTTPException(status_code=400, detail="office không hợp lệ")
    return office


def normalize_month(month: int | None) -> int | None:
    if month is None:
        return None
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="month không hợp lệ")
    return month


def normalize_shift(shift: str | None) -> str | None:
    if not shift:
        return None
    shift = shift.strip().upper()
    if shift not in SHIFT_ORDER:
        raise HTTPException(status_code=400, detail="shift không hợp lệ")
    return shift


def require_auth(auth_token: Annotated[str | None, Cookie()] = None) -> dict:
    token = auth_token or ""
    user = app.state.sessions.get(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return user


def sql_date(value: date) -> str:
    return value.strftime("%Y-%m-%d")


def sql_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def month_window(month: int) -> tuple[date, date]:
    start = date(CURRENT_YEAR, month, 1)
    end = date(CURRENT_YEAR + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    return start, end


def analysis_window() -> tuple[date, date]:
    return date(CURRENT_YEAR, 1, 1), month_window(CURRENT_DATE.month)[1]


def _copy_df(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.copy(deep=True)


def cached_dataframe(cache_key: tuple, loader) -> pd.DataFrame:
    now = time.time()
    cached = QUERY_CACHE.get(cache_key)
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        return _copy_df(cached[1])
    frame = loader()
    QUERY_CACHE[cache_key] = (now, frame)
    return _copy_df(frame)


def cached_meta(cache_key: tuple, loader) -> dict:
    now = time.time()
    cached = META_CACHE.get(cache_key)
    if cached and now - cached[0] < 30:
        return dict(cached[1])
    data = loader()
    META_CACHE[cache_key] = (now, data)
    return dict(data)


def _safe_str(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _khl_file_path(file_path: str | None) -> Path:
    if file_path:
        return Path(file_path)
    return KHL_DEFAULT_FILE


def load_khl_dataframe(file_path: str | None = None) -> pd.DataFrame:
    path = _khl_file_path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Khong tim thay file Excel: {path}")

    stat = path.stat()
    cache_key = ("khl", str(path.resolve()), stat.st_mtime_ns, stat.st_size)

    def _load() -> pd.DataFrame:
        # The workbook has a metadata row, then a header row.
        df = pd.read_excel(path, sheet_name="Chi tiet", header=1, engine="openpyxl")
        df = df.dropna(how="all")
        df.columns = [str(c).strip() for c in df.columns]
        return df

    return cached_dataframe(cache_key, _load)


def _khl_normalize(df: pd.DataFrame) -> pd.DataFrame:
    frame = df.copy()
    # Normalize common columns
    for col in ("Số hiệu BG", "Mã BCVH", "BCVH", "Tỉnh", "Kết quả phát lần 1", "Kết quả phát lần 2", "Tình trạng BCVH"):
        if col in frame.columns:
            frame[col] = frame[col].map(_safe_str)

    # Dates/times can be mixed formats in the sheet
    for col in ("Ngày chấp nhận", "Ngày phát lần 1", "Ngày phát lần 2"):
        if col in frame.columns:
            frame[col] = pd.to_datetime(frame[col], errors="coerce", dayfirst=True)

    # J+3 columns
    if "Ngày (J+3)" in frame.columns:
        frame["Ngày (J+3)"] = pd.to_numeric(frame["Ngày (J+3)"], errors="coerce")
    if "Toàn trình (h)\nJ+3" in frame.columns:
        frame["Toàn trình (h)\nJ+3"] = pd.to_numeric(frame["Toàn trình (h)\nJ+3"], errors="coerce")

    # Compute final delivery result
    if "Kết quả phát lần 2" in frame.columns:
        frame["_final_result"] = frame["Kết quả phát lần 2"].where(frame["Kết quả phát lần 2"] != "", frame.get("Kết quả phát lần 1", ""))
    else:
        frame["_final_result"] = frame.get("Kết quả phát lần 1", "")

    frame["_is_delivered"] = frame["_final_result"].eq("Đã phát thành công")

    # J+3 compliance: use days if available; fallback to hours <= 72.
    if "Ngày (J+3)" in frame.columns:
        frame["_j3_ok"] = frame["Ngày (J+3)"].le(3)
    elif "Toàn trình (h)\nJ+3" in frame.columns:
        frame["_j3_ok"] = frame["Toàn trình (h)\nJ+3"].le(72)
    else:
        frame["_j3_ok"] = pd.NA

    return frame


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


def run_sql(office: OfficeConfig, sql: str, columns: list[str], timeout: int = 180) -> pd.DataFrame:
    sqlcmd = resolve_sqlcmd_command()
    if not sqlcmd:
        raise HTTPException(status_code=500, detail="Khong tim thay sqlcmd tren may")
    if not office.server or not office.username or not office.password:
        raise HTTPException(status_code=500, detail=f"Chua cau hinh SQL cho buu cuc {office.code}")

    command = [
        sqlcmd,
        "-S",
        office.server,
        "-U",
        office.username,
        "-P",
        office.password,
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

    result = subprocess.run(
        command,
        capture_output=True,
        timeout=timeout,
    )

    stdout = decode_sqlcmd_bytes(result.stdout).strip()
    stderr = decode_sqlcmd_bytes(result.stderr).strip()
    error_lines = [line for line in stdout.splitlines() if line.lstrip().startswith("Msg ")]
    if result.returncode != 0 or stderr or error_lines:
        message = stderr or "\n".join(error_lines) or "Loi truy van SQL Server"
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

        conn = pyodbc.connect(
            f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE={database};Trusted_Connection=yes;",
            timeout=timeout,
        )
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
        raise HTTPException(status_code=500, detail=f"Loi truy van SQL Server local: {str(exc)[:300]}")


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


def to_int_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0).astype(int)


def to_float_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0.0).astype(float)


def normalize_text(value: str) -> str:
    # ASCII-fold for matching office names in the pricing sheet.
    text = str(value or "").strip().lower()
    text = text.replace("đ", "d").replace("Đ", "d")
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


PAYROLL_V2_PROCESS_ORDER = {
    "Khai thác": 1,
    "Quá giang": 2,
    "Thu gom": 3,
    "Vận chuyển": 4,
    "Phát": 5,
    "XLNV/PHBC": 6,
}

LABOR_PROCESS_BY_TITLE_CODE = {
    "236": "Khai thác",
    "238": "Vận chuyển",
    "1551": "Thu gom",
    "234": "Phát",
    "1527": "Phát",
    "1529": "Phát",
    "1553": "XLNV/PHBC",
    "1550": "XLNV/PHBC",
    "1426": "XLNV/PHBC",
}


def labor_office_aliases() -> dict[str, list[str]]:
    aliases: dict[str, list[str]] = {}
    for code, meta in BUSINESS_OFFICES.items():
        values = [meta["name"], *meta.get("collection_aliases", []), *meta.get("transport_aliases", [])]
        if code == "530100":
            values.extend(
                [
                    "Bưu cục Khai thác",
                    "Bưu cục Khai thác cấp 1 Huế",
                    "Trung tâm khai thác Huế",
                    "Trung tam khai thac Hue",
                    "KTC1 Huế 1",
                ]
            )
        aliases[code] = list(dict.fromkeys(values))
    return aliases


def resolve_business_office_by_name(office_name: str) -> dict | None:
    office_norm = normalize_text(office_name)
    if not office_norm or office_norm in {"#ref!", "ref"}:
        return None
    for code, alias_values in labor_office_aliases().items():
        for alias in alias_values:
            alias_norm = normalize_text(alias)
            if office_norm == alias_norm or office_norm in alias_norm or alias_norm in office_norm:
                return BUSINESS_OFFICES[code]
    return None


def guess_labor_process(job_title: str) -> str:
    text = clean_cell_text(job_title)
    title_norm = normalize_text(text)
    matched = re.match(r"^(\d+)", text)
    if matched and matched.group(1) in LABOR_PROCESS_BY_TITLE_CODE:
        return LABOR_PROCESS_BY_TITLE_CODE[matched.group(1)]
    if "khai thac" in title_norm:
        return "Khai thác"
    if "van chuyen" in title_norm:
        return "Vận chuyển"
    if "thu gom" in title_norm:
        return "Thu gom"
    if "phat" in title_norm or "buu ta" in title_norm:
        return "Phát"
    if "phbc" in title_norm or "xu ly" in title_norm:
        return "XLNV/PHBC"
    return "Chưa phân loại"


def labor_employee_key(employee_code: str, employee_name: str, office_code: str) -> str:
    code = normalize_hrm_code(employee_code)
    if code:
        return f"HRM::{code}"
    return f"NAME::{office_code}::{normalize_text(employee_name)}"


def normalize_hrm_code(value) -> str:
    text = clean_cell_text(value).removesuffix(".0").strip()
    if not text or text.lower() in {"null", "none", "nan"}:
        return ""
    digits = re.sub(r"\D", "", text)
    if digits:
        return digits[-8:].zfill(8)
    return text.upper()


def normalize_postman_code(value) -> str:
    text = clean_cell_text(value).removesuffix(".0").strip()
    if not text or text.lower() in {"null", "none", "nan"}:
        return ""
    return re.sub(r"\s+", "", text).upper()


def apply_labor_identity_crosswalk(frame: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or frame.empty or not {"office_code", "employee_hrm", "employee_name"}.issubset(frame.columns):
        return frame
    labor_rows = cached_labor_directory().get("rows", [])
    if not labor_rows:
        return frame
    labor = pd.DataFrame(labor_rows)
    if labor.empty or not {"office_code", "employee_code", "employee_name"}.issubset(labor.columns):
        return frame
    labor["office_code"] = labor["office_code"].astype(str)
    labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
    labor["name_norm"] = labor["employee_name"].map(normalize_text)
    unique_labor = (
        labor[labor["employee_code"].ne("") & labor["name_norm"].ne("")]
        .drop_duplicates(["office_code", "name_norm"], keep=False)
        [["office_code", "name_norm", "employee_code", "employee_name"]]
        .rename(columns={"employee_code": "employee_hrm_labor", "employee_name": "employee_name_labor"})
    )
    if unique_labor.empty:
        return frame
    result = frame.copy()
    result["office_code"] = result["office_code"].astype(str)
    result["employee_hrm"] = result["employee_hrm"].map(normalize_hrm_code)
    result["postman_code"] = result["postman_code"].map(normalize_postman_code) if "postman_code" in result.columns else ""
    result["name_norm"] = result["employee_name"].map(normalize_text)
    result = result.merge(unique_labor, on=["office_code", "name_norm"], how="left")
    has_labor = result["employee_hrm_labor"].fillna("").ne("")
    result.loc[has_labor, "employee_hrm"] = result.loc[has_labor, "employee_hrm_labor"]
    result.loc[has_labor & result["employee_name_labor"].fillna("").ne(""), "employee_name"] = result.loc[
        has_labor & result["employee_name_labor"].fillna("").ne(""), "employee_name_labor"
    ]
    return result.drop(columns=["name_norm", "employee_hrm_labor", "employee_name_labor"], errors="ignore")


def apply_labor_identity_crosswalk_to_transport(frame: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or frame.empty or not {"DonVi", "TenLaiXe", "MaHRM"}.issubset(frame.columns):
        return frame
    labor_rows = cached_labor_directory().get("rows", [])
    if not labor_rows:
        result = frame.copy()
        result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
        return result
    labor = pd.DataFrame(labor_rows)
    if labor.empty or not {"office_code", "employee_code", "employee_name"}.issubset(labor.columns):
        result = frame.copy()
        result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
        return result

    labor["office_code"] = labor["office_code"].astype(str)
    labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
    labor["name_norm"] = labor["employee_name"].map(normalize_text)
    unique_labor = (
        labor[labor["employee_code"].ne("") & labor["name_norm"].ne("")]
        .drop_duplicates(["office_code", "name_norm"], keep=False)
        [["office_code", "name_norm", "employee_code", "employee_name"]]
        .rename(columns={"employee_code": "MaHRM_labor", "employee_name": "TenLaiXe_labor"})
    )
    if unique_labor.empty:
        result = frame.copy()
        result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
        return result

    result = frame.copy()
    result["MaHRM_raw_digits"] = result["MaHRM"].map(lambda value: re.sub(r"\D", "", clean_cell_text(value)))
    result["MaHRM"] = result["MaHRM"].map(normalize_hrm_code)
    result["office_code"] = result["DonVi"].map(lambda value: (resolve_business_office_by_name(value) or {}).get("code", ""))
    result["name_norm"] = result["TenLaiXe"].map(normalize_text)
    result = result.merge(unique_labor, on=["office_code", "name_norm"], how="left")
    has_labor = result["MaHRM_labor"].fillna("").ne("")
    result.loc[has_labor, "MaHRM"] = result.loc[has_labor, "MaHRM_labor"]
    result.loc[has_labor & result["TenLaiXe_labor"].fillna("").ne(""), "TenLaiXe"] = result.loc[
        has_labor & result["TenLaiXe_labor"].fillna("").ne(""), "TenLaiXe_labor"
    ]

    # Some source reports contain one bad HRM character (for example 0006215x).
    # If the remaining digits match exactly one labor HRM in the same office, use the labor directory.
    labor_by_office = {
        office_code: group[["employee_code", "employee_name"]].drop_duplicates().to_dict(orient="records")
        for office_code, group in labor[labor["employee_code"].ne("")].groupby("office_code")
    }
    unresolved = result["MaHRM_labor"].fillna("").eq("") & result["MaHRM_raw_digits"].str.len().between(5, 7)
    for idx, row in result[unresolved].iterrows():
        raw_digits = row.get("MaHRM_raw_digits", "")
        candidates = [
            item
            for item in labor_by_office.get(str(row.get("office_code", "")), [])
            if item["employee_code"].startswith(raw_digits) or item["employee_code"].endswith(raw_digits)
        ]
        if len(candidates) == 1:
            result.at[idx, "MaHRM"] = candidates[0]["employee_code"]
            result.at[idx, "TenLaiXe"] = candidates[0]["employee_name"]

    return result.drop(columns=["office_code", "name_norm", "MaHRM_labor", "TenLaiXe_labor", "MaHRM_raw_digits"], errors="ignore")


def read_ktc1_shift_schedule(month: int, year: int) -> pd.DataFrame:
    if month != 3 or year != 2026 or not KTC1_SHIFT_SCHEDULE_FILE.exists():
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])
    try:
        raw = pd.read_excel(KTC1_SHIFT_SCHEDULE_FILE, sheet_name=0, header=1).dropna(how="all")
    except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    expected = ["NGÀY", "CÔNG VIỆC", "TÊN", "HỆ SỐ HDC", "CA", "Tổng hệ số ca"]
    if any(col not in raw.columns for col in expected):
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    df = raw[expected].copy()
    df["NGÀY"] = pd.to_numeric(df["NGÀY"], errors="coerce")
    df["CA"] = pd.to_numeric(df["CA"], errors="coerce")
    df["HỆ SỐ HDC"] = pd.to_numeric(df["HỆ SỐ HDC"], errors="coerce")
    df["Tổng hệ số ca"] = pd.to_numeric(df["Tổng hệ số ca"], errors="coerce")
    df = df[df["NGÀY"].notna() & df["CA"].notna()].copy()
    if df.empty:
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    df["day"] = df["NGÀY"].astype(int)
    df["shift_code"] = df["CA"].astype(int).map(lambda value: f"CA{value}" if value in (1, 2, 3) else "")
    df["employee_name"] = df["TÊN"].fillna("").map(clean_cell_text)
    df["job"] = df["CÔNG VIỆC"].fillna("").map(clean_cell_text)
    df["factor"] = df["HỆ SỐ HDC"].fillna(0.0).astype(float)
    df["total_factor"] = df["Tổng hệ số ca"].fillna(0.0).astype(float)
    df = df[df["shift_code"].ne("")].copy()
    df = df[df["employee_name"].ne("") & (df["factor"] > 0)].copy()
    if df.empty:
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    labor_rows = cached_labor_directory().get("rows", [])
    labor = pd.DataFrame([row for row in labor_rows if row.get("office_code") == "530100"])
    if not labor.empty and {"employee_code", "employee_name"}.issubset(labor.columns):
        labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
        labor["name_norm"] = labor["employee_name"].map(normalize_text)
        unique_map = (
            labor[labor["employee_code"].ne("") & labor["name_norm"].ne("")]
            .drop_duplicates(["name_norm"], keep=False)[["name_norm", "employee_code", "employee_name"]]
            .rename(columns={"employee_code": "employee_code_mapped", "employee_name": "employee_name_mapped"})
        )
        df["name_norm"] = df["employee_name"].map(normalize_text)
        df = df.merge(unique_map, on="name_norm", how="left")
        df["employee_code"] = df["employee_code_mapped"].fillna("").astype(str)
        has_name = df["employee_name_mapped"].fillna("").ne("")
        df.loc[has_name, "employee_name"] = df.loc[has_name, "employee_name_mapped"]
        df = df.drop(columns=["name_norm", "employee_code_mapped", "employee_name_mapped"], errors="ignore")
    else:
        df["employee_code"] = ""

    return df[["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"]].reset_index(drop=True)


def allocate_office_wage_by_shift_schedule(
    office: OfficeConfig,
    month: int,
    year: int,
    schedule_df: pd.DataFrame,
    day_shift_totals: dict[tuple[int, str], dict],
) -> tuple[list[dict], list[dict]]:
    summary_rows: list[dict] = []
    detail_rows: list[dict] = []
    if schedule_df.empty:
        return summary_rows, detail_rows

    schedule_df = schedule_df.copy()
    schedule_df["factor"] = pd.to_numeric(schedule_df["factor"], errors="coerce").fillna(0.0)
    schedule_df = schedule_df[schedule_df["factor"] > 0].copy()
    if schedule_df.empty:
        return summary_rows, detail_rows

    groups = schedule_df.groupby(["day", "shift_code"], as_index=False)
    employee_process_totals: dict[str, dict[str, dict]] = {}
    employee_counts: dict[str, set[str]] = {"Khai thác": set(), "Quá giang": set()}
    output_totals = {"Khai thác": {"output": 0, "weight": 0.0}, "Quá giang": {"output": 0, "weight": 0.0}}

    for _, group in groups:
        day_value = int(group["day"].iloc[0])
        shift_code = str(group["shift_code"].iloc[0])
        total = day_shift_totals.get((day_value, shift_code), {})
        items_wage = float(total.get("items_wage", 0.0) or 0.0)
        items_count = int(total.get("items_count", 0) or 0)
        transit_wage = float(total.get("transit_wage", 0.0) or 0.0)
        transit_bags = int(total.get("transit_bags", 0) or 0)
        transit_weight = float(total.get("transit_weight_kg", 0.0) or 0.0)

        factor_sum = float(group["factor"].sum())
        if factor_sum <= 0:
            continue

        # Allocate wages (keep sums stable; output counts are informational and may be rounded).
        for process_name, proc_wage, proc_output, proc_weight in [
            ("Khai thác", items_wage, items_count, 0.0),
            ("Quá giang", transit_wage, transit_bags, transit_weight),
        ]:
            if proc_wage <= 0 and proc_output <= 0 and proc_weight <= 0:
                continue
            output_totals[process_name]["output"] += int(proc_output or 0)
            output_totals[process_name]["weight"] = round(float(output_totals[process_name]["weight"]) + float(proc_weight or 0.0), 3)

            remaining_wage = proc_wage
            remaining_output = float(proc_output or 0)
            remaining_weight = float(proc_weight or 0.0)
            rounded_rows: list[tuple[str, str, float, int, float]] = []
            for idx, row in enumerate(group.to_dict(orient="records")):
                employee_name = clean_cell_text(row.get("employee_name", "")) or "Chưa rõ"
                employee_code = normalize_hrm_code(row.get("employee_code", ""))
                employee_key = f"HRM::{employee_code}" if employee_code else f"NAME::{office.code}::{normalize_text(employee_name)}"
                share = float(row.get("factor", 0.0) or 0.0) / factor_sum
                wage_share = round_money(proc_wage * share)
                output_share = int(round(float(proc_output or 0) * share)) if proc_output else 0
                weight_share = round(float(proc_weight or 0.0) * share, 3) if proc_weight else 0.0
                rounded_rows.append((employee_key, employee_name, wage_share, output_share, weight_share))
                remaining_wage = round_money(remaining_wage - wage_share)
                remaining_output = float(remaining_output - output_share)
                remaining_weight = round(float(remaining_weight - weight_share), 3)
                employee_counts[process_name].add(employee_key)

            if rounded_rows and (abs(remaining_wage) >= 0.01 or abs(remaining_output) >= 0.5 or abs(remaining_weight) >= 0.5):
                # Apply rounding remainder to the largest share (first is fine because shares are stable per group).
                key0, name0, wage0, out0, w0 = rounded_rows[0]
                rounded_rows[0] = (
                    key0,
                    name0,
                    round_money(wage0 + remaining_wage),
                    int(out0 + int(round(remaining_output))) if proc_output else out0,
                    round(float(w0 + remaining_weight), 3) if proc_weight else w0,
                )

            for employee_key, employee_name, wage_share, out_share, w_share in rounded_rows:
                if wage_share == 0 and out_share == 0 and abs(w_share) < 0.001:
                    continue
                entry = employee_process_totals.setdefault(employee_key, {}).setdefault(
                    process_name,
                    {"wage": 0.0, "output_count": 0, "weight_kg": 0.0},
                )
                entry["wage"] = round_money(float(entry["wage"]) + float(wage_share))
                entry["output_count"] += int(out_share or 0)
                entry["weight_kg"] = round(float(entry["weight_kg"]) + float(w_share or 0.0), 3)

    # Convert to detail rows
    for employee_key, processes in employee_process_totals.items():
        code = ""
        name = ""
        if employee_key.startswith("HRM::"):
            code = employee_key.split("::", 1)[1]
        name = ""
        for row in schedule_df.to_dict(orient="records"):
            guess_key = f"HRM::{normalize_hrm_code(row.get('employee_code',''))}" if row.get("employee_code") else f"NAME::{office.code}::{normalize_text(row.get('employee_name',''))}"
            if guess_key == employee_key:
                name = clean_cell_text(row.get("employee_name", "")) or name
                break
        if not name:
            name = "Chưa rõ"
        for process_name, meta in processes.items():
            wage_value = float(meta.get("wage", 0.0) or 0.0)
            detail_rows.append(
                {
                    "office_code": office.code,
                    "office_name": BUSINESS_OFFICES.get(office.code, {}).get("name", office.name),
                    "process_name": process_name,
                    "employee_name": name,
                    "employee_code": code,
                    "contract_type": "",
                    "vehicle": "",
                    "output_count": int(meta.get("output_count", 0) or 0),
                    "weight_kg": round(float(meta.get("weight_kg", 0.0) or 0.0), 3),
                    "trip_count": 0,
                    "bag_count": int(meta.get("output_count", 0) or 0) if process_name == "Quá giang" else 0,
                    "wage": round_money(wage_value),
                    "note": f"Phân bổ theo bảng chấm công ca tháng {month:02d}/{year}.",
                    "granularity": "employee",
                }
            )

    # Summary rows (employee allocation exists)
    for process_name in ["Khai thác", "Quá giang"]:
        total_wage = round_money(
            sum(float((processes.get(process_name) or {}).get("wage", 0.0) or 0.0) for processes in employee_process_totals.values())
        )
        if total_wage <= 0 and output_totals[process_name]["output"] <= 0 and output_totals[process_name]["weight"] <= 0:
            continue
        summary_rows.append(
            {
                "office_code": office.code,
                "office_name": BUSINESS_OFFICES.get(office.code, {}).get("name", office.name),
                "process_name": process_name,
                "employee_count": len(employee_counts[process_name]),
                "total_output": int(output_totals[process_name]["output"] or 0),
                "total_weight_kg": round(float(output_totals[process_name]["weight"] or 0.0), 3),
                "total_trips": 0,
                "total_wage": round_money(total_wage),
                "note": f"Đã phân bổ theo bảng chấm công ca tháng {month:02d}/{year}.",
            }
        )

    return summary_rows, detail_rows


def cached_labor_directory() -> dict:
    key = "labor_directory"
    now = time.time()
    if warehouse_ready():
        cached = LABOR_CACHE.get(key)
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == signature:
            return cached[1]
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT employee_key, office_code, office_name, employee_code, employee_name, phone, job_title, contract_type, process_guess, is_mapped
            FROM meta.labor_directory
            ORDER BY office_name, employee_name, employee_code;
            """,
            ["employee_key", "office_code", "office_name", "employee_code", "employee_name", "phone", "job_title", "contract_type", "process_guess", "is_mapped"],
            timeout=60,
        )
        if not frame.empty:
            frame["employee_code"] = frame["employee_code"].map(normalize_hrm_code)
            frame["employee_key"] = frame.apply(
                lambda row: labor_employee_key(row.get("employee_code", ""), row.get("employee_name", ""), row.get("office_code", "")),
                axis=1,
            )
            frame["is_mapped"] = frame["is_mapped"].astype(str).isin({"1", "True", "true"})
            frame = (
                frame.sort_values(["office_code", "employee_code", "employee_name"])
                .drop_duplicates(subset=["employee_key", "office_code"], keep="first")
                .reset_index(drop=True)
            )
        rows = frame.to_dict(orient="records") if not frame.empty else []
        offices_df = frame.copy()
        if offices_df.empty:
            office_rows = []
        else:
            office_rows = (
                offices_df.groupby(["office_code", "office_name"], dropna=False, as_index=False)
                .agg(labor_count=("employee_key", "nunique"), mapped_count=("is_mapped", "sum"))
                .sort_values(["office_name", "office_code"])
                .to_dict(orient="records")
            )
        payload = {"_mtime": signature, "rows": rows, "offices": office_rows, "source": "warehouse"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    file_mtime = LABOR_FILE.stat().st_mtime if LABOR_FILE.exists() else 0.0
    cached = LABOR_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == file_mtime:
        return cached[1]

    if not LABOR_FILE.exists():
        payload = {"_mtime": file_mtime, "rows": [], "offices": [], "error": f"Khong tim thay file lao dong: {LABOR_FILE}"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    raw = pd.read_excel(LABOR_FILE).dropna(how="all")
    if raw.empty:
        payload = {"_mtime": file_mtime, "rows": [], "offices": [], "error": "File lao dong khong co du lieu"}
        LABOR_CACHE[key] = (now, payload)
        return payload

    columns = list(raw.columns)
    selected = pd.DataFrame(
        {
            "employee_code": raw.iloc[:, 1].fillna("").astype(str).str.strip(),
            "employee_name": raw.iloc[:, 2].fillna("").astype(str).str.strip(),
            "office_raw_name": raw.iloc[:, 3].fillna("").astype(str).str.strip(),
            "phone": raw.iloc[:, 4].fillna("").astype(str).str.strip(),
            "job_title": raw.iloc[:, 5].fillna("").astype(str).str.strip(),
            "contract_type": raw.iloc[:, 8].fillna("").astype(str).str.strip(),
        }
    )

    rows: list[dict] = []
    for row in selected.to_dict(orient="records"):
        if not row["employee_name"] and not row["employee_code"]:
            continue
        office_meta = resolve_business_office_by_name(row["office_raw_name"])
        office_code = office_meta["code"] if office_meta else ""
        office_name = office_meta["name"] if office_meta else clean_cell_text(row["office_raw_name"])
        record = {
            "employee_key": labor_employee_key(row["employee_code"], row["employee_name"], office_code or "unknown"),
            "employee_code": normalize_hrm_code(row["employee_code"]),
            "employee_name": clean_cell_text(row["employee_name"]),
            "office_code": office_code,
            "office_name": office_name,
            "office_raw_name": clean_cell_text(row["office_raw_name"]),
            "phone": clean_phone_text(row["phone"]),
            "job_title": clean_cell_text(row["job_title"]),
            "contract_type": clean_cell_text(row["contract_type"]),
            "process_guess": guess_labor_process(row["job_title"]),
            "is_mapped": bool(office_code),
        }
        rows.append(record)

    offices_df = pd.DataFrame(rows)
    if offices_df.empty:
        office_rows: list[dict] = []
    else:
        office_rows = (
            offices_df.groupby(["office_code", "office_name"], dropna=False, as_index=False)
            .agg(
                labor_count=("employee_key", "nunique"),
                mapped_count=("is_mapped", "sum"),
            )
            .sort_values(["office_name", "office_code"])
            .to_dict(orient="records")
        )

    payload = {"_mtime": file_mtime, "rows": rows, "offices": office_rows, "source_columns": [str(col) for col in columns]}
    LABOR_CACHE[key] = (now, payload)
    return payload


def payroll_process_metric_label(process_name: str, row: dict) -> str:
    if process_name == "Vận chuyển":
        return f"{int(row.get('total_trips', 0) or 0)} chuyến / {round(float(row.get('total_weight_kg', 0.0) or 0.0), 3)} kg"
    if process_name == "Quá giang":
        return f"{int(row.get('output_count', 0) or 0)} túi / {round(float(row.get('total_weight_kg', 0.0) or 0.0), 3)} kg"
    return f"{int(row.get('output_count', 0) or 0)} sản lượng"


def explain_payroll_change(current_total: float, previous_total: float, current_processes: dict, previous_processes: dict, is_unallocated: bool) -> str:
    if is_unallocated:
        return "Nguồn SQL hiện mới tổng hợp theo bưu cục, chưa phân bổ được đến từng lao động."
    if current_total == 0 and previous_total == 0:
        return "Chưa phát sinh tiền lương từ các nguồn dữ liệu hiện có."
    process_names = sorted(set(current_processes) | set(previous_processes), key=lambda name: PAYROLL_V2_PROCESS_ORDER.get(name, 99))
    changes: list[tuple[float, str]] = []
    for process_name in process_names:
        current_row = current_processes.get(process_name, {})
        previous_row = previous_processes.get(process_name, {})
        current_wage = float(current_row.get("wage", 0.0) or 0.0)
        previous_wage = float(previous_row.get("wage", 0.0) or 0.0)
        delta = current_wage - previous_wage
        if abs(delta) < 0.5:
            continue
        if previous_wage == 0 and current_wage > 0:
            changes.append((abs(delta), f"Phát sinh lương ở công đoạn {process_name}: {payroll_process_metric_label(process_name, current_row)}."))
            continue
        if current_wage == 0 and previous_wage > 0:
            changes.append((abs(delta), f"Không còn phát sinh lương ở công đoạn {process_name} so với tháng trước."))
            continue
        current_output = int(current_row.get("output_count", 0) or 0)
        previous_output = int(previous_row.get("output_count", 0) or 0)
        current_weight = round(float(current_row.get("total_weight_kg", 0.0) or 0.0), 3)
        previous_weight = round(float(previous_row.get("total_weight_kg", 0.0) or 0.0), 3)
        current_trips = int(current_row.get("total_trips", 0) or 0)
        previous_trips = int(previous_row.get("total_trips", 0) or 0)
        if process_name == "Vận chuyển":
            reason = (
                f"{process_name} thay đổi do chuyến {previous_trips} -> {current_trips}, "
                f"km/kg quy đổi sang lương tháng này khác tháng trước."
            )
        elif process_name == "Quá giang":
            reason = f"{process_name} thay đổi do số túi/khối lượng {previous_output} túi, {previous_weight} kg -> {current_output} túi, {current_weight} kg."
        else:
            reason = f"{process_name} thay đổi do sản lượng {previous_output} -> {current_output}."
        changes.append((abs(delta), reason))
    if not changes:
        return "Tổng lương gần như không thay đổi so với tháng trước."
    changes.sort(key=lambda item: item[0], reverse=True)
    return " ".join(reason for _, reason in changes[:2])


def round_money(value: float) -> float:
    return round(float(value or 0.0), 2)


def build_labor_directory(office_code: str) -> dict:
    business = normalize_business_office(office_code)
    labor_payload = cached_labor_directory()
    rows = [
        {
            "office_code": row.get("office_code", ""),
            "office_name": row.get("office_name", ""),
            "employee_code": row.get("employee_code", ""),
            "employee_name": row.get("employee_name", ""),
            "phone": clean_phone_text(row.get("phone", "")),
            "job_title": row.get("job_title", ""),
            "contract_type": row.get("contract_type", ""),
            "process_guess": row.get("process_guess", ""),
        }
        for row in labor_payload.get("rows", [])
        if row.get("office_code") == business["code"]
    ]
    rows.sort(key=lambda row: (row.get("employee_name", ""), row.get("employee_code", "")))
    return {
        "office_code": business["code"],
        "office_name": business["name"],
        "count": len(rows),
        "rows": rows,
        "error": labor_payload.get("error"),
    }


def build_payroll_v2(office_code: str, month: int | None, employee_key: str | None = None) -> dict:
    business = normalize_business_office(office_code)
    months_available = available_months_for_module(business["code"], "wages")
    selected_month = month or (months_available[-1] if months_available else None)
    previous_month = selected_month - 1 if selected_month and selected_month > 1 else None

    labor_payload = cached_labor_directory()
    labor_rows = labor_payload.get("rows", [])
    office_labor_rows = [row for row in labor_rows if row.get("office_code") == business["code"]]
    office_labor_rows.sort(key=lambda row: (PAYROLL_V2_PROCESS_ORDER.get(row.get("process_guess", ""), 99), row.get("employee_name", "")))

    roster_map = {row["employee_key"]: dict(row) for row in office_labor_rows}

    def identity_for_detail(row: dict) -> tuple[str, dict]:
        granularity = clean_cell_text(row.get("granularity", ""))
        process_name = clean_cell_text(row.get("process_name", ""))
        code = normalize_hrm_code(row.get("employee_code", ""))
        name = clean_cell_text(row.get("employee_name", "")) or "Chưa rõ"
        if granularity != "employee":
            key = f"UNALLOCATED::{business['code']}::{process_name}"
            return key, {
                "employee_key": key,
                "employee_code": "",
                "employee_name": f"Chưa phân bổ cá nhân - {process_name}",
                "office_code": business["code"],
                "office_name": business["name"],
                "phone": "",
                "job_title": "Nguồn SQL tổng theo bưu cục",
                "contract_type": "",
                "process_guess": process_name,
                "is_mapped": True,
                "is_unallocated": True,
            }
        key = labor_employee_key(code, name, business["code"])
        roster = roster_map.get(key)
        if not roster:
            for candidate in office_labor_rows:
                if normalize_text(candidate.get("employee_name", "")) == normalize_text(name):
                    roster = candidate
                    key = candidate["employee_key"]
                    code = normalize_hrm_code(candidate.get("employee_code", ""))
                    break
        base = dict(roster) if roster else {
            "employee_key": key,
            "employee_code": code,
            "employee_name": name,
            "office_code": business["code"],
            "office_name": business["name"],
            "phone": "",
            "job_title": "",
            "contract_type": clean_cell_text(row.get("contract_type", "")),
            "process_guess": process_name,
            "is_mapped": True,
        }
        base["is_unallocated"] = False
        if not base.get("contract_type"):
            base["contract_type"] = clean_cell_text(row.get("contract_type", ""))
        return key, base

    def aggregate_rows(detail_rows: list[dict]) -> dict[str, dict]:
        aggregated: dict[str, dict] = {}
        for row in detail_rows:
            key, base = identity_for_detail(row)
            item = aggregated.setdefault(
                key,
                {
                    **base,
                    "processes": {},
                    "total_wage": 0.0,
                },
            )
            process_name = clean_cell_text(row.get("process_name", "")) or "Khác"
            process_entry = item["processes"].setdefault(
                process_name,
                {
                    "process_name": process_name,
                    "output_count": 0,
                    "total_weight_kg": 0.0,
                    "total_trips": 0,
                    "wage": 0.0,
                    "note": "",
                    "granularity": clean_cell_text(row.get("granularity", "")),
                },
            )
            output_count = row.get("output_count", row.get("bag_count", 0))
            total_weight = row.get("total_weight_kg", row.get("weight_kg", 0.0))
            total_trips = row.get("total_trips", row.get("trip_count", 0))
            process_entry["output_count"] += int(output_count or 0)
            process_entry["total_weight_kg"] = round(float(process_entry["total_weight_kg"]) + float(total_weight or 0.0), 3)
            process_entry["total_trips"] += int(total_trips or 0)
            process_entry["wage"] = round_money(float(process_entry["wage"]) + float(row.get("wage", 0.0) or 0.0))
            process_entry["note"] = clean_cell_text(row.get("note", "")) or process_entry["note"]
            item["total_wage"] = round_money(float(item["total_wage"]) + float(row.get("wage", 0.0) or 0.0))
        return aggregated

    current_detail = build_payroll_board_for_office(business["code"], selected_month, None, None)[1] if selected_month else []
    previous_detail = build_payroll_board_for_office(business["code"], previous_month, None, None)[1] if previous_month else []

    current_map = aggregate_rows(current_detail)
    previous_map = aggregate_rows(previous_detail)

    for key, row in roster_map.items():
        current_map.setdefault(key, {**row, "is_unallocated": False, "processes": {}, "total_wage": 0.0})

    all_keys = sorted(
        set(current_map) | set(previous_map),
        key=lambda key: (
            1 if str(key).startswith("UNALLOCATED::") else 0,
            -float((current_map.get(key) or previous_map.get(key) or {}).get("total_wage", 0.0) or 0.0),
            str((current_map.get(key) or previous_map.get(key) or {}).get("employee_name", "")),
        ),
    )

    process_catalog = [
        {"name": process_name, "order": order}
        for process_name, order in PAYROLL_V2_PROCESS_ORDER.items()
        if any(process_name in (current_map.get(key, {}).get("processes", {}) or previous_map.get(key, {}).get("processes", {})) for key in all_keys)
        or process_name in {"Khai thác", "Quá giang", "Thu gom", "Vận chuyển", "Phát"}
    ]

    directory_rows = []
    payroll_rows = []
    variance_rows = []
    payslip_options = []
    selected_payslip = None

    for key in all_keys:
        current_entry = current_map.get(key, {})
        previous_entry = previous_map.get(key, {})
        entry = dict(previous_entry)
        entry.update(current_entry)
        current_total = round_money(current_entry.get("total_wage", 0.0))
        previous_total = round_money(previous_entry.get("total_wage", 0.0))
        delta = round_money(current_total - previous_total)
        delta_pct = round((delta / previous_total) * 100, 1) if previous_total else (100.0 if current_total else 0.0)
        explanation = explain_payroll_change(current_total, previous_total, current_entry.get("processes", {}), previous_entry.get("processes", {}), bool(entry.get("is_unallocated")))

        directory_rows.append(
            {
                "employee_key": key,
                "employee_code": entry.get("employee_code", ""),
                "employee_name": entry.get("employee_name", ""),
                "office_code": entry.get("office_code", business["code"]),
                "office_name": entry.get("office_name", business["name"]),
                "phone": entry.get("phone", ""),
                "job_title": entry.get("job_title", ""),
                "contract_type": entry.get("contract_type", ""),
                "process_guess": entry.get("process_guess", ""),
                "is_unallocated": bool(entry.get("is_unallocated")),
            }
        )

        process_summary = {}
        payslip_process_rows = []
        for process_meta in process_catalog:
            process_name = process_meta["name"]
            current_process = current_entry.get("processes", {}).get(process_name, {})
            previous_process = previous_entry.get("processes", {}).get(process_name, {})
            process_summary[process_name] = {
                "output_count": int(current_process.get("output_count", 0) or 0),
                "total_weight_kg": round(float(current_process.get("total_weight_kg", 0.0) or 0.0), 3),
                "total_trips": int(current_process.get("total_trips", 0) or 0),
                "wage": round_money(current_process.get("wage", 0.0)),
            }
            if round_money(current_process.get("wage", 0.0)) > 0:
                payslip_process_rows.append(
                    {
                        "process_name": process_name,
                        "output_count": int(current_process.get("output_count", 0) or 0),
                        "total_weight_kg": round(float(current_process.get("total_weight_kg", 0.0) or 0.0), 3),
                        "total_trips": int(current_process.get("total_trips", 0) or 0),
                        "wage": round_money(current_process.get("wage", 0.0)),
                        "previous_wage": round_money(previous_process.get("wage", 0.0)),
                        "delta_wage": round_money(round_money(current_process.get("wage", 0.0)) - round_money(previous_process.get("wage", 0.0))),
                        "note": clean_cell_text(current_process.get("note", "")) or clean_cell_text(previous_process.get("note", "")),
                    }
                )

        payroll_rows.append(
            {
                "employee_key": key,
                "employee_code": entry.get("employee_code", ""),
                "employee_name": entry.get("employee_name", ""),
                "office_code": entry.get("office_code", business["code"]),
                "office_name": entry.get("office_name", business["name"]),
                "phone": entry.get("phone", ""),
                "job_title": entry.get("job_title", ""),
                "contract_type": entry.get("contract_type", ""),
                "process_guess": entry.get("process_guess", ""),
                "is_unallocated": bool(entry.get("is_unallocated")),
                "process_summary": process_summary,
                "total_wage": current_total,
                "previous_total_wage": previous_total,
                "delta_wage": delta,
                "delta_pct": delta_pct,
                "explanation": explanation,
            }
        )

        if current_total or previous_total:
            variance_rows.append(
                {
                    "employee_key": key,
                    "employee_code": entry.get("employee_code", ""),
                    "employee_name": entry.get("employee_name", ""),
                    "office_name": entry.get("office_name", business["name"]),
                    "process_guess": entry.get("process_guess", ""),
                    "job_title": entry.get("job_title", ""),
                    "contract_type": entry.get("contract_type", ""),
                    "total_wage": current_total,
                    "previous_total_wage": previous_total,
                    "delta_wage": delta,
                    "delta_pct": delta_pct,
                    "explanation": explanation,
                    "process_summary": process_summary,
                    "is_unallocated": bool(entry.get("is_unallocated")),
                }
            )

        payslip_options.append(
            {
                "employee_key": key,
                "employee_label": entry.get("employee_name", ""),
                "employee_code": entry.get("employee_code", ""),
                "is_unallocated": bool(entry.get("is_unallocated")),
            }
        )

        if employee_key and employee_key == key:
            selected_payslip = {
                "employee_key": key,
                "employee_name": entry.get("employee_name", ""),
                "employee_code": entry.get("employee_code", ""),
                "office_name": entry.get("office_name", business["name"]),
                "phone": entry.get("phone", ""),
                "job_title": entry.get("job_title", ""),
                "contract_type": entry.get("contract_type", ""),
                "process_guess": entry.get("process_guess", ""),
                "total_wage": current_total,
                "previous_total_wage": previous_total,
                "delta_wage": delta,
                "delta_pct": delta_pct,
                "explanation": explanation,
                "process_rows": sorted(payslip_process_rows, key=lambda row: PAYROLL_V2_PROCESS_ORDER.get(row["process_name"], 99)),
            }

    if not selected_payslip and payslip_options:
        selected_key = employee_key or payslip_options[0]["employee_key"]
        for row in payroll_rows:
            if row["employee_key"] == selected_key:
                fallback_process_rows = []
                for process_name, process_meta in (row.get("process_summary") or {}).items():
                    if any(
                        [
                            process_meta.get("wage", 0.0),
                        ]
                    ):
                        fallback_process_rows.append(
                            {
                                "process_name": process_name,
                                "output_count": int(process_meta.get("output_count", 0) or 0),
                                "total_weight_kg": round(float(process_meta.get("total_weight_kg", 0.0) or 0.0), 3),
                                "total_trips": int(process_meta.get("total_trips", 0) or 0),
                                "wage": round_money(process_meta.get("wage", 0.0)),
                                "previous_wage": 0.0,
                                "delta_wage": round_money(process_meta.get("wage", 0.0)),
                                "note": "",
                            }
                        )
                selected_payslip = {
                    "employee_key": row["employee_key"],
                    "employee_name": row["employee_name"],
                    "employee_code": row["employee_code"],
                    "office_name": row["office_name"],
                    "phone": row["phone"],
                    "job_title": row["job_title"],
                    "contract_type": row["contract_type"],
                    "process_guess": row["process_guess"],
                    "total_wage": row["total_wage"],
                    "previous_total_wage": row["previous_total_wage"],
                    "delta_wage": row["delta_wage"],
                    "delta_pct": row["delta_pct"],
                    "explanation": row["explanation"],
                    "process_rows": sorted(fallback_process_rows, key=lambda item: PAYROLL_V2_PROCESS_ORDER.get(item["process_name"], 99)),
                }
                break

    payroll_rows.sort(key=lambda row: (1 if row["is_unallocated"] else 0, -row["total_wage"], row["employee_name"]))
    variance_rows.sort(key=lambda row: (-abs(row["delta_wage"]), 1 if row["is_unallocated"] else 0, row["employee_name"]))

    return {
        "office_code": business["code"],
        "office_name": business["name"],
        "selected_month": selected_month,
        "previous_month": previous_month,
        "months_available": months_available,
        "process_catalog": process_catalog,
        "labor_directory": directory_rows,
        "directory_count": len(directory_rows),
        "payroll_rows": payroll_rows,
        "variance_rows": variance_rows,
        "payslip_options": payslip_options,
        "selected_employee_key": selected_payslip.get("employee_key", "") if selected_payslip else "",
        "selected_payslip": selected_payslip,
        "summary": {
            "total_labor": len([row for row in directory_rows if not row["is_unallocated"]]),
            "active_payroll_labor": len([row for row in payroll_rows if not row["is_unallocated"] and row["total_wage"] > 0]),
            "unallocated_total_wage": round_money(sum(row["total_wage"] for row in payroll_rows if row["is_unallocated"])),
            "grand_total_wage": round_money(sum(row["total_wage"] for row in payroll_rows)),
        },
        "labor_error": labor_payload.get("error"),
    }


def empty_transport_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "TT",
            "MaTinh",
            "MaDuongThu",
            "DonVi",
            "TenTuyen",
            "TenLaiXe",
            "MaHRM",
            "LoaiHDLD",
            "SoKmDuongThu",
            "SoChuyen",
            "CuLyKm",
            "KhoiLuongKg",
            "GhiChu",
            "Thang",
            "Nam",
            "FileName",
            "TienKm",
            "TienKg",
            "TongTien",
        ]
    )


def month_from_transport_filename(path: Path) -> int | None:
    matched = re.search(r"_T(\d{2})(?:$|[^0-9])", path.stem, flags=re.IGNORECASE)
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def transport_source_files() -> list[Path]:
    files: list[Path] = []
    for pattern in (TRANSPORT_FILE_GLOB, TRANSPORT_COMPACT_FILE_GLOB):
        files.extend(path for path in sorted(TRANSPORT_DATA_DIR.glob(pattern)) if is_usable_excel_file(path))
    return list(dict.fromkeys(files))


def month_from_transport_compact_file(path: Path) -> int | None:
    stem = path.stem
    matched = re.search(r"_(\d{6})\d{6,}", stem)
    if matched:
        month_value = int(matched.group(1)[2:4])
        return month_value if 1 <= month_value <= 12 else None
    matched = re.search(r"(?:^|[^0-9])(\d{2})[.\-_ ]?(\d{4})(?:$|[^0-9])", stem)
    if matched:
        month_value = int(matched.group(1))
        return month_value if 1 <= month_value <= 12 else None
    return None


TRANSPORT_COMPACT_UNIT_NAMES = {
    "53_VC HTA": "BCVH Hương Trà",
    "53_VC HTY": "BCVH Hương Thủy",
    "53_VC PLC": "BCVH Phú Lộc",
    "53_VC THA": "BCVH Thuận Hóa",
    "53_VC HUE": "Đội vận chuyển - BĐ TP Huế",
}


def read_transport_compact_report_file(path: Path, month: int, year: int | None = None) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="Bao cao", header=17).dropna(how="all")
    if raw.empty:
        return empty_transport_df()

    required_indexes = [3, 4, 6, 7, 8, 9, 19, 20, 22, 29]
    if len(raw.columns) <= max(required_indexes):
        return empty_transport_df()

    frame = pd.DataFrame(
        {
            "MaTinh": raw.iloc[:, 2],
            "MaDonViQuanLy": raw.iloc[:, 3],
            "MaDuongThu": raw.iloc[:, 4],
            "DonVi": raw.iloc[:, 3].map(lambda value: TRANSPORT_COMPACT_UNIT_NAMES.get(clean_cell_text(value), clean_cell_text(value))),
            "TenTuyen": raw.iloc[:, 6],
            "TenLaiXe": raw.iloc[:, 7],
            "MaHRM": raw.iloc[:, 8],
            "LoaiHDLD": raw.iloc[:, 9],
            "SoKmDuongThu": raw.iloc[:, 20],
            "SoChuyen": raw.iloc[:, 19],
            "CuLyKm": raw.iloc[:, 22],
            "KhoiLuongKg": raw.iloc[:, 29],
            "GhiChu": raw.iloc[:, 17] if len(raw.columns) > 17 else "",
        }
    )

    for column in ["MaTinh", "MaDonViQuanLy", "MaDuongThu", "DonVi", "TenTuyen", "TenLaiXe", "MaHRM", "LoaiHDLD", "GhiChu"]:
        frame[column] = frame[column].fillna("").map(clean_cell_text)
        frame.loc[frame[column].isin({"(blank)", "nan", "None"}), column] = ""

    for column in ["SoKmDuongThu", "SoChuyen", "CuLyKm", "KhoiLuongKg"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame = frame[
        frame["DonVi"].ne("")
        & frame["TenTuyen"].ne("")
        & frame["TenLaiXe"].ne("")
        & (frame["SoChuyen"].fillna(0) > 0)
        & ((frame["CuLyKm"].fillna(0) > 0) | (frame["KhoiLuongKg"].fillna(0) > 0))
    ].copy()
    if frame.empty:
        return empty_transport_df()

    frame["TT"] = range(1, len(frame) + 1)
    frame["SoKmDuongThu"] = to_float_series(frame["SoKmDuongThu"])
    frame["SoChuyen"] = to_int_series(frame["SoChuyen"])
    frame["CuLyKm"] = to_float_series(frame["CuLyKm"])
    frame["KhoiLuongKg"] = to_float_series(frame["KhoiLuongKg"])
    frame["Thang"] = int(month)
    frame["Nam"] = int(year or CURRENT_YEAR)
    frame["FileName"] = path.name
    frame["TienKm"] = frame["CuLyKm"] * TRANSPORT_RATE_PER_KM
    frame["TienKg"] = frame["KhoiLuongKg"] * TRANSPORT_RATE_PER_KG
    frame["TongTien"] = frame["TienKm"] + frame["TienKg"]
    frame = apply_labor_identity_crosswalk_to_transport(frame)
    return frame[empty_transport_df().columns.tolist()]


def read_transport_file(path: Path, month: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=0, header=7).dropna(how="all")
    if raw.empty:
        return empty_transport_df()

    columns = [
        "TT",
        "MaTinh",
        "MaDuongThu",
        "DonVi",
        "TenTuyen",
        "TenLaiXe",
        "MaHRM",
        "LoaiHDLD",
        "SoKmDuongThu",
        "SoChuyen",
        "CuLyKm",
        "KhoiLuongKg",
        "GhiChu",
    ]
    frame = pd.DataFrame(raw.iloc[:, : len(columns)].values, columns=columns)

    for column in ["TT", "SoKmDuongThu", "SoChuyen", "CuLyKm", "KhoiLuongKg"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    for column in ["MaTinh", "MaDuongThu", "DonVi", "TenTuyen", "TenLaiXe", "MaHRM", "LoaiHDLD", "GhiChu"]:
        frame[column] = frame[column].fillna("").astype(str).str.strip()
        frame.loc[frame[column].isin({"nan", "None"}), column] = ""

    frame = frame[
        frame["CuLyKm"].notna()
        & frame["KhoiLuongKg"].notna()
        & frame["DonVi"].ne("")
        & frame["TenTuyen"].ne("")
        & frame["TenLaiXe"].ne("")
    ].copy()
    if frame.empty:
        return empty_transport_df()

    frame["TT"] = to_int_series(frame["TT"])
    frame["SoKmDuongThu"] = to_float_series(frame["SoKmDuongThu"])
    frame["SoChuyen"] = to_int_series(frame["SoChuyen"])
    frame["CuLyKm"] = to_float_series(frame["CuLyKm"])
    frame["KhoiLuongKg"] = to_float_series(frame["KhoiLuongKg"])
    frame["Thang"] = int(month)
    frame["Nam"] = CURRENT_YEAR
    frame["FileName"] = path.name
    frame["MaHRM"] = frame["MaHRM"].map(normalize_hrm_code)
    frame["TienKm"] = frame["CuLyKm"] * TRANSPORT_RATE_PER_KM
    frame["TienKg"] = frame["KhoiLuongKg"] * TRANSPORT_RATE_PER_KG
    frame["TongTien"] = frame["TienKm"] + frame["TienKg"]
    return apply_labor_identity_crosswalk_to_transport(frame)


def cached_transport() -> dict:
    key = "transport"
    now = time.time()
    if warehouse_ready():
        signature = ("warehouse", WAREHOUSE_DB_NAME, warehouse_audit_token("ops.transport_detail"))
        cached = TRANSPORT_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
            return cached[1]
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT DonVi, TenTuyen, TenLaiXe, MaHRM, LoaiHDLD, SoChuyen, CuLyKm, KhoiLuongKg, FileName, Thang, Nam, TienKm, TienKg, TongTien
            FROM ops.transport_detail
            ORDER BY Nam, Thang, DonVi, TenTuyen, TenLaiXe;
            """,
            ["DonVi", "TenTuyen", "TenLaiXe", "MaHRM", "LoaiHDLD", "SoChuyen", "CuLyKm", "KhoiLuongKg", "FileName", "Thang", "Nam", "TienKm", "TienKg", "TongTien"],
            timeout=120,
        )
        if frame.empty:
            payload = {"_signature": signature, "files": [], "months": [], "data": empty_transport_df(), "source": "warehouse"}
        else:
            frame["SoChuyen"] = to_int_series(frame["SoChuyen"])
            for column in ["CuLyKm", "KhoiLuongKg", "TienKm", "TienKg", "TongTien"]:
                frame[column] = to_float_series(frame[column])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            files_df = (
                frame.groupby(["FileName", "Thang"], as_index=False)
                .agg(row_count=("DonVi", "size"))
                .sort_values(["Thang", "FileName"])
            )
            payload = {
                "_signature": signature,
                "files": [
                    {
                        "name": row["FileName"],
                        "path": row["FileName"],
                        "month": int(row["Thang"]),
                        "period_label": month_label(int(row["Thang"])),
                        "row_count": int(row["row_count"]),
                        "updated_at": "",
                    }
                    for row in files_df.to_dict(orient="records")
                ],
                "months": sorted(int(month) for month in frame["Thang"].dropna().unique().tolist()),
                "data": frame,
                "source": "warehouse",
            }
        TRANSPORT_CACHE[key] = (now, payload)
        return payload

    files = transport_source_files()
    signature = tuple((path.name, path.stat().st_mtime, path.stat().st_size) for path in files if path.exists())
    cached = TRANSPORT_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
        return cached[1]

    if not files:
        payload = {
            "_signature": signature,
            "error": f"Khong tim thay file VCC2 trong thu muc: {TRANSPORT_DATA_DIR}",
            "files": [],
            "months": [],
            "data": empty_transport_df(),
        }
        TRANSPORT_CACHE[key] = (now, payload)
        return payload

    frames: list[pd.DataFrame] = []
    file_rows: list[dict] = []
    months: set[int] = set()
    for path in files:
        is_compact_report = path.name.lower().startswith("baocaochiphirutgon")
        month_value = month_from_transport_compact_file(path) if is_compact_report else month_from_transport_filename(path)
        if month_value is None:
            continue
        try:
            frame = read_transport_compact_report_file(path, month_value) if is_compact_report else read_transport_file(path, month_value)
        except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError):
            continue
        if not frame.empty:
            frames.append(frame)
            months.add(month_value)
        file_rows.append(
            {
                "name": path.name,
                "path": str(path),
                "month": month_value,
                "period_label": month_label(month_value),
                "row_count": int(len(frame)),
                "updated_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
            }
        )

    payload = {
        "_signature": signature,
        "files": sorted(file_rows, key=lambda item: item.get("month") or 0),
        "months": sorted(months),
        "data": pd.concat(frames, ignore_index=True) if frames else empty_transport_df(),
    }
    TRANSPORT_CACHE[key] = (now, payload)
    return payload


def transport_data(month: int | None = None, office_code: str | None = None) -> pd.DataFrame:
    data = cached_transport().get("data")
    if not isinstance(data, pd.DataFrame) or data.empty:
        return empty_transport_df()
    result = data.copy()
    if month is not None:
        result = result[result["Thang"] == month].copy()
    if office_code:
        result = filter_dataframe_by_aliases(result, "DonVi", office_aliases(office_code, "transport_aliases"))
    return result


def round_records(frame: pd.DataFrame, km_columns: list[str] | None = None, money_columns: list[str] | None = None) -> pd.DataFrame:
    if frame.empty:
        return frame
    rounded = frame.copy()
    for column in km_columns or []:
        if column in rounded.columns:
            rounded[column] = rounded[column].round(3)
    for column in money_columns or []:
        if column in rounded.columns:
            rounded[column] = rounded[column].round(2)
    return rounded


def transport_breakdowns(df: pd.DataFrame) -> tuple[dict, list[dict], list[dict], list[dict]]:
    if df.empty:
        return (
            {
                "row_count": 0,
                "unit_count": 0,
                "route_count": 0,
                "driver_count": 0,
                "trip_count": 0,
                "total_km": 0.0,
                "total_weight_kg": 0.0,
                "km_wage": 0.0,
                "weight_wage": 0.0,
                "grand_total": 0.0,
                "top_unit": "",
                "top_route": "",
                "top_driver": "",
            },
            [],
            [],
            [],
        )

    working = df.copy()
    working["SoChuyen"] = to_int_series(working["SoChuyen"])
    working["CuLyKm"] = to_float_series(working["CuLyKm"])
    working["KhoiLuongKg"] = to_float_series(working["KhoiLuongKg"])
    working["TienKm"] = to_float_series(working["TienKm"])
    working["TienKg"] = to_float_series(working["TienKg"])
    working["TongTien"] = to_float_series(working["TongTien"])

    by_unit = (
        working.groupby("DonVi", as_index=False)
        .agg(
            route_count=("TenTuyen", "nunique"),
            driver_count=("TenLaiXe", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            km_wage=("TienKm", "sum"),
            weight_wage=("TienKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .rename(columns={"DonVi": "unit_name"})
        .sort_values(["grand_total", "total_km", "total_weight_kg"], ascending=False)
    )

    by_route = (
        working.groupby(["TenTuyen", "DonVi"], as_index=False)
        .agg(
            driver_count=("TenLaiXe", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            km_wage=("TienKm", "sum"),
            weight_wage=("TienKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .rename(columns={"TenTuyen": "route_name", "DonVi": "unit_name"})
        .sort_values(["grand_total", "total_km", "total_weight_kg"], ascending=False)
    )

    driver_units = (
        working.groupby(["TenLaiXe", "DonVi"], as_index=False)["CuLyKm"]
        .sum()
        .sort_values(["TenLaiXe", "CuLyKm"], ascending=[True, False])
        .drop_duplicates("TenLaiXe")
        .rename(columns={"TenLaiXe": "driver_name", "DonVi": "primary_unit"})
    )
    driver_profiles = (
        working.groupby(["TenLaiXe", "MaHRM", "LoaiHDLD", "DonVi"], as_index=False)["CuLyKm"]
        .sum()
        .sort_values(["TenLaiXe", "CuLyKm"], ascending=[True, False])
        .drop_duplicates("TenLaiXe")
        .rename(
            columns={
                "TenLaiXe": "driver_name",
                "MaHRM": "driver_hrm",
                "LoaiHDLD": "contract_type",
                "DonVi": "primary_unit",
            }
        )
    )
    by_driver = (
        working.groupby("TenLaiXe", as_index=False)
        .agg(
            unit_count=("DonVi", "nunique"),
            route_count=("TenTuyen", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            km_wage=("TienKm", "sum"),
            weight_wage=("TienKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .rename(columns={"TenLaiXe": "driver_name"})
        .merge(driver_units[["driver_name", "primary_unit"]], on="driver_name", how="left")
        .merge(driver_profiles[["driver_name", "driver_hrm", "contract_type"]], on="driver_name", how="left")
        .sort_values(["grand_total", "total_km", "total_weight_kg"], ascending=False)
    )

    summary = {
        "row_count": int(len(working)),
        "unit_count": int(working["DonVi"].nunique()),
        "route_count": int(working["TenTuyen"].nunique()),
        "driver_count": int(working["TenLaiXe"].nunique()),
        "trip_count": int(working["SoChuyen"].sum()),
        "total_km": round(float(working["CuLyKm"].sum()), 3),
        "total_weight_kg": round(float(working["KhoiLuongKg"].sum()), 3),
        "km_wage": round(float(working["TienKm"].sum()), 2),
        "weight_wage": round(float(working["TienKg"].sum()), 2),
        "grand_total": round(float(working["TongTien"].sum()), 2),
        "top_unit": str(by_unit.iloc[0]["unit_name"]) if not by_unit.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_driver": str(by_driver.iloc[0]["driver_name"]) if not by_driver.empty else "",
    }

    km_fields = ["total_km", "total_weight_kg"]
    money_fields = ["km_wage", "weight_wage", "grand_total"]
    by_unit = round_records(by_unit, km_fields, money_fields)
    by_route = round_records(by_route, km_fields, money_fields)
    by_driver = round_records(by_driver, km_fields, money_fields)
    return (
        summary,
        by_unit.to_dict(orient="records"),
        by_route.to_dict(orient="records"),
        by_driver.to_dict(orient="records"),
    )


def transport_months_for_office(office_code: str) -> list[int]:
    data = transport_data(office_code=office_code)
    if data.empty:
        return []
    return sorted(int(month) for month in data["Thang"].dropna().unique().tolist() if int(month) > 0)


def build_transport_monthly_comparison(office_code: str | None = None) -> list[dict]:
    data = transport_data(office_code=office_code)
    if data.empty:
        return []
    grouped = (
        data.groupby("Thang", as_index=False)
        .agg(
            row_count=("TenTuyen", "size"),
            unit_count=("DonVi", "nunique"),
            route_count=("TenTuyen", "nunique"),
            driver_count=("TenLaiXe", "nunique"),
            trip_count=("SoChuyen", "sum"),
            total_km=("CuLyKm", "sum"),
            total_weight_kg=("KhoiLuongKg", "sum"),
            grand_total=("TongTien", "sum"),
        )
        .sort_values("Thang")
    )
    grouped["km_change_pct"] = grouped["total_km"].pct_change().fillna(0) * 100
    grouped["wage_change_pct"] = grouped["grand_total"].pct_change().fillna(0) * 100
    grouped = round_records(grouped, ["total_km", "total_weight_kg"], ["grand_total"])
    grouped["km_change_pct"] = grouped["km_change_pct"].round(1)
    grouped["wage_change_pct"] = grouped["wage_change_pct"].round(1)
    return grouped.to_dict(orient="records")


def build_transport(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    payload = cached_transport()
    all_data = transport_data(office_code=business["code"])
    filtered = transport_data(month, office_code=business["code"])
    summary, by_unit, by_route, by_driver = transport_breakdowns(filtered)
    period_label = month_label(month) if month else "Tất cả tháng"
    note = "Nguồn VCC2 là file Excel tổng hợp lái xe vận chuyển dùng chung toàn mạng; bộ lọc ngày/ca không áp dụng cho module này."
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "source_note": note,
        "rate_per_km": TRANSPORT_RATE_PER_KM,
        "rate_per_kg": TRANSPORT_RATE_PER_KG,
        "available_months": transport_months_for_office(business["code"]),
        "files": payload.get("files", []),
        "summary": summary,
        "monthly_comparison": build_transport_monthly_comparison(business["code"]),
        "by_unit": by_unit,
        "by_route": by_route,
        "by_driver": by_driver,
    }
    if payload.get("error"):
        response["error"] = payload["error"]
    if month is not None and month not in set(response["available_months"]):
        response["warning"] = f"Chưa có file VCC2 cho {month_label(month)}"
    if all_data.empty:
        response.setdefault("warning", f"Chưa có dữ liệu vận chuyển VCC2 cho {business['name']}")
    return response


def collection_month_from_text(value: str) -> int | None:
    text = normalize_text(value)
    matched = re.search(r"thang\s*(\d{1,2})\s*[/\.]\s*(\d{4})", text)
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def collection_month_from_filename(path: Path) -> int | None:
    text = normalize_text(path.stem)
    matched = re.search(r"thang\s*(\d{1,2})[._/](\d{4})", text)
    if matched:
        month_value = int(matched.group(1))
        return month_value if 1 <= month_value <= 12 else None
    matched = re.search(r"(\d{4})\D+(\d{1,2})", text)
    if not matched:
        return None
    month_value = int(matched.group(2))
    return month_value if 1 <= month_value <= 12 else None


def clean_cell_text(value) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text in {"nan", "None"} else text


def clean_phone_text(value) -> str:
    text = clean_cell_text(value)
    if not text:
        return ""
    text = text.removesuffix(".0")
    digits = re.sub(r"\D", "", text)
    if digits.startswith("84") and len(digits) == 11:
        digits = f"0{digits[2:]}"
    if len(digits) == 9:
        digits = f"0{digits}"
    if len(digits) > 10:
        digits = digits[-10:]
    return digits or text


def safe_float(value) -> float:
    parsed = pd.to_numeric(value, errors="coerce")
    if pd.isna(parsed):
        return 0.0
    return float(parsed)


def delivery_source_files() -> list[Path]:
    results: list[Path] = []
    for path in sorted(DELIVERY_DATA_DIR.glob("*.xlsb")):
        if not is_usable_excel_file(path):
            continue
        name = normalize_text(path.stem)
        if "phat" not in name:
            continue
        if any(token in name for token in ("co che", "tchc", "file chay data")):
            results.append(path)
    return results


def month_from_delivery_filename(path: Path) -> int | None:
    matched = re.search(r"\bt\s*0?(\d{1,2})(?:\D|$)", normalize_text(path.stem))
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def detect_sheet_header_row(raw: pd.DataFrame, required_tokens: set[str], max_rows: int = 12) -> int | None:
    limit = min(len(raw), max_rows)
    for idx in range(limit):
        tokens = {normalize_text(cell) for cell in raw.iloc[idx].tolist() if clean_cell_text(cell)}
        if required_tokens.issubset(tokens):
            return idx
    return None


def clean_code_text(value) -> str:
    return clean_cell_text(value).removesuffix(".0")


def empty_delivery_detail_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "LadingCode",
            "office_code",
            "office_name",
            "route_code",
            "route_name",
            "route_group",
            "postman_code",
            "employee_hrm",
            "employee_name",
            "type_code_payroll",
            "type_name_payroll",
            "service_name_payroll",
            "status_code",
            "quantity",
            "weight_kg",
            "weight_kg_signed",
            "weight_under_2kg",
            "weight_2_15kg",
            "weight_over_15kg",
            "wage_under_2kg",
            "wage_2_15kg",
            "wage_over_15kg",
            "delivery_wage",
            "price_group",
            "reference_key",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def empty_delivery_payroll_ref_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "office_code",
            "office_name",
            "route_code",
            "route_name",
            "employee_hrm",
            "postman_code",
            "employee_name",
            "price_group",
            "unit_rate_core",
            "unit_rate_tct",
            "unit_rate_adjusted",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def empty_delivery_route_ref_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "route_code",
            "route_group",
            "price_group_code",
            "office_code",
            "office_name",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def read_delivery_ct_sheet(path: Path, month_value: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="CT", engine="pyxlsb", header=None).fillna("")
    header_idx = detect_sheet_header_row(raw, {"lading_code", "postman_code", "route_po_code", "quantity", "mabc_phat"})
    if header_idx is None or raw.shape[1] < 35:
        return empty_delivery_detail_df()

    data = raw.iloc[header_idx + 3 :].reset_index(drop=True)
    if data.empty:
        return empty_delivery_detail_df()

    detail = pd.DataFrame(
        {
            "LadingCode": data.iloc[:, 0].map(clean_code_text),
            "postman_code": data.iloc[:, 4].map(normalize_postman_code),
            "route_code": data.iloc[:, 5].map(clean_code_text),
            "status_code": data.iloc[:, 6].map(clean_cell_text),
            "type_code_payroll": data.iloc[:, 7].map(clean_cell_text),
            "type_name_payroll": data.iloc[:, 8].map(clean_cell_text),
            "service_name_payroll": data.iloc[:, 9].map(clean_cell_text),
            "weight_raw": to_float_series(data.iloc[:, 11]),
            "quantity": to_int_series(data.iloc[:, 16]),
            "office_code": data.iloc[:, 19].map(clean_code_text),
            "price_group": data.iloc[:, 28].map(clean_cell_text),
            "weight_under_2kg": to_float_series(data.iloc[:, 29]),
            "weight_2_15kg": to_float_series(data.iloc[:, 30]),
            "weight_over_15kg": to_float_series(data.iloc[:, 31]),
            "wage_under_2kg": to_float_series(data.iloc[:, 32]),
            "wage_2_15kg": to_float_series(data.iloc[:, 33]),
            "wage_over_15kg": to_float_series(data.iloc[:, 34]),
            "reference_key": data.iloc[:, 39].map(clean_cell_text) if data.shape[1] > 39 else "",
        }
    )
    detail = detail[detail["LadingCode"].astype(str).str.contains(r"[A-Za-z].*VN$", regex=True, na=False)].copy()
    if detail.empty:
        return empty_delivery_detail_df()

    detail["weight_kg"] = (detail["weight_raw"] / 1000.0).round(3)
    detail["weight_kg_signed"] = (detail["weight_kg"] * detail["quantity"]).round(3)
    non_payable_mask = detail["status_code"].astype(str).str.strip().str.upper().ne("PTC") | detail["quantity"].le(0)
    detail.loc[non_payable_mask, ["wage_under_2kg", "wage_2_15kg", "wage_over_15kg"]] = 0.0
    detail["delivery_wage"] = (detail["wage_under_2kg"] + detail["wage_2_15kg"] + detail["wage_over_15kg"]).round(2)
    detail["office_name"] = detail["office_code"].map(lambda code: BUSINESS_OFFICES.get(str(code), {}).get("name", ""))
    detail["route_name"] = ""
    detail["route_group"] = ""
    detail["employee_hrm"] = ""
    detail["employee_name"] = ""
    detail["Thang"] = month_value
    detail["Nam"] = CURRENT_YEAR
    detail["FileName"] = path.name
    return detail[empty_delivery_detail_df().columns.tolist()]


def read_delivery_payroll_sheet(path: Path, month_value: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="TH-TP", engine="pyxlsb", header=None).fillna("")
    header_idx = detect_sheet_header_row(raw, {"ma bc phat", "ma tuyen", "ma hrm", "ma buu ta"})
    if header_idx is None:
        return empty_delivery_payroll_ref_df()

    data = raw.iloc[header_idx + 1 :].reset_index(drop=True)
    if data.empty:
        return empty_delivery_payroll_ref_df()

    frame = pd.DataFrame(
        {
            "office_code": data.iloc[:, 0].map(clean_code_text),
            "office_name": data.iloc[:, 1].map(clean_cell_text),
            "route_code": data.iloc[:, 2].map(clean_code_text),
            "route_name": data.iloc[:, 3].map(clean_cell_text),
            "employee_hrm": data.iloc[:, 4].map(normalize_hrm_code),
            "postman_code": data.iloc[:, 5].map(normalize_postman_code),
            "employee_name": data.iloc[:, 6].map(clean_cell_text),
            "price_group": data.iloc[:, 7].map(clean_cell_text),
            "unit_rate_core": to_float_series(data.iloc[:, 8]),
            "unit_rate_tct": to_float_series(data.iloc[:, 9]),
            "unit_rate_adjusted": to_float_series(data.iloc[:, 10]),
        }
    )
    frame = frame[(frame["office_code"] != "") & ((frame["employee_name"] != "") | (frame["postman_code"] != ""))].copy()
    frame["Thang"] = month_value
    frame["Nam"] = CURRENT_YEAR
    frame["FileName"] = path.name
    return frame[empty_delivery_payroll_ref_df().columns.tolist()]


def read_delivery_route_sheet(path: Path, month_value: int) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="Tuyến", engine="pyxlsb", header=None).fillna("")
    header_idx = detect_sheet_header_row(raw, {"ma tuyen", "ma bc phat"})
    if header_idx is None:
        return empty_delivery_route_ref_df()

    data = raw.iloc[header_idx + 1 :].reset_index(drop=True)
    if data.empty:
        return empty_delivery_route_ref_df()

    frame = pd.DataFrame(
        {
            "route_code": data.iloc[:, 0].map(clean_code_text),
            "route_group": data.iloc[:, 1].map(clean_cell_text),
            "price_group_code": data.iloc[:, 2].map(clean_cell_text),
            "office_code": data.iloc[:, 4].map(clean_code_text),
            "office_name": data.iloc[:, 6].map(clean_cell_text),
        }
    )
    frame = frame[frame["route_code"] != ""].copy()
    frame["Thang"] = month_value
    frame["Nam"] = CURRENT_YEAR
    frame["FileName"] = path.name
    return frame[empty_delivery_route_ref_df().columns.tolist()]


def enrich_delivery_detail(detail: pd.DataFrame, payroll_ref: pd.DataFrame, route_ref: pd.DataFrame) -> pd.DataFrame:
    if detail.empty:
        return empty_delivery_detail_df()

    enriched = detail.copy()
    if not payroll_ref.empty:
        route_lookup = payroll_ref.drop_duplicates(["office_code", "route_code", "postman_code"])
        enriched = enriched.merge(
            route_lookup[
                [
                    "office_code",
                    "route_code",
                    "postman_code",
                    "employee_hrm",
                    "employee_name",
                    "route_name",
                    "price_group",
                ]
            ],
            on=["office_code", "route_code", "postman_code"],
            how="left",
            suffixes=("", "_ref"),
        )
        postman_lookup = (
            payroll_ref.sort_values(["office_code", "postman_code", "route_code"])
            .drop_duplicates(["office_code", "postman_code"])
            .rename(
                columns={
                    "employee_hrm": "employee_hrm_fb",
                    "employee_name": "employee_name_fb",
                    "route_name": "route_name_fb",
                    "price_group": "price_group_fb",
                }
            )
        )
        enriched = enriched.merge(
            postman_lookup[
                [
                    "office_code",
                    "postman_code",
                    "employee_hrm_fb",
                    "employee_name_fb",
                    "route_name_fb",
                    "price_group_fb",
                ]
            ],
            on=["office_code", "postman_code"],
            how="left",
        )
        for target, fallback in (
            ("employee_hrm", "employee_hrm_fb"),
            ("employee_name", "employee_name_fb"),
            ("route_name", "route_name_fb"),
            ("price_group", "price_group_fb"),
        ):
            enriched[target] = enriched[target].fillna("").astype(str)
            enriched[target] = enriched[target].where(enriched[target].str.strip() != "", enriched[fallback].fillna("").astype(str))
        enriched = enriched.drop(columns=[column for column in enriched.columns if column.endswith("_fb")], errors="ignore")

        postman_lookup = (
            payroll_ref[payroll_ref["employee_hrm"].fillna("").astype(str).str.strip().ne("")]
            .sort_values(["office_code", "postman_code", "route_code"])
            .drop_duplicates(["office_code", "postman_code"])
            .rename(
                columns={
                    "employee_hrm": "employee_hrm_postman",
                    "employee_name": "employee_name_postman",
                    "route_name": "route_name_postman",
                    "price_group": "price_group_postman",
                }
            )
        )
        if not postman_lookup.empty:
            enriched = enriched.merge(
                postman_lookup[["office_code", "postman_code", "employee_hrm_postman", "employee_name_postman", "route_name_postman", "price_group_postman"]],
                on=["office_code", "postman_code"],
                how="left",
            )
            for target, fallback in (
                ("employee_hrm", "employee_hrm_postman"),
                ("employee_name", "employee_name_postman"),
                ("route_name", "route_name_postman"),
                ("price_group", "price_group_postman"),
            ):
                enriched[target] = enriched[target].where(enriched[target].astype(str).str.strip() != "", enriched[fallback].fillna("").astype(str))
            enriched = enriched.drop(columns=["employee_hrm_postman", "employee_name_postman", "route_name_postman", "price_group_postman"], errors="ignore")

    if not route_ref.empty:
        route_lookup = route_ref.drop_duplicates(["office_code", "route_code"])
        enriched = enriched.merge(
            route_lookup[["office_code", "route_code", "route_group", "office_name"]],
            on=["office_code", "route_code"],
            how="left",
            suffixes=("", "_route"),
        )
        enriched["route_group"] = enriched["route_group"].fillna("").astype(str)
        enriched["office_name"] = enriched["office_name"].fillna("").astype(str)
        enriched["office_name"] = enriched["office_name"].where(
            enriched["office_name"].str.strip() != "",
            enriched["office_name_route"].fillna("").astype(str),
        )
        enriched = enriched.drop(columns=["office_name_route"], errors="ignore")

    enriched["office_name"] = enriched["office_name"].fillna("").astype(str)
    enriched["office_name"] = enriched["office_name"].where(
        enriched["office_name"].str.strip() != "",
        enriched["office_code"].map(lambda code: BUSINESS_OFFICES.get(str(code), {}).get("name", "")),
    )
    enriched["employee_name"] = enriched["employee_name"].fillna("").astype(str)
    enriched["employee_name"] = enriched["employee_name"].where(
        enriched["employee_name"].str.strip() != "",
        enriched["postman_code"].map(lambda code: f"Bưu tá {code}" if clean_cell_text(code) else "Chưa rõ"),
    )
    enriched["route_name"] = enriched["route_name"].fillna("").astype(str)
    enriched["route_name"] = enriched["route_name"].where(
        enriched["route_name"].str.strip() != "",
        enriched["route_code"].map(lambda code: code or "Chưa rõ tuyến"),
    )
    enriched["route_group"] = enriched["route_group"].fillna("").astype(str)
    return enriched[empty_delivery_detail_df().columns.tolist()]


def cached_delivery() -> dict:
    key = "delivery"
    now = time.time()
    if warehouse_ready():
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        cached = DELIVERY_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
            return cached[1]
        frame = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT LadingCode, office_code, office_name, route_code, route_name, route_group, postman_code, employee_hrm, employee_name,
                   type_code_payroll, type_name_payroll, service_name_payroll, status_code, quantity, weight_kg, weight_kg_signed,
                   weight_under_2kg, weight_2_15kg, weight_over_15kg, wage_under_2kg, wage_2_15kg, wage_over_15kg,
                   delivery_wage, price_group, reference_key, Thang, Nam, FileName
            FROM ops.delivery_detail
            ORDER BY Nam, Thang, office_code, postman_code, LadingCode;
            """,
            ["LadingCode", "office_code", "office_name", "route_code", "route_name", "route_group", "postman_code", "employee_hrm", "employee_name", "type_code_payroll", "type_name_payroll", "service_name_payroll", "status_code", "quantity", "weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage", "price_group", "reference_key", "Thang", "Nam", "FileName"],
            timeout=300,
        )
        if not frame.empty:
            frame["postman_code"] = frame["postman_code"].map(normalize_postman_code)
            frame["employee_hrm"] = frame["employee_hrm"].map(normalize_hrm_code)
            frame = apply_labor_identity_crosswalk(frame)
            frame["quantity"] = to_int_series(frame["quantity"])
            for column in ["weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage"]:
                frame[column] = to_float_series(frame[column])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            file_rows = (
                frame.groupby(["FileName", "Thang"], as_index=False)
                .agg(row_count=("LadingCode", "size"))
                .sort_values(["Thang", "FileName"])
            )
            payload = {
                "_signature": signature,
                "files": [
                    {
                        "name": row["FileName"],
                        "path": row["FileName"],
                        "month": int(row["Thang"]),
                        "period_label": month_label(int(row["Thang"])),
                        "row_count": int(row["row_count"]),
                        "updated_at": "",
                    }
                    for row in file_rows.to_dict(orient="records")
                ],
                "months": sorted(int(month) for month in frame["Thang"].dropna().unique().tolist()),
                "detail": frame,
                "payroll_ref": empty_delivery_payroll_ref_df(),
                "route_ref": empty_delivery_route_ref_df(),
                "source": "warehouse",
            }
        else:
            payload = {
                "_signature": signature,
                "files": [],
                "months": [],
                "detail": empty_delivery_detail_df(),
                "payroll_ref": empty_delivery_payroll_ref_df(),
                "route_ref": empty_delivery_route_ref_df(),
                "source": "warehouse",
            }
        DELIVERY_CACHE[key] = (now, payload)
        return payload

    files = delivery_source_files()
    signature = tuple((path.name, path.stat().st_mtime, path.stat().st_size) for path in files if path.exists())
    cached = DELIVERY_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
        return cached[1]

    if not files:
        payload = {
            "_signature": signature,
            "error": f"Khong tim thay file cong doan Phat trong thu muc: {DELIVERY_DATA_DIR}",
            "files": [],
            "months": [],
            "detail": empty_delivery_detail_df(),
            "payroll_ref": empty_delivery_payroll_ref_df(),
            "route_ref": empty_delivery_route_ref_df(),
        }
        DELIVERY_CACHE[key] = (now, payload)
        return payload

    detail_frames: list[pd.DataFrame] = []
    payroll_frames: list[pd.DataFrame] = []
    route_frames: list[pd.DataFrame] = []
    file_rows: list[dict] = []
    months: set[int] = set()
    for path in files:
        month_value = month_from_delivery_filename(path)
        if month_value is None:
            continue
        try:
            ct_df = read_delivery_ct_sheet(path, month_value)
            payroll_df = read_delivery_payroll_sheet(path, month_value)
            route_df = read_delivery_route_sheet(path, month_value)
        except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError, KeyError):
            continue
        detail_frames.append(enrich_delivery_detail(ct_df, payroll_df, route_df))
        if not payroll_df.empty:
            payroll_frames.append(payroll_df)
        if not route_df.empty:
            route_frames.append(route_df)
        months.add(month_value)
        file_rows.append(
            {
                "name": path.name,
                "path": str(path),
                "month": month_value,
                "period_label": month_label(month_value),
                "row_count": int(len(ct_df)),
                "updated_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
            }
        )

    detail_payload = apply_labor_identity_crosswalk(pd.concat(detail_frames, ignore_index=True)) if detail_frames else empty_delivery_detail_df()
    payload = {
        "_signature": signature,
        "files": sorted(file_rows, key=lambda item: item.get("month") or 0),
        "months": sorted(months),
        "detail": detail_payload,
        "payroll_ref": pd.concat(payroll_frames, ignore_index=True) if payroll_frames else empty_delivery_payroll_ref_df(),
        "route_ref": pd.concat(route_frames, ignore_index=True) if route_frames else empty_delivery_route_ref_df(),
    }
    DELIVERY_CACHE[key] = (now, payload)
    return payload


def delivery_data(month: int | None = None, office_code: str | None = None) -> pd.DataFrame:
    data = cached_delivery().get("detail")
    if not isinstance(data, pd.DataFrame) or data.empty:
        return empty_delivery_detail_df()
    result = data.copy()
    if month is not None:
        result = result[result["Thang"] == month].copy()
    if office_code:
        result = result[result["office_code"].astype(str) == str(office_code)].copy()
    return result


def delivery_months_for_office(office_code: str) -> list[int]:
    if warehouse_ready():
        return delivery_months_for_office_sql(office_code)
    data = delivery_data(office_code=office_code)
    if data.empty:
        return []
    return sorted(int(month) for month in data["Thang"].dropna().unique().tolist() if int(month) > 0)


def build_delivery_monthly_comparison(office_code: str) -> list[dict]:
    if warehouse_ready():
        return build_delivery_monthly_comparison_sql(office_code)
    data = delivery_data(office_code=office_code)
    if data.empty:
        return []
    positive = data[data["quantity"] > 0].copy()
    if positive.empty:
        return []
    grouped = (
        positive.groupby("Thang", as_index=False)
        .agg(
            item_total=("LadingCode", "count"),
            total_weight_kg=("weight_kg", "sum"),
            total_wage=("delivery_wage", "sum"),
            employee_count=("employee_name", "nunique"),
            route_count=("route_code", "nunique"),
        )
        .sort_values("Thang")
    )
    grouped["item_change_pct"] = grouped["item_total"].pct_change().fillna(0) * 100
    grouped["wage_change_pct"] = grouped["total_wage"].pct_change().fillna(0) * 100
    grouped["total_weight_kg"] = grouped["total_weight_kg"].round(3)
    grouped["total_wage"] = grouped["total_wage"].round(2)
    grouped["item_change_pct"] = grouped["item_change_pct"].round(1)
    grouped["wage_change_pct"] = grouped["wage_change_pct"].round(1)
    return grouped.to_dict(orient="records")


def delivery_sql_where(office_code: str, month: int | None = None, positive_only: bool = False) -> str:
    office_safe = str(office_code).replace("'", "''")
    clauses = [f"office_code = '{office_safe}'", "Nam = 2026"]
    if month is not None:
        clauses.append(f"Thang = {int(month)}")
    if positive_only:
        clauses.append("quantity > 0")
        clauses.append("UPPER(LTRIM(RTRIM(status_code))) = 'PTC'")
    return " AND ".join(clauses)


def delivery_months_for_office_sql(office_code: str) -> list[int]:
    df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"SELECT DISTINCT Thang FROM ops.delivery_detail WHERE {delivery_sql_where(office_code)} ORDER BY Thang;",
        ["Thang"],
        timeout=60,
    )
    if df.empty:
        return []
    return [int(month) for month in pd.to_numeric(df["Thang"], errors="coerce").dropna().tolist()]


def build_delivery_monthly_comparison_sql(office_code: str) -> list[dict]:
    df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT Thang,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage,
               COUNT(DISTINCT employee_name) AS employee_count,
               COUNT(DISTINCT route_code) AS route_count
        FROM ops.delivery_detail
        WHERE {delivery_sql_where(office_code, positive_only=True)}
        GROUP BY Thang
        ORDER BY Thang;
        """,
        ["Thang", "item_total", "total_weight_kg", "total_wage", "employee_count", "route_count"],
        timeout=120,
    )
    if df.empty:
        return []
    for column in ["Thang", "item_total", "employee_count", "route_count"]:
        df[column] = to_int_series(df[column])
    for column in ["total_weight_kg", "total_wage"]:
        df[column] = to_float_series(df[column])
    df["item_change_pct"] = df["item_total"].pct_change().fillna(0) * 100
    df["wage_change_pct"] = df["total_wage"].pct_change().fillna(0) * 100
    df["total_weight_kg"] = df["total_weight_kg"].round(3)
    df["total_wage"] = df["total_wage"].round(2)
    df["item_change_pct"] = df["item_change_pct"].round(1)
    df["wage_change_pct"] = df["wage_change_pct"].round(1)
    return df.to_dict(orient="records")


def build_delivery_sql(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    available_months = delivery_months_for_office_sql(business["code"])
    period_label = month_label(month) if month else "Tat ca thang"
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "available_months": available_months,
        "source_note": "Nguon cong doan Phat doc tu SQL warehouse; dashboard dung truy van tong hop truc tiep de tang toc.",
        "summary": {
            "row_count": 0,
            "item_total": 0,
            "total_weight_kg": 0.0,
            "total_wage": 0.0,
            "employee_count": 0,
            "route_count": 0,
            "adjustment_count": 0,
            "top_employee": "",
            "top_route": "",
            "top_service": "",
        },
        "monthly_comparison": build_delivery_monthly_comparison_sql(business["code"]),
        "by_service": [],
        "by_route": [],
        "by_employee": [],
        "details": [],
    }
    if month is not None and month not in set(available_months):
        response["warning"] = f"Chua co file cong doan Phat cho {month_label(month)}"
        return response

    where_all = delivery_sql_where(business["code"], month)
    where_positive = delivery_sql_where(business["code"], month, positive_only=True)
    summary_df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT COUNT(*) AS row_count,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN 1 ELSE 0 END) AS item_total,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN CAST(weight_kg AS float) ELSE 0 END) AS total_weight_kg,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN CAST(delivery_wage AS float) ELSE 0 END) AS total_wage,
               COUNT(DISTINCT CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN employee_name END) AS employee_count,
               COUNT(DISTINCT CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN route_code END) AS route_count,
               SUM(CASE WHEN quantity < 0 THEN 1 ELSE 0 END) AS adjustment_count
        FROM ops.delivery_detail
        WHERE {where_all};
        """,
        ["row_count", "item_total", "total_weight_kg", "total_wage", "employee_count", "route_count", "adjustment_count"],
        timeout=120,
    )
    if summary_df.empty or int(float(summary_df.iloc[0]["item_total"] or 0)) == 0:
        response.setdefault("warning", f"Chua co du lieu cong doan Phat cho {business['name']}")
        return response

    by_service = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 50 type_code_payroll, type_name_payroll, service_name_payroll,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY type_code_payroll, type_name_payroll, service_name_payroll
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["type_code_payroll", "type_name_payroll", "service_name_payroll", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    )
    by_route = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 100 route_code, route_name, route_group,
               COUNT(DISTINCT employee_name) AS employee_count,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY route_code, route_name, route_group
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["route_code", "route_name", "route_group", "employee_count", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    )
    by_employee = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT employee_hrm, employee_name, postman_code,
               COUNT(DISTINCT route_code) AS route_count,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY employee_hrm, employee_name, postman_code
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["employee_hrm", "employee_name", "postman_code", "route_count", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    )
    details = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 300 LadingCode, office_code, office_name, route_code, route_name, route_group, postman_code, employee_hrm, employee_name,
               type_code_payroll, type_name_payroll, service_name_payroll, status_code, quantity, CAST(weight_kg AS float) AS weight_kg,
               CAST(weight_kg_signed AS float) AS weight_kg_signed, CAST(weight_under_2kg AS float) AS weight_under_2kg,
               CAST(weight_2_15kg AS float) AS weight_2_15kg, CAST(weight_over_15kg AS float) AS weight_over_15kg,
               CAST(wage_under_2kg AS float) AS wage_under_2kg, CAST(wage_2_15kg AS float) AS wage_2_15kg,
               CAST(wage_over_15kg AS float) AS wage_over_15kg, CAST(delivery_wage AS float) AS delivery_wage,
               price_group, reference_key, Thang, Nam, FileName
        FROM ops.delivery_detail
        WHERE {where_positive}
        ORDER BY delivery_wage DESC, weight_kg DESC;
        """,
        ["LadingCode", "office_code", "office_name", "route_code", "route_name", "route_group", "postman_code", "employee_hrm", "employee_name", "type_code_payroll", "type_name_payroll", "service_name_payroll", "status_code", "quantity", "weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage", "price_group", "reference_key", "Thang", "Nam", "FileName"],
        timeout=120,
    )

    for frame in [by_service, by_route, by_employee, details]:
        for column in ["item_total", "employee_count", "route_count", "quantity", "Thang", "Nam"]:
            if column in frame.columns:
                frame[column] = to_int_series(frame[column])
        for column in ["total_weight_kg", "total_wage", "weight_kg", "weight_kg_signed", "weight_under_2kg", "weight_2_15kg", "weight_over_15kg", "wage_under_2kg", "wage_2_15kg", "wage_over_15kg", "delivery_wage"]:
            if column in frame.columns:
                frame[column] = to_float_series(frame[column]).round(3 if "weight" in column else 2)

    summary = summary_df.iloc[0]
    response["summary"] = {
        "row_count": int(float(summary["item_total"] or 0)),
        "item_total": int(float(summary["item_total"] or 0)),
        "total_weight_kg": round(float(summary["total_weight_kg"] or 0), 3),
        "total_wage": round(float(summary["total_wage"] or 0), 2),
        "employee_count": int(float(summary["employee_count"] or 0)),
        "route_count": int(float(summary["route_count"] or 0)),
        "adjustment_count": int(float(summary["adjustment_count"] or 0)),
        "top_employee": str(by_employee.iloc[0]["employee_name"]) if not by_employee.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_service": str(by_service.iloc[0]["type_name_payroll"]) if not by_service.empty else "",
    }
    response["by_service"] = by_service.to_dict(orient="records")
    response["by_route"] = by_route.to_dict(orient="records")
    response["by_employee"] = by_employee.to_dict(orient="records")
    response["details"] = details.to_dict(orient="records")
    return response


def build_delivery(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    if warehouse_ready():
        return build_delivery_sql(business["code"], month)
    payload = cached_delivery()
    data = delivery_data(month=month, office_code=business["code"])
    period_label = month_label(month) if month else "Tat ca thang"
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "available_months": delivery_months_for_office(business["code"]),
        "source_note": "Nguon cong doan Phat doc tu file XLSB co che phat; san luong tinh theo tong QUANTITY, tien luong tinh theo cac cot cong thuc AJ/AK/AL da co san trong file.",
        "summary": {
            "row_count": 0,
            "item_total": 0,
            "total_weight_kg": 0.0,
            "total_wage": 0.0,
            "employee_count": 0,
            "route_count": 0,
            "adjustment_count": 0,
            "top_employee": "",
            "top_route": "",
            "top_service": "",
        },
        "monthly_comparison": build_delivery_monthly_comparison(business["code"]),
        "by_service": [],
        "by_route": [],
        "by_employee": [],
        "details": [],
    }
    if "error" in payload:
        response["error"] = payload["error"]
    if month is not None and month not in set(response["available_months"]):
        response["warning"] = f"Chua co file cong doan Phat cho {month_label(month)}"
    if data.empty:
        response.setdefault("warning", f"Chua co du lieu cong doan Phat cho {business['name']}")
        return response

    positive = data[(data["quantity"] > 0) & (data["status_code"].fillna("").astype(str).str.strip().str.upper().eq("PTC"))].copy()
    negative = data[data["quantity"] < 0].copy()
    if positive.empty:
        response.setdefault("warning", f"Chua co dong QUANTITY = 1 cho {business['name']}")
        response["summary"]["adjustment_count"] = int(len(negative))
        return response

    by_service = (
        positive.groupby(["type_code_payroll", "type_name_payroll", "service_name_payroll"], as_index=False)
        .agg(item_total=("LadingCode", "count"), total_weight_kg=("weight_kg", "sum"), total_wage=("delivery_wage", "sum"))
        .sort_values(["total_wage", "item_total"], ascending=False)
    )
    by_service["total_weight_kg"] = by_service["total_weight_kg"].round(3)
    by_service["total_wage"] = by_service["total_wage"].round(2)

    by_route = (
        positive.groupby(["route_code", "route_name", "route_group"], as_index=False)
        .agg(
            employee_count=("employee_name", "nunique"),
            item_total=("LadingCode", "count"),
            total_weight_kg=("weight_kg", "sum"),
            total_wage=("delivery_wage", "sum"),
        )
        .sort_values(["total_wage", "item_total"], ascending=False)
    )
    by_route["total_weight_kg"] = by_route["total_weight_kg"].round(3)
    by_route["total_wage"] = by_route["total_wage"].round(2)

    by_employee = (
        positive.groupby(["employee_hrm", "employee_name", "postman_code"], as_index=False)
        .agg(
            route_count=("route_code", "nunique"),
            item_total=("LadingCode", "count"),
            total_weight_kg=("weight_kg", "sum"),
            total_wage=("delivery_wage", "sum"),
        )
        .sort_values(["total_wage", "item_total"], ascending=False)
    )
    by_employee["total_weight_kg"] = by_employee["total_weight_kg"].round(3)
    by_employee["total_wage"] = by_employee["total_wage"].round(2)

    response["summary"] = {
        "row_count": int(len(positive)),
        "item_total": int(len(positive)),
        "total_weight_kg": round(float(positive["weight_kg"].sum()), 3),
        "total_wage": round(float(positive["delivery_wage"].sum()), 2),
        "employee_count": int(by_employee["employee_name"].nunique()),
        "route_count": int(by_route["route_code"].nunique()),
        "adjustment_count": int(len(negative)),
        "top_employee": str(by_employee.iloc[0]["employee_name"]) if not by_employee.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_service": str(by_service.iloc[0]["type_name_payroll"]) if not by_service.empty else "",
    }
    response["by_service"] = by_service.to_dict(orient="records")
    response["by_route"] = by_route.to_dict(orient="records")
    response["by_employee"] = by_employee.to_dict(orient="records")
    response["details"] = (
        positive.sort_values(["delivery_wage", "weight_kg"], ascending=False)
        .head(300)
        .to_dict(orient="records")
    )
    return response


def collection_google_month() -> int:
    return CURRENT_DATE.month


def collection_source_file_label(label: str, month_value: int | None = None) -> str:
    if month_value:
        return f"{label} - {CURRENT_YEAR}-{month_value:02d}"
    return label


def collection_known_aliases() -> set[str]:
    aliases: set[str] = set()
    for meta in BUSINESS_OFFICES.values():
        aliases.add(normalize_text(meta.get("name", "")))
        for alias in meta.get("collection_aliases", []):
            aliases.add(normalize_text(alias))
    return {alias for alias in aliases if alias}


def is_collection_known_office(office_name: str) -> bool:
    office_norm = normalize_text(office_name)
    if not office_norm:
        return False
    for alias in collection_known_aliases():
        if office_norm == alias or office_norm in alias or alias in office_norm:
            return True
    return False


def collection_office_bucket(office_name: str) -> str:
    office_norm = normalize_text(office_name)
    if "thuan hoa" in office_norm:
        return "bcvh thuan hoa"
    return "bcvh con lai"


def canonical_collection_vehicle(value: str) -> str:
    text = normalize_text(value)
    if not text:
        return ""
    text = re.sub(r"[\-_/]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    has_motorbike = any(token in text for token in ["xe may", "xemay"])
    has_car = any(token in text for token in ["o to", "oto", "xe oto"])
    if has_motorbike and has_car:
        return "xe may + o to"
    if has_motorbike:
        return "xe may"
    if has_car:
        return "o to"
    return text


def collection_vehicle_label(value: str) -> str:
    key = canonical_collection_vehicle(value)
    if key == "xe may":
        return "Xe máy"
    if key == "o to":
        return "Ô tô"
    if key == "xe may + o to":
        return "Xe máy + Ô tô"
    return clean_cell_text(value)


def collection_vehicle_order(value: str) -> int:
    key = canonical_collection_vehicle(value)
    return {
        "xe may": 1,
        "o to": 2,
        "xe may + o to": 3,
    }.get(key, 99)


def collection_weight_bands() -> list[tuple[str, str]]:
    return [
        ("Den2kgTong", "den 2kg"),
        ("Tren2Den5kg", "tren 2kg den 5kg"),
        ("Tren5Den10kg", "tren 5kg den 10kg"),
        ("Tren10kg", "tren 10kg"),
    ]


def collection_month_from_sheet_name(sheet_name: str) -> int | None:
    matched = re.search(r"\bt\s*(\d{1,2})\b", normalize_text(sheet_name))
    if not matched:
        return None
    month_value = int(matched.group(1))
    return month_value if 1 <= month_value <= 12 else None


def parse_collection_pricing_sheet(raw_collect: pd.DataFrame) -> list[dict]:
    raw_collect = raw_collect.fillna("")
    collection_rows: list[dict] = []
    if len(raw_collect) < 3:
        return collection_rows

    office_headers = raw_collect.iloc[0].tolist()
    weight_headers = raw_collect.iloc[1].tolist()
    current_group = ""
    normalized_groups: list[str] = []
    for header in office_headers:
        text = str(header).strip()
        if text:
            current_group = text
        normalized_groups.append(current_group)

    for row_idx in range(2, len(raw_collect)):
        vehicle = str(raw_collect.iat[row_idx, 1]).strip()
        vehicle_key = canonical_collection_vehicle(vehicle)
        if not vehicle_key:
            continue
        record = {"vehicle": collection_vehicle_label(vehicle), "vehicle_key": vehicle_key}
        for col_idx in range(2, raw_collect.shape[1]):
            office_group = str(normalized_groups[col_idx]).strip() if col_idx < len(normalized_groups) else ""
            weight_band = str(weight_headers[col_idx]).strip()
            if not office_group or not weight_band:
                continue
            numeric = pd.to_numeric(raw_collect.iat[row_idx, col_idx], errors="coerce")
            if pd.isna(numeric):
                continue
            # Google Sheets exports some VND rates with locale dots, e.g. 1.035 -> 1035, 2.415 -> 2415.
            if 0 < float(numeric) < 10:
                numeric = float(numeric) * 1000
            record[f"{normalize_text(office_group)}|{normalize_text(weight_band)}"] = float(numeric)
        collection_rows.append(record)
    return collection_rows


def parse_collection_google_sheet(raw: pd.DataFrame, month_value: int, file_label: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = raw.fillna("")
    details: list[dict] = []
    current_employee = {
        "id": "",
        "name": "",
        "hrm": "",
        "contract": "",
        "accepted_code": "",
        "accepted_name": "",
        "completion_rate": "",
        "source_code": "",
        "office_name": "",
    }

    for row_idx in range(12, len(raw)):
        row = raw.iloc[row_idx]
        source_code = clean_cell_text(row.iloc[0] if len(row) > 0 else "")
        office_name = clean_cell_text(row.iloc[1] if len(row) > 1 else "")
        stt = clean_cell_text(row.iloc[2] if len(row) > 2 else "")
        employee_id = clean_cell_text(row.iloc[3] if len(row) > 3 else "")
        employee_name = clean_cell_text(row.iloc[4] if len(row) > 4 else "")
        employee_hrm = normalize_hrm_code(row.iloc[5] if len(row) > 5 else "")
        contract_type = clean_cell_text(row.iloc[6] if len(row) > 6 else "")
        header_accept_code = clean_cell_text(row.iloc[7] if len(row) > 7 else "")
        header_accept_name = clean_cell_text(row.iloc[8] if len(row) > 8 else "")
        route_code = clean_cell_text(row.iloc[9] if len(row) > 9 else "")
        route_name = clean_cell_text(row.iloc[10] if len(row) > 10 else "")
        vehicle = clean_cell_text(row.iloc[11] if len(row) > 11 else "")
        metrics = {
            "Den2kgCoSo": safe_float(row.iloc[14] if len(row) > 14 else 0),
            "Den2kgKhongSo": safe_float(row.iloc[15] if len(row) > 15 else 0),
            "Den2kgTong": safe_float(row.iloc[16] if len(row) > 16 else 0),
            "Tren2Den5kg": safe_float(row.iloc[17] if len(row) > 17 else 0),
            "Tren5Den10kg": safe_float(row.iloc[18] if len(row) > 18 else 0),
            "Tren10kg": safe_float(row.iloc[19] if len(row) > 19 else 0),
            "TongSanLuong": safe_float(row.iloc[20] if len(row) > 20 else 0),
        }
        completion_rate = clean_cell_text(row.iloc[21] if len(row) > 21 else "")

        if stt.isdigit() and office_name:
            current_employee = {
                "id": employee_id,
                "name": employee_name,
                "hrm": employee_hrm,
                "contract": contract_type,
                "accepted_code": header_accept_code,
                "accepted_name": header_accept_name,
                "completion_rate": completion_rate,
                "source_code": source_code,
                "office_name": office_name,
            }
            continue

        if not route_code or not route_name:
            continue

        effective_source_code = source_code or current_employee["source_code"]
        effective_office_name = office_name or current_employee["office_name"]
        effective_contract = contract_type or current_employee["contract"]
        effective_completion_rate = completion_rate or current_employee["completion_rate"]

        details.append(
            {
                "SourceCode": effective_source_code,
                "OfficeName": effective_office_name,
                "OfficeNameNorm": normalize_text(effective_office_name),
                "RowType": "route",
                "LoaiHopDong": effective_contract,
                "PhuongTien": vehicle,
                "EmployeeId": current_employee["id"],
                "EmployeeName": current_employee["name"],
                "EmployeeHRM": current_employee["hrm"],
                "AcceptedOfficeCode": current_employee["accepted_code"],
                "AcceptedOfficeName": current_employee["accepted_name"],
                "RouteCode": route_code,
                "RouteName": route_name,
                "CompletionRate": effective_completion_rate,
                **metrics,
                "Thang": month_value,
                "Nam": CURRENT_YEAR,
                "FileName": file_label,
            }
        )

    detail_df = pd.DataFrame(details) if details else empty_collection_detail_df()
    if detail_df.empty:
        return empty_collection_summary_df(), detail_df

    summary_df = (
        detail_df.groupby(["SourceCode", "OfficeName", "OfficeNameNorm"], as_index=False)
        .agg(
            Den2kgCoSo=("Den2kgCoSo", "sum"),
            Den2kgKhongSo=("Den2kgKhongSo", "sum"),
            Den2kgTong=("Den2kgTong", "sum"),
            Tren2Den5kg=("Tren2Den5kg", "sum"),
            Tren5Den10kg=("Tren5Den10kg", "sum"),
            Tren10kg=("Tren10kg", "sum"),
            TongSanLuong=("TongSanLuong", "sum"),
        )
    )
    summary_df["Thang"] = month_value
    summary_df["Nam"] = CURRENT_YEAR
    summary_df["FileName"] = file_label
    summary_df = summary_df[empty_collection_summary_df().columns.tolist()]
    return summary_df, detail_df


def read_collection_google_workbook() -> tuple[pd.DataFrame, pd.DataFrame, list[int], list[dict], list[dict]]:
    workbook = pd.ExcelFile(COLLECTION_GOOGLE_WORKBOOK_URL)
    summary_frames: list[pd.DataFrame] = []
    detail_frames: list[pd.DataFrame] = []
    file_rows: list[dict] = []
    months: set[int] = set()
    pricing_rows: list[dict] = []

    for sheet_name in workbook.sheet_names:
        normalized_name = normalize_text(sheet_name)
        if normalized_name.startswith("sltg t"):
            month_value = collection_month_from_sheet_name(sheet_name)
            if not month_value:
                continue
            raw = pd.read_excel(COLLECTION_GOOGLE_WORKBOOK_URL, sheet_name=sheet_name, header=None).fillna("")
            summary_df, detail_df = parse_collection_google_sheet(raw, month_value, collection_source_file_label(sheet_name, month_value))
            if not summary_df.empty:
                summary_frames.append(summary_df)
            if not detail_df.empty:
                detail_frames.append(detail_df)
            months.add(month_value)
            file_rows.append(
                {
                    "name": f"Google Sheets - {sheet_name}",
                    "path": COLLECTION_GOOGLE_WORKBOOK_URL,
                    "month": month_value,
                    "period_label": month_label(month_value),
                    "summary_rows": int(len(summary_df)),
                    "detail_rows": int(len(detail_df)),
                    "updated_at": datetime.now().isoformat(timespec="seconds"),
                    "source": "google_sheets",
                }
            )
        elif normalized_name == "don gia":
            raw_pricing = pd.read_excel(COLLECTION_GOOGLE_WORKBOOK_URL, sheet_name=sheet_name, header=None).fillna("")
            pricing_rows = parse_collection_pricing_sheet(raw_pricing)

    summary_df = pd.concat(summary_frames, ignore_index=True) if summary_frames else empty_collection_summary_df()
    detail_df = pd.concat(detail_frames, ignore_index=True) if detail_frames else empty_collection_detail_df()
    return summary_df, detail_df, sorted(months), file_rows, pricing_rows


def empty_collection_summary_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "SourceCode",
            "OfficeName",
            "OfficeNameNorm",
            "Den2kgCoSo",
            "Den2kgKhongSo",
            "Den2kgTong",
            "Tren2Den5kg",
            "Tren5Den10kg",
            "Tren10kg",
            "TongSanLuong",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def empty_collection_detail_df() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "SourceCode",
            "OfficeName",
            "OfficeNameNorm",
            "RowType",
            "LoaiHopDong",
            "PhuongTien",
            "EmployeeId",
            "EmployeeName",
            "EmployeeHRM",
            "AcceptedOfficeCode",
            "AcceptedOfficeName",
            "RouteCode",
            "RouteName",
            "CompletionRate",
            "Den2kgCoSo",
            "Den2kgKhongSo",
            "Den2kgTong",
            "Tren2Den5kg",
            "Tren5Den10kg",
            "Tren10kg",
            "TongSanLuong",
            "Thang",
            "Nam",
            "FileName",
        ]
    )


def read_collection_file(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, int | None]:
    book = pd.ExcelFile(path)
    sheet_name = next((name for name in book.sheet_names if normalize_text(name).startswith("tong hop")), book.sheet_names[0])
    raw = pd.read_excel(path, sheet_name=sheet_name, header=None).dropna(how="all")
    if raw.empty:
        return empty_collection_summary_df(), empty_collection_detail_df(), collection_month_from_filename(path)

    month_value = None
    for idx in range(min(len(raw), 12)):
        row_text = " ".join(clean_cell_text(cell) for cell in raw.iloc[idx].tolist())
        month_value = collection_month_from_text(row_text)
        if month_value:
            break
    if month_value is None:
        month_value = collection_month_from_filename(path)

    summaries: list[dict] = []
    details: list[dict] = []
    current_office_name = ""
    current_office_code = ""
    current_office_norm = ""

    for _, row in raw.iterrows():
        first = clean_cell_text(row.iloc[0] if len(row) > 0 else "")
        if "chi tiet" in normalize_text(first):
            continue

        source_code = clean_cell_text(row.iloc[1] if len(row) > 1 else "")
        office_name = clean_cell_text(row.iloc[2] if len(row) > 2 else "")
        contract_type = clean_cell_text(row.iloc[3] if len(row) > 3 else "")
        vehicle = clean_cell_text(row.iloc[6] if len(row) > 6 else "")
        metrics = {
            "Den2kgCoSo": safe_float(row.iloc[9] if len(row) > 9 else 0),
            "Den2kgKhongSo": safe_float(row.iloc[10] if len(row) > 10 else 0),
            "Den2kgTong": safe_float(row.iloc[11] if len(row) > 11 else 0),
            "Tren2Den5kg": safe_float(row.iloc[12] if len(row) > 12 else 0),
            "Tren5Den10kg": safe_float(row.iloc[13] if len(row) > 13 else 0),
            "Tren10kg": safe_float(row.iloc[14] if len(row) > 14 else 0),
            "TongSanLuong": safe_float(row.iloc[15] if len(row) > 15 else 0),
        }

        is_summary = first.isdigit() and office_name not in {"", "Tong cong", "Tổng cộng"}
        if is_summary:
            current_office_code = source_code
            current_office_name = office_name
            current_office_norm = normalize_text(office_name)
            summaries.append(
                {
                    "SourceCode": current_office_code,
                    "OfficeName": current_office_name,
                    "OfficeNameNorm": current_office_norm,
                    **metrics,
                    "Thang": month_value,
                    "Nam": CURRENT_YEAR,
                    "FileName": path.name,
                }
            )
            continue

        has_detail = current_office_name and (contract_type or vehicle or metrics["TongSanLuong"] > 0)
        if has_detail:
            details.append(
                {
                    "SourceCode": current_office_code,
                    "OfficeName": current_office_name,
                    "OfficeNameNorm": current_office_norm,
                    "RowType": "route",
                    "LoaiHopDong": contract_type,
                    "PhuongTien": vehicle,
                    "EmployeeId": "",
                    "EmployeeName": "",
                    "EmployeeHRM": "",
                    "AcceptedOfficeCode": "",
                    "AcceptedOfficeName": "",
                    "RouteCode": "",
                    "RouteName": "",
                    "CompletionRate": "",
                    **metrics,
                    "Thang": month_value,
                    "Nam": CURRENT_YEAR,
                    "FileName": path.name,
                }
            )

    summary_df = pd.DataFrame(summaries) if summaries else empty_collection_summary_df()
    detail_df = pd.DataFrame(details) if details else empty_collection_detail_df()
    return summary_df, detail_df, month_value


def cached_collection() -> dict:
    key = "collection"
    now = time.time()
    if warehouse_ready():
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        cached = COLLECTION_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
            return cached[1]
        detail_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            """
            SELECT SourceCode, OfficeName, OfficeNameNorm, RowType, LoaiHopDong, PhuongTien, EmployeeId, EmployeeName, EmployeeHRM,
                   AcceptedOfficeCode, AcceptedOfficeName, RouteCode, RouteName, CompletionRate, Den2kgCoSo, Den2kgKhongSo,
                   Den2kgTong, Tren2Den5kg, Tren5Den10kg, Tren10kg, TongSanLuong, Thang, Nam, FileName
            FROM ops.collection_detail
            ORDER BY Nam, Thang, OfficeName, RouteCode, EmployeeName;
            """,
            ["SourceCode", "OfficeName", "OfficeNameNorm", "RowType", "LoaiHopDong", "PhuongTien", "EmployeeId", "EmployeeName", "EmployeeHRM", "AcceptedOfficeCode", "AcceptedOfficeName", "RouteCode", "RouteName", "CompletionRate", "Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong", "Thang", "Nam", "FileName"],
            timeout=120,
        )
        pricing_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT office_group_key, vehicle_key, vehicle_label, weight_key, rate_value FROM meta.pricing_collection ORDER BY office_group_key, vehicle_key, weight_key;",
            ["office_group_key", "vehicle_key", "vehicle_label", "weight_key", "rate_value"],
            timeout=60,
        )
        if not detail_df.empty:
            for column in ["Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong"]:
                detail_df[column] = to_float_series(detail_df[column])
            detail_df["Thang"] = to_int_series(detail_df["Thang"])
            detail_df["Nam"] = to_int_series(detail_df["Nam"])
        if not pricing_df.empty:
            pricing_df["rate_value"] = to_float_series(pricing_df["rate_value"])
        pricing_rows = pricing_df.to_dict(orient="records") if not pricing_df.empty else []
        if not pricing_rows:
            local_pricing = cached_pricing()
            pricing_rows = local_pricing.get("collection_rows") or local_pricing.get("pricing_rows") or []
        summary_df = empty_collection_summary_df()
        file_rows = []
        months: list[int] = []
        if not detail_df.empty:
            summary_df = (
                detail_df.groupby(["SourceCode", "OfficeName", "OfficeNameNorm", "Thang", "Nam", "FileName"], as_index=False)
                .agg(
                    Den2kgCoSo=("Den2kgCoSo", "sum"),
                    Den2kgKhongSo=("Den2kgKhongSo", "sum"),
                    Den2kgTong=("Den2kgTong", "sum"),
                    Tren2Den5kg=("Tren2Den5kg", "sum"),
                    Tren5Den10kg=("Tren5Den10kg", "sum"),
                    Tren10kg=("Tren10kg", "sum"),
                    TongSanLuong=("TongSanLuong", "sum"),
                )
                [["SourceCode", "OfficeName", "OfficeNameNorm", "Den2kgCoSo", "Den2kgKhongSo", "Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg", "TongSanLuong", "Thang", "Nam", "FileName"]]
            )
            files_df = (
                detail_df.groupby(["FileName", "Thang"], as_index=False)
                .agg(row_count=("SourceCode", "size"))
                .sort_values(["Thang", "FileName"])
            )
            file_rows = [
                {
                    "name": row["FileName"],
                    "path": row["FileName"],
                    "month": int(row["Thang"]),
                    "period_label": month_label(int(row["Thang"])),
                    "row_count": int(row["row_count"]),
                    "updated_at": "",
                }
                for row in files_df.to_dict(orient="records")
            ]
            months = sorted(int(month) for month in detail_df["Thang"].dropna().unique().tolist())
        payload = {
            "_signature": signature,
            "files": file_rows,
            "months": months,
            "summaries": summary_df,
            "details": detail_df if not detail_df.empty else empty_collection_detail_df(),
            "pricing_rows": pricing_rows,
            "source": "warehouse",
        }
        COLLECTION_CACHE[key] = (now, payload)
        return payload

    signature = (COLLECTION_GOOGLE_WORKBOOK_URL, CURRENT_YEAR)
    cached = COLLECTION_CACHE.get(key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_signature") == signature:
        return cached[1]

    try:
        summary_df, detail_df, months, file_rows, pricing_rows = read_collection_google_workbook()
        payload = {
            "_signature": signature,
            "files": sorted(file_rows, key=lambda item: item.get("month") or 0),
            "months": months,
            "summaries": summary_df,
            "details": detail_df,
            "pricing_rows": pricing_rows,
        }
        if not file_rows:
            payload["error"] = f"Khong tim thay sheet SLTG trong Google Sheets: {COLLECTION_GOOGLE_WORKBOOK_URL}"
        if not pricing_rows:
            payload["pricing_error"] = "Khong tim thay sheet Don gia trong Google Sheets"
    except Exception as exc:
        payload = {
            "_signature": signature,
            "files": [],
            "months": [],
            "summaries": empty_collection_summary_df(),
            "details": empty_collection_detail_df(),
            "pricing_rows": [],
            "error": f"Khong doc duoc Google Sheets Thu gom: {exc}",
        }
    COLLECTION_CACHE[key] = (now, payload)
    return payload


def office_aliases(office_code: str, alias_key: str) -> set[str]:
    meta = normalize_business_office(office_code)
    return {normalize_text(alias) for alias in meta.get(alias_key, []) if str(alias).strip()}


def filter_dataframe_by_aliases(df: pd.DataFrame, column: str, aliases: set[str]) -> pd.DataFrame:
    if df.empty or column not in df.columns or not aliases:
        return df.copy()
    normalized_series = df[column].fillna("").astype(str).map(normalize_text)
    mask = normalized_series.apply(lambda value: any(value == alias or value in alias or alias in value for alias in aliases if value))
    return df.loc[mask].copy()


def collection_data(office_code: str, month: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    payload = cached_collection()
    summaries = payload.get("summaries")
    details = payload.get("details")
    summary_df = summaries.copy() if isinstance(summaries, pd.DataFrame) else empty_collection_summary_df()
    detail_df = details.copy() if isinstance(details, pd.DataFrame) else empty_collection_detail_df()
    aliases = office_aliases(office_code, "collection_aliases")
    summary_df = filter_dataframe_by_aliases(summary_df, "OfficeName", aliases)
    detail_df = filter_dataframe_by_aliases(detail_df, "OfficeName", aliases)
    if month is not None:
        summary_df = summary_df[summary_df["Thang"] == month].copy()
        detail_df = detail_df[detail_df["Thang"] == month].copy()
    return summary_df, detail_df


def collection_months_for_office(office_code: str) -> list[int]:
    summary_df, _ = collection_data(office_code)
    if summary_df.empty:
        return []
    return sorted(int(month) for month in summary_df["Thang"].dropna().unique().tolist() if int(month) > 0)


def build_collection_monthly_comparison(office_code: str) -> list[dict]:
    _, detail_df = collection_data(office_code)
    if detail_df.empty:
        return []
    priced_df = add_collection_wages(detail_df)
    if not priced_df.empty and "RowType" in priced_df.columns:
        priced_df = priced_df[priced_df["RowType"].fillna("").eq("route")].copy()
    if priced_df.empty:
        return []
    grouped = (
        priced_df.groupby("Thang", as_index=False)
        .agg(total_items=("TongSanLuong", "sum"), total_wage=("TongTienCong", "sum"))
        .sort_values("Thang")
    )
    grouped["change_pct"] = grouped["total_items"].pct_change().fillna(0) * 100
    grouped["wage_change_pct"] = grouped["total_wage"].pct_change().fillna(0) * 100
    grouped["total_items"] = grouped["total_items"].round(0).astype(int)
    grouped["total_wage"] = grouped["total_wage"].round(2)
    grouped["change_pct"] = grouped["change_pct"].round(1)
    grouped["wage_change_pct"] = grouped["wage_change_pct"].round(1)
    return grouped.to_dict(orient="records")


def build_collection(office_code: str, month: int | None) -> dict:
    office = normalize_business_office(office_code)
    payload = cached_collection()
    summary_df, detail_df = collection_data(office_code, month)
    available_months = collection_months_for_office(office_code)
    priced_detail_df = add_collection_wages(detail_df)
    route_detail_df = priced_detail_df[priced_detail_df.get("RowType", "").fillna("").eq("route")].copy() if not priced_detail_df.empty and "RowType" in priced_detail_df.columns else priced_detail_df.copy()

    all_summaries = payload.get("summaries")
    all_details = payload.get("details")
    global_summary_df = all_summaries.copy() if isinstance(all_summaries, pd.DataFrame) else empty_collection_summary_df()
    global_detail_df = all_details.copy() if isinstance(all_details, pd.DataFrame) else empty_collection_detail_df()
    if month is not None:
        if not global_summary_df.empty:
            global_summary_df = global_summary_df[global_summary_df["Thang"] == month].copy()
        if not global_detail_df.empty:
            global_detail_df = global_detail_df[global_detail_df["Thang"] == month].copy()
    global_priced_df = add_collection_wages(global_detail_df)
    if not global_priced_df.empty and "RowType" in global_priced_df.columns:
        global_priced_df = global_priced_df[global_priced_df["RowType"].fillna("").eq("route")].copy()

    by_contract = []
    by_vehicle = []
    detail_rows = []
    by_employee = []
    other_offices = []
    top_contract = ""
    top_vehicle = ""

    if not route_detail_df.empty:
        by_contract_df = (
            route_detail_df.groupby("LoaiHopDong", as_index=False)
            .agg(total_items=("TongSanLuong", "sum"), total_wage=("TongTienCong", "sum"))
            .sort_values(["total_items", "total_wage", "LoaiHopDong"], ascending=[False, False, True])
        )
        by_vehicle_df = (
            route_detail_df.groupby("PhuongTien", as_index=False)
            .agg(total_items=("TongSanLuong", "sum"), total_wage=("TongTienCong", "sum"))
            .assign(_vehicle_order=lambda df: df["PhuongTien"].map(collection_vehicle_order))
            .sort_values(["_vehicle_order", "total_items", "total_wage", "PhuongTien"], ascending=[True, False, False, True])
            .drop(columns=["_vehicle_order"])
        )
        top_contract = str(by_contract_df.iloc[0]["LoaiHopDong"]) if not by_contract_df.empty else ""
        top_vehicle = str(by_vehicle_df.iloc[0]["PhuongTien"]) if not by_vehicle_df.empty else ""
        by_contract = by_contract_df.to_dict(orient="records")
        by_vehicle = by_vehicle_df.to_dict(orient="records")
        detail_rows = (
            route_detail_df.sort_values(["TongTienCong", "TongSanLuong", "LoaiHopDong", "PhuongTien"], ascending=[False, False, True, True])
            .head(20)
            .to_dict(orient="records")
        )

        if "EmployeeName" in route_detail_df.columns:
            employee_source = route_detail_df[route_detail_df["EmployeeName"].fillna("").astype(str).str.strip().ne("")].copy()
            if not employee_source.empty:
                employee_df = (
                    employee_source.groupby(["EmployeeName", "EmployeeHRM", "LoaiHopDong", "PhuongTien"], as_index=False)
                    .agg(
                        route_count=("RouteCode", "nunique"),
                        total_items=("TongSanLuong", "sum"),
                        total_under_2kg=("Den2kgTong", "sum"),
                        total_over_2kg=("Tren2Den5kg", "sum"),
                        total_5_10kg=("Tren5Den10kg", "sum"),
                        total_over_10kg=("Tren10kg", "sum"),
                        total_wage=("TongTienCong", "sum"),
                    )
                    .assign(_vehicle_order=lambda df: df["PhuongTien"].map(collection_vehicle_order))
                    .sort_values(["total_wage", "_vehicle_order", "total_items", "EmployeeName"], ascending=[False, True, False, True])
                    .drop(columns=["_vehicle_order"])
                )
                employee_df["total_over_2kg"] = employee_df["total_over_2kg"] + employee_df["total_5_10kg"] + employee_df["total_over_10kg"]
                employee_df.drop(columns=["total_5_10kg", "total_over_10kg"], inplace=True)
                by_employee = employee_df.head(50).to_dict(orient="records")

    if not global_priced_df.empty:
        other_route_df = global_priced_df[~global_priced_df["OfficeName"].map(is_collection_known_office)].copy()
        if not other_route_df.empty:
            other_office_df = (
                other_route_df.groupby(["SourceCode", "OfficeName"], as_index=False)
                .agg(
                    total_items=("TongSanLuong", "sum"),
                    total_under_2kg=("Den2kgTong", "sum"),
                    total_over_2kg=("Tren2Den5kg", "sum"),
                    total_5_10kg=("Tren5Den10kg", "sum"),
                    total_over_10kg=("Tren10kg", "sum"),
                    total_wage=("TongTienCong", "sum"),
                )
                .sort_values(["total_items", "OfficeName"], ascending=[False, True])
            )
            other_office_df["total_over_2kg"] = other_office_df["total_over_2kg"] + other_office_df["total_5_10kg"] + other_office_df["total_over_10kg"]
            other_office_df["total_wage"] = other_office_df["total_wage"].fillna(0.0).round(2)
            other_office_df.drop(columns=["total_5_10kg", "total_over_10kg"], inplace=True)
            other_offices = other_office_df.head(50).to_dict(orient="records")

    total_items = int(round(float(route_detail_df["TongSanLuong"].sum()), 0)) if not route_detail_df.empty else (int(round(float(summary_df["TongSanLuong"].sum()), 0)) if not summary_df.empty else 0)
    total_under_2kg = int(round(float(route_detail_df["Den2kgTong"].sum()), 0)) if not route_detail_df.empty else (int(round(float(summary_df["Den2kgTong"].sum()), 0)) if not summary_df.empty else 0)
    total_over_2kg = int(round(float((route_detail_df["Tren2Den5kg"] + route_detail_df["Tren5Den10kg"] + route_detail_df["Tren10kg"]).sum()), 0)) if not route_detail_df.empty else (int(round(float((summary_df["Tren2Den5kg"] + summary_df["Tren5Den10kg"] + summary_df["Tren10kg"]).sum()), 0)) if not summary_df.empty else 0)
    total_wage = round(float(route_detail_df["TongTienCong"].sum()), 2) if not route_detail_df.empty and "TongTienCong" in route_detail_df.columns else 0.0
    priced_row_count = int(len(route_detail_df)) if not route_detail_df.empty else 0

    response = {
        "selected_office": office["code"],
        "selected_office_name": office["name"],
        "scope_label": month_label(month) if month else "Tat ca thang",
        "source_note": "Thu gom doc truc tiep tu Google Sheets; chi tinh cac dong co ma tuyen va ten tuyen thu gom.",
        "available_months": available_months,
        "files": payload.get("files", []),
        "summary": {
            "row_count": int(len(summary_df)),
            "detail_count": int(len(detail_df)),
            "priced_row_count": priced_row_count,
            "total_items": total_items,
            "total_under_2kg": total_under_2kg,
            "total_over_2kg": total_over_2kg,
            "total_wage": total_wage,
            "employee_count": len(by_employee),
            "top_contract": top_contract,
            "top_vehicle": top_vehicle,
        },
        "monthly_comparison": build_collection_monthly_comparison(office_code),
        "by_contract": by_contract,
        "by_vehicle": by_vehicle,
        "details": detail_rows,
        "employee_wages": by_employee,
        "other_offices": other_offices,
    }
    if payload.get("error"):
        response["error"] = payload["error"]
    if payload.get("pricing_error"):
        response["google_error"] = payload["pricing_error"]
    if month is not None and month not in set(available_months):
        response["warning"] = f"Chua co file Thu gom cho {month_label(month)}"
    if summary_df.empty:
        response.setdefault("warning", f"Chua co du lieu Thu gom cho {office['name']}")
    return response


def cached_pricing() -> dict:
    key = "pricing"
    now = time.time()
    if warehouse_ready():
        cached = PRICING_CACHE.get(key)
        signature = ("warehouse", WAREHOUSE_DB_NAME)
        if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == signature:
            return cached[1]
        khai_thac_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT unit_code, unit_name, rate_e, rate_r, rate_c, rate_u, rate_kt1, rate_phbc, rate_transit FROM meta.pricing_khaithac;",
            ["unit_code", "unit_name", "rate_e", "rate_r", "rate_c", "rate_u", "rate_kt1", "rate_phbc", "rate_transit"],
            timeout=60,
        )
        transport_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT vehicle_label, rate_value FROM meta.pricing_transport;",
            ["vehicle_label", "rate_value"],
            timeout=60,
        )
        xlnv_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT unit_name, rate_cod, rate_non_cod, rate_phbc FROM meta.pricing_xlnv;",
            ["unit_name", "rate_cod", "rate_non_cod", "rate_phbc"],
            timeout=60,
        )
        collection_pricing_df = run_local_sql(
            WAREHOUSE_DB_NAME,
            "SELECT office_group_key, vehicle_key, vehicle_label, weight_key, rate_value FROM meta.pricing_collection ORDER BY office_group_key, vehicle_key, weight_key;",
            ["office_group_key", "vehicle_key", "vehicle_label", "weight_key", "rate_value"],
            timeout=60,
        )
        rows = []
        for row in khai_thac_df.to_dict(orient="records"):
            rows.append(
                {
                    "unit_code": row.get("unit_code", ""),
                    "unit_name": row.get("unit_name", ""),
                    "E": float(row.get("rate_e") or 0.0),
                    "R": float(row.get("rate_r") or 0.0),
                    "C": float(row.get("rate_c") or 0.0),
                    "U": float(row.get("rate_u") or 0.0),
                    "KT1": float(row.get("rate_kt1") or 0.0),
                    "PHBC": float(row.get("rate_phbc") or 0.0),
                    "TRANSIT": float(row.get("rate_transit") or 0.0),
                }
            )
        collection_rows = collection_pricing_df.to_dict(orient="records") if not collection_pricing_df.empty else []
        if not collection_rows and PRICING_FILE.exists():
            try:
                workbook = pd.ExcelFile(PRICING_FILE)
                thu_gom_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "thu gom"), None)
                if thu_gom_sheet:
                    raw_collect = pd.read_excel(PRICING_FILE, sheet_name=thu_gom_sheet, header=None).fillna("")
                    collection_rows = parse_collection_pricing_sheet(raw_collect)
            except Exception:
                collection_rows = []

        pricing_payload = {
            "_mtime": signature,
            "file": WAREHOUSE_DB_NAME,
            "rows": rows,
            "sheets": ["warehouse"],
            "collection_rows": collection_rows,
            "transport_rows": [{"vehicle": row.get("vehicle_label", ""), "rate": float(row.get("rate_value") or 0.0)} for row in transport_df.to_dict(orient="records")],
            "xlnv_rows": [{"unit_name": row.get("unit_name", ""), "cod": float(row.get("rate_cod") or 0.0), "non_cod": float(row.get("rate_non_cod") or 0.0), "phbc": float(row.get("rate_phbc") or 0.0)} for row in xlnv_df.to_dict(orient="records")],
            "source": "warehouse",
        }
        PRICING_CACHE[key] = (now, pricing_payload)
        return pricing_payload

    cached = PRICING_CACHE.get(key)
    # refresh if file timestamp changes or cache gets old
    file_mtime = PRICING_FILE.stat().st_mtime if PRICING_FILE.exists() else 0.0
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS and cached[1].get("_mtime") == file_mtime:
        return cached[1]

    if not PRICING_FILE.exists():
        PRICING_CACHE[key] = (now, {"_mtime": file_mtime, "error": f"Khong tim thay file don gia: {PRICING_FILE}"})
        return PRICING_CACHE[key][1]

    workbook = pd.ExcelFile(PRICING_FILE)

    # Sheet KHAITHAC keeps the legacy office-level rates used by the current wages module.
    raw = pd.read_excel(PRICING_FILE, sheet_name=workbook.sheet_names[0], header=None)
    header_idx = None
    for idx in range(min(len(raw), 30)):
        row = raw.iloc[idx].astype(str).tolist()
        if any(normalize_text(cell) == "ma bc" for cell in row):
            header_idx = idx
            break
    if header_idx is None or header_idx + 2 >= len(raw):
        PRICING_CACHE[key] = (now, {"_mtime": file_mtime, "error": "Khong nhan dien duoc dong tieu de 'Ma BC' trong file don gia"})
        return PRICING_CACHE[key][1]

    service_row = raw.iloc[header_idx + 1].tolist()
    # map column index -> normalized service key
    service_cols: dict[int, str] = {}
    for col_idx, cell in enumerate(service_row):
        label = normalize_text(cell)
        if label in {"e", "r", "c", "u", "kt1", "phbc"}:
            service_cols[col_idx] = label.upper()
        elif "qua giang" in label or label == "qua giang":
            service_cols[col_idx] = "TRANSIT"

    # Expected services at least: E, R, C, KT1, U, TRANSIT
    rows = []
    for idx in range(header_idx + 2, len(raw)):
        ma_bc = raw.iat[idx, 1] if raw.shape[1] > 1 else None
        don_vi = raw.iat[idx, 2] if raw.shape[1] > 2 else ""
        if pd.isna(ma_bc) and pd.isna(don_vi):
            continue
        if str(ma_bc).strip() == "" and str(don_vi).strip() == "":
            continue

        record = {"unit_code": str(ma_bc).strip(), "unit_name": str(don_vi).strip()}
        for col_idx, key_name in service_cols.items():
            try:
                value = raw.iat[idx, col_idx]
            except Exception:
                value = None
            numeric = pd.to_numeric(value, errors="coerce")
            if pd.isna(numeric):
                numeric = 0.0
            record[key_name] = float(numeric)
        rows.append(record)

    pricing_payload = {
        "_mtime": file_mtime,
        "file": str(PRICING_FILE),
        "rows": rows,
        "sheets": workbook.sheet_names,
    }

    # Thu gom: grouped by office bucket and vehicle x weight band.
    thu_gom_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "thu gom"), None)
    if thu_gom_sheet:
        raw_collect = pd.read_excel(PRICING_FILE, sheet_name=thu_gom_sheet, header=None).fillna("")
        collection_rows = []
        if len(raw_collect) >= 3:
            office_headers = raw_collect.iloc[0].tolist()
            weight_headers = raw_collect.iloc[1].tolist()
            current_group = ""
            normalized_groups: list[str] = []
            for header in office_headers:
                text = str(header).strip()
                if text:
                    current_group = text
                normalized_groups.append(current_group)
            for row_idx in range(2, len(raw_collect)):
                vehicle = str(raw_collect.iat[row_idx, 1]).strip()
                if not vehicle:
                    continue
                record = {"vehicle": vehicle}
                for col_idx in range(2, raw_collect.shape[1]):
                    office_group = str(normalized_groups[col_idx]).strip() if col_idx < len(normalized_groups) else ""
                    weight_band = str(weight_headers[col_idx]).strip()
                    if not office_group or not weight_band:
                        continue
                    numeric = pd.to_numeric(raw_collect.iat[row_idx, col_idx], errors="coerce")
                    if pd.isna(numeric):
                        continue
                    record[f"{normalize_text(office_group)}|{normalize_text(weight_band)}"] = float(numeric)
                collection_rows.append(record)
        pricing_payload["collection_rows"] = collection_rows

    # Van chuyen: vehicle-based unit rate.
    van_chuyen_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "van chuyen"), None)
    if van_chuyen_sheet:
        raw_transport = pd.read_excel(PRICING_FILE, sheet_name=van_chuyen_sheet, header=0).fillna("")
        transport_rows = []
        for _, row in raw_transport.iterrows():
            vehicle = str(row.iloc[1]).strip() if len(row) > 1 else ""
            rate = pd.to_numeric(row.iloc[2], errors="coerce") if len(row) > 2 else None
            if vehicle and not pd.isna(rate):
                transport_rows.append({"vehicle": vehicle, "rate": float(rate)})
        pricing_payload["transport_rows"] = transport_rows

    # XLNV: per-unit COD / non-COD / PHBC.
    xlnv_sheet = next((name for name in workbook.sheet_names if normalize_text(name) == "xlnv"), None)
    if xlnv_sheet:
        raw_xlnv = pd.read_excel(PRICING_FILE, sheet_name=xlnv_sheet, header=0).fillna("")
        xlnv_rows = []
        for _, row in raw_xlnv.iterrows():
            unit_name = str(row.iloc[1]).strip() if len(row) > 1 else ""
            if not unit_name:
                continue
            xlnv_rows.append(
                {
                    "unit_name": unit_name,
                    "cod": safe_float(row.iloc[2]) if len(row) > 2 else 0.0,
                    "non_cod": safe_float(row.iloc[3]) if len(row) > 3 else 0.0,
                    "phbc": safe_float(row.iloc[4]) if len(row) > 4 else 0.0,
                }
            )
        pricing_payload["xlnv_rows"] = xlnv_rows

    PRICING_CACHE[key] = (now, pricing_payload)
    return PRICING_CACHE[key][1]


def pricing_for_office(office: OfficeConfig, pricing: dict) -> dict[str, float]:
    rows = pricing.get("rows") or []
    if not rows:
        return {}

    office_key = normalize_text(office.name)
    best = None
    for row in rows:
        name = normalize_text(row.get("unit_name", ""))
        if not name:
            continue
        if ("huong tra" in office_key and "huong tra" in name) or ("hue" in office_key and "hue" in name):
            best = row
            break

    if not best:
        # fallback: if exactly 2 rows, assume row 0 = KTC Hue, row 1 = Huong Tra
        if len(rows) == 2:
            best = rows[0] if office.code == "530100" else rows[1]
        else:
            best = rows[0]

    result = {}
    for key in ["E", "R", "C", "KT1", "U", "PHBC", "TRANSIT"]:
        if key in best:
            result[key] = float(best.get(key) or 0.0)
    return result


def collection_price_lookup(pricing: dict) -> dict[tuple[str, str, str], float]:
    lookup: dict[tuple[str, str, str], float] = {}
    rows = pricing.get("collection_rows") or pricing.get("pricing_rows") or []
    for row in rows:
        if {"office_group_key", "vehicle_key", "weight_key", "rate_value"}.issubset(set(row.keys())):
            vehicle = canonical_collection_vehicle(row.get("vehicle_key", ""))
            if vehicle:
                lookup[
                    (
                        normalize_text(row.get("office_group_key", "")),
                        vehicle,
                        normalize_text(row.get("weight_key", "")),
                    )
                ] = float(row.get("rate_value") or 0.0)
            continue
        vehicle = canonical_collection_vehicle(row.get("vehicle_key") or row.get("vehicle", ""))
        if not vehicle:
            continue
        for key, value in row.items():
            if key in {"vehicle", "vehicle_key"} or "|" not in key:
                continue
            office_group, weight_band = key.split("|", 1)
            lookup[(normalize_text(office_group), vehicle, normalize_text(weight_band))] = float(value or 0.0)
    return lookup


def add_collection_wages(detail_df: pd.DataFrame) -> pd.DataFrame:
    base = detail_df.copy() if isinstance(detail_df, pd.DataFrame) else empty_collection_detail_df()
    if base.empty:
        return base

    pricing = cached_collection()
    lookup = collection_price_lookup(pricing)
    if not lookup:
        base["OfficeBucket"] = ""
        base["PhuongTien"] = base.get("PhuongTien", pd.Series(dtype=str)).map(collection_vehicle_label)
        base["WageDen2kg"] = 0.0
        base["WageTren2Den5kg"] = 0.0
        base["WageTren5Den10kg"] = 0.0
        base["WageTren10kg"] = 0.0
        base["TongTienCong"] = 0.0
        return base

    base["OfficeBucket"] = base.get("OfficeName", pd.Series(dtype=str)).map(collection_office_bucket)
    base["VehicleKey"] = base.get("PhuongTien", pd.Series(dtype=str)).map(canonical_collection_vehicle)
    base["PhuongTien"] = base.get("PhuongTien", pd.Series(dtype=str)).map(collection_vehicle_label)
    for metric_col in ["Den2kgTong", "Tren2Den5kg", "Tren5Den10kg", "Tren10kg"]:
        if metric_col not in base.columns:
            base[metric_col] = 0.0
        base[metric_col] = to_float_series(base[metric_col])

    for metric_col, weight_band in collection_weight_bands():
        price_col = f"Price_{metric_col}"
        wage_col = f"Wage_{metric_col}"
        base[price_col] = base.apply(
            lambda row: lookup.get(
                (
                    normalize_text(row.get("OfficeBucket", "")),
                    normalize_text(row.get("VehicleKey", "")),
                    normalize_text(weight_band),
                ),
                0.0,
            ),
            axis=1,
        )
        base[wage_col] = to_float_series(base[metric_col]) * to_float_series(base[price_col])

    base["WageDen2kg"] = base.get("Wage_Den2kgTong", 0.0)
    base["WageTren2Den5kg"] = base.get("Wage_Tren2Den5kg", 0.0)
    base["WageTren5Den10kg"] = base.get("Wage_Tren5Den10kg", 0.0)
    base["WageTren10kg"] = base.get("Wage_Tren10kg", 0.0)
    base["TongTienCong"] = base[["WageDen2kg", "WageTren2Den5kg", "WageTren5Den10kg", "WageTren10kg"]].sum(axis=1)
    base.drop(columns=[col for col in base.columns if col.startswith("Price_") or col.startswith("Wage_") or col == "VehicleKey"], inplace=True, errors="ignore")
    return base


def loai_to_price_key(loai: str) -> str | None:
    if not loai:
        return None
    loai = str(loai)
    if loai == "KT1":
        return "KT1"
    if loai.startswith("E_"):
        return "E"
    if loai.startswith("R_"):
        return "R"
    if loai.startswith("C_"):
        return "C"
    if loai.startswith("U_"):
        return "U"
    return None


def build_wages_for_office(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> dict:
    pricing = cached_pricing()
    prices = pricing_for_office(office, pricing)
    if pricing.get("error"):
        return {
            "office_code": office.code,
            "office_name": office.name,
            "error": pricing["error"],
            "prices": prices,
            "totals": {"items_count": 0, "items_wage": 0.0, "transit_bags": 0, "transit_wage": 0.0, "grand_total": 0.0},
            "by_shift": [],
            "by_day": [],
        }

    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month, day, shift)
    transit = apply_filters(transit, month, day, shift)

    # Item wages
    item_calc = item.copy()
    if item_calc.empty:
        item_calc = pd.DataFrame(columns=["Loai", "Ca", "Ngay", "SoLuong"])
    item_calc["PriceKey"] = item_calc["Loai"].map(loai_to_price_key)
    item_calc["UnitPrice"] = item_calc["PriceKey"].map(lambda k: prices.get(k, 0.0) if k else 0.0).astype(float)
    item_calc["Wage"] = to_float_series(item_calc["UnitPrice"]) * to_float_series(item_calc.get("SoLuong", pd.Series(dtype=float)))

    # Transit wages (per kg)
    transit_calc = transit.copy()
    if transit_calc.empty:
        transit_calc = pd.DataFrame(columns=["Ca", "Ngay", "SoTui", "TongKhoiLuongKg"])
    transit_unit = float(prices.get("TRANSIT", 0.0))
    transit_calc["UnitPrice"] = transit_unit
    transit_calc["TongKhoiLuongKg"] = to_float_series(transit_calc.get("TongKhoiLuongKg", pd.Series(dtype=float)))
    transit_calc["Wage"] = transit_unit * transit_calc["TongKhoiLuongKg"]

    totals = {
        "items_count": int(item_calc["SoLuong"].sum()) if "SoLuong" in item_calc.columns and not item_calc.empty else 0,
        "items_wage": float(item_calc["Wage"].sum()) if not item_calc.empty else 0.0,
        "transit_bags": int(transit_calc["SoTui"].sum()) if "SoTui" in transit_calc.columns and not transit_calc.empty else 0,
        "transit_weight_kg": float(transit_calc["TongKhoiLuongKg"].sum()) if ("TongKhoiLuongKg" in transit_calc.columns and not transit_calc.empty) else 0.0,
        "transit_wage": float(transit_calc["Wage"].sum()) if not transit_calc.empty else 0.0,
    }
    totals["grand_total"] = float(totals["items_wage"] + totals["transit_wage"])

    # By shift
    by_shift = []
    for shift_code in ["CA1", "CA2", "CA3"]:
        items_wage = float(item_calc.loc[item_calc["Ca"] == shift_code, "Wage"].sum()) if (not item_calc.empty and "Ca" in item_calc.columns) else 0.0
        items_count = int(item_calc.loc[item_calc["Ca"] == shift_code, "SoLuong"].sum()) if (not item_calc.empty and "Ca" in item_calc.columns) else 0
        transit_wage = float(transit_calc.loc[transit_calc["Ca"] == shift_code, "Wage"].sum()) if (not transit_calc.empty and "Ca" in transit_calc.columns) else 0.0
        transit_bags = int(transit_calc.loc[transit_calc["Ca"] == shift_code, "SoTui"].sum()) if (not transit_calc.empty and "Ca" in transit_calc.columns) else 0
        transit_weight = float(transit_calc.loc[transit_calc["Ca"] == shift_code, "TongKhoiLuongKg"].sum()) if (not transit_calc.empty and "Ca" in transit_calc.columns) else 0.0
        by_shift.append(
            {
                "code": shift_code,
                "label": SHIFT_LABELS.get(shift_code, shift_code),
                "items_count": items_count,
                "items_wage": round(items_wage, 2),
                "transit_bags": transit_bags,
                "transit_weight_kg": round(transit_weight, 3),
                "transit_wage": round(transit_wage, 2),
                "grand_total": round(items_wage + transit_wage, 2),
            }
        )

    # By day (within current filter scope)
    if "Ngay" in item_calc.columns or "Ngay" in transit_calc.columns:
        days = sorted(set(item_calc.get("Ngay", pd.Series(dtype=int)).tolist()) | set(transit_calc.get("Ngay", pd.Series(dtype=int)).tolist()))
    else:
        days = []
    by_day = []
    for d in days:
        items_wage = float(item_calc.loc[item_calc["Ngay"] == d, "Wage"].sum()) if (not item_calc.empty and "Ngay" in item_calc.columns) else 0.0
        transit_wage = float(transit_calc.loc[transit_calc["Ngay"] == d, "Wage"].sum()) if (not transit_calc.empty and "Ngay" in transit_calc.columns) else 0.0
        transit_weight = float(transit_calc.loc[transit_calc["Ngay"] == d, "TongKhoiLuongKg"].sum()) if (not transit_calc.empty and "Ngay" in transit_calc.columns) else 0.0
        by_day.append(
            {
                "day": int(d),
                "items_wage": round(items_wage, 2),
                "transit_weight_kg": round(transit_weight, 3),
                "transit_wage": round(transit_wage, 2),
                "grand_total": round(items_wage + transit_wage, 2),
            }
        )

    return {
        "office_code": office.code,
        "office_name": office.name,
        "pricing_file": pricing.get("file", ""),
        "prices": prices,
        "totals": {
            **totals,
            "items_wage": round(float(totals["items_wage"]), 2),
            "transit_weight_kg": round(float(totals["transit_weight_kg"]), 3),
            "transit_wage": round(float(totals["transit_wage"]), 2),
            "grand_total": round(float(totals["grand_total"]), 2),
        },
        "by_shift": by_shift,
        "by_day": by_day,
    }


PROCESS_PAYROLL_ORDER = {
    "Khai thác": 1,
    "Quá giang": 2,
    "Thu gom": 3,
    "Vận chuyển": 4,
    "Phát": 5,
}


def build_payroll_board_for_office(office_code: str, month: int | None, day: int | None, shift: str | None) -> tuple[list[dict], list[dict]]:
    business = normalize_business_office(office_code)
    summary_rows: list[dict] = []
    detail_rows: list[dict] = []

    sql_code = business.get("sql_code")
    if sql_code and sql_code in OFFICES:
        wage_payload = build_wages_for_office(OFFICES[sql_code], month, day, shift)
        totals = wage_payload.get("totals", {})
        items_count = int(totals.get("items_count", 0) or 0)
        items_wage = float(totals.get("items_wage", 0.0) or 0.0)
        transit_bags = int(totals.get("transit_bags", 0) or 0)
        transit_weight = float(totals.get("transit_weight_kg", 0.0) or 0.0)
        transit_wage = float(totals.get("transit_wage", 0.0) or 0.0)

        # Special rule: allocate KTC1 (530100) Khai thác + Quá giang wages by shift schedule (03/2026).
        allocated_summary: list[dict] = []
        allocated_details: list[dict] = []
        if business["code"] == "530100" and month == 3 and day is None and shift is None:
            schedule_df = read_ktc1_shift_schedule(3, 2026)
            if not schedule_df.empty:
                day_shift_totals: dict[tuple[int, str], dict] = {}
                for row in schedule_df[["day", "shift_code"]].drop_duplicates().to_dict(orient="records"):
                    day_value = int(row["day"])
                    shift_code = str(row["shift_code"])
                    payload = build_wages_for_office(OFFICES[sql_code], month, day_value, shift_code)
                    day_shift_totals[(day_value, shift_code)] = payload.get("totals", {}) if isinstance(payload, dict) else {}
                allocated_summary, allocated_details = allocate_office_wage_by_shift_schedule(
                    OFFICES[sql_code], month, 2026, schedule_df, day_shift_totals
                )

                allocated_items_total = round_money(sum(row.get("wage", 0.0) or 0.0 for row in allocated_details if row.get("process_name") == "Khai thác"))
                allocated_transit_total = round_money(sum(row.get("wage", 0.0) or 0.0 for row in allocated_details if row.get("process_name") == "Quá giang"))
                if abs(round_money(items_wage) - allocated_items_total) >= 0.5:
                    remainder = round_money(round_money(items_wage) - allocated_items_total)
                    allocated_summary.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Khai thác",
                            "employee_count": 0,
                            "total_output": items_count,
                            "total_weight_kg": 0.0,
                            "total_trips": 0,
                            "total_wage": round_money(remainder),
                            "note": "Phần chênh lệch do thiếu phân ca hoặc làm tròn; giữ ở nhóm chưa phân bổ cá nhân.",
                        }
                    )
                    allocated_details.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Khai thác",
                            "employee_name": "Chưa phân bổ cá nhân",
                            "employee_code": "",
                            "contract_type": "",
                            "vehicle": "",
                            "output_count": items_count,
                            "weight_kg": 0.0,
                            "trip_count": 0,
                            "bag_count": 0,
                            "wage": round_money(remainder),
                            "note": "Phần còn lại không phân bổ được theo bảng chấm công ca.",
                            "granularity": "office",
                        }
                    )
                if abs(round_money(transit_wage) - allocated_transit_total) >= 0.5:
                    remainder = round_money(round_money(transit_wage) - allocated_transit_total)
                    allocated_summary.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Quá giang",
                            "employee_count": 0,
                            "total_output": transit_bags,
                            "total_weight_kg": round(transit_weight, 3),
                            "total_trips": 0,
                            "total_wage": round_money(remainder),
                            "note": "Phần chênh lệch do thiếu phân ca hoặc làm tròn; giữ ở nhóm chưa phân bổ cá nhân.",
                        }
                    )
                    allocated_details.append(
                        {
                            "office_code": business["code"],
                            "office_name": business["name"],
                            "process_name": "Quá giang",
                            "employee_name": "Chưa phân bổ cá nhân",
                            "employee_code": "",
                            "contract_type": "",
                            "vehicle": "",
                            "output_count": transit_bags,
                            "weight_kg": round(transit_weight, 3),
                            "trip_count": 0,
                            "bag_count": transit_bags,
                            "wage": round_money(remainder),
                            "note": "Phần còn lại không phân bổ được theo bảng chấm công ca.",
                            "granularity": "office",
                        }
                    )

                if allocated_summary or allocated_details:
                    summary_rows.extend(allocated_summary)
                    detail_rows.extend(allocated_details)

        if allocated_details:
            # Skip default unallocated rows for these 2 processes when we have schedule allocation.
            items_count = 0
            items_wage = 0.0
            transit_bags = 0
            transit_weight = 0.0
            transit_wage = 0.0

        if items_count > 0 or items_wage > 0:
            summary_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Khai thác",
                    "employee_count": 0,
                    "total_output": items_count,
                    "total_weight_kg": 0.0,
                    "total_trips": 0,
                    "total_wage": round(items_wage, 2),
                    "note": "Nguồn SQL hiện chưa phân bổ tới từng cá nhân lao động.",
                }
            )
            detail_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Khai thác",
                    "employee_name": "Chưa phân bổ cá nhân",
                    "employee_code": "",
                    "contract_type": "",
                    "vehicle": "",
                    "output_count": items_count,
                    "weight_kg": 0.0,
                    "trip_count": 0,
                    "bag_count": 0,
                    "wage": round(items_wage, 2),
                    "note": "Tổng tiền khai thác theo bưu cục.",
                    "granularity": "office",
                }
            )

        if transit_bags > 0 or transit_weight > 0 or transit_wage > 0:
            summary_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Quá giang",
                    "employee_count": 0,
                    "total_output": transit_bags,
                    "total_weight_kg": round(transit_weight, 3),
                    "total_trips": 0,
                    "total_wage": round(transit_wage, 2),
                    "note": "Nguồn SQL hiện chưa phân bổ tới từng cá nhân lao động.",
                }
            )
            detail_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "process_name": "Quá giang",
                    "employee_name": "Chưa phân bổ cá nhân",
                    "employee_code": "",
                    "contract_type": "",
                    "vehicle": "",
                    "output_count": transit_bags,
                    "weight_kg": round(transit_weight, 3),
                    "trip_count": 0,
                    "bag_count": transit_bags,
                    "wage": round(transit_wage, 2),
                    "note": "Tổng tiền quá giang theo bưu cục.",
                    "granularity": "office",
                }
            )

    collection_payload = build_collection(business["code"], month)
    collection_summary = collection_payload.get("summary", {})
    collection_employees = collection_payload.get("employee_wages", []) or []
    if collection_summary.get("total_wage", 0):
        summary_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Thu gom",
                "employee_count": int(collection_summary.get("employee_count", 0) or 0),
                "total_output": int(collection_summary.get("total_items", 0) or 0),
                "total_weight_kg": 0.0,
                "total_trips": 0,
                "total_wage": round(float(collection_summary.get("total_wage", 0.0) or 0.0), 2),
                "note": f"<=2kg: {int(collection_summary.get('total_under_2kg', 0) or 0)} / >2kg: {int(collection_summary.get('total_over_2kg', 0) or 0)}",
            }
        )
    for row in collection_employees:
        detail_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Thu gom",
                "employee_name": row.get("EmployeeName", "") or "Chưa rõ",
                "employee_code": normalize_hrm_code(row.get("EmployeeHRM", "")),
                "contract_type": row.get("LoaiHopDong", "") or "",
                "vehicle": row.get("PhuongTien", "") or "",
                "output_count": int(row.get("total_items", 0) or 0),
                "weight_kg": 0.0,
                "trip_count": int(row.get("route_count", 0) or 0),
                "bag_count": 0,
                "wage": round(float(row.get("total_wage", 0.0) or 0.0), 2),
                "note": f"<=2kg: {int(row.get('total_under_2kg', 0) or 0)} / >2kg: {int(row.get('total_over_2kg', 0) or 0)}",
                "granularity": "employee",
            }
        )

    transport_payload = build_transport(business["code"], month)
    transport_summary = transport_payload.get("summary", {})
    transport_drivers = transport_payload.get("by_driver", []) or []
    if transport_summary.get("grand_total", 0):
        summary_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Vận chuyển",
                "employee_count": int(transport_summary.get("driver_count", 0) or 0),
                "total_output": int(transport_summary.get("route_count", 0) or 0),
                "total_weight_kg": round(float(transport_summary.get("total_weight_kg", 0.0) or 0.0), 3),
                "total_trips": int(transport_summary.get("trip_count", 0) or 0),
                "total_wage": round(float(transport_summary.get("grand_total", 0.0) or 0.0), 2),
                "note": f"Tổng km: {round(float(transport_summary.get('total_km', 0.0) or 0.0), 3)}",
            }
        )
    for row in transport_drivers:
        detail_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Vận chuyển",
                "employee_name": row.get("driver_name", "") or "Chưa rõ",
                "employee_code": normalize_hrm_code(row.get("driver_hrm", "")),
                "contract_type": row.get("contract_type", "") or "",
                "vehicle": "Ô tô",
                "output_count": int(row.get("route_count", 0) or 0),
                "weight_kg": round(float(row.get("total_weight_kg", 0.0) or 0.0), 3),
                "trip_count": int(row.get("trip_count", 0) or 0),
                "bag_count": 0,
                "wage": round(float(row.get("grand_total", 0.0) or 0.0), 2),
                "note": f"Đơn vị chính: {row.get('primary_unit', '') or '-'} / Km: {round(float(row.get('total_km', 0.0) or 0.0), 3)}",
                "granularity": "employee",
            }
        )

    delivery_payload = build_delivery(business["code"], month)
    delivery_summary = delivery_payload.get("summary", {})
    delivery_employees = delivery_payload.get("by_employee", []) or []
    if delivery_summary.get("total_wage", 0):
        summary_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Phát",
                "employee_count": int(delivery_summary.get("employee_count", 0) or 0),
                "total_output": int(delivery_summary.get("item_total", 0) or 0),
                "total_weight_kg": round(float(delivery_summary.get("total_weight_kg", 0.0) or 0.0), 3),
                "total_trips": int(delivery_summary.get("route_count", 0) or 0),
                "total_wage": round(float(delivery_summary.get("total_wage", 0.0) or 0.0), 2),
                "note": f"Số tuyến: {int(delivery_summary.get('route_count', 0) or 0)} / Điều chỉnh: {int(delivery_summary.get('adjustment_count', 0) or 0)}",
            }
        )
    for row in delivery_employees:
        detail_rows.append(
            {
                "office_code": business["code"],
                "office_name": business["name"],
                "process_name": "Phát",
                "employee_name": row.get("employee_name", "") or "Chưa rõ",
                "employee_code": normalize_hrm_code(row.get("employee_hrm", "")),
                "contract_type": "",
                "vehicle": "",
                "output_count": int(row.get("item_total", 0) or 0),
                "weight_kg": round(float(row.get("total_weight_kg", 0.0) or 0.0), 3),
                "trip_count": int(row.get("route_count", 0) or 0),
                "bag_count": 0,
                "wage": round(float(row.get("total_wage", 0.0) or 0.0), 2),
                "note": f"Mã bưu tá: {row.get('postman_code', '') or '-'}",
                "granularity": "employee",
            }
        )

    summary_rows.sort(
        key=lambda row: (
            row.get("office_code", ""),
            PROCESS_PAYROLL_ORDER.get(row.get("process_name", ""), 99),
        )
    )
    detail_rows.sort(
        key=lambda row: (
            row.get("office_code", ""),
            PROCESS_PAYROLL_ORDER.get(row.get("process_name", ""), 99),
            0 if row.get("granularity") == "employee" else 1,
            -float(row.get("wage", 0.0) or 0.0),
            str(row.get("employee_name", "")),
        )
    )
    return summary_rows, detail_rows


def build_payroll_board(target_codes: list[str], month: int | None, day: int | None, shift: str | None) -> dict:
    summary_rows: list[dict] = []
    detail_rows: list[dict] = []
    for code in target_codes:
        office_summary, office_details = build_payroll_board_for_office(code, month, day, shift)
        summary_rows.extend(office_summary)
        detail_rows.extend(office_details)

    employee_count = len(
        {
            (
                str(row.get("office_code", "")),
                str(row.get("process_name", "")),
                str(row.get("employee_name", "")),
                str(row.get("employee_code", "")),
            )
            for row in detail_rows
            if row.get("granularity") == "employee"
        }
    )
    grand_total = round(sum(float(row.get("total_wage", 0.0) or 0.0) for row in summary_rows), 2)
    return {
        "summary_rows": summary_rows,
        "detail_rows": detail_rows,
        "employee_count": employee_count,
        "grand_total": grand_total,
    }


def office_machine_filter(office: OfficeConfig) -> str:
    if not office.exclude_machine:
        return ""
    return f"AND ISNULL(t.TransferMachine, '') <> '{office.exclude_machine}'"


def office_machine_filter_sql(alias: str, office: OfficeConfig) -> str:
    if not office.exclude_machine:
        return ""
    return f"AND ISNULL({alias}.TransferMachine, '') <> '{office.exclude_machine}'"


def fetch_item_detail_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    cache_key = ("item_detail_dt", office.code, start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds"))

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Loai, Ca, Ngay, Thang, Nam, Weight, SoLuong
                FROM ops.production_item
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start_dt.date())}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end_dt.date())}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, Loai, Weight;
                """,
                ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoLuong"] = to_int_series(frame["SoLuong"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        sql = f"""
WITH TraceBase AS (
    SELECT
        t.ItemCode,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE WHEN CAST(t.TraceDate AS time) < '05:00:00' THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date)) ELSE CAST(t.TraceDate AS date) END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00' AND CAST(t.TraceDate AS time) < '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00' AND CAST(t.TraceDate AS time) < '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = '{office.pos_code}'
      {office_machine_filter_sql('t', office)}
      AND t.TraceDate >= '{sql_datetime(start_dt)}'
      AND t.TraceDate <  '{sql_datetime(end_dt)}'
),
TraceFiltered AS (
    SELECT ItemCode, NgayCa, Ca
    FROM TraceBase
    WHERE rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'
    UNION
    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        tf.Ca,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'
            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
SELECT
    Loai,
    Ca,
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Weight,
    SoLuong = COUNT(*)
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY Loai, Ca, DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Weight
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    Loai, Weight;
"""
        frame = run_sql(office, sql, ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"])
        if frame.empty:
            return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoLuong"] = to_int_series(frame["SoLuong"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        return frame

    return cached_dataframe(cache_key, loader)


def fetch_item_detail_source_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    sql = f"""
WITH TraceBase AS (
    SELECT
        t.ItemCode,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE WHEN CAST(t.TraceDate AS time) < '05:00:00' THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date)) ELSE CAST(t.TraceDate AS date) END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00' AND CAST(t.TraceDate AS time) < '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00' AND CAST(t.TraceDate AS time) < '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = '{office.pos_code}'
      {office_machine_filter_sql('t', office)}
      AND t.TraceDate >= '{sql_datetime(start_dt)}'
      AND t.TraceDate <  '{sql_datetime(end_dt)}'
),
TraceFiltered AS (
    SELECT ItemCode, NgayCa, Ca
    FROM TraceBase
    WHERE rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'
    UNION
    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        tf.Ca,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'
            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
SELECT
    Loai,
    Ca,
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Weight,
    SoLuong = COUNT(*)
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY Loai, Ca, DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Weight
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    Loai, Weight;
"""
    frame = run_sql(office, sql, ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"])
    if frame.empty:
        return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
    frame["Ngay"] = to_int_series(frame["Ngay"])
    frame["Thang"] = to_int_series(frame["Thang"])
    frame["Nam"] = to_int_series(frame["Nam"])
    frame["SoLuong"] = to_int_series(frame["SoLuong"])
    frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
    frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
    return frame


def fetch_transit_service_source_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_datetime(start_dt)}'
      AND tp.TraceDate <  '{sql_datetime(end_dt)}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    ServiceCode;
"""
    frame = run_sql(office, sql, ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"])
    if frame.empty:
        return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
    frame["Ngay"] = to_int_series(frame["Ngay"])
    frame["Thang"] = to_int_series(frame["Thang"])
    frame["Nam"] = to_int_series(frame["Nam"])
    frame["SoTui"] = to_int_series(frame["SoTui"])
    frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
    frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
    frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
    frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
    return frame


def fetch_transit_route_source(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.FromPOSCode,
        tp.ToPOSCode,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_date(start)}'
      AND tp.TraceDate <  '{sql_date(end)}'
      AND tp.FromPOSCode <> '{office.pos_code}'
      AND tp.ToPOSCode   <> '{office.pos_code}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    FromPOSCode,
    ToPOSCode,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, FromPOSCode, ToPOSCode, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    FromPOSCode, ToPOSCode, ServiceCode;
"""
    frame = run_sql(
        office,
        sql,
        ["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
        timeout=240,
    )
    if frame.empty:
        return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort", "Tuyen"])
    frame["Ngay"] = to_int_series(frame["Ngay"])
    frame["Thang"] = to_int_series(frame["Thang"])
    frame["Nam"] = to_int_series(frame["Nam"])
    frame["SoTui"] = to_int_series(frame["SoTui"])
    frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
    frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
    frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
    frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
    frame["Tuyen"] = frame["FromPOSCode"].astype(str) + " -> " + frame["ToPOSCode"].astype(str)
    return frame


def fetch_transit_service_window(office: OfficeConfig, start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
    cache_key = ("transit_service_dt", office.code, start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds"))

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_service
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start_dt.date())}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end_dt.date())}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, ServiceCode;
                """,
                ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoTui"] = to_int_series(frame["SoTui"])
            frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
            frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_datetime(start_dt)}'
      AND tp.TraceDate <  '{sql_datetime(end_dt)}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    ServiceCode;
"""
        frame = run_sql(office, sql, ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"])
        if frame.empty:
            return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoTui"] = to_int_series(frame["SoTui"])
        frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
        frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        return frame

    return cached_dataframe(cache_key, loader)


def fetch_item_detail(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    cache_key = ("item_detail", office.code, start.isoformat(), end.isoformat())

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Loai, Ca, Ngay, Thang, Nam, Weight, SoLuong
                FROM ops.production_item
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start)}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end)}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, Loai, Weight;
                """,
                ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoLuong"] = to_int_series(frame["SoLuong"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        sql = f"""
WITH TraceBase AS (
    SELECT
        t.ItemCode,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE WHEN CAST(t.TraceDate AS time) < '05:00:00' THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date)) ELSE CAST(t.TraceDate AS date) END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00' AND CAST(t.TraceDate AS time) < '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00' AND CAST(t.TraceDate AS time) < '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = '{office.pos_code}'
      {office_machine_filter(office)}
      AND t.TraceDate >= '{sql_date(start)}'
      AND t.TraceDate <  '{sql_date(end)}'
),
TraceFiltered AS (
    SELECT ItemCode, NgayCa, Ca
    FROM TraceBase
    WHERE rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'
    UNION
    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        tf.Ca,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'
            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
SELECT
    Loai,
    Ca,
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Weight,
    SoLuong = COUNT(*)
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY Loai, Ca, DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Weight
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    Loai, Weight;
"""
        frame = run_sql(office, sql, ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"])
        if frame.empty:
            return pd.DataFrame(columns=["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong", "CaSort"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoLuong"] = to_int_series(frame["SoLuong"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        return frame

    return cached_dataframe(cache_key, loader)


def fetch_transit_service(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    cache_key = ("transit_service", office.code, start.isoformat(), end.isoformat())

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_service
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start)}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end)}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, ServiceCode;
                """,
                ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
                timeout=120,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoTui"] = to_int_series(frame["SoTui"])
            frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
            frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            return frame

        sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_date(start)}'
      AND tp.TraceDate <  '{sql_date(end)}'
      AND tp.FromPOSCode <> '{office.pos_code}'
      AND tp.ToPOSCode   <> '{office.pos_code}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    ServiceCode;
"""
        frame = run_sql(
            office,
            sql,
            ["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
        )
        if frame.empty:
            return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoTui"] = to_int_series(frame["SoTui"])
        frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
        frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        return frame

    return cached_dataframe(cache_key, loader)


def fetch_transit_route(office: OfficeConfig, start: date, end: date) -> pd.DataFrame:
    cache_key = ("transit_route", office.code, start.isoformat(), end.isoformat())

    def loader() -> pd.DataFrame:
        if warehouse_ready():
            frame = run_local_sql(
                WAREHOUSE_DB_NAME,
                f"""
                SELECT Ngay, Thang, Nam, Ca, FromPOSCode, ToPOSCode, ServiceCode, SoTui, TongSoLuongBuuGui, TongKhoiLuongKg
                FROM ops.transit_route
                WHERE office_code = '{office.code}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) >= '{sql_date(start)}'
                  AND DATEFROMPARTS(Nam, Thang, Ngay) < '{sql_date(end)}'
                ORDER BY Nam, Thang, Ngay, CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END, FromPOSCode, ToPOSCode, ServiceCode;
                """,
                ["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
                timeout=180,
            )
            if frame.empty:
                return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort", "Tuyen"])
            frame["Ngay"] = to_int_series(frame["Ngay"])
            frame["Thang"] = to_int_series(frame["Thang"])
            frame["Nam"] = to_int_series(frame["Nam"])
            frame["SoTui"] = to_int_series(frame["SoTui"])
            frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
            frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
            frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
            frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
            frame["Tuyen"] = frame["FromPOSCode"].astype(str) + " -> " + frame["ToPOSCode"].astype(str)
            return frame

        sql = f"""
WITH TransitBase AS (
    SELECT
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00' AND CAST(tp.TraceDate AS time) < '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00' AND CAST(tp.TraceDate AS time) < '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.FromPOSCode,
        tp.ToPOSCode,
        tp.ServiceCode,
        pb.Quantity,
        pb.Weight
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = '{office.pos_code}'
      AND tp.Status = 4
      AND tp.TraceDate >= '{sql_date(start)}'
      AND tp.TraceDate <  '{sql_date(end)}'
      AND tp.FromPOSCode <> '{office.pos_code}'
      AND tp.ToPOSCode   <> '{office.pos_code}'
)
SELECT
    Ngay = DAY(NgayCa),
    Thang = MONTH(NgayCa),
    Nam = YEAR(NgayCa),
    Ca,
    FromPOSCode,
    ToPOSCode,
    ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM TransitBase
GROUP BY DAY(NgayCa), MONTH(NgayCa), YEAR(NgayCa), Ca, FromPOSCode, ToPOSCode, ServiceCode
ORDER BY YEAR(NgayCa), MONTH(NgayCa), DAY(NgayCa),
    CASE Ca WHEN 'CA1' THEN 1 WHEN 'CA2' THEN 2 WHEN 'CA3' THEN 3 ELSE 4 END,
    FromPOSCode, ToPOSCode, ServiceCode;
"""
        frame = run_sql(
            office,
            sql,
            ["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
        )
        if frame.empty:
            return pd.DataFrame(columns=["Ngay", "Thang", "Nam", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg", "CaSort", "Tuyen"])
        frame["Ngay"] = to_int_series(frame["Ngay"])
        frame["Thang"] = to_int_series(frame["Thang"])
        frame["Nam"] = to_int_series(frame["Nam"])
        frame["SoTui"] = to_int_series(frame["SoTui"])
        frame["TongSoLuongBuuGui"] = to_int_series(frame["TongSoLuongBuuGui"])
        frame["TongKhoiLuongKg"] = to_float_series(frame["TongKhoiLuongKg"])
        frame = frame[frame["Nam"] == CURRENT_YEAR].copy()
        frame["CaSort"] = frame["Ca"].map(SHIFT_ORDER).fillna(99).astype(int)
        frame["Tuyen"] = frame["FromPOSCode"].astype(str) + " -> " + frame["ToPOSCode"].astype(str)
        return frame

    return cached_dataframe(cache_key, loader)


def fetch_meta(office: OfficeConfig) -> dict:
    cache_key = ("meta", office.code)

    def loader() -> dict:
        item_sql = f"""
SELECT
    LatestRelevant = CONVERT(VARCHAR(19), MAX(CASE WHEN Status = 2 AND POSCode = '{office.pos_code}' THEN TraceDate END), 120),
    LatestAny = CONVERT(VARCHAR(19), MAX(CASE WHEN POSCode = '{office.pos_code}' THEN TraceDate END), 120)
FROM dbo.TraceItem;
"""
        transit_sql = f"""
SELECT
    LatestRelevant = CONVERT(VARCHAR(19), MAX(CASE WHEN Status = 4 AND POSCode = '{office.pos_code}' THEN TraceDate END), 120),
    LatestAny = CONVERT(VARCHAR(19), MAX(CASE WHEN POSCode = '{office.pos_code}' THEN TraceDate END), 120)
FROM dbo.TracePostBag;
"""
        item_meta = run_sql(office, item_sql, ["LatestRelevant", "LatestAny"])
        transit_meta = run_sql(office, transit_sql, ["LatestRelevant", "LatestAny"])
        return {
            "latest_item_relevant": item_meta.iloc[0]["LatestRelevant"] if not item_meta.empty else "",
            "latest_item_any": item_meta.iloc[0]["LatestAny"] if not item_meta.empty else "",
            "latest_transit_relevant": transit_meta.iloc[0]["LatestRelevant"] if not transit_meta.empty else "",
            "latest_transit_any": transit_meta.iloc[0]["LatestAny"] if not transit_meta.empty else "",
        }

    return cached_meta(cache_key, loader)


def analysis_data(office: OfficeConfig) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    start, end = analysis_window()
    return (
        fetch_item_detail(office, start, end),
        fetch_transit_service(office, start, end),
        fetch_transit_route(office, start, end),
    )


def months_for_office(office: OfficeConfig) -> list[int]:
    item, transit, _ = analysis_data(office)
    months = sorted(set(item.get("Thang", pd.Series(dtype=int)).tolist()) | set(transit.get("Thang", pd.Series(dtype=int)).tolist()))
    return [int(month) for month in months if int(month) > 0]


def build_days_by_month(office: OfficeConfig) -> dict[str, list[int]]:
    result: dict[str, list[int]] = {}
    for month in months_for_office(office):
        start, end = month_window(month)
        item = fetch_item_detail(office, start, end)
        transit = fetch_transit_service(office, start, end)
        days = sorted(set(item.get("Ngay", pd.Series(dtype=int)).tolist()) | set(transit.get("Ngay", pd.Series(dtype=int)).tolist()))
        max_day = calendar.monthrange(CURRENT_YEAR, month)[1]
        result[str(month)] = [int(day) for day in days if 1 <= int(day) <= max_day]
    return result


def available_months_for_module(office_code: str, module: str | None) -> list[int]:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    months: set[int] = set()
    if module in {None, "overview", "production", "transit", "today", "downloads", "data"} and sql_code and sql_code in OFFICES:
        months.update(months_for_office(OFFICES[sql_code]))
    if module in {None, "wages"} and sql_code and sql_code in OFFICES:
        months.update(months_for_office(OFFICES[sql_code]))
    if module in {None, "wages"}:
        months.update(transport_months_for_office(business["code"]))
        months.update(collection_months_for_office(business["code"]))
        months.update(delivery_months_for_office(business["code"]))
    if module in {None, "transport", "downloads", "data"}:
        months.update(transport_months_for_office(business["code"]))
    if module in {None, "collection", "downloads", "data"}:
        months.update(collection_months_for_office(business["code"]))
    if module in {None, "delivery", "downloads", "data"}:
        months.update(delivery_months_for_office(business["code"]))
    return sorted(months)


def days_by_month_for_module(office_code: str, module: str | None) -> dict[str, list[int]]:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    if module not in {None, "overview", "production", "transit", "today", "wages", "downloads", "data"} or not sql_code or sql_code not in OFFICES:
        return {}
    return build_days_by_month(OFFICES[sql_code])


def apply_filters(df: pd.DataFrame, month: int | None = None, day: int | None = None, shift: str | None = None) -> pd.DataFrame:
    filtered = df
    if month is not None and "Thang" in filtered.columns:
        filtered = filtered[filtered["Thang"] == month]
    if day is not None and "Ngay" in filtered.columns:
        filtered = filtered[filtered["Ngay"] == day]
    if shift and "Ca" in filtered.columns:
        filtered = filtered[filtered["Ca"] == shift]
    return filtered.copy()


def build_summary(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> dict:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month, day, shift)
    transit = apply_filters(transit, month, day, shift)

    top_item = None
    if not item.empty:
        row = item.groupby("Loai", as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False).iloc[0]
        top_item = {"label": str(row["Loai"]), "value": int(row["SoLuong"])}

    top_transit = None
    if not transit.empty:
        row = transit.groupby("ServiceCode", as_index=False)["SoTui"].sum().sort_values("SoTui", ascending=False).iloc[0]
        top_transit = {"label": str(row["ServiceCode"]), "value": int(row["SoTui"])}

    scope = [office.name, month_label(month) if month else "Tất cả tháng", f"Ngày {day}" if day else "Toàn tháng", SHIFT_LABELS.get(shift, "Tất cả ca")]
    return {
        "office_name": office.name,
        "scope_label": " / ".join(scope),
        "item_total": int(item["SoLuong"].sum()) if not item.empty else 0,
        "transit_bags": int(transit["SoTui"].sum()) if not transit.empty else 0,
        "transit_items": int(transit["TongSoLuongBuuGui"].sum()) if not transit.empty else 0,
        "transit_weight": round(float(transit["TongKhoiLuongKg"].sum()), 3) if not transit.empty else 0.0,
        "top_item_type": top_item,
        "top_transit_service": top_transit,
    }


def build_overview(office: OfficeConfig, month: int | None) -> dict:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month=month)
    transit = apply_filters(transit, month=month)
    meta = fetch_meta(office)

    item_total = int(item["SoLuong"].sum()) if not item.empty else 0
    transit_bags = int(transit["SoTui"].sum()) if not transit.empty else 0
    shift_cards = []
    for shift in ["CA1", "CA2", "CA3"]:
        item_value = int(item.loc[item["Ca"] == shift, "SoLuong"].sum()) if not item.empty else 0
        transit_value = int(transit.loc[transit["Ca"] == shift, "SoTui"].sum()) if not transit.empty else 0
        transit_items = int(transit.loc[transit["Ca"] == shift, "TongSoLuongBuuGui"].sum()) if not transit.empty else 0
        shift_cards.append(
            {
                "code": shift,
                "label": SHIFT_LABELS[shift],
                "item_volume": item_value,
                "item_share": round(item_value * 100 / item_total, 1) if item_total else 0,
                "transit_bags": transit_value,
                "transit_bag_share": round(transit_value * 100 / transit_bags, 1) if transit_bags else 0,
                "transit_items": transit_items,
            }
        )

    top_item_days = (
        item.groupby(["Thang", "Ngay", "Ca"], as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False).head(6).to_dict(orient="records")
        if not item.empty
        else []
    )
    top_transit_days = (
        transit.groupby(["Thang", "Ngay", "Ca"], as_index=False)["SoTui"].sum().sort_values("SoTui", ascending=False).head(6).to_dict(orient="records")
        if not transit.empty
        else []
    )

    return {
        "office_name": office.name,
        "kpis": {
            "item_total": item_total,
            "transit_bags": transit_bags,
            "transit_items": int(transit["TongSoLuongBuuGui"].sum()) if not transit.empty else 0,
            "transit_weight": round(float(transit["TongKhoiLuongKg"].sum()), 3) if not transit.empty else 0.0,
            "latest_item_relevant": meta["latest_item_relevant"],
            "latest_transit_relevant": meta["latest_transit_relevant"],
        },
        "shift_cards": shift_cards,
        "top_item_days": top_item_days,
        "top_transit_days": top_transit_days,
    }


def build_daily(office: OfficeConfig, month: int | None) -> list[dict]:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month=month)
    transit = apply_filters(transit, month=month)
    days = sorted(set(item.get("Ngay", pd.Series(dtype=int)).tolist()) | set(transit.get("Ngay", pd.Series(dtype=int)).tolist()))

    rows: list[dict] = []
    for day in days:
        row = {"day": int(day), "item_total": 0, "transit_bags_total": 0}
        for shift in ["CA1", "CA2", "CA3"]:
            item_value = int(item[(item["Ngay"] == day) & (item["Ca"] == shift)]["SoLuong"].sum()) if not item.empty else 0
            transit_value = int(transit[(transit["Ngay"] == day) & (transit["Ca"] == shift)]["SoTui"].sum()) if not transit.empty else 0
            row[f"{shift}_item"] = item_value
            row[f"{shift}_transit_bags"] = transit_value
            row["item_total"] += item_value
            row["transit_bags_total"] += transit_value
        rows.append(row)
    return rows


def build_mix(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> dict:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month, day, shift)
    transit = apply_filters(transit, month, day, shift)
    item_mix = (
        item.groupby("Loai", as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False).head(12).to_dict(orient="records")
        if not item.empty
        else []
    )
    transit_mix = (
        transit.groupby("ServiceCode", as_index=False)[["SoTui", "TongSoLuongBuuGui"]].sum().sort_values("SoTui", ascending=False).head(12).to_dict(orient="records")
        if not transit.empty
        else []
    )
    return {"item_mix": item_mix, "transit_mix": transit_mix}


def build_routes(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> list[dict]:
    _, _, routes = analysis_data(office)
    routes = apply_filters(routes, month, day, shift)
    if routes.empty:
        return []
    grouped = (
        routes.groupby(["Tuyen", "ServiceCode"], as_index=False)[["SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]]
        .sum()
        .sort_values(["SoTui", "TongSoLuongBuuGui"], ascending=False)
        .head(20)
    )
    grouped["TongKhoiLuongKg"] = grouped["TongKhoiLuongKg"].round(3)
    return grouped.to_dict(orient="records")


def build_monthly_comparison(office: OfficeConfig) -> list[dict]:
    item, transit, _ = analysis_data(office)
    if item.empty and transit.empty:
        return []

    item_month = item.groupby("Thang", as_index=False)["SoLuong"].sum().rename(columns={"SoLuong": "item_total"})
    transit_month = (
        transit.groupby("Thang", as_index=False)[["SoTui", "TongSoLuongBuuGui"]]
        .sum()
        .rename(columns={"SoTui": "transit_bags", "TongSoLuongBuuGui": "transit_items"})
    )
    merged = item_month.merge(transit_month, on="Thang", how="outer").fillna(0).sort_values("Thang")
    merged["item_total"] = merged["item_total"].astype(int)
    merged["transit_bags"] = merged["transit_bags"].astype(int)
    merged["transit_items"] = merged["transit_items"].astype(int)
    merged["item_change_pct"] = merged["item_total"].pct_change().fillna(0) * 100
    merged["transit_change_pct"] = merged["transit_bags"].pct_change().fillna(0) * 100
    return merged.round({"item_change_pct": 1, "transit_change_pct": 1}).to_dict(orient="records")


def build_today(office: OfficeConfig) -> dict:
    now = datetime.now()
    # "Ngày khai thác" chạy từ 05:00 đến 05:00 hôm sau.
    operating_day = CURRENT_DATE if now.time() >= dtime(5, 0) else (CURRENT_DATE - timedelta(days=1))
    start_dt = datetime.combine(operating_day, dtime(5, 0, 0))
    end_dt = start_dt + timedelta(days=1)
    item = fetch_item_detail_window(office, start_dt, end_dt)
    transit = fetch_transit_service_window(office, start_dt, end_dt)
    meta = fetch_meta(office)

    shifts = []
    for shift in ["CA1", "CA2", "CA3"]:
        item_value = int(item.loc[item["Ca"] == shift, "SoLuong"].sum()) if not item.empty else 0
        transit_value = int(transit.loc[transit["Ca"] == shift, "SoTui"].sum()) if not transit.empty else 0
        transit_items = int(transit.loc[transit["Ca"] == shift, "TongSoLuongBuuGui"].sum()) if not transit.empty else 0
        shifts.append({"code": shift, "label": SHIFT_LABELS[shift], "item_total": item_value, "transit_bags": transit_value, "transit_items": transit_items})

    return {
        "office_name": office.name,
        "date_label": operating_day.strftime("%d/%m/%Y"),
        "item_total": int(item["SoLuong"].sum()) if not item.empty else 0,
        "transit_bags": int(transit["SoTui"].sum()) if not transit.empty else 0,
        "transit_items": int(transit["TongSoLuongBuuGui"].sum()) if not transit.empty else 0,
        "latest_item_relevant": meta["latest_item_relevant"],
        "latest_item_any": meta["latest_item_any"],
        "latest_transit_relevant": meta["latest_transit_relevant"],
        "latest_transit_any": meta["latest_transit_any"],
        "shifts": shifts,
    }


def build_downloads(office_code: str) -> list[dict]:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    months: set[int] = set()
    if sql_code and sql_code in OFFICES:
        months.update(months_for_office(OFFICES[sql_code]))
    months.update(transport_months_for_office(business["code"]))
    months.update(collection_months_for_office(business["code"]))
    months.update(delivery_months_for_office(business["code"]))

    downloads = []
    for month in sorted(months):
        processes = []
        if sql_code and sql_code in OFFICES and month in months_for_office(OFFICES[sql_code]):
            processes.extend(["Khai thác", "Quá giang"])
        if month in collection_months_for_office(business["code"]):
            processes.append("Thu gom")
        if month in transport_months_for_office(business["code"]):
            processes.append("Vận chuyển")
        if month in delivery_months_for_office(business["code"]):
            processes.append("Phát")
        downloads.append(
            {
                "kind": "bundle",
                "kind_label": "Báo cáo tổng hợp bưu cục",
                "month": month,
                "period_label": month_label(month),
                "count": len(processes),
                "count_note": " / ".join(processes) if processes else "Không có công đoạn",
                "download_url": f"/api/download-report?office={business['code']}&kind=bundle&month={month}",
            }
        )
    return downloads


def build_system_info(office_code: str) -> dict:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    office = OFFICES[sql_code] if sql_code and sql_code in OFFICES else None
    meta = fetch_meta(office) if office else {"latest_item_relevant": "", "latest_item_any": "", "latest_transit_relevant": "", "latest_transit_any": ""}
    transport = cached_transport()
    collection = cached_collection()
    delivery = cached_delivery()
    return {
        "server": office.server if office else DEFAULT_SQL_SERVER,
        "office_code": business["code"],
        "office_name": business["name"],
        "database": office.database if office else "Chưa có Database",
        "pos_code": office.pos_code if office else business["code"],
        "months": months_for_office(office) if office else [],
        "latest_item_relevant": meta["latest_item_relevant"],
        "latest_item_any": meta["latest_item_any"],
        "latest_transit_relevant": meta["latest_transit_relevant"],
        "latest_transit_any": meta["latest_transit_any"],
        "transport_months": transport_months_for_office(business["code"]),
        "transport_file_count": len(transport.get("files", [])),
        "collection_months": collection_months_for_office(business["code"]),
        "collection_file_count": len(collection.get("files", [])),
        "delivery_months": delivery_months_for_office(business["code"]),
        "delivery_file_count": len(delivery.get("files", [])),
        "transport_note": "VCC2 đọc từ file Excel lái xe vận chuyển, tính tiền theo km/kg.",
        "collection_note": "Thu gom đọc trực tiếp từ Google Sheets và chỉ lấy dòng có mã tuyến/tên tuyến.",
        "delivery_note": "Phát đọc từ file XLSB cơ chế phát; sản lượng theo QUANTITY, lương theo các cột công thức cuối sheet CT.",
        "source_note": "Dữ liệu SQL áp dụng cho công đoạn đã có Database; các công đoạn còn lại dùng Excel hoặc chờ bổ sung.",
    }


def normalize_month_list(values) -> list[int]:
    months: list[int] = []
    for value in values or []:
        try:
            month = int(value)
        except (TypeError, ValueError):
            continue
        if 1 <= month <= 12 and month not in months:
            months.append(month)
    return sorted(months)


def data_status_row(
    office_code: str,
    office_name: str,
    process_name: str,
    source_type: str,
    available_months=None,
    row_count=None,
    last_loaded_at: str | None = None,
    status: str | None = None,
    message: str | None = None,
) -> dict:
    months = normalize_month_list(available_months)
    computed_status = status or ("OK" if months or (row_count and int(row_count) > 0) else "WARN")
    computed_message = message or ("Co du lieu" if computed_status == "OK" else "Chua thay du lieu")
    return {
        "office_code": str(office_code),
        "office_name": office_name,
        "process_name": process_name,
        "source_type": source_type,
        "available_months": months,
        "latest_month": months[-1] if months else None,
        "row_count": int(row_count) if row_count not in (None, "") else None,
        "last_loaded_at": last_loaded_at or None,
        "status": computed_status,
        "message": computed_message,
    }


def warehouse_status_rows(allowed_codes: list[str]) -> list[dict]:
    if not warehouse_ready():
        return []
    allowed = {str(code) for code in allowed_codes}
    df = run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT office_code, office_name, process_name, source_type, dataset_name, Thang, COUNT(*) AS row_count
        FROM (
            SELECT office_code, office_name, N'Khai thac' AS process_name, 'warehouse' AS source_type, 'ops.production_item' AS dataset_name, Thang
            FROM ops.production_item
            UNION ALL
            SELECT office_code, office_name, N'Qua giang' AS process_name, 'warehouse' AS source_type, 'ops.transit_service' AS dataset_name, Thang
            FROM ops.transit_service
            UNION ALL
            SELECT office_code, office_name, N'Phat' AS process_name, 'warehouse' AS source_type, 'ops.delivery_detail' AS dataset_name, Thang
            FROM ops.delivery_detail
            UNION ALL
            SELECT office_code, office_name, N'Phat SLP' AS process_name, 'warehouse' AS source_type, 'ops.delivery_slp_detail' AS dataset_name, Thang
            FROM ops.delivery_slp_detail
            UNION ALL
            SELECT office_code, office_name, process_name, 'warehouse' AS source_type, 'mart.process_wage_month' AS dataset_name, Thang
            FROM mart.process_wage_month
            UNION ALL
            SELECT office_code, office_name, N'Lao dong' AS process_name, 'warehouse' AS source_type, 'meta.labor_directory' AS dataset_name, NULL AS Thang
            FROM meta.labor_directory
        ) src
        GROUP BY office_code, office_name, process_name, source_type, dataset_name, Thang;
        """,
        ["office_code", "office_name", "process_name", "source_type", "dataset_name", "Thang", "row_count"],
        timeout=60,
    )
    if df.empty:
        return []

    audit = run_local_sql(
        WAREHOUSE_DB_NAME,
        """
        SELECT dataset_name, CONVERT(varchar(30), MAX(loaded_at), 126) AS loaded_at
        FROM meta.load_audit
        GROUP BY dataset_name;
        """,
        ["dataset_name", "loaded_at"],
        timeout=30,
    )
    audit_map = {}
    if not audit.empty:
        audit_map = {str(row["dataset_name"]): str(row["loaded_at"]) for _, row in audit.iterrows()}

    rows = []
    grouped = df.groupby(["office_code", "office_name", "process_name", "source_type", "dataset_name"], dropna=False)
    for (office_code, office_name, process_name, source_type, dataset_name), group in grouped:
        code = str(office_code)
        if code not in allowed:
            continue
        row_count = pd.to_numeric(group["row_count"], errors="coerce").fillna(0).sum()
        rows.append(
            data_status_row(
                code,
                str(office_name),
                str(process_name),
                str(source_type),
                group["Thang"].tolist(),
                int(row_count),
                audit_map.get(str(dataset_name)),
                "OK" if row_count else "WARN",
                "Warehouse co du lieu" if row_count else "Warehouse chua co dong du lieu",
            )
        )
    return rows


def fallback_data_status_rows(user: dict) -> list[dict]:
    rows = []
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    labor_payload = None
    warehouse_is_ready = warehouse_ready()
    for code in allowed:
        business = BUSINESS_OFFICES[code]
        office_name = business["name"]
        sql_code = business.get("sql_code")
        if sql_code and sql_code in OFFICES:
            try:
                months = months_for_office(OFFICES[sql_code])
                rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", months))
            except Exception as exc:
                rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", [], None, None, "ERROR", f"Loi kiem tra SQL: {str(exc)[:160]}"))
        else:
            rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", [], None, None, "WARN", "Buu cuc chua cau hinh SQL"))

        checks = [
            ("Van chuyen", "excel", transport_months_for_office),
            ("Thu gom", "google_sheet", collection_months_for_office),
            ("Phat", "warehouse" if warehouse_is_ready else "excel", delivery_months_for_office),
        ]
        for process_name, source_type, loader in checks:
            try:
                months = loader(code)
                rows.append(data_status_row(code, office_name, process_name, source_type, months))
            except Exception as exc:
                rows.append(data_status_row(code, office_name, process_name, source_type, [], None, None, "ERROR", f"Loi kiem tra nguon: {str(exc)[:160]}"))

        try:
            if labor_payload is None:
                labor_payload = cached_labor_directory()
            labor_rows = [row for row in labor_payload.get("rows", []) if str(row.get("office_code")) == code]
            rows.append(data_status_row(code, office_name, "Lao dong", "warehouse" if warehouse_is_ready else "excel", [], len(labor_rows), None, "OK" if labor_rows else "WARN", "Co danh muc lao dong" if labor_rows else "Chua thay danh muc lao dong"))
        except Exception as exc:
            rows.append(data_status_row(code, office_name, "Lao dong", "config", [], None, None, "ERROR", f"Loi kiem tra lao dong: {str(exc)[:160]}"))
    return rows


def build_data_status(user: dict) -> dict:
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    try:
        warehouse_rows = warehouse_status_rows(allowed)
    except Exception:
        warehouse_rows = []
    fallback_rows = fallback_data_status_rows(user)
    seen = {(row["office_code"], row["process_name"]) for row in warehouse_rows if row["status"] == "OK"}
    merged = warehouse_rows + [row for row in fallback_rows if (row["office_code"], row["process_name"]) not in seen]
    order = {code: index for index, code in enumerate(allowed)}
    merged.sort(key=lambda row: (order.get(row["office_code"], 999), row["process_name"]))
    return {"rows": merged}

def create_item_report(office: OfficeConfig, month: int) -> Path:
    start, end = month_window(month)
    item = fetch_item_detail(office, start, end)
    summary_by_shift = (
        item.groupby("Ca", as_index=False)["SoLuong"].sum().sort_values("Ca", key=lambda s: s.map(SHIFT_ORDER))
        if not item.empty
        else pd.DataFrame(columns=["Ca", "SoLuong"])
    )
    summary_by_type = (
        item.groupby("Loai", as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False)
        if not item.empty
        else pd.DataFrame(columns=["Loai", "SoLuong"])
    )
    info = pd.DataFrame(
        [["Bưu cục", office.name], ["Database", office.database], ["POS", office.pos_code], ["Kỳ", month_label(month)], ["Loại báo cáo", "Sản lượng theo ca"]],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"item_{office.code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        item.sort_values(["Nam", "Thang", "Ngay", "CaSort", "Loai"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="ChiTiet", index=False)
        summary_by_shift.to_excel(writer, sheet_name="TongHopTheoCa", index=False)
        summary_by_type.to_excel(writer, sheet_name="TongHopLoai", index=False)
    return temp_path


def create_transit_report(office: OfficeConfig, month: int) -> Path:
    start, end = month_window(month)
    transit = fetch_transit_service(office, start, end)
    routes = fetch_transit_route(office, start, end)
    summary_by_shift = (
        transit.groupby("Ca", as_index=False)[["SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]].sum().sort_values("Ca", key=lambda s: s.map(SHIFT_ORDER))
        if not transit.empty
        else pd.DataFrame(columns=["Ca", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"])
    )
    info = pd.DataFrame(
        [["Bưu cục", office.name], ["Database", office.database], ["POS", office.pos_code], ["Kỳ", month_label(month)], ["Loại báo cáo", "Quá giang"]],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"transit_{office.code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        transit.sort_values(["Nam", "Thang", "Ngay", "CaSort", "ServiceCode"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="TongHopDichVu", index=False)
        routes.sort_values(["Nam", "Thang", "Ngay", "CaSort", "FromPOSCode", "ToPOSCode"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="TongHopTuyen", index=False)
        summary_by_shift.to_excel(writer, sheet_name="TongHopTheoCa", index=False)
    return temp_path


def create_transport_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    data = transport_data(month, office_code=business["code"])
    summary, by_unit, by_route, by_driver = transport_breakdowns(data)
    info = pd.DataFrame(
        [
            ["Nguồn", "Thong ke VCC2"],
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Đơn giá km", TRANSPORT_RATE_PER_KM],
            ["Đơn giá kg", TRANSPORT_RATE_PER_KG],
            ["Tổng km", summary["total_km"]],
            ["Tổng kg", summary["total_weight_kg"]],
            ["Tiền km", summary["km_wage"]],
            ["Tiền kg", summary["weight_wage"]],
            ["Tổng tiền", summary["grand_total"]],
            ["Số đơn vị", summary["unit_count"]],
            ["Số đường thư", summary["route_count"]],
            ["Số lái xe", summary["driver_count"]],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"transport_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        data.sort_values(["DonVi", "TenTuyen", "TenLaiXe"]).to_excel(writer, sheet_name="ChiTiet", index=False)
        pd.DataFrame(by_unit).to_excel(writer, sheet_name="TongHopDonVi", index=False)
        pd.DataFrame(by_route).to_excel(writer, sheet_name="TongHopDuongThu", index=False)
        pd.DataFrame(by_driver).to_excel(writer, sheet_name="TongHopLaiXe", index=False)
    return temp_path


def create_delivery_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    payload = build_delivery(office_code, month)
    summary = payload.get("summary", {})
    info = pd.DataFrame(
        [
            ["Nguồn", "File XLSB cơ chế phát"],
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Sản lượng phát", summary.get("item_total", 0)],
            ["Khối lượng quy đổi (kg)", summary.get("total_weight_kg", 0)],
            ["Tiền lương phát", summary.get("total_wage", 0)],
            ["Số lao động", summary.get("employee_count", 0)],
            ["Số tuyến", summary.get("route_count", 0)],
            ["Số dòng điều chỉnh", summary.get("adjustment_count", 0)],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"delivery_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        pd.DataFrame(payload.get("by_service", [])).to_excel(writer, sheet_name="TongHopDichVu", index=False)
        pd.DataFrame(payload.get("by_route", [])).to_excel(writer, sheet_name="TongHopTuyen", index=False)
        pd.DataFrame(payload.get("by_employee", [])).to_excel(writer, sheet_name="TongHopBuuTa", index=False)
        pd.DataFrame(payload.get("details", [])).to_excel(writer, sheet_name="ChiTietPhat", index=False)
    return temp_path


def create_collection_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    summary_df, detail_df = collection_data(office_code, month)
    priced_detail_df = add_collection_wages(detail_df)
    route_detail_df = priced_detail_df[priced_detail_df.get("RowType", "").fillna("").eq("route")].copy() if not priced_detail_df.empty and "RowType" in priced_detail_df.columns else priced_detail_df.copy()
    total_wage = round(float(route_detail_df["TongTienCong"].sum()), 2) if not route_detail_df.empty and "TongTienCong" in route_detail_df.columns else 0.0
    total_items = int(round(float(route_detail_df["TongSanLuong"].sum()), 0)) if not route_detail_df.empty else 0
    total_under_2kg = int(round(float(route_detail_df["Den2kgTong"].sum()), 0)) if not route_detail_df.empty else 0
    total_over_2kg = int(round(float((route_detail_df["Tren2Den5kg"] + route_detail_df["Tren5Den10kg"] + route_detail_df["Tren10kg"]).sum()), 0)) if not route_detail_df.empty else 0
    info = pd.DataFrame(
        [
            ["Nguồn", "Google Sheets"],
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Tổng sản lượng", total_items],
            ["<=2kg", total_under_2kg],
            [">2kg", total_over_2kg],
            ["Tổng tiền công", total_wage],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"collection_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        summary_df.sort_values(["OfficeName", "TongSanLuong"], ascending=[True, False]).to_excel(writer, sheet_name="TongHopBuuCuc", index=False)
        route_detail_df.sort_values(["OfficeName", "TongSanLuong"], ascending=[True, False]).to_excel(writer, sheet_name="ChiTiet", index=False)
        route_detail_df.sort_values(["TongTienCong", "OfficeName", "EmployeeName"], ascending=[False, True, True]).to_excel(writer, sheet_name="TienCongThuGom", index=False)
    return temp_path


def create_payroll_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    payroll_payload = build_payroll_board([business["code"]], month, None, None)
    summary_rows = payroll_payload.get("summary_rows", [])
    detail_rows = payroll_payload.get("detail_rows", [])
    info = pd.DataFrame(
        [
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Số dòng tổng hợp", len(summary_rows)],
            ["Số dòng chi tiết", len(detail_rows)],
            ["Số lao động có dữ liệu", payroll_payload.get("employee_count", 0)],
            ["Tổng tiền lương", payroll_payload.get("grand_total", 0)],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"payroll_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="TongHopCongDoan", index=False)
        pd.DataFrame(detail_rows).to_excel(writer, sheet_name="ChiTietLaoDong", index=False)
    return temp_path


def create_payroll_v2_report(month: int, office_code: str) -> Path:
    payload = build_payroll_v2(office_code, month)
    summary = payload.get("summary", {})
    info = pd.DataFrame(
        [
            ["Bưu cục", payload.get("office_name", office_code)],
            ["Kỳ lương", month_label(month)],
            ["Tổng lao động danh mục", summary.get("total_labor", 0)],
            ["Lao động có phát sinh lương", summary.get("active_payroll_labor", 0)],
            ["Tổng tiền lương", summary.get("grand_total_wage", 0)],
            ["Lương chưa phân bổ cá nhân", summary.get("unallocated_total_wage", 0)],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    directory_df = pd.DataFrame(payload.get("labor_directory", []))
    if not directory_df.empty:
        directory_df = directory_df.rename(
            columns={
                "employee_code": "Mã nhân sự",
                "employee_name": "Tên người lao động",
                "office_name": "Bưu cục",
                "phone": "Di động",
                "job_title": "Chức danh",
                "contract_type": "Loại hợp đồng",
                "process_guess": "Công đoạn chuẩn",
                "is_unallocated": "Là dòng chưa phân bổ",
            }
        )[
            ["Mã nhân sự", "Tên người lao động", "Bưu cục", "Di động", "Chức danh", "Loại hợp đồng", "Công đoạn chuẩn", "Là dòng chưa phân bổ"]
        ]

    process_names = [row.get("name", "") for row in payload.get("process_catalog", [])]
    payroll_export_rows = []
    for row in payload.get("payroll_rows", []):
        export_row = {
            "Mã nhân sự": row.get("employee_code", ""),
            "Tên người lao động": row.get("employee_name", ""),
            "Bưu cục": row.get("office_name", ""),
            "Di động": row.get("phone", ""),
            "Chức danh": row.get("job_title", ""),
            "Loại hợp đồng": row.get("contract_type", ""),
            "Công đoạn chuẩn": row.get("process_guess", ""),
        }
        for process_name in process_names:
            process_summary = row.get("process_summary", {}).get(process_name, {})
            export_row[f"{process_name} - Sản lượng"] = process_summary.get("output_count", 0)
            export_row[f"{process_name} - Kg"] = process_summary.get("total_weight_kg", 0)
            export_row[f"{process_name} - Chuyến"] = process_summary.get("total_trips", 0)
            export_row[f"{process_name} - Tiền lương"] = process_summary.get("wage", 0)
        export_row["Tổng tiền lương"] = row.get("total_wage", 0)
        export_row["Tổng lương kỳ trước"] = row.get("previous_total_wage", 0)
        export_row["Chênh lệch"] = row.get("delta_wage", 0)
        export_row["Tỷ lệ chênh lệch (%)"] = row.get("delta_pct", 0)
        export_row["Giải thích"] = row.get("explanation", "")
        payroll_export_rows.append(export_row)
    payroll_df = pd.DataFrame(payroll_export_rows)

    variance_df = pd.DataFrame(payload.get("variance_rows", [])).rename(
        columns={
            "employee_code": "Mã nhân sự",
            "employee_name": "Tên người lao động",
            "office_name": "Bưu cục",
            "process_guess": "Công đoạn chuẩn",
            "total_wage": "Tổng lương tháng này",
            "previous_total_wage": "Tổng lương tháng trước",
            "delta_wage": "Chênh lệch",
            "delta_pct": "Tỷ lệ chênh lệch (%)",
            "explanation": "Nguyên nhân",
            "is_unallocated": "Là dòng chưa phân bổ",
        }
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"payroll_v2_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="Tổng quan", index=False)
        directory_df.to_excel(writer, sheet_name="Danh mục lao động", index=False)
        payroll_df.to_excel(writer, sheet_name="Bảng lương lao động", index=False)
        variance_df.to_excel(writer, sheet_name="Biến động lương", index=False)
    return temp_path


def create_employee_payslip_report(month: int, office_code: str, employee_key: str) -> Path:
    payload = build_payroll_v2(office_code, month, employee_key=employee_key)
    payslip = payload.get("selected_payslip") or {}
    if not payslip:
        raise HTTPException(status_code=404, detail="Khong tim thay phieu luong lao dong")

    handle = tempfile.NamedTemporaryFile(prefix=f"phieu_luong_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Phiếu lương"

    thin = Side(style="thin", color="6B7280")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    title_font = Font(name="Times New Roman", size=14, bold=True)
    normal_font = Font(name="Times New Roman", size=12)
    bold_font = Font(name="Times New Roman", size=12, bold=True)
    header_fill = PatternFill("solid", fgColor="EAF2FF")
    total_fill = PatternFill("solid", fgColor="FFF3D6")

    def write_cell(row: int, col: int, value, font=normal_font, fill=None, align="left"):
        cell = ws.cell(row=row, column=col, value=value)
        cell.font = font
        cell.border = border
        cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
        if fill:
            cell.fill = fill
        return cell

    for col in range(1, 9):
        ws.column_dimensions[get_column_letter(col)].width = [8, 22, 18, 16, 18, 18, 18, 28][col - 1]

    ws.merge_cells("A1:H1")
    write_cell(1, 1, "Bưu điện thành phố Huế", bold_font)
    ws.merge_cells("A2:H2")
    write_cell(2, 1, "Địa chỉ: 08 Hoàng Hoa Thám, Phường Thuận Hóa, TP Huế", normal_font)
    ws.merge_cells("A3:H3")
    write_cell(3, 1, "PHIẾU LƯƠNG", title_font, align="center")
    ws.merge_cells("A4:H4")
    write_cell(4, 1, f"Ngày in phiếu lương: {CURRENT_DATE.strftime('%d/%m/%Y')}    Kỳ lương: {month_label(month)}", normal_font)

    info_rows = [
        ("Mã nhân viên", payslip.get("employee_code", ""), "Lương đóng BHBB", ""),
        ("Họ và tên", payslip.get("employee_name", ""), "Ngày công đi làm", ""),
        ("Chức danh", payslip.get("job_title", ""), "Ngày công chuẩn", ""),
        ("Bưu cục", payload.get("office_name", office_code), "Loại hợp đồng", payslip.get("contract_type", "")),
    ]
    start = 5
    for idx, (left_label, left_value, right_label, right_value) in enumerate(info_rows, start=start):
        write_cell(idx, 1, left_label, bold_font, header_fill)
        write_cell(idx, 2, left_value)
        write_cell(idx, 3, "")
        write_cell(idx, 4, "")
        write_cell(idx, 5, right_label, bold_font, header_fill)
        write_cell(idx, 6, right_value)
        write_cell(idx, 7, "")
        write_cell(idx, 8, "")

    row_idx = start + len(info_rows) + 1
    ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=4)
    write_cell(row_idx, 1, "Các khoản thu nhập", bold_font, header_fill, align="center")
    ws.merge_cells(start_row=row_idx, start_column=5, end_row=row_idx, end_column=8)
    write_cell(row_idx, 5, "Các khoản trừ vào lương", bold_font, header_fill, align="center")

    row_idx += 1
    for col, label in enumerate(["STT", "Công đoạn", "Sản lượng/Kg/Chuyến", "Thành tiền", "STT", "Khoản trừ", "Tỷ lệ", "Số tiền"], start=1):
        write_cell(row_idx, col, label, bold_font, header_fill, align="center")

    income_rows = [row for row in payslip.get("process_rows", []) if float(row.get("wage", 0) or 0) > 0]
    if not income_rows:
        income_rows = [{"process_name": "Chưa phát sinh tiền lương", "output_count": 0, "total_weight_kg": 0, "total_trips": 0, "wage": 0}]

    deduction_rows = [
        ("1", "Bảo hiểm bắt buộc", "", ""),
        ("1.1", "Bảo hiểm xã hội", "8%", ""),
        ("1.2", "Bảo hiểm y tế", "1,5%", ""),
        ("1.3", "Bảo hiểm thất nghiệp", "1%", ""),
        ("2", "Thuế thu nhập cá nhân", "", ""),
        ("3", "Tạm ứng", "", ""),
        ("4", "Khác", "", ""),
    ]
    detail_start = row_idx + 1
    max_rows = max(len(income_rows), len(deduction_rows))
    for offset in range(max_rows):
        row_idx = detail_start + offset
        income = income_rows[offset] if offset < len(income_rows) else {}
        metric_bits = []
        if int(income.get("output_count", 0) or 0):
            metric_bits.append(f"{int(income.get('output_count', 0) or 0):,} SL")
        if float(income.get("total_weight_kg", 0) or 0):
            metric_bits.append(f"{float(income.get('total_weight_kg', 0) or 0):,.3f} kg")
        if int(income.get("total_trips", 0) or 0):
            metric_bits.append(f"{int(income.get('total_trips', 0) or 0):,} chuyến")
        deduction = deduction_rows[offset] if offset < len(deduction_rows) else ("", "", "", "")
        write_cell(row_idx, 1, offset + 1 if income else "")
        write_cell(row_idx, 2, income.get("process_name", ""))
        write_cell(row_idx, 3, " / ".join(metric_bits))
        write_cell(row_idx, 4, float(income.get("wage", 0) or 0))
        write_cell(row_idx, 5, deduction[0])
        write_cell(row_idx, 6, deduction[1])
        write_cell(row_idx, 7, deduction[2])
        write_cell(row_idx, 8, deduction[3])

    total_row = detail_start + max_rows
    total_wage = float(payslip.get("total_wage", 0) or 0)
    write_cell(total_row, 1, "Tổng cộng", bold_font, total_fill)
    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=3)
    write_cell(total_row, 4, total_wage, bold_font, total_fill)
    write_cell(total_row, 5, "Tổng cộng", bold_font, total_fill)
    ws.merge_cells(start_row=total_row, start_column=5, end_row=total_row, end_column=7)
    write_cell(total_row, 8, 0, bold_font, total_fill)

    net_row = total_row + 1
    ws.merge_cells(start_row=net_row, start_column=1, end_row=net_row, end_column=3)
    write_cell(net_row, 1, "Tổng số tiền lương thực nhận", bold_font, total_fill)
    ws.merge_cells(start_row=net_row, start_column=4, end_row=net_row, end_column=8)
    write_cell(net_row, 4, total_wage, bold_font, total_fill)

    words_row = net_row + 1
    ws.merge_cells(start_row=words_row, start_column=1, end_row=words_row, end_column=8)
    write_cell(words_row, 1, "Bằng chữ:", normal_font)

    sign_row = words_row + 2
    ws.merge_cells(start_row=sign_row, start_column=1, end_row=sign_row, end_column=4)
    write_cell(sign_row, 1, "Người lập phiếu", bold_font, align="center")
    ws.merge_cells(start_row=sign_row, start_column=5, end_row=sign_row, end_column=8)
    write_cell(sign_row, 5, "Người nhận tiền", bold_font, align="center")
    ws.merge_cells(start_row=sign_row + 1, start_column=1, end_row=sign_row + 1, end_column=4)
    write_cell(sign_row + 1, 1, "Ký và ghi rõ họ tên", normal_font, align="center")
    ws.merge_cells(start_row=sign_row + 1, start_column=5, end_row=sign_row + 1, end_column=8)
    write_cell(sign_row + 1, 5, "Ký và ghi rõ họ tên", normal_font, align="center")

    for row in ws.iter_rows(min_row=1, max_row=sign_row + 1, min_col=1, max_col=8):
        for cell in row:
            cell.border = border
    ws.freeze_panes = "A10"
    wb.save(temp_path)
    return temp_path


def create_bundle_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    office = OFFICES[sql_code] if sql_code and sql_code in OFFICES else None
    info_rows = [
        ["Bưu cục", business["name"]],
        ["Kỳ báo cáo", month_label(month)],
    ]

    handle = tempfile.NamedTemporaryFile(prefix=f"bundle_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        if office:
            item = fetch_item_detail(office, *month_window(month))
            transit = fetch_transit_service(office, *month_window(month))
            if not item.empty:
                info_rows.append(["Khai thác", int(item["SoLuong"].sum())])
                item.sort_values(["Nam", "Thang", "Ngay", "CaSort", "Loai"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="Khai thác", index=False)
            if not transit.empty:
                info_rows.append(["Quá giang", int(transit["SoTui"].sum())])
                transit.sort_values(["Nam", "Thang", "Ngay", "CaSort", "ServiceCode"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="Quá giang", index=False)

        transport_df = transport_data(month, office_code=business["code"])
        if not transport_df.empty:
            info_rows.append(["Vận chuyển", int(transport_df["SoChuyen"].sum())])
            transport_df.sort_values(["DonVi", "TenTuyen", "TenLaiXe"]).to_excel(writer, sheet_name="Vận chuyển", index=False)

        _, collection_detail = collection_data(business["code"], month)
        if not collection_detail.empty:
            collection_priced = add_collection_wages(collection_detail)
            collection_priced.sort_values(["OfficeName", "TongSanLuong"], ascending=[True, False]).to_excel(writer, sheet_name="Thu gom", index=False)
            info_rows.append(["Thu gom", int(round(float(collection_priced.get("TongSanLuong", pd.Series(dtype=float)).sum()), 0))])

        delivery_payload = build_delivery(business["code"], month)
        if delivery_payload.get("by_employee"):
            pd.DataFrame(delivery_payload.get("by_employee", [])).to_excel(writer, sheet_name="Phat", index=False)
            info_rows.append(["Phát", int(delivery_payload.get("summary", {}).get("item_total", 0) or 0)])

        payroll_v2 = build_payroll_v2(business["code"], month)
        payroll_rows = payroll_v2.get("payroll_rows", [])
        if payroll_rows:
            payroll_df = pd.DataFrame(
                [
                    {
                        "Mã HRM": row.get("employee_code", ""),
                        "Tên lao động": row.get("employee_name", ""),
                        "Bưu cục": row.get("office_name", ""),
                        "Chức danh": row.get("job_title", ""),
                        "Công đoạn chuẩn": row.get("process_guess", ""),
                        "Tổng lương": row.get("total_wage", 0),
                        "Lương kỳ trước": row.get("previous_total_wage", 0),
                        "Chênh lệch": row.get("delta_wage", 0),
                        "Giải thích": row.get("explanation", ""),
                    }
                    for row in payroll_rows
                ]
            )
            payroll_df.to_excel(writer, sheet_name="Tiền lương", index=False)
            info_rows.append(["Tiền lương", payroll_v2.get("summary", {}).get("grand_total_wage", 0)])

        labor_payload = build_labor_directory(business["code"])
        labor_rows = labor_payload.get("rows", [])
        if labor_rows:
            pd.DataFrame(
                [
                    {
                        "Tên BCVH": row.get("office_name", ""),
                        "Mã HRM": row.get("employee_code", ""),
                        "Tên lao động": row.get("employee_name", ""),
                        "Số điện thoại": clean_phone_text(row.get("phone", "")),
                        "Chức danh": row.get("job_title", ""),
                    }
                    for row in labor_rows
                ]
            ).to_excel(writer, sheet_name="Lao động", index=False)
            info_rows.append(["Lao động", len(labor_rows)])

        pd.DataFrame(info_rows, columns=["Chỉ tiêu", "Giá trị"]).to_excel(writer, sheet_name="Tổng hợp", index=False)

    return temp_path


app = FastAPI(title="Web app san luong theo ca", default_response_class=JSONResponse)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.state.sessions = {}


def health_status(items: list[dict]) -> str:
    statuses = {item.get("status") for item in items}
    if "ERROR" in statuses:
        return "ERROR"
    if "WARN" in statuses:
        return "WARN"
    return "OK"


def status_item(name: str, ok: bool, warn_if_missing: bool = True) -> dict:
    if ok:
        return {"name": name, "status": "OK"}
    return {"name": name, "status": "WARN" if warn_if_missing else "ERROR"}


def safe_exists(path: Path) -> bool:
    try:
        return path.exists()
    except OSError:
        return False


@app.get("/api/health")
def api_health() -> dict:
    return {
        "status": "OK",
        "message": "Application is running",
        "app": "VNPost Dieu hanh san luong",
        "env": env_text("APP_ENV", "local"),
        "date": CURRENT_DATE.isoformat(),
    }


@app.get("/api/health/config")
def api_health_config() -> dict:
    items = [
        status_item("APP_ENV", env_configured("APP_ENV")),
        status_item("APP_HOST", env_configured("APP_HOST")),
        status_item("APP_PORT", env_configured("APP_PORT")),
        status_item("APP_COOKIE_SECURE", env_configured("APP_COOKIE_SECURE")),
        status_item("SQLCMD_PATH_OR_PATH", bool(resolve_sqlcmd_command())),
        status_item("DEFAULT_SQL_SERVER", env_configured("DEFAULT_SQL_SERVER") or env_configured("SQL_SERVER")),
        status_item("DEFAULT_SQL_USERNAME", env_configured("DEFAULT_SQL_USERNAME") or env_configured("SQL_USERNAME")),
        status_item("DEFAULT_SQL_PASSWORD", env_configured("DEFAULT_SQL_PASSWORD") or env_configured("SQL_PASSWORD")),
        status_item("WAREHOUSE_DB_NAME", env_configured("WAREHOUSE_DB_NAME")),
        status_item("USE_WAREHOUSE_DB", env_configured("USE_WAREHOUSE_DB")),
        status_item("COLLECTION_GOOGLE_SHEET_ID", env_configured("COLLECTION_GOOGLE_SHEET_ID")),
        status_item("COLLECTION_GOOGLE_GID", env_configured("COLLECTION_GOOGLE_GID")),
    ]
    return {
        "status": health_status(items),
        "message": "Configuration presence check completed",
        "items": items,
        "notes": ["Secret values are intentionally not returned."],
    }


@app.get("/api/health/files")
def api_health_files() -> dict:
    items = [
        status_item("static/index.html", safe_exists(STATIC_DIR / "index.html"), warn_if_missing=False),
        status_item("static/khl.html", safe_exists(STATIC_DIR / "khl.html")),
        status_item("webapp/config.json", safe_exists(CONFIG_FILE)),
        status_item("KHL_FILE_PATH", safe_exists(KHL_DEFAULT_FILE)),
        status_item("PRICING_FILE", safe_exists(PRICING_FILE)),
        status_item("LABOR_FILE", safe_exists(LABOR_FILE)),
        status_item("TRANSPORT_DATA_DIR", safe_exists(TRANSPORT_DATA_DIR)),
        status_item("DELIVERY_DATA_DIR", safe_exists(DELIVERY_DATA_DIR)),
        status_item("COLLECTION_DATA_DIR", safe_exists(COLLECTION_DATA_DIR)),
    ]
    return {
        "status": health_status(items),
        "message": "Runtime file presence check completed",
        "items": items,
        "notes": ["Only file presence is returned; paths and data contents are hidden."],
    }


@app.get("/api/health/warehouse")
def api_health_warehouse() -> dict:
    if not USE_WAREHOUSE_DB:
        return {"status": "WARN", "message": "Warehouse is disabled", "items": [{"name": "warehouse", "status": "WARN"}]}
    try:
        ready = warehouse_ready()
    except Exception:
        return {"status": "ERROR", "message": "Warehouse check failed", "items": [{"name": "warehouse", "status": "ERROR"}]}
    return {
        "status": "OK" if ready else "WARN",
        "message": "Warehouse is ready" if ready else "Warehouse is not ready",
        "items": [{"name": "warehouse", "status": "OK" if ready else "WARN"}],
    }


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@app.post("/api/login")
def api_login(payload: LoginPayload) -> JSONResponse:
    matched_user = next(
        (
            user
            for user in get_auth_users()
            if payload.username == user.get("username") and verify_password(payload.password, user)
        ),
        None,
    )
    if not matched_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sai tài khoản hoặc mật khẩu")

    token = secrets.token_urlsafe(24)
    session_user = {
        "username": matched_user.get("username"),
        "allowed_offices": matched_user.get("allowed_offices", []),
        "default_office": matched_user.get("default_office"),
        "is_admin": matched_user.get("username") == "admin",
    }
    app.state.sessions[token] = session_user
    response = JSONResponse({"ok": True, "username": session_user["username"]})
    response.set_cookie(key="auth_token", value=token, httponly=True, secure=APP_COOKIE_SECURE, samesite="lax", max_age=60 * 60 * 12)
    return response


@app.post("/api/logout")
def api_logout(auth_token: Annotated[str | None, Cookie()] = None) -> JSONResponse:
    if auth_token:
        app.state.sessions.pop(auth_token, None)
    response = JSONResponse({"ok": True})
    response.delete_cookie("auth_token")
    return response


@app.get("/api/session")
def api_session(user: dict = Depends(require_auth)) -> dict:
    return {
        "authenticated": True,
        "username": user["username"],
        "is_admin": is_admin_user(user),
        "offices": public_offices_for_user(user),
        "default_office": user.get("default_office") or (user.get("allowed_offices") or ["530100"])[0],
    }


@app.get("/api/filters")
def api_filters(
    office: str | None = Query(default=None),
    module: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    months = available_months_for_module(business["code"], module)
    sql_available = bool(business.get("sql_code"))
    return {
        "office": business["code"],
        "office_name": business["name"],
        "months": months,
        "preferred_month": CURRENT_DATE.month if CURRENT_DATE.month in months else (months[-1] if months else None),
        "days_by_month": days_by_month_for_module(business["code"], module),
        "shifts": [{"code": code, "label": label} for code, label in SHIFT_LABELS.items()] if sql_available and module in {None, "overview", "production", "transit", "today", "wages", "downloads", "data"} else [],
        "offices": public_offices_for_user(user),
    }


@app.get("/api/overview")
def api_overview(office: str | None = Query(default=None), month: int | None = Query(default=None, ge=1, le=12), user: dict = Depends(require_auth)) -> dict:
    return build_overview(resolve_user_office(user, office), normalize_month(month))


@app.get("/api/daily")
def api_daily(office: str | None = Query(default=None), month: int | None = Query(default=None, ge=1, le=12), user: dict = Depends(require_auth)) -> list[dict]:
    return build_daily(resolve_user_office(user, office), normalize_month(month))


@app.get("/api/summary")
def api_summary(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    return build_summary(resolve_user_office(user, office), normalize_month(month), day, normalize_shift(shift))


@app.get("/api/mix")
def api_mix(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    return build_mix(resolve_user_office(user, office), normalize_month(month), day, normalize_shift(shift))


@app.get("/api/routes")
def api_routes(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> list[dict]:
    return build_routes(resolve_user_office(user, office), normalize_month(month), day, normalize_shift(shift))


@app.get("/api/monthly-comparison")
def api_monthly_comparison(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> list[dict]:
    return build_monthly_comparison(resolve_user_office(user, office))


@app.get("/api/today")
def api_today(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    business = resolve_user_business_office(user, office)
    sql_code = business.get("sql_code")
    if not sql_code or sql_code not in OFFICES:
        return {
            "office_name": business["name"],
            "date_label": CURRENT_DATE.strftime("%d/%m/%Y"),
            "item_total": 0,
            "transit_bags": 0,
            "transit_items": 0,
            "latest_item_relevant": "",
            "latest_item_any": "",
            "latest_transit_relevant": "",
            "latest_transit_any": "",
            "shifts": [],
            "warning": f"{business['name']} chưa có Database cho công đoạn hôm nay",
        }
    return build_today(OFFICES[sql_code])


@app.get("/api/transport")
def api_transport(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    return build_transport(business["code"], normalize_month(month))


@app.get("/api/collection")
def api_collection(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    return build_collection(business["code"], normalize_month(month))


@app.get("/api/labor-directory")
def api_labor_directory(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    business = resolve_user_business_office(user, office)
    return build_labor_directory(business["code"])


@app.get("/api/downloads")
def api_downloads(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> list[dict]:
    business = resolve_user_business_office(user, office)
    return build_downloads(business["code"])


@app.get("/api/download-report")
def api_download_report(
    office: str | None = Query(default=None),
    kind: str = Query(...),
    month: int = Query(..., ge=1, le=12),
    user: dict = Depends(require_auth),
) -> FileResponse:
    business = resolve_user_business_office(user, office)
    report_month = normalize_month(month)
    if kind not in {"item", "transit", "transport", "collection", "delivery", "payroll", "payroll_v2", "bundle"}:
        raise HTTPException(status_code=400, detail="kind không hợp lệ")

    if kind == "bundle":
        file_path = create_bundle_report(report_month, business["code"])
        filename = f"bao_cao_tong_hop_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    elif kind == "item":
        _, office_config = resolve_user_sql_office(user, business["code"], "báo cáo sản lượng")
        file_path = create_item_report(office_config, report_month)
        filename = f"san_luong_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    elif kind == "transit":
        _, office_config = resolve_user_sql_office(user, business["code"], "báo cáo quá giang")
        file_path = create_transit_report(office_config, report_month)
        filename = f"qua_giang_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    elif kind == "collection":
        file_path = create_collection_report(report_month, business["code"])
        filename = f"thu_gom_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    elif kind == "delivery":
        file_path = create_delivery_report(report_month, business["code"])
        filename = f"phat_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    elif kind == "payroll":
        file_path = create_payroll_report(report_month, business["code"])
        filename = f"bang_luong_cong_doan_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    elif kind == "payroll_v2":
        file_path = create_payroll_v2_report(report_month, business["code"])
        filename = f"bang_luong_lao_dong_v2_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"
    else:
        file_path = create_transport_report(report_month, business["code"])
        filename = f"van_chuyen_vcc2_{business['code']}_{report_month:02d}_{CURRENT_YEAR}.xlsx"

    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )


@app.get("/api/download-payslip")
def api_download_payslip(
    office: str | None = Query(default=None),
    month: int = Query(..., ge=1, le=12),
    employee_key: str = Query(...),
    user: dict = Depends(require_auth),
) -> FileResponse:
    business = resolve_user_business_office(user, office)
    report_month = normalize_month(month)
    file_path = create_employee_payslip_report(report_month, business["code"], employee_key)
    safe_name = re.sub(r"[^a-zA-Z0-9_\\-]+", "_", employee_key)[:80]
    filename = f"phieu_luong_{business['code']}_{report_month:02d}_{CURRENT_YEAR}_{safe_name}.xlsx"
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )


@app.get("/api/system-info")
def api_system_info(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    business = resolve_user_business_office(user, office)
    return build_system_info(business["code"])


@app.get("/api/data-status")
def api_data_status(user: dict = Depends(require_auth)) -> dict:
    return build_data_status(user)


@app.get("/api/delivery")
def api_delivery(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    return build_delivery(business["code"], normalize_month(month))


@app.get("/api/wages")
def api_wages(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    compare: bool = Query(default=False),
    employee_key: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    # If compare=true, compute for all offices the user can access (or a single office if only one is available).
    shift_norm = normalize_shift(shift)
    month_norm = normalize_month(month)
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    selected_office = resolve_user_business_office(user, office)
    target_codes = [selected_office["code"]]
    if compare:
        target_codes = allowed or [selected_office["code"]]

    scope = [month_label(month_norm) if month_norm else "Tất cả tháng", f"Ngày {day}" if day else "Toàn tháng", SHIFT_LABELS.get(shift_norm, "Tất cả ca")]
    office_rows = []
    for code in target_codes:
        business = BUSINESS_OFFICES.get(code)
        if not business:
            continue
        sql_code = business.get("sql_code")
        if sql_code and sql_code in OFFICES:
            office_rows.append(build_wages_for_office(OFFICES[sql_code], month_norm, day, shift_norm))
        else:
            office_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "error": f"{business['name']} chưa có Database cho công đoạn tiền lương",
                    "totals": {"grand_total": 0, "items_wage": 0, "transit_wage": 0, "transit_weight_kg": 0, "items_count": 0, "transit_bags": 0},
                    "by_shift": [],
                    "by_day": [],
                }
            )
    payroll_board = build_payroll_board(target_codes, month_norm, day, shift_norm)
    payroll_v2 = build_payroll_v2(selected_office["code"], month_norm, employee_key=employee_key)
    return {
        "scope_label": " / ".join(scope),
        "selected_office": selected_office["code"],
        "currency": "VND",
        "offices": office_rows,
        "payroll_summary": payroll_board["summary_rows"],
        "payroll_rows": payroll_board["detail_rows"],
        "payroll_employee_count": payroll_board["employee_count"],
        "payroll_grand_total": payroll_board["grand_total"],
        "payroll_v2": payroll_v2,
    }


@app.get("/api/users")
def api_users(user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    return {
        "users": [sanitize_user_record(item) for item in get_auth_users()],
        "offices": [{"code": meta["code"], "name": meta["name"]} for meta in BUSINESS_OFFICES.values()],
    }


@app.post("/api/users")
def api_create_user(payload: UserUpsertPayload, user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    users = get_auth_users()
    if any(item.get("username") == payload.username for item in users):
        raise HTTPException(status_code=400, detail="Username da ton tai")
    if not payload.password:
        raise HTTPException(status_code=400, detail="Can nhap mat khau")
    allowed = [code for code in payload.allowed_offices if code in BUSINESS_OFFICES]
    if not allowed:
        raise HTTPException(status_code=400, detail="Can chon it nhat 1 buu cuc")
    if payload.default_office not in allowed:
        raise HTTPException(status_code=400, detail="Buu cuc mac dinh phai nam trong danh sach duoc phep")
    users.append(
        {
            "username": payload.username.strip(),
            "password_hash": hash_password(payload.password),
            "allowed_offices": allowed,
            "default_office": payload.default_office,
        }
    )
    save_auth_users(users)
    return {"ok": True}


@app.put("/api/users/{username}")
def api_update_user(username: str, payload: UserUpsertPayload, user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    users = get_auth_users()
    target = next((item for item in users if item.get("username") == username), None)
    if not target:
        raise HTTPException(status_code=404, detail="Khong tim thay user")
    allowed = [code for code in payload.allowed_offices if code in BUSINESS_OFFICES]
    if not allowed:
        raise HTTPException(status_code=400, detail="Can chon it nhat 1 buu cuc")
    if payload.default_office not in allowed:
        raise HTTPException(status_code=400, detail="Buu cuc mac dinh phai nam trong danh sach duoc phep")
    if username == "admin" and set(allowed) != set(BUSINESS_OFFICES.keys()):
        raise HTTPException(status_code=400, detail="Khong duoc thu hep quyen cua admin")
    target["allowed_offices"] = allowed
    target["default_office"] = payload.default_office
    if payload.password:
        target["password_hash"] = hash_password(payload.password)
        target.pop("password", None)
    save_auth_users(users)
    return {"ok": True}


@app.delete("/api/users/{username}")
def api_delete_user(username: str, user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    if username == "admin":
        raise HTTPException(status_code=400, detail="Khong duoc xoa tai khoan admin")
    users = get_auth_users()
    new_users = [item for item in users if item.get("username") != username]
    if len(new_users) == len(users):
        raise HTTPException(status_code=404, detail="Khong tim thay user")
    save_auth_users(new_users)
    return {"ok": True}


@app.get("/khl", response_class=HTMLResponse)
def khl_page(user: dict = Depends(require_auth)) -> HTMLResponse:
    _ = user
    html_path = STATIC_DIR / "khl.html"
    if not html_path.exists():
        raise HTTPException(status_code=500, detail="Missing static/khl.html")
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@app.get("/api/khl/summary")
def api_khl_summary(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    df = _khl_normalize(load_khl_dataframe(file_path))

    total = int(len(df))
    delivered = int(df["_is_delivered"].sum())
    delivered_rate = (delivered / total) if total else 0.0

    status_counts = df["_final_result"].value_counts(dropna=False).to_dict()
    bcvh_health = df["Tình trạng BCVH"].value_counts(dropna=False).to_dict() if "Tình trạng BCVH" in df.columns else {}

    j3_available = int(df["_j3_ok"].notna().sum())
    j3_ok = int(df["_j3_ok"].fillna(False).sum()) if j3_available else 0
    j3_rate = (j3_ok / j3_available) if j3_available else None

    avg_days = float(df["Ngày (J+3)"].mean()) if "Ngày (J+3)" in df.columns else None
    avg_hours = float(df["Toàn trình (h)\nJ+3"].mean()) if "Toàn trình (h)\nJ+3" in df.columns else None

    return {
        "file": str(_khl_file_path(file_path)),
        "total": total,
        "delivered": delivered,
        "delivered_rate": delivered_rate,
        "status_counts": status_counts,
        "bcvh_health_counts": bcvh_health,
        "j3_available": j3_available,
        "j3_ok": j3_ok,
        "j3_rate": j3_rate,
        "avg_days_j3": avg_days,
        "avg_hours_j3": avg_hours,
    }


@app.get("/api/khl/by-province")
def api_khl_by_province(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    df = _khl_normalize(load_khl_dataframe(file_path))
    if "Tỉnh" not in df.columns:
        return {"rows": []}

    rows = []
    for key, grp in df.groupby("Tỉnh", dropna=False):
        total = int(len(grp))
        delivered = int(grp["_is_delivered"].sum())
        j3_avail = int(grp["_j3_ok"].notna().sum())
        j3_ok = int(grp["_j3_ok"].fillna(False).sum()) if j3_avail else 0
        rows.append(
            {
                "province": key or "(Blank)",
                "total": total,
                "delivered": delivered,
                "delivered_rate": (delivered / total) if total else 0.0,
                "j3_available": j3_avail,
                "j3_ok": j3_ok,
                "j3_rate": (j3_ok / j3_avail) if j3_avail else None,
                "avg_days_j3": float(grp["Ngày (J+3)"].mean()) if "Ngày (J+3)" in grp.columns else None,
            }
        )

    rows.sort(key=lambda r: (-(r["total"] or 0), r["province"]))
    return {"rows": rows}


@app.get("/api/khl/by-bcvh")
def api_khl_by_bcvh(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    df = _khl_normalize(load_khl_dataframe(file_path))
    label_col = "BCVH" if "BCVH" in df.columns else ("Mã BCVH" if "Mã BCVH" in df.columns else None)
    if not label_col:
        return {"rows": []}

    rows = []
    for key, grp in df.groupby(label_col, dropna=False):
        total = int(len(grp))
        delivered = int(grp["_is_delivered"].sum())
        health = ""
        if "Tình trạng BCVH" in grp.columns and total:
            try:
                health = grp["Tình trạng BCVH"].mode().iloc[0]
            except Exception:
                health = ""
        rows.append(
            {
                "bcvh": key or "(Blank)",
                "total": total,
                "delivered": delivered,
                "delivered_rate": (delivered / total) if total else 0.0,
                "health": health,
                "avg_days_j3": float(grp["Ngày (J+3)"].mean()) if "Ngày (J+3)" in grp.columns else None,
            }
        )

    rows.sort(key=lambda r: (-(r["total"] or 0), r["bcvh"]))
    return {"rows": rows}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "date": CURRENT_DATE.isoformat(), "offices": list(BUSINESS_OFFICES.keys())}

