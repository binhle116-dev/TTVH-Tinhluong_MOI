from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

from ..auth import require_auth
from ..services.attendance_530100_service import (
    ATTENDANCE_OFFICE_CODE,
    build_attendance_530100_template,
    ensure_attendance_530100_access,
    export_attendance_530100,
    get_attendance_530100,
    get_attendance_530100_labor,
    save_attendance_530100,
)


router = APIRouter()


class Attendance530100SavePayload(BaseModel):
    office_code: str = ATTENDANCE_OFFICE_CODE
    year: int
    month: int
    rows: list[dict]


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


@router.post("/api/attendance/530100")
def api_save_attendance_530100(payload: Attendance530100SavePayload, user: dict = Depends(require_auth)) -> dict:
    ensure_attendance_530100_access(user)
    if payload.office_code != ATTENDANCE_OFFICE_CODE:
        raise HTTPException(status_code=400, detail="office_code phai la 530100")
    return save_attendance_530100(payload.year, payload.month, payload.rows)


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
