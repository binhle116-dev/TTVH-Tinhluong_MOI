from webapp.services.availability import public_offices_for_user
from webapp.utils.office_names import (
    CANONICAL_OFFICE_NAMES,
    contains_mojibake,
    get_canonical_office_name,
    normalize_office_name,
)


def test_canonical_office_names_cover_all_expected_codes():
    assert CANONICAL_OFFICE_NAMES == {
        "530100": "KTC1 Huế 1",
        "533140": "BCVH Thuận Hóa",
        "535470": "BCVH Hương Trà",
        "535790": "BCVH A Lưới",
        "536250": "BCVH Hương Thủy",
        "537015": "BCVH Thuận An",
        "537220": "BCVH Phú Lộc",
    }


def test_contains_mojibake_detects_broken_names():
    assert contains_mojibake("KTC1 Huáº¿ 1") is True
    assert contains_mojibake("BCVH Thuáº­n HÃ³a") is True
    assert contains_mojibake("BCVH Hương Trà") is False


def test_get_canonical_office_name_returns_expected_values():
    assert get_canonical_office_name("530100") == "KTC1 Huế 1"
    assert get_canonical_office_name("537220") == "BCVH Phú Lộc"


def test_normalize_office_name_prefers_canonical_name():
    assert normalize_office_name("535470", "BCVH Huong Tra") == "BCVH Hương Trà"
    assert normalize_office_name("999999", "Ten tu do") == "Ten tu do"


def test_public_offices_for_user_returns_canonical_names(monkeypatch):
    monkeypatch.setattr(
        "webapp.services.availability.process_status_for_office",
        lambda office_code: (
            {
                "overview": "available",
                "production": "available",
                "transit": "available",
                "transport": "empty",
                "collection": "empty",
                "delivery": "empty",
                "today": "available",
                "wages": "available",
                "labor": "available",
            },
            {},
        ),
    )
    monkeypatch.setattr(
        "webapp.services.availability.process_flags_for_office",
        lambda office_code: {
            "overview": True,
            "production": True,
            "transit": True,
            "transport": False,
            "collection": False,
            "delivery": False,
            "today": True,
            "wages": True,
            "labor": True,
        },
    )

    rows = public_offices_for_user({"allowed_offices": ["530100", "537220"]})

    assert rows[0]["name"] == "KTC1 Huế 1"
    assert rows[1]["name"] == "BCVH Phú Lộc"
    assert all(not contains_mojibake(row["name"]) for row in rows)
