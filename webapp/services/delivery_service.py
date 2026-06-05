from __future__ import annotations

from ..config import WAREHOUSE_DB_NAME
from ..db import run_local_sql
from ..offices import normalize_business_office
from ..repositories.delivery_repository import (
    build_delivery_monthly_comparison_sql,
    delivery_months_for_office_sql,
    delivery_sql_where,
)
from ..services.filter_date_service import month_label


def build_delivery_sql(office_code: str, month: int | None) -> dict:
    business = normalize_business_office(office_code)
    available_months = delivery_months_for_office_sql(business["code"])
    period_label = month_label(month) if month else "Tat ca thang"
    response = {
        "selected_office": business["code"],
        "selected_office_name": business["name"],
        "scope_label": period_label,
        "available_months": available_months,
        "source_note": "Nguon cong doan Phat doc tu SQL warehouse; dashboard dung truy van tong hop truc tiep de tang toc.",
        "summary": {
            "row_count": 0,
            "item_total": 0,
            "total_weight_kg": 0.0,
            "total_wage": 0.0,
            "employee_count": 0,
            "route_count": 0,
            "adjustment_count": 0,
            "top_employee": "",
            "top_route": "",
            "top_service": "",
        },
        "monthly_comparison": build_delivery_monthly_comparison_sql(business["code"]),
        "by_service": [],
        "by_route": [],
        "by_employee": [],
        "details": [],
    }
    if month is not None and month not in set(available_months):
        response["warning"] = f"Chua co file cong doan Phat cho {month_label(month)}"
        return response

    where_all = delivery_sql_where(business["code"], month)
    where_positive = delivery_sql_where(business["code"], month, positive_only=True)
    summary_df = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT COUNT(*) AS row_count,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN 1 ELSE 0 END) AS item_total,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN CAST(weight_kg AS float) ELSE 0 END) AS total_weight_kg,
               SUM(CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN CAST(delivery_wage AS float) ELSE 0 END) AS total_wage,
               COUNT(DISTINCT CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN employee_name END) AS employee_count,
               COUNT(DISTINCT CASE WHEN quantity > 0 AND UPPER(LTRIM(RTRIM(status_code))) = 'PTC' THEN route_code END) AS route_count,
               SUM(CASE WHEN quantity < 0 THEN 1 ELSE 0 END) AS adjustment_count
        FROM ops.delivery_detail
        WHERE {where_all};
        """,
        ["row_count", "item_total", "total_weight_kg", "total_wage", "employee_count", "route_count", "adjustment_count"],
        timeout=120,
    )
    if summary_df.empty or int(float(summary_df.iloc[0]["item_total"] or 0)) == 0:
        response.setdefault("warning", f"Chua co du lieu cong doan Phat cho {business['name']}")
        return response

    by_service = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 50 type_code_payroll, type_name_payroll, service_name_payroll,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY type_code_payroll, type_name_payroll, service_name_payroll
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["type_code_payroll", "type_name_payroll", "service_name_payroll", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    ).fillna("")
    by_route = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 50 route_code, route_name, route_group,
               COUNT(DISTINCT employee_name) AS employee_count,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY route_code, route_name, route_group
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["route_code", "route_name", "route_group", "employee_count", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    ).fillna("")
    by_employee = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 100 employee_hrm, employee_name, postman_code,
               COUNT(DISTINCT route_code) AS route_count,
               COUNT(*) AS item_total,
               SUM(CAST(weight_kg AS float)) AS total_weight_kg,
               SUM(CAST(delivery_wage AS float)) AS total_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        GROUP BY employee_hrm, employee_name, postman_code
        ORDER BY total_wage DESC, item_total DESC;
        """,
        ["employee_hrm", "employee_name", "postman_code", "route_count", "item_total", "total_weight_kg", "total_wage"],
        timeout=120,
    ).fillna("")
    details = run_local_sql(
        WAREHOUSE_DB_NAME,
        f"""
        SELECT TOP 300 route_code, route_name, route_group, employee_hrm, employee_name, postman_code,
               status_code, service_name_payroll, type_name_payroll, lading_code, quantity, weight_kg, delivery_wage
        FROM ops.delivery_detail
        WHERE {where_positive}
        ORDER BY CAST(delivery_wage AS float) DESC, CAST(weight_kg AS float) DESC;
        """,
        [
            "route_code",
            "route_name",
            "route_group",
            "employee_hrm",
            "employee_name",
            "postman_code",
            "status_code",
            "service_name_payroll",
            "type_name_payroll",
            "lading_code",
            "quantity",
            "weight_kg",
            "delivery_wage",
        ],
        timeout=120,
    ).fillna("")

    summary = summary_df.iloc[0]
    response["summary"] = {
        "row_count": int(float(summary["row_count"] or 0)),
        "item_total": int(float(summary["item_total"] or 0)),
        "total_weight_kg": round(float(summary["total_weight_kg"] or 0), 3),
        "total_wage": round(float(summary["total_wage"] or 0), 2),
        "employee_count": int(float(summary["employee_count"] or 0)),
        "route_count": int(float(summary["route_count"] or 0)),
        "adjustment_count": int(float(summary["adjustment_count"] or 0)),
        "top_employee": str(by_employee.iloc[0]["employee_name"]) if not by_employee.empty else "",
        "top_route": str(by_route.iloc[0]["route_name"]) if not by_route.empty else "",
        "top_service": str(by_service.iloc[0]["type_name_payroll"]) if not by_service.empty else "",
    }
    response["by_service"] = by_service.to_dict(orient="records")
    response["by_route"] = by_route.to_dict(orient="records")
    response["by_employee"] = by_employee.to_dict(orient="records")
    response["details"] = details.to_dict(orient="records")
    return response
