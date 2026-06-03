from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from ..auth import require_auth
from ..offices import resolve_user_business_office, resolve_user_sql_office
from ..services.report_service import (
    VALID_REPORT_KINDS,
    build_downloads,
    create_bundle_report,
    create_collection_report,
    create_delivery_report,
    create_employee_payslip_report,
    create_item_report,
    create_payroll_report,
    create_payroll_v2_report,
    create_transit_report,
    create_transport_report,
    current_year,
    normalize_report_month,
    safe_payslip_name,
)


router = APIRouter()


@router.get("/api/downloads")
def api_downloads(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> list[dict]:
    business = resolve_user_business_office(user, office)
    return build_downloads(business["code"])


@router.get("/api/download-report")
def api_download_report(
    office: str | None = Query(default=None),
    kind: str = Query(...),
    month: int = Query(..., ge=1, le=12),
    user: dict = Depends(require_auth),
) -> FileResponse:
    business = resolve_user_business_office(user, office)
    report_month = normalize_report_month(month)
    report_year = current_year()
    if kind not in VALID_REPORT_KINDS:
        raise HTTPException(status_code=400, detail="kind không hợp lệ")

    if kind == "bundle":
        file_path = create_bundle_report(report_month, business["code"])
        filename = f"bao_cao_tong_hop_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    elif kind == "item":
        _, office_config = resolve_user_sql_office(user, business["code"], "báo cáo sản lượng")
        file_path = create_item_report(office_config, report_month)
        filename = f"san_luong_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    elif kind == "transit":
        _, office_config = resolve_user_sql_office(user, business["code"], "báo cáo quá giang")
        file_path = create_transit_report(office_config, report_month)
        filename = f"qua_giang_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    elif kind == "collection":
        file_path = create_collection_report(report_month, business["code"])
        filename = f"thu_gom_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    elif kind == "delivery":
        file_path = create_delivery_report(report_month, business["code"])
        filename = f"phat_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    elif kind == "payroll":
        file_path = create_payroll_report(report_month, business["code"])
        filename = f"bang_luong_cong_doan_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    elif kind == "payroll_v2":
        file_path = create_payroll_v2_report(report_month, business["code"])
        filename = f"bang_luong_lao_dong_v2_{business['code']}_{report_month:02d}_{report_year}.xlsx"
    else:
        file_path = create_transport_report(report_month, business["code"])
        filename = f"van_chuyen_vcc2_{business['code']}_{report_month:02d}_{report_year}.xlsx"

    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )


@router.get("/api/download-payslip")
def api_download_payslip(
    office: str | None = Query(default=None),
    month: int = Query(..., ge=1, le=12),
    employee_key: str = Query(...),
    user: dict = Depends(require_auth),
) -> FileResponse:
    business = resolve_user_business_office(user, office)
    report_month = normalize_report_month(month)
    report_year = current_year()
    file_path = create_employee_payslip_report(report_month, business["code"], employee_key)
    safe_name = safe_payslip_name(employee_key)
    filename = f"phieu_luong_{business['code']}_{report_month:02d}_{report_year}_{safe_name}.xlsx"
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )
