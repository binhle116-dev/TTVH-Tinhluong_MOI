from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException

from .config import DEFAULT_SQL_PASSWORD, DEFAULT_SQL_SERVER, DEFAULT_SQL_USERNAME, SQL_TRUSTED_CONNECTION, office_sql_config
from .utils.office_names import get_canonical_office_name


@dataclass(frozen=True)
class OfficeConfig:
    code: str
    name: str
    database: str
    pos_code: str
    server: str = DEFAULT_SQL_SERVER
    username: str = DEFAULT_SQL_USERNAME
    password: str = DEFAULT_SQL_PASSWORD
    trusted_connection: bool = SQL_TRUSTED_CONNECTION
    exclude_machine: str | None = None


OFFICES = {
    "530100": OfficeConfig(
        code="530100",
        name="BÆ°u cá»¥c Khai thÃ¡c cáº¥p 1 Huáº¿",
        pos_code="530100",
        exclude_machine="530100-HUE",
        **office_sql_config("530100", "BCCP530100_2024"),
    ),
    "535470": OfficeConfig(
        code="535470",
        name="BÆ°u cá»¥c váº­n hÃ nh HÆ°Æ¡ng TrÃ ",
        pos_code="535470",
        exclude_machine=None,
        **office_sql_config("535470", "BCCP535470"),
    ),
    "536250": OfficeConfig(
        code="536250",
        name="BCVH HÆ°Æ¡ng Thá»§y",
        pos_code="536250",
        exclude_machine=None,
        **office_sql_config("536250", "BCCP536250"),
    ),
    "537220": OfficeConfig(
        code="537220",
        name="BCVH PhÃº Lá»™c",
        pos_code="537220",
        exclude_machine=None,
        **office_sql_config("537220", "BCCP.537220"),
    ),
}

BUSINESS_OFFICES = {
    "533140": {
        "code": "533140",
        "name": "BCVH Thuáº­n HÃ³a",
        "sql_code": None,
        "labor_aliases": ["BCVH Thu\u1eadn H\u00f3a", "B\u01b0u c\u1ee5c V\u1eadn h\u00e0nh Thu\u1eadn H\u00f3a"],
        "collection_aliases": ["BCVH Thuáº­n HÃ³a"],
        "transport_aliases": ["BCVH Thuáº­n HÃ³a", "BÆ°u cá»¥c Váº­n hÃ nh Thuáº­n HÃ³a", "BÆ°u cá»¥c Váº­n hÃ nh Thuáº­n HoÃ¡"],
    },
    "535470": {
        "code": "535470",
        "name": "BCVH HÆ°Æ¡ng TrÃ ",
        "sql_code": "535470",
        "labor_aliases": ["BCVH H\u01b0\u01a1ng Tr\u00e0", "B\u01b0u c\u1ee5c V\u1eadn h\u00e0nh H\u01b0\u01a1ng Tr\u00e0"],
        "collection_aliases": ["BCVH HÆ°Æ¡ng TrÃ "],
        "transport_aliases": ["BCVH HÆ°Æ¡ng TrÃ ", "BÆ°u cá»¥c Váº­n hÃ nh HÆ°Æ¡ng TrÃ ", "BÆ°u cá»¥c váº­n hÃ nh HÆ°Æ¡ng TrÃ ", "BĐ Phong Điền", "BĐ KV HTA-QĐN"],
    },
    "535790": {
        "code": "535790",
        "name": "BCVH A LÆ°á»›i",
        "sql_code": None,
        "labor_aliases": ["BCVH A L\u01b0\u1edbi", "B\u01b0u c\u1ee5c V\u1eadn h\u00e0nh A L\u01b0\u1edbi", "X\u00e3 A L\u01b0\u1edbi 3"],
        "collection_aliases": ["BCVH A LÆ°á»›i", "BCVH A LÆ°Æ¡Ìi"],
        "transport_aliases": ["BCVH A LÆ°á»›i", "BCVH A LÆ°Æ¡Ìi"],
    },
    "536250": {
        "code": "536250",
        "name": "BCVH HÆ°Æ¡ng Thá»§y",
        "sql_code": None,
        "labor_aliases": ["BCVH H\u01b0\u01a1ng Th\u1ee7y", "B\u01b0u c\u1ee5c V\u1eadn h\u00e0nh H\u01b0\u01a1ng Th\u1ee7y", "Ph\u01b0\u1eddng H\u01b0\u01a1ng Th\u1ee7y", "Ph\u01b0\u1eddng Ph\u00fa B\u00e0i", "X\u00e3 B\u00ecnh \u0110i\u1ec1n"],
        "collection_aliases": ["BCVH HÆ°Æ¡ng Thá»§y", "BCVH HÆ°Æ¡ng ThuyÌ‰"],
        "transport_aliases": ["BCVH HÆ°Æ¡ng Thá»§y", "BCVH HÆ°Æ¡ng ThuyÌ‰", "BÆ°u cá»¥c Váº­n hÃ nh HÆ°Æ¡ng Thá»§y", "BÆ°u cá»¥c Váº­n hÃ nh HÆ°Æ¡ng ThuyÌ‰", "BĐ Hương Thủy"],
    },
    "537015": {
        "code": "537015",
        "name": "BCVH Thuáº­n An",
        "sql_code": None,
        "labor_aliases": ["BCVH Thu\u1eadn An", "B\u01b0u c\u1ee5c V\u1eadn h\u00e0nh Thu\u1eadn An"],
        "collection_aliases": ["BCVH Thuáº­n An"],
        "transport_aliases": ["BCVH Thuáº­n An"],
    },
    "537220": {
        "code": "537220",
        "name": "BCVH PhÃº Lá»™c",
        "sql_code": None,
        "labor_aliases": ["BCVH Ph\u00fa L\u1ed9c", "B\u01b0u c\u1ee5c V\u1eadn h\u00e0nh Ph\u00fa L\u1ed9c", "X\u00e3 Ph\u00fa L\u1ed9c"],
        "collection_aliases": ["BCVH PhÃº Lá»™c"],
        "transport_aliases": ["BCVH PhÃº Lá»™c", "BÆ°u cá»¥c Váº­n hÃ nh PhÃº Lá»™c", "BÆ°u cá»¥c Váº­n hÃ nh PhuÌ LÃ´Ì£c", "BĐ Phú Lộc"],
    },
    "530100": {
        "code": "530100",
        "name": "KTC1 Huáº¿ 1",
        "sql_code": "530100",
        "labor_aliases": ["KTC1 Hu\u1ebf 1", "BCKTC1", "BC KTC1 Hu\u1ebf", "B\u01b0u c\u1ee5c Khai th\u00e1c c\u1ea5p 1 Hu\u1ebf", "TRUNG T\u00c2M V\u1eacN H\u00c0NH"],
        "collection_aliases": ["KTC1 Huáº¿ 1"],
        "transport_aliases": ["KTC1 Huáº¿ 1", "BC KTC1 Huáº¿", "BÆ°u cá»¥c Khai thÃ¡c cáº¥p 1 Huáº¿", "Äá»™i váº­n chuyá»ƒn - BÄ TP Huáº¿", "TT KTVC"],
    },
}

