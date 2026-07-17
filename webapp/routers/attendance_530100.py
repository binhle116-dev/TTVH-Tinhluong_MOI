from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from ..auth import require_auth
from ..services.attendance_530100_service import (
    ATTENDANCE_OFFICE_CODE,
    build_attendance_530100_template,
    ensure_attendance_530100_access,
    export_attendance_530100,
    get_attendance_530100,
    get_attendance_530100_history,
    get_attendance_530100_labor,
    get_attendance_530100_status,
    lock_attendance_530100_month,
    save_attendance_530100,
    unlock_attendance_530100_month,
)
from ..services.attendance_wage_preview_service import (
    build_attendance_wage_preview,
    export_attendance_wage_preview,
)
from ..services.attendance_wage_allocation_comparison_service import (
    build_attendance_wage_allocation_comparison,
    export_attendance_wage_allocation_comparison,
)


router = APIRouter()


class Attendance530100SavePayload(BaseModel):
    office_code: str = ATTENDANCE_OFFICE_CODE
    year: int | None = None
    month: int | str | None = None
    rows: list[dict] = Field(default_factory=list)


class Attendance530100MonthPayload(BaseModel):
    month: str


class Attendance530100UnlockPayload(BaseModel):
    month: str
    reason: str


@router.get("/api/attendance/530100/labor")
def api_attendance_530100_labor(user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    return get_attendance_530100_labor()


@router.get("/api/attendance/530100/template")
def api_attendance_530100_template(
    year: int | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> dict:
    ensure_attendance_530100_access(user)
    return build_attendance_530100_template(year, month)


@router.get("/api/attendance/530100")
def api_attendance_530100(
    year: int | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    ensure_attendance_530100_access(user)
    return get_attendance_530100(year=year, month=month, date_from=date_from, date_to=date_to)


@router.get("/api/attendance/530100/status")
def api_attendance_530100_status(month: str = Query(...), user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    return get_attendance_530100_status(month)


@router.get("/api/attendance/530100/history")
def api_attendance_530100_history(month: str = Query(...), user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    return get_attendance_530100_history(month)


@router.get("/api/attendance/530100/wage-preview")
def api_attendance_530100_wage_preview(
    month: str = Query(...),
    allocation_method: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> dict:
    ensure_attendance_530100_access(user)
    return build_attendance_wage_preview(month, allocation_method=allocation_method)


@router.get("/api/attendance/530100/wage-preview/export")
def api_export_attendance_530100_wage_preview(
    month: str = Query(...),
    allocation_method: str | None = Query(default=None),
    user: dict = Depends(require_auth),
) -> FileResponse:
    ensure_attendance_530100_access(user)
    file_path = export_attendance_wage_preview(month, allocation_method=allocation_method)
    return FileResponse(
        file_path,
        filename=f"preview_luong_cham_cong_530100_{month.replace('-', '_')}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )


@router.get("/api/attendance/530100/allocation-comparison")
def api_attendance_530100_allocation_comparison(
    month: str = Query(...),
    user: dict = Depends(require_auth),
) -> dict:
    ensure_attendance_530100_access(user)
    return build_attendance_wage_allocation_comparison(month)


@router.get("/api/attendance/530100/allocation-comparison/export")
def api_export_attendance_530100_allocation_comparison(
    month: str = Query(...),
    user: dict = Depends(require_auth),
) -> FileResponse:
    ensure_attendance_530100_access(user)
    file_path = export_attendance_wage_allocation_comparison(month)
    return FileResponse(
        file_path,
        filename=f"so_sanh_preview_luong_530100_{month.replace('-', '_')}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )


def _normalize_save_payload(payload: Attendance530100SavePayload | list[dict]) -> Attendance530100SavePayload:
    if isinstance(payload, list):
        return Attendance530100SavePayload(rows=payload)
    return payload


@router.post("/api/attendance/530100")
@router.post("/api/attendance/530100/save")
def api_save_attendance_530100(payload: Attendance530100SavePayload | list[dict] = Body(...), user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    payload = _normalize_save_payload(payload)
    if payload.office_code != ATTENDANCE_OFFICE_CODE:
        raise HTTPException(status_code=400, detail="office_code phai la 530100")
    return save_attendance_530100(payload.year, payload.month, payload.rows, user=user)


@router.post("/api/attendance/530100/lock")
def api_lock_attendance_530100(payload: Attendance530100MonthPayload, user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    return lock_attendance_530100_month(payload.month, user)


@router.post("/api/attendance/530100/unlock")
def api_unlock_attendance_530100(payload: Attendance530100UnlockPayload, user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    return unlock_attendance_530100_month(payload.month, payload.reason, user)


@router.get("/api/attendance/530100/export")
def api_export_attendance_530100(
    year: int | None = Query(default=None),
    month: int | None = Query(default=None, ge=1, le=12),
    user: dict = Depends(require_auth),
) -> FileResponse:
    ensure_attendance_530100_access(user)
    file_path = export_attendance_530100(year, month)
    return FileResponse(
        file_path,
        filename=f"bang_cham_cong_530100_{year or ''}_{month or ''}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )
