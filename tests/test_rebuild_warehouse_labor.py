import pandas as pd

import scripts.rebuild_warehouse as rebuild_warehouse


def test_labor_frame_reads_source_when_warehouse_payload_is_empty(monkeypatch):
    source_frame = pd.DataFrame(
        [
            {
                "employee_code": "123",
                "employee_name": "Nguyen Van A",
                "office_raw_name": "KTC1 Huế 1",
                "phone": "0905",
                "job_title": "236 Khai thác",
                "contract_type": "HD",
            }
        ]
    )

    monkeypatch.setattr(rebuild_warehouse, "read_labor_source_frame", lambda: (source_frame, list(source_frame.columns), 0.0, None))

    frame = rebuild_warehouse.labor_frame()

    assert len(frame) == 1
    assert frame.iloc[0]["office_code"] == "530100"
    assert frame.iloc[0]["office_name"] == "KTC1 Huế 1"
    assert frame.iloc[0]["employee_code"] == "00000123"
    assert frame.iloc[0]["employee_key"] == "HRM::00000123"
    assert bool(frame.iloc[0]["is_mapped"]) is True


def test_labor_frame_marks_unmapped_source_rows(monkeypatch):
    source_frame = pd.DataFrame(
        [
            {
                "employee_code": "",
                "employee_name": "Nhan Su La",
                "office_raw_name": "Chua xac dinh",
                "phone": "",
                "job_title": "Nhan vien",
                "contract_type": "TV",
            }
        ]
    )

    monkeypatch.setattr(rebuild_warehouse, "read_labor_source_frame", lambda: (source_frame, list(source_frame.columns), 0.0, None))

    frame = rebuild_warehouse.labor_frame()

    assert len(frame) == 1
    assert frame.iloc[0]["office_code"] == "UNMAPPED"
    assert frame.iloc[0]["office_name"] == "Chua xac dinh"
    assert bool(frame.iloc[0]["is_mapped"]) is False