BUSINESS_OFFICES["536250"]["sql_code"] = "536250"
BUSINESS_OFFICES["537220"]["sql_code"] = "537220"


def _canonicalize_office_configs() -> dict[str, OfficeConfig]:
    normalized: dict[str, OfficeConfig] = {}
    for code, office in OFFICES.items():
        normalized[code] = OfficeConfig(
            code=office.code,
            name=get_canonical_office_name(code, office.name),
            database=office.database,
            pos_code=office.pos_code,
            server=office.server,
            username=office.username,
            password=office.password,
            trusted_connection=office.trusted_connection,
            exclude_machine=office.exclude_machine,
        )
    return normalized


def _canonicalize_business_offices() -> dict[str, dict]:
    normalized: dict[str, dict] = {}
    for code, meta in BUSINESS_OFFICES.items():
        item = dict(meta)
        item["name"] = get_canonical_office_name(code, item.get("name"))
        normalized[code] = item
    return normalized


OFFICES = _canonicalize_office_configs()
BUSINESS_OFFICES = _canonicalize_business_offices()


def business_office_codes() -> list[str]:
    return list(BUSINESS_OFFICES.keys())


def normalize_business_office(office_code: str | None) -> dict:
    if not office_code:
        return BUSINESS_OFFICES["530100"]
    office = BUSINESS_OFFICES.get(str(office_code))
    if not office:
        raise HTTPException(status_code=400, detail="office khong hop le")
    return office


def resolve_user_business_office(user: dict, office_code: str | None) -> dict:
    allowed = [code for code in user.get("allowed_offices", []) if code in BUSINESS_OFFICES]
    requested = office_code or user.get("default_office") or (allowed[0] if allowed else "530100")
    if requested not in allowed:
        raise HTTPException(status_code=403, detail="Ban khong duoc phep xem buu cuc nay")
    return normalize_business_office(requested)


def resolve_user_sql_office(user: dict, office_code: str | None, process_name: str = "cong doan nay") -> tuple[dict, OfficeConfig]:
    business = resolve_user_business_office(user, office_code)
    sql_code = business.get("sql_code")
    if not sql_code or sql_code not in OFFICES:
        raise HTTPException(status_code=400, detail=f"{business['name']} chua co Database cho {process_name}")
    return business, OFFICES[sql_code]


def resolve_user_office(user: dict, office_code: str | None) -> OfficeConfig:
    return resolve_user_sql_office(user, office_code, "cong doan SQL")[1]


def normalize_office(office_code: str | None) -> OfficeConfig:
    if not office_code:
        return OFFICES["530100"]
    office = OFFICES.get(str(office_code))
    if not office:
        raise HTTPException(status_code=400, detail="office khÃ´ng há»£p lá»‡")
    return office
