from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..auth import require_auth
from ..offices import resolve_user_office
from ..services.dashboard_service import (
    build_daily,
    build_filters,
    build_mix,
    build_monthly_comparison,
    build_overview,
    build_routes,
    build_summary,
    build_today_for_user,
    normalize_dashboard_month,
    normalize_dashboard_shift,
)


router = APIRouter()


@router.get("/api/filters")
def api_filters(
    office: str | None = Query(default=None),
    module: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    return build_filters(user, office, module)


@router.get("/api/overview")
def api_overview(office: str | None = Query(default=None), month: int | None = Query(default=None, ge=1, le=12), user: dict = Depends(require_auth)) -> dict:
    return build_overview(resolve_user_office(user, office), normalize_dashboard_month(month))


@router.get("/api/daily")
def api_daily(office: str | None = Query(default=None), month: int | None = Query(default=None, ge=1, le=12), user: dict = Depends(require_auth)) -> list[dict]:
    return build_daily(resolve_user_office(user, office), normalize_dashboard_month(month))


@router.get("/api/summary")
def api_summary(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    return build_summary(resolve_user_office(user, office), normalize_dashboard_month(month), day, normalize_dashboard_shift(shift))


@router.get("/api/mix")
def api_mix(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    return build_mix(resolve_user_office(user, office), normalize_dashboard_month(month), day, normalize_dashboard_shift(shift))


@router.get("/api/routes")
def api_routes(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> list[dict]:
    return build_routes(resolve_user_office(user, office), normalize_dashboard_month(month), day, normalize_dashboard_shift(shift))


@router.get("/api/monthly-comparison")
def api_monthly_comparison(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> list[dict]:
    return build_monthly_comparison(resolve_user_office(user, office))


@router.get("/api/today")
def api_today(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    return build_today_for_user(user, office)
