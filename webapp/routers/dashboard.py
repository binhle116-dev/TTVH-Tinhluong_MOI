from __future__ import annotations

from collections.abc import Callable
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import require_auth
from ..offices import OFFICES, resolve_user_business_office, resolve_user_office
from ..services.availability import available_months_for_module, days_by_month_for_module, public_offices_for_user


router = APIRouter()

_build_overview: Callable[[object, int | None], dict] | None = None
_build_daily: Callable[[object, int | None], list[dict]] | None = None
_build_summary: Callable[[object, int | None, int | None, str | None], dict] | None = None
_build_mix: Callable[[object, int | None, int | None, str | None], dict] | None = None
_build_routes: Callable[[object, int | None, int | None, str | None], list[dict]] | None = None
_build_monthly_comparison: Callable[[object], list[dict]] | None = None
_build_today: Callable[[object], dict] | None = None
_normalize_month: Callable[[int | None], int | None] | None = None
_normalize_shift: Callable[[str | None], str | None] | None = None
_current_date_provider: Callable[[], date] | None = None
_shift_labels_provider: Callable[[], dict[str, str]] | None = None


def register_dashboard_dependencies(
    *,
    build_overview: Callable[[object, int | None], dict],
    build_daily: Callable[[object, int | None], list[dict]],
    build_summary: Callable[[object, int | None, int | None, str | None], dict],
    build_mix: Callable[[object, int | None, int | None, str | None], dict],
    build_routes: Callable[[object, int | None, int | None, str | None], list[dict]],
    build_monthly_comparison: Callable[[object], list[dict]],
    build_today: Callable[[object], dict],
    normalize_month: Callable[[int | None], int | None],
    normalize_shift: Callable[[str | None], str | None],
    current_date_provider: Callable[[], date],
    shift_labels_provider: Callable[[], dict[str, str]],
) -> None:
    global _build_overview
    global _build_daily
    global _build_summary
    global _build_mix
    global _build_routes
    global _build_monthly_comparison
    global _build_today
    global _normalize_month
    global _normalize_shift
    global _current_date_provider
    global _shift_labels_provider

    _build_overview = build_overview
    _build_daily = build_daily
    _build_summary = build_summary
    _build_mix = build_mix
    _build_routes = build_routes
    _build_monthly_comparison = build_monthly_comparison
    _build_today = build_today
    _normalize_month = normalize_month
    _normalize_shift = normalize_shift
    _current_date_provider = current_date_provider
    _shift_labels_provider = shift_labels_provider


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Dashboard dependency is not configured: {name}")
    return value


@router.get("/api/filters")
def api_filters(
    office: str | None = Query(default=None),
    module: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    current_date = _require_dependency(_current_date_provider, "current_date_provider")()
    shift_labels = _require_dependency(_shift_labels_provider, "shift_labels_provider")()

    business = resolve_user_business_office(user, office)
    months = available_months_for_module(business["code"], module)
    sql_available = bool(business.get("sql_code"))
    return {
        "office": business["code"],
        "office_name": business["name"],
        "months": months,
        "preferred_month": current_date.month if current_date.month in months else (months[-1] if months else None),
        "days_by_month": days_by_month_for_module(business["code"], module),
        "shifts": [{"code": code, "label": label} for code, label in shift_labels.items()] if sql_available and module in {None, "overview", "production", "transit", "today", "wages", "downloads", "data"} else [],
        "offices": public_offices_for_user(user),
    }


@router.get("/api/overview")
def api_overview(office: str | None = Query(default=None), month: int | None = Query(default=None, ge=1, le=12), user: dict = Depends(require_auth)) -> dict:
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    return _require_dependency(_build_overview, "build_overview")(resolve_user_office(user, office), normalize_month(month))


@router.get("/api/daily")
def api_daily(office: str | None = Query(default=None), month: int | None = Query(default=None, ge=1, le=12), user: dict = Depends(require_auth)) -> list[dict]:
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    return _require_dependency(_build_daily, "build_daily")(resolve_user_office(user, office), normalize_month(month))


@router.get("/api/summary")
def api_summary(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    normalize_shift = _require_dependency(_normalize_shift, "normalize_shift")
    return _require_dependency(_build_summary, "build_summary")(resolve_user_office(user, office), normalize_month(month), day, normalize_shift(shift))


@router.get("/api/mix")
def api_mix(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    normalize_shift = _require_dependency(_normalize_shift, "normalize_shift")
    return _require_dependency(_build_mix, "build_mix")(resolve_user_office(user, office), normalize_month(month), day, normalize_shift(shift))


@router.get("/api/routes")
def api_routes(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> list[dict]:
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    normalize_shift = _require_dependency(_normalize_shift, "normalize_shift")
    return _require_dependency(_build_routes, "build_routes")(resolve_user_office(user, office), normalize_month(month), day, normalize_shift(shift))


@router.get("/api/monthly-comparison")
def api_monthly_comparison(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> list[dict]:
    return _require_dependency(_build_monthly_comparison, "build_monthly_comparison")(resolve_user_office(user, office))


@router.get("/api/today")
def api_today(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    current_date = _require_dependency(_current_date_provider, "current_date_provider")()

    business = resolve_user_business_office(user, office)
    sql_code = business.get("sql_code")
    if not sql_code or sql_code not in OFFICES:
        return {
            "office_name": business["name"],
            "date_label": current_date.strftime("%d/%m/%Y"),
            "item_total": 0,
            "transit_bags": 0,
            "transit_items": 0,
            "latest_item_relevant": "",
            "latest_item_any": "",
            "latest_transit_relevant": "",
            "latest_transit_any": "",
            "shifts": [],
            "warning": f"{business['name']} chÆ°a cÃ³ Database cho cÃ´ng Ä‘oáº¡n hÃ´m nay",
        }
    return _require_dependency(_build_today, "build_today")(OFFICES[sql_code])
