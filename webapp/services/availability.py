from __future__ import annotations

from ..config import LABOR_FILE
from ..offices import BUSINESS_OFFICES, OFFICES, normalize_business_office
from ..repositories.collection_repository import collection_months_for_office
from ..repositories.delivery_repository import delivery_months_for_office
from ..repositories.metadata_repository import build_days_by_month
from ..repositories.production_repository import months_for_office
from ..repositories.transport_repository import transport_months_for_office


def process_flags_for_office(office_code: str) -> dict[str, bool]:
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
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    if module not in {None, "overview", "production", "transit", "today", "wages", "downloads", "data"} or not sql_code or sql_code not in OFFICES:
        return {}
    return build_days_by_month(OFFICES[sql_code])
