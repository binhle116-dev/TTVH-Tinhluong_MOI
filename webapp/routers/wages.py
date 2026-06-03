from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import require_auth
from ..offices import BUSINESS_OFFICES, OFFICES, resolve_user_business_office


router = APIRouter()

_build_wages_for_office: Callable[[object, int | None, int | None, str | None], dict] | None = None
_build_payroll_board: Callable[[list[str], int | None, int | None, str | None], dict] | None = None
_build_payroll_v2: Callable[..., dict] | None = None
_normalize_month: Callable[[int | None], int | None] | None = None
_normalize_shift: Callable[[str | None], str | None] | None = None
_month_label: Callable[[int], str] | None = None
_shift_labels_provider: Callable[[], dict[str, str]] | None = None


def register_wages_dependencies(
    *,
    build_wages_for_office: Callable[[object, int | None, int | None, str | None], dict],
    build_payroll_board: Callable[[list[str], int | None, int | None, str | None], dict],
    build_payroll_v2: Callable[..., dict],
    normalize_month: Callable[[int | None], int | None],
    normalize_shift: Callable[[str | None], str | None],
    month_label: Callable[[int], str],
    shift_labels_provider: Callable[[], dict[str, str]],
) -> None:
    global _build_wages_for_office
    global _build_payroll_board
    global _build_payroll_v2
    global _normalize_month
    global _normalize_shift
    global _month_label
    global _shift_labels_provider

    _build_wages_for_office = build_wages_for_office
    _build_payroll_board = build_payroll_board
    _build_payroll_v2 = build_payroll_v2
    _normalize_month = normalize_month
    _normalize_shift = normalize_shift
    _month_label = month_label
    _shift_labels_provider = shift_labels_provider


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Wages dependency is not configured: {name}")
    return value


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
    # If compare=true, compute for all offices the user can access (or a single office if only one is available).
    normalize_shift = _require_dependency(_normalize_shift, "normalize_shift")
    normalize_month = _require_dependency(_normalize_month, "normalize_month")
    month_label = _require_dependency(_month_label, "month_label")
    shift_labels = _require_dependency(_shift_labels_provider, "shift_labels_provider")()

    shift_norm = normalize_shift(shift)
    month_norm = normalize_month(month)
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    selected_office = resolve_user_business_office(user, office)
    target_codes = [selected_office["code"]]
    if compare:
        target_codes = allowed or [selected_office["code"]]

    scope = [month_label(month_norm) if month_norm else "Tất cả tháng", f"Ngày {day}" if day else "Toàn tháng", shift_labels.get(shift_norm, "Tất cả ca")]
    office_rows = []
    for code in target_codes:
        business = BUSINESS_OFFICES.get(code)
        if not business:
            continue
        sql_code = business.get("sql_code")
        if sql_code and sql_code in OFFICES:
            office_rows.append(_require_dependency(_build_wages_for_office, "build_wages_for_office")(OFFICES[sql_code], month_norm, day, shift_norm))
        else:
            office_rows.append(
                {
                    "office_code": business["code"],
                    "office_name": business["name"],
                    "error": f"{business['name']} chưa có Database cho công đoạn tiền lương",
                    "totals": {"grand_total": 0, "items_wage": 0, "transit_wage": 0, "transit_weight_kg": 0, "items_count": 0, "transit_bags": 0},
                    "by_shift": [],
                    "by_day": [],
                }
            )
    payroll_board = _require_dependency(_build_payroll_board, "build_payroll_board")(target_codes, month_norm, day, shift_norm)
    payroll_v2 = _require_dependency(_build_payroll_v2, "build_payroll_v2")(selected_office["code"], month_norm, employee_key=employee_key)
    return {
        "scope_label": " / ".join(scope),
        "selected_office": selected_office["code"],
        "currency": "VND",
        "offices": office_rows,
        "payroll_summary": payroll_board["summary_rows"],
        "payroll_rows": payroll_board["detail_rows"],
        "payroll_employee_count": payroll_board["employee_count"],
        "payroll_grand_total": payroll_board["grand_total"],
        "payroll_v2": payroll_v2,
    }
