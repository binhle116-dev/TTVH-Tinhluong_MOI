from pathlib import Path

import pandas as pd

from webapp.repositories import collection_repository


def test_collection_repository_import_and_month_helpers():
    assert callable(collection_repository.cached_collection)
    assert callable(collection_repository.collection_data)
    assert callable(collection_repository.collection_months_for_office)
    assert callable(collection_repository.add_collection_wages)
    assert collection_repository.collection_month_from_filename(Path("Thu gom thang 06_2026.xlsx")) == 6
    assert collection_repository.collection_month_from_sheet_name("SLTG T6") == 6
    assert collection_repository.collection_vehicle_order("Xe máy") == 1


def test_collection_data_filters_by_month_and_alias(monkeypatch):
    summary_df = pd.DataFrame(
        [
            {"OfficeName": "BCVH Huong Tra", "Thang": 6, "TongSanLuong": 10},
            {"OfficeName": "BCVH Phu Loc", "Thang": 5, "TongSanLuong": 20},
        ]
    )
    detail_df = pd.DataFrame(
        [
            {"OfficeName": "BCVH Huong Tra", "Thang": 6, "TongSanLuong": 10},
            {"OfficeName": "BCVH Phu Loc", "Thang": 5, "TongSanLuong": 20},
        ]
    )

    monkeypatch.setattr(collection_repository, "cached_collection", lambda: {"summaries": summary_df, "details": detail_df})
    monkeypatch.setattr(collection_repository, "office_aliases", lambda office_code, alias_key: {"bcvh huong tra"})

    filtered_summary, filtered_detail = collection_repository.collection_data("530100", 6)

    assert len(filtered_summary) == 1
    assert len(filtered_detail) == 1
    assert int(filtered_summary.iloc[0]["Thang"]) == 6


def test_add_collection_wages_uses_pricing(monkeypatch):
    detail_df = pd.DataFrame(
        [
            {
                "OfficeName": "BCVH Thuan Hoa",
                "PhuongTien": "Xe máy",
                "Den2kgTong": 2,
                "Tren2Den5kg": 1,
                "Tren5Den10kg": 0,
                "Tren10kg": 0,
            }
        ]
    )
    pricing_payload = {
        "pricing_rows": [
            {"office_group_key": "bcvh thuan hoa", "vehicle_key": "xe may", "weight_key": "den 2kg", "rate_value": 1000},
            {"office_group_key": "bcvh thuan hoa", "vehicle_key": "xe may", "weight_key": "tren 2kg den 5kg", "rate_value": 2000},
        ]
    }

    monkeypatch.setattr(collection_repository, "cached_collection", lambda: pricing_payload)

    priced = collection_repository.add_collection_wages(detail_df)

    assert float(priced.iloc[0]["WageDen2kg"]) == 2000
    assert float(priced.iloc[0]["WageTren2Den5kg"]) == 2000
    assert float(priced.iloc[0]["TongTienCong"]) == 4000
