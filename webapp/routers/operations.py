from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import require_auth
from ..offices import resolve_user_business_office


router = APIRouter()

_build_transport: Callable[[str, int | None], dict] | None = None
_build_collection: Callable[[str, int | None], dict] | None = None
_build_delivery: Callable[[str, int | None], dict] | None = None
_build_labor_directory: Callable[[str], dict] | None = None
_normalize_month: Callable[[int | None], int | None] | None = None


def register_operations_dependencies(
    *,
    build_transport: Callable[[str, int | None], dict],
    build_collection: Callable[[str, int | None], dict],
    build_delivery: Callable[[str, int | None], dict],
    build_labor_directory: Callable[[str], dict],
    normalize_month: Callable[[int | None], int | None],
) -> None:
    global _build_transport
    global _build_collection
    global _build_delivery
    global _build_labor_directory
    global _normalize_month

    _build_transport = build_transport
    _build_collection = build_collection
    _build_delivery = build_delivery
    _build_labor_directory = build_labor_directory
    _normalize_month = normalize_month


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Operations dependency is not configured: {name}")
    return value


@router.get("/api/transport")
def api_transport(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    month_norm = _require_dependency(_normalize_month, "normalize_month")(month)
    return _require_dependency(_build_transport, "build_transport")(business["code"], month_norm)


@router.get("/api/collection")
def api_collection(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    month_norm = _require_dependency(_normalize_month, "normalize_month")(month)
    return _require_dependency(_build_collection, "build_collection")(business["code"], month_norm)


@router.get("/api/labor-directory")
def api_labor_directory(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    business = resolve_user_business_office(user, office)
    return _require_dependency(_build_labor_directory, "build_labor_directory")(business["code"])


@router.get("/api/delivery")
def api_delivery(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    month_norm = _require_dependency(_normalize_month, "normalize_month")(month)
    return _require_dependency(_build_delivery, "build_delivery")(business["code"], month_norm)
