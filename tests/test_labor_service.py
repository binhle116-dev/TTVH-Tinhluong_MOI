import pandas as pd

from webapp.services import labor_service


def test_labor_service_import_and_normalizers():
    assert labor_service.normalize_hrm_code("HRM 12345") == "00012345"
    assert labor_service.normalize_hrm_code("0006215x") == "00006215"
    assert labor_service.normalize_postman_code(" bt 01 ") == "BT01"
    assert labor_service.labor_employee_key("123", "Nguyen Van A", "530100") == "HRM::00000123"


def test_apply_labor_identity_crosswalk_updates_delivery_like_frame(monkeypatch):
    monkeypatch.setattr(
        labor_service,
        "cached_labor_directory",
        lambda: {
            "rows": [
                {
                    "office_code": "530100",
                    "employee_code": "00001234",
                    "employee_name": "Nguyen Van A",
                }
            ]
        },
    )
    frame = pd.DataFrame(
        [
            {
                "office_code": "530100",
                "employee_hrm": "",
                "employee_name": "Nguyen Van A",
                "postman_code": " bt01 ",
            }
        ]
    )

    result = labor_service.apply_labor_identity_crosswalk(frame)

    assert result.iloc[0]["employee_hrm"] == "00001234"
    assert result.iloc[0]["employee_name"] == "Nguyen Van A"
    assert result.iloc[0]["postman_code"] == "BT01"


def test_apply_labor_identity_crosswalk_to_transport_updates_hrm(monkeypatch):
    monkeypatch.setattr(
        labor_service,
        "cached_labor_directory",
        lambda: {
            "rows": [
                {
                    "office_code": "530100",
                    "employee_code": "00001234",
                    "employee_name": "Nguyen Van A",
                }
            ]
        },
    )
    frame = pd.DataFrame([{"DonVi": "KTC1 Hue 1", "TenLaiXe": "Nguyen Van A", "MaHRM": ""}])

    result = labor_service.apply_labor_identity_crosswalk_to_transport(frame)

    assert result.iloc[0]["MaHRM"] == "00001234"
    assert result.iloc[0]["TenLaiXe"] == "Nguyen Van A"


def test_resolve_business_office_by_name_maps_bcvh_unicode_aliases():
    assert labor_service.resolve_business_office_by_name("BCVH A Lưới")["code"] == "535790"
    assert labor_service.resolve_business_office_by_name("BCVH Hương Trà")["code"] == "535470"
    assert labor_service.resolve_business_office_by_name("BCVH Hương Thủy")["code"] == "536250"
    assert labor_service.resolve_business_office_by_name("BCVH Phú Lộc")["code"] == "537220"
    assert labor_service.resolve_business_office_by_name("BCVH Thuận Hóa")["code"] == "533140"
    assert labor_service.resolve_business_office_by_name("BCVH Thuận An")["code"] == "537015"
    assert labor_service.resolve_business_office_by_name("KTC1 Huế 1")["code"] == "530100"

def test_resolve_business_office_by_name_maps_labor_ward_and_commune_aliases():
    assert labor_service.resolve_business_office_by_name("TRUNG TÂM VẬN HÀNH")["code"] == "530100"
    assert labor_service.resolve_business_office_by_name("Phường Hương Thủy")["code"] == "536250"
    assert labor_service.resolve_business_office_by_name("Phường Phú Bài")["code"] == "536250"
    assert labor_service.resolve_business_office_by_name("Xã Bình Điền")["code"] == "536250"
    assert labor_service.resolve_business_office_by_name("Xã A Lưới 3")["code"] == "535790"
    assert labor_service.resolve_business_office_by_name("Xã Phú Lộc")["code"] == "537220"

