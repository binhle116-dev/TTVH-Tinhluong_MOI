from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import require_auth
from ..config import (
    COLLECTION_DATA_DIR,
    CONFIG_FILE,
    DELIVERY_DATA_DIR,
    KHL_DEFAULT_FILE,
    LABOR_FILE,
    PRICING_FILE,
    STATIC_DIR,
    TRANSPORT_DATA_DIR,
    USE_WAREHOUSE_DB,
    env_configured,
    env_text,
)


router = APIRouter()

_current_date_provider: Callable[[], date] | None = None
_resolve_sqlcmd_command: Callable[[], str | None] | None = None
_warehouse_ready: Callable[[], bool] | None = None
_business_office_codes: Callable[[], list[str]] | None = None
_resolve_user_business_office: Callable[[dict, str | None], dict] | None = None
_build_system_info: Callable[[str], dict] | None = None
_build_data_status: Callable[[dict], dict] | None = None


def register_system_dependencies(
    *,
    current_date_provider: Callable[[], date],
    resolve_sqlcmd_command: Callable[[], str | None],
    warehouse_ready: Callable[[], bool],
    business_office_codes: Callable[[], list[str]],
    resolve_user_business_office: Callable[[dict, str | None], dict],
    build_system_info: Callable[[str], dict],
    build_data_status: Callable[[dict], dict],
) -> None:
    global _current_date_provider
    global _resolve_sqlcmd_command
    global _warehouse_ready
    global _business_office_codes
    global _resolve_user_business_office
    global _build_system_info
    global _build_data_status

    _current_date_provider = current_date_provider
    _resolve_sqlcmd_command = resolve_sqlcmd_command
    _warehouse_ready = warehouse_ready
    _business_office_codes = business_office_codes
    _resolve_user_business_office = resolve_user_business_office
    _build_system_info = build_system_info
    _build_data_status = build_data_status


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"System router dependency is not configured: {name}")
    return value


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


@router.get("/api/health")
def api_health() -> dict:
    current_date = _require_dependency(_current_date_provider, "current_date_provider")()
    return {
        "status": "OK",
        "message": "Application is running",
        "app": "VNPost Dieu hanh san luong",
        "env": env_text("APP_ENV", "local"),
        "date": current_date.isoformat(),
    }


@router.get("/health")
def health() -> dict:
    current_date = _require_dependency(_current_date_provider, "current_date_provider")()
    office_codes = _require_dependency(_business_office_codes, "business_office_codes")()
    return {"status": "ok", "date": current_date.isoformat(), "offices": office_codes}


@router.get("/api/health/config")
def api_health_config() -> dict:
    resolve_sqlcmd_command = _require_dependency(_resolve_sqlcmd_command, "resolve_sqlcmd_command")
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


@router.get("/api/health/files")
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


@router.get("/api/health/warehouse")
def api_health_warehouse() -> dict:
    if not USE_WAREHOUSE_DB:
        return {"status": "WARN", "message": "Warehouse is disabled", "items": [{"name": "warehouse", "status": "WARN"}]}
    try:
        ready = _require_dependency(_warehouse_ready, "warehouse_ready")()
    except Exception:
        return {"status": "ERROR", "message": "Warehouse check failed", "items": [{"name": "warehouse", "status": "ERROR"}]}
    return {
        "status": "OK" if ready else "WARN",
        "message": "Warehouse is ready" if ready else "Warehouse is not ready",
        "items": [{"name": "warehouse", "status": "OK" if ready else "WARN"}],
    }


@router.get("/api/system-info")
def api_system_info(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    business = _require_dependency(_resolve_user_business_office, "resolve_user_business_office")(user, office)
    return _require_dependency(_build_system_info, "build_system_info")(business["code"])


@router.get("/api/data-status")
def api_data_status(user: dict = Depends(require_auth)) -> dict:
    return _require_dependency(_build_data_status, "build_data_status")(user)
