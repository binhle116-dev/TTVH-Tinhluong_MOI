from __future__ import annotations

from ..config import DEFAULT_SQL_SERVER
from ..db import warehouse_ready
from ..offices import BUSINESS_OFFICES, OFFICES, normalize_business_office
from ..repositories.warehouse_repository import data_status_row, warehouse_status_rows
from ..repositories.metadata_repository import fetch_meta
from ..repositories.production_repository import months_for_office
from ..repositories.transport_repository import cached_transport, transport_months_for_office
from ..repositories.collection_repository import cached_collection, collection_months_for_office
from ..repositories.delivery_repository import cached_delivery, delivery_months_for_office
from ..services.labor_service import cached_labor_directory


def build_system_info(office_code: str) -> dict:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    office = OFFICES[sql_code] if sql_code and sql_code in OFFICES else None
    meta = fetch_meta(office) if office else {"latest_item_relevant": "", "latest_item_any": "", "latest_transit_relevant": "", "latest_transit_any": ""}
    transport = cached_transport()
    collection = cached_collection()
    delivery = cached_delivery()
    return {
        "server": office.server if office else DEFAULT_SQL_SERVER,
        "office_code": business["code"],
        "office_name": business["name"],
        "database": office.database if office else "Chua co Database",
        "pos_code": office.pos_code if office else business["code"],
        "months": months_for_office(office) if office else [],
        "latest_item_relevant": meta["latest_item_relevant"],
        "latest_item_any": meta["latest_item_any"],
        "latest_transit_relevant": meta["latest_transit_relevant"],
        "latest_transit_any": meta["latest_transit_any"],
        "transport_months": transport_months_for_office(business["code"]),
        "transport_file_count": len(transport.get("files", [])),
        "collection_months": collection_months_for_office(business["code"]),
        "collection_file_count": len(collection.get("files", [])),
        "delivery_months": delivery_months_for_office(business["code"]),
        "delivery_file_count": len(delivery.get("files", [])),
        "transport_note": "VCC2 doc tu file Excel lai xe van chuyen, tinh tien theo km/kg.",
        "collection_note": "Thu gom doc truc tiep tu Google Sheets va chi lay dong co ma tuyen/ten tuyen.",
        "delivery_note": "Phat doc tu file XLSB co che phat; san luong theo QUANTITY, luong theo cac cot cong thuc cuoi sheet CT.",
        "source_note": "Du lieu SQL ap dung cho cong doan da co Database; cac cong doan con lai dung Excel hoac cho bo sung.",
    }


def fallback_data_status_rows(user: dict) -> list[dict]:
    rows = []
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    labor_payload = None
    warehouse_is_ready = warehouse_ready()
    for code in allowed:
        business = BUSINESS_OFFICES[code]
        office_name = business["name"]
        sql_code = business.get("sql_code")
        if sql_code and sql_code in OFFICES:
            try:
                months = months_for_office(OFFICES[sql_code])
                rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", months))
            except Exception as exc:
                rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", [], None, None, "ERROR", f"Loi kiem tra SQL: {str(exc)[:160]}"))
        else:
            rows.append(data_status_row(code, office_name, "Khai thac / Qua giang", "sql", [], None, None, "WARN", "Buu cuc chua cau hinh SQL"))

        checks = [
            ("Van chuyen", "excel", transport_months_for_office),
            ("Thu gom", "google_sheet", collection_months_for_office),
            ("Phat", "warehouse" if warehouse_is_ready else "excel", delivery_months_for_office),
        ]
        for process_name, source_type, loader in checks:
            try:
                months = loader(code)
                rows.append(data_status_row(code, office_name, process_name, source_type, months))
            except Exception as exc:
                rows.append(data_status_row(code, office_name, process_name, source_type, [], None, None, "ERROR", f"Loi kiem tra nguon: {str(exc)[:160]}"))

        try:
            if labor_payload is None:
                labor_payload = cached_labor_directory()
            labor_rows = [row for row in labor_payload.get("rows", []) if str(row.get("office_code")) == code]
            rows.append(
                data_status_row(
                    code,
                    office_name,
                    "Lao dong",
                    "warehouse" if warehouse_is_ready else "excel",
                    [],
                    len(labor_rows),
                    None,
                    "OK" if labor_rows else "WARN",
                    "Co danh muc lao dong" if labor_rows else "Chua thay danh muc lao dong",
                )
            )
        except Exception as exc:
            rows.append(data_status_row(code, office_name, "Lao dong", "config", [], None, None, "ERROR", f"Loi kiem tra lao dong: {str(exc)[:160]}"))
    return rows


def build_data_status(user: dict) -> dict:
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    try:
        warehouse_rows = warehouse_status_rows(allowed)
    except Exception:
        warehouse_rows = []
    fallback_rows = fallback_data_status_rows(user)
    seen = {(row["office_code"], row["process_name"]) for row in warehouse_rows if row["status"] == "OK"}
    merged = warehouse_rows + [row for row in fallback_rows if (row["office_code"], row["process_name"]) not in seen]
    order = {code: index for index, code in enumerate(allowed)}
    merged.sort(key=lambda row: (order.get(row["office_code"], 999), row["process_name"]))
    return {"rows": merged}
