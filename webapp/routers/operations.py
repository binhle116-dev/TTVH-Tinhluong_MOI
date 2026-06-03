from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..auth import require_auth
from ..offices import resolve_user_business_office
from ..services.operations_service import (
    build_collection,
    build_delivery,
    build_labor_directory,
    build_transport,
    normalize_operations_month,
)


router = APIRouter()


@router.get("/api/transport")
def api_transport(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    month_norm = normalize_operations_month(month)
    return build_transport(business["code"], month_norm)


@router.get("/api/collection")
def api_collection(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    month_norm = normalize_operations_month(month)
    return build_collection(business["code"], month_norm)


@router.get("/api/labor-directory")
def api_labor_directory(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> dict:
    business = resolve_user_business_office(user, office)
    return build_labor_directory(business["code"])


@router.get("/api/delivery")
def api_delivery(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    business = resolve_user_business_office(user, office)
    month_norm = normalize_operations_month(month)
    return build_delivery(business["code"], month_norm)
