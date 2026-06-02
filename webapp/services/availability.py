from __future__ import annotations

from collections.abc import Callable

from fastapi import HTTPException

from ..config import LABOR_FILE
from ..offices import BUSINESS_OFFICES, OFFICES, normalize_business_office


_months_for_office: Callable[[object], list[int]] | None = None
_transport_months_for_office: Callable[[str], list[int]] | None = None
_collection_months_for_office: Callable[[str], list[int]] | None = None
_delivery_months_for_office: Callable[[str], list[int]] | None = None
_build_days_by_month: Callable[[object], dict[str, list[int]]] | None = None


def register_availability_dependencies(
    *,
    months_for_office: Callable[[object], list[int]],
    transport_months_for_office: Callable[[str], list[int]],
    collection_months_for_office: Callable[[str], list[int]],
    delivery_months_for_office: Callable[[str], list[int]],
    build_days_by_month: Callable[[object], dict[str, list[int]]],
) -> None:
    global _months_for_office
    global _transport_months_for_office
    global _collection_months_for_office
    global _delivery_months_for_office
    global _build_days_by_month

    _months_for_office = months_for_office
    _transport_months_for_office = transport_months_for_office
    _collection_months_for_office = collection_months_for_office
    _delivery_months_for_office = delivery_months_for_office
    _build_days_by_month = build_days_by_month


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Availability dependency is not configured: {name}")
    return value


def process_flags_for_office(office_code: str) -> dict[str, bool]:
    transport_months_for_office = _require_dependency(_transport_months_for_office, "transport_months_for_office")
    collection_months_for_office = _require_dependency(_collection_months_for_office, "collection_months_for_office")
    delivery_months_for_office = _require_dependency(_delivery_months_for_office, "delivery_months_for_office")

    meta = BUSINESS_OFFICES.get(str(office_code), {})
    has_sql = bool(meta.get("sql_code"))
    collection_available = collection_months_for_office(str(office_code)) != []
    transport_available = transport_months_for_office(str(office_code)) != []
    delivery_available = delivery_months_for_office(str(office_code)) != []
    labor_available = LABOR_FILE.exists()
    wages_available = has_sql or collection_available or transport_available or delivery_available or LABOR_FILE.exists()
    return {
        "overview": has_sql,
        "production": has_sql,
        "transit": has_sql,
        "transport": transport_available,
        "collection": collection_available,
        "delivery": delivery_available,
        "today": has_sql,
        "wages": wages_available,
        "labor": labor_available,
    }


def public_offices_for_user(user: dict) -> list[dict]:
    allowed = user.get("allowed_offices", [])
    results = []
    for code in allowed:
        meta = BUSINESS_OFFICES.get(str(code))
        if not meta:
            continue
        results.append(
            {
                "code": meta["code"],
                "name": meta["name"],
                "sql_code": meta.get("sql_code"),
                "processes": process_flags_for_office(meta["code"]),
            }
        )
    return results


def available_months_for_module(office_code: str, module: str | None) -> list[int]:
    months_for_office = _require_dependency(_months_for_office, "months_for_office")
    transport_months_for_office = _require_dependency(_transport_months_for_office, "transport_months_for_office")
    collection_months_for_office = _require_dependency(_collection_months_for_office, "collection_months_for_office")
    delivery_months_for_office = _require_dependency(_delivery_months_for_office, "delivery_months_for_office")

    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    months: set[int] = set()
    if module in {None, "overview", "production", "transit", "today", "downloads", "data"} and sql_code and sql_code in OFFICES:
        months.update(months_for_office(OFFICES[sql_code]))
    if module in {None, "wages"} and sql_code and sql_code in OFFICES:
        months.update(months_for_office(OFFICES[sql_code]))
    if module in {None, "wages"}:
        months.update(transport_months_for_office(business["code"]))
        months.update(collection_months_for_office(business["code"]))
        months.update(delivery_months_for_office(business["code"]))
    if module in {None, "transport", "downloads", "data"}:
        months.update(transport_months_for_office(business["code"]))
    if module in {None, "collection", "downloads", "data"}:
        months.update(collection_months_for_office(business["code"]))
    if module in {None, "delivery", "downloads", "data"}:
        months.update(delivery_months_for_office(business["code"]))
    return sorted(months)


def days_by_month_for_module(office_code: str, module: str | None) -> dict[str, list[int]]:
    build_days_by_month = _require_dependency(_build_days_by_month, "build_days_by_month")

    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    if module not in {None, "overview", "production", "transit", "today", "wages", "downloads", "data"} or not sql_code or sql_code not in OFFICES:
        return {}
    return build_days_by_month(OFFICES[sql_code])
