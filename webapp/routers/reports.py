from __future__ import annotations

import re
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from ..auth import require_auth
from ..offices import resolve_user_business_office, resolve_user_sql_office


router = APIRouter()

_build_downloads: Callable[[str], list[dict]] | None = None
_create_bundle_report: Callable[[int, str], object] | None = None
_create_item_report: Callable[[object, int], object] | None = None
_create_transit_report: Callable[[object, int], object] | None = None
_create_transport_report: Callable[[int, str], object] | None = None
_create_collection_report: Callable[[int, str], object] | None = None
_create_delivery_report: Callable[[int, str], object] | None = None
_create_payroll_report: Callable[[int, str], object] | None = None
_create_payroll_v2_report: Callable[[int, str], object] | None = None
_create_employee_payslip_report: Callable[[int, str, str], object] | None = None
_normalize_month: Callable[[int | None], int | None] | None = None
_current_year_provider: Callable[[], int] | None = None


def register_report_dependencies(
    *,
    build_downloads: Callable[[str], list[dict]],
    create_bundle_report: Callable[[int, str], object],
    create_item_report: Callable[[object, int], object],
    create_transit_report: Callable[[object, int], object],
    create_transport_report: Callable[[int, str], object],
    create_collection_report: Callable[[int, str], object],
    create_delivery_report: Callable[[int, str], object],
    create_payroll_report: Callable[[int, str], object],
    create_payroll_v2_report: Callable[[int, str], object],
    create_employee_payslip_report: Callable[[int, str, str], object],
    normalize_month: Callable[[int | None], int | None],
    current_year_provider: Callable[[], int],
) -> None:
    global _build_downloads
    global _create_bundle_report
    global _create_item_report
    global _create_transit_report
    global _create_transport_report
    global _create_collection_report
    global _create_delivery_report
    global _create_payroll_report
    global _create_payroll_v2_report
    global _create_employee_payslip_report
    global _normalize_month
    global _current_year_provider

    _build_downloads = build_downloads
    _create_bundle_report = create_bundle_report
    _create_item_report = create_item_report
    _create_transit_report = create_transit_report
    _create_transport_report = create_transport_report
    _create_collection_report = create_collection_report
    _create_delivery_report = create_delivery_report
    _create_payroll_report = create_payroll_report
    _create_payroll_v2_report = create_payroll_v2_report
    _create_employee_payslip_report = create_employee_payslip_report
    _normalize_month = normalize_month
    _current_year_provider = current_year_provider


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Report dependency is not configured: {name}")
    return value


@router.get("/api/downloads")
def api_downloads(office: str | None = Query(default=None), user: dict = Depends(require_auth)) -> list[dict]:
    business = resolve_user_business_office(user, office)
    return _require_dependency(_build_downloads, "build_downloads")(business["code"])


@router.get("/api/download-report")
def api_download_report(
    office: str | None = Query(default=None),
    kind: str = Query(...),
    month: int = Query(..., ge=1, le=12),
    user: dict = Depends(require_auth),
) -> FileResponse:
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    current_year = _require_dependency(_current_year_provider, "current_year_provider")()

    business = resolve_user_business_office(user, office)
    report_month = normalize_month(month)
    if kind not in {"item", "transit", "transport", "collection", "delivery", "payroll", "payroll_v2", "bundle"}:
        raise HTTPException(status_code=400, detail="kind không hợp lệ")

    if kind == "bundle":
        file_path = _require_dependency(_create_bundle_report, "create_bundle_report")(report_month, business["code"])
        filename = f"bao_cao_tong_hop_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    elif kind == "item":
        _, office_config = resolve_user_sql_office(user, business["code"], "báo cáo sản lượng")
        file_path = _require_dependency(_create_item_report, "create_item_report")(office_config, report_month)
        filename = f"san_luong_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    elif kind == "transit":
        _, office_config = resolve_user_sql_office(user, business["code"], "báo cáo quá giang")
        file_path = _require_dependency(_create_transit_report, "create_transit_report")(office_config, report_month)
        filename = f"qua_giang_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    elif kind == "collection":
        file_path = _require_dependency(_create_collection_report, "create_collection_report")(report_month, business["code"])
        filename = f"thu_gom_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    elif kind == "delivery":
        file_path = _require_dependency(_create_delivery_report, "create_delivery_report")(report_month, business["code"])
        filename = f"phat_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    elif kind == "payroll":
        file_path = _require_dependency(_create_payroll_report, "create_payroll_report")(report_month, business["code"])
        filename = f"bang_luong_cong_doan_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    elif kind == "payroll_v2":
        file_path = _require_dependency(_create_payroll_v2_report, "create_payroll_v2_report")(report_month, business["code"])
        filename = f"bang_luong_lao_dong_v2_{business['code']}_{report_month:02d}_{current_year}.xlsx"
    else:
        file_path = _require_dependency(_create_transport_report, "create_transport_report")(report_month, business["code"])
        filename = f"van_chuyen_vcc2_{business['code']}_{report_month:02d}_{current_year}.xlsx"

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
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    current_year = _require_dependency(_current_year_provider, "current_year_provider")()

    business = resolve_user_business_office(user, office)
    report_month = normalize_month(month)
    file_path = _require_dependency(_create_employee_payslip_report, "create_employee_payslip_report")(report_month, business["code"], employee_key)
    safe_name = re.sub(r"[^a-zA-Z0-9_\\-]+", "_", employee_key)[:80]
    filename = f"phieu_luong_{business['code']}_{report_month:02d}_{current_year}_{safe_name}.xlsx"
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        background=BackgroundTask(lambda path=file_path: path.unlink(missing_ok=True)),
    )
