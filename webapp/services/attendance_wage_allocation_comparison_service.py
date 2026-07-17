from __future__ import annotations

import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from .attendance_530100_service import ATTENDANCE_OFFICE_CODE, ATTENDANCE_OFFICE_NAME, ATTENDANCE_STATUS_LOCKED
from .attendance_wage_preview_service import (
    ALLOCATION_METHOD_A1,
    ALLOCATION_METHOD_A2,
    build_attendance_wage_preview,
)


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _to_float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _to_int(value: Any) -> int:
    try:
        return int(round(float(value or 0.0)))
    except (TypeError, ValueError):
        return 0


def _difference_percent(a1_amount: float, a2_amount: float) -> float:
    base = a2_amount if abs(a2_amount) > 0 else a1_amount
    if abs(base) <= 0:
        return 0.0
    return round(((a1_amount - a2_amount) / base) * 100.0, 4)


def _normalize_row_map(payload: dict) -> dict[str, dict]:
    return {
        str(row.get("employee_key") or "").strip(): row
        for row in (payload.get("rows") or [])
        if str(row.get("employee_key") or "").strip()
    }


def _build_recommendation(
    *,
    month: str,
    month_status: str,
    reconciliation_ready: bool,
    employees_changed_count: int,
    total_amount: int,
    warnings: list[str],
) -> dict[str, Any]:
    if month_status != ATTENDANCE_STATUS_LOCKED or not reconciliation_ready:
        reasons: list[str] = []
        if month_status != ATTENDANCE_STATUS_LOCKED:
            reasons.append(f"Thang {month} chua LOCKED.")
        if not reconciliation_ready:
            reasons.append("Du lieu doi soat preview chua san sang.")
        return {
            "recommendation_status": "NOT_READY",
            "recommended_method": None,
            "message": "Chua du dieu kien de de xuat phuong an phan bo chinh thuc.",
            "reasons": reasons,
            "notes": [
                "A1 uu tien khi thang da khoa va he so cham cong da duoc xac nhan nghiep vu.",
                "A2 chi de tham khao doi chieu theo so ca, chua phai phuong an chinh thuc.",
                "So sanh nay chi doc du lieu, chua ghi vao payroll chinh.",
            ],
            "warnings": list(dict.fromkeys(warnings)),
        }

    return {
        "recommendation_status": "READY_FOR_REVIEW",
        "recommended_method": ALLOCATION_METHOD_A1,
        "message": "Co the trinh nghiep vu xem A1 la phuong an uu tien de phe duyet chinh thuc.",
        "reasons": [
            "Thang cham cong da LOCKED.",
            "Du lieu doi soat preview da san sang.",
            f"Tong tien doi soat: {total_amount}. Co {employees_changed_count} lao dong thay doi giua A1 va A2.",
        ],
        "notes": [
            "A1 phan bo theo tong he so cham cong, phu hop hon khi da kiem soat vai tro va he so.",
            "A2 giu lai de doi chieu tham khao theo tong so ca.",
            "Can nghiep vu chap thuan rieng truoc khi ap dung vao luong chinh.",
        ],
        "warnings": list(dict.fromkeys(warnings)),
    }


