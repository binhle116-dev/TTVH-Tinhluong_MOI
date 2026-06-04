from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..auth import require_auth
from ..services.wages_service import build_wages_response


router = APIRouter()


@router.get("/api/wages")
def api_wages(
    office: str | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
    shift: str | None = Query(default=None),
    compare: bool = Query(default=False),
    employee_key: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    return build_wages_response(user, office, month, day, shift, compare, employee_key)
