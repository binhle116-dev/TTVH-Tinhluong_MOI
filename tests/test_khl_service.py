import pandas as pd

from webapp.services import khl_service


def fake_khl_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "_final_result": "Delivered",
                "_is_delivered": True,
                "_j3_ok": True,
                "Tỉnh": "Hue",
                "BCVH": "BCVH A",
                "Tình trạng BCVH": "OK",
                "Ngày (J+3)": 2,
            },
            {
                "_final_result": "Failed",
                "_is_delivered": False,
                "_j3_ok": False,
                "Tỉnh": "Hue",
                "BCVH": "BCVH A",
                "Tình trạng BCVH": "OK",
                "Ngày (J+3)": 5,
            },
        ]
    )


def test_build_khl_summary_from_normalized_dataframe(monkeypatch):
    monkeypatch.setattr(khl_service, "load_normalized_khl", lambda file_path=None: fake_khl_frame())

    payload = khl_service.build_khl_summary("fake.xlsx")

    assert payload["file"] == "fake.xlsx"
    assert payload["total"] == 2
    assert payload["delivered"] == 1
    assert payload["delivered_rate"] == 0.5
    assert payload["j3_available"] == 2
    assert payload["j3_ok"] == 1
    assert payload["j3_rate"] == 0.5


def test_build_khl_by_province_from_normalized_dataframe(monkeypatch):
    monkeypatch.setattr(khl_service, "load_normalized_khl", lambda file_path=None: fake_khl_frame())

    payload = khl_service.build_khl_by_province()

    assert payload["rows"] == [
        {
            "province": "Hue",
            "total": 2,
            "delivered": 1,
            "delivered_rate": 0.5,
            "j3_available": 2,
            "j3_ok": 1,
            "j3_rate": 0.5,
            "avg_days_j3": 3.5,
        }
    ]


def test_build_khl_by_bcvh_from_normalized_dataframe(monkeypatch):
    monkeypatch.setattr(khl_service, "load_normalized_khl", lambda file_path=None: fake_khl_frame())

    payload = khl_service.build_khl_by_bcvh()

    assert payload["rows"] == [
        {
            "bcvh": "BCVH A",
            "total": 2,
            "delivered": 1,
            "delivered_rate": 0.5,
            "health": "OK",
            "avg_days_j3": 3.5,
        }
    ]


def test_build_khl_summary_sets_warning_when_dataframe_empty(monkeypatch):
    monkeypatch.setattr(khl_service, "load_normalized_khl", lambda file_path=None: pd.DataFrame(columns=["_final_result", "_is_delivered", "_j3_ok"]))

    payload = khl_service.build_khl_summary()

    assert payload["total"] == 0
    assert payload["warning"] == "File KHL khong co dong du lieu hop le cho dashboard."