def build_attendance_wage_allocation_comparison(month: str) -> dict:
    payload_a1 = build_attendance_wage_preview(month, allocation_method=ALLOCATION_METHOD_A1)
    payload_a2 = build_attendance_wage_preview(month, allocation_method=ALLOCATION_METHOD_A2)

    rows_a1 = _normalize_row_map(payload_a1)
    rows_a2 = _normalize_row_map(payload_a2)
    employee_keys = sorted(set(rows_a1) | set(rows_a2), key=lambda key: (
        str((rows_a1.get(key) or rows_a2.get(key) or {}).get("employee_name") or ""),
        str((rows_a1.get(key) or rows_a2.get(key) or {}).get("employee_code") or ""),
        key,
    ))

    comparison_rows: list[dict[str, Any]] = []
    differences: list[float] = []
    employees_changed_count = 0

    for employee_key in employee_keys:
        row_a1 = rows_a1.get(employee_key) or {}
        row_a2 = rows_a2.get(employee_key) or {}
        a1_amount = _to_int(row_a1.get("allocated_preview_amount"))
        a2_amount = _to_int(row_a2.get("allocated_preview_amount"))
        difference = int(a1_amount - a2_amount)
        if difference != 0:
            employees_changed_count += 1
        differences.append(float(difference))
        comparison_rows.append(
            {
                "employee_key": employee_key,
                "employee_code": row_a1.get("employee_code") or row_a2.get("employee_code") or "",
                "employee_name": row_a1.get("employee_name") or row_a2.get("employee_name") or "",
                "shift_count": _to_int(row_a1.get("shift_count") or row_a2.get("shift_count")),
                "coefficient_sum": round(_to_float(row_a1.get("coefficient_sum") or row_a2.get("coefficient_sum")), 3),
                "a1_weight": round(_to_float(row_a1.get("allocation_weight")), 6),
                "a1_ratio": round(_to_float(row_a1.get("allocation_ratio")), 6),
                "a1_amount": a1_amount,
                "a2_weight": round(_to_float(row_a2.get("allocation_weight")), 6),
                "a2_ratio": round(_to_float(row_a2.get("allocation_ratio")), 6),
                "a2_amount": a2_amount,
                "difference_a1_minus_a2": difference,
                "difference_percent": _difference_percent(a1_amount, a2_amount),
                "role_summary": row_a1.get("role_summary") or row_a2.get("role_summary") or "",
                "note": " ".join(
                    part
                    for part in [
                        str(row_a1.get("allocation_note") or "").strip(),
                        str(row_a2.get("allocation_note") or "").strip(),
                        str(row_a1.get("preview_note") or row_a2.get("preview_note") or "").strip(),
                    ]
                    if part
                ).strip(),
            }
        )

    summary_a1 = payload_a1.get("summary") or {}
    summary_a2 = payload_a2.get("summary") or {}
    total_amount = _to_int(summary_a1.get("allocation_total_amount") or summary_a2.get("allocation_total_amount"))
    warnings = list(dict.fromkeys([
        *(payload_a1.get("warnings") or []),
        *(payload_a2.get("warnings") or []),
        *(payload_a1.get("reconciliation_reasons") or []),
        *(payload_a2.get("reconciliation_reasons") or []),
    ]))
    reconciliation_ready = bool(summary_a1.get("reconciliation_ready")) and bool(summary_a2.get("reconciliation_ready"))
    month_status = str(payload_a1.get("month_status") or payload_a2.get("month_status") or "")

    recommendation = _build_recommendation(
        month=month,
        month_status=month_status,
        reconciliation_ready=reconciliation_ready,
        employees_changed_count=employees_changed_count,
        total_amount=total_amount,
        warnings=warnings,
    )

    summary = {
        "employee_count": len(comparison_rows),
        "total_amount": total_amount,
        "a1_total": _to_int(summary_a1.get("allocation_allocated_total")),
        "a2_total": _to_int(summary_a2.get("allocation_allocated_total")),
        "a1_rounding_difference": _to_int(summary_a1.get("allocation_rounding_difference")),
        "a2_rounding_difference": _to_int(summary_a2.get("allocation_rounding_difference")),
        "max_positive_difference": int(max(differences) if differences else 0),
        "max_negative_difference": int(min(differences) if differences else 0),
        "employees_changed_count": employees_changed_count,
        "recommendation_status": recommendation["recommendation_status"],
        "month_status": month_status,
        "reconciliation_ready": reconciliation_ready,
    }

    return {
        "month": month,
        "office_code": ATTENDANCE_OFFICE_CODE,
        "office_name": ATTENDANCE_OFFICE_NAME,
        "total_amount": total_amount,
        "method_a1": {
            "code": ALLOCATION_METHOD_A1,
            "label": "A1 - Theo tong he so cham cong",
            "summary": summary_a1,
        },
        "method_a2": {
            "code": ALLOCATION_METHOD_A2,
            "label": "A2 - Theo tong so ca",
            "summary": summary_a2,
        },
        "rows": comparison_rows,
        "summary": summary,
        "recommendation": recommendation,
        "warnings": warnings,
        "generated_at": _now_iso(),
    }


def export_attendance_wage_allocation_comparison(month: str) -> Path:
    payload = build_attendance_wage_allocation_comparison(month)
    summary = payload.get("summary") or {}
    recommendation = payload.get("recommendation") or {}
    rows = payload.get("rows") or []
    warnings = payload.get("warnings") or []

    summary_frame = pd.DataFrame(
        [
            {"metric": "month", "value": payload.get("month")},
            {"metric": "office_code", "value": payload.get("office_code")},
            {"metric": "total_amount", "value": summary.get("total_amount")},
            {"metric": "employee_count", "value": summary.get("employee_count")},
            {"metric": "a1_total", "value": summary.get("a1_total")},
            {"metric": "a2_total", "value": summary.get("a2_total")},
            {"metric": "a1_rounding_difference", "value": summary.get("a1_rounding_difference")},
            {"metric": "a2_rounding_difference", "value": summary.get("a2_rounding_difference")},
            {"metric": "employees_changed_count", "value": summary.get("employees_changed_count")},
            {"metric": "recommendation_status", "value": summary.get("recommendation_status")},
            {"metric": "generated_at", "value": payload.get("generated_at")},
        ]
    )
    recommendation_frame = pd.DataFrame(
        [
            {"field": "recommendation_status", "value": recommendation.get("recommendation_status")},
            {"field": "recommended_method", "value": recommendation.get("recommended_method")},
            {"field": "message", "value": recommendation.get("message")},
            {"field": "reasons", "value": " | ".join(recommendation.get("reasons") or [])},
            {"field": "notes", "value": " | ".join(recommendation.get("notes") or [])},
        ]
    )
    warnings_frame = pd.DataFrame([{"warning": item} for item in warnings]) if warnings else pd.DataFrame([{"warning": ""}])
    comparison_frame = pd.DataFrame(rows)

    export_dir = Path(tempfile.mkdtemp(prefix="attendance_530100_allocation_comparison_"))
    export_path = export_dir / f"so_sanh_preview_luong_530100_{month.replace('-', '_')}.xlsx"

    with pd.ExcelWriter(export_path, engine="openpyxl") as writer:
        comparison_frame.to_excel(writer, index=False, sheet_name="SoSanh_A1_A2")
        summary_frame.to_excel(writer, index=False, sheet_name="TongHop")
        recommendation_frame.to_excel(writer, index=False, sheet_name="KhuyenNghi")
        warnings_frame.to_excel(writer, index=False, sheet_name="CanhBao")

    return export_path
