import pandas as pd

from webapp.offices import OFFICES
from webapp.services import shift_allocation_service


def test_shift_allocation_service_import_and_empty_schedule():
    frame = shift_allocation_service.read_ktc1_shift_schedule(4, 2026)

    assert isinstance(frame, pd.DataFrame)
    assert list(frame.columns) == ["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"]
    assert callable(shift_allocation_service.allocate_office_wage_by_shift_schedule)


def test_allocate_office_wage_by_shift_schedule_with_fake_data():
    office = OFFICES["530100"]
    schedule_df = pd.DataFrame(
        [
            {
                "day": 1,
                "shift_code": "CA1",
                "employee_name": "Worker A",
                "employee_code": "123",
                "job": "Khai thac",
                "factor": 1.0,
                "total_factor": 3.0,
            },
            {
                "day": 1,
                "shift_code": "CA1",
                "employee_name": "Worker B",
                "employee_code": "456",
                "job": "Qua giang",
                "factor": 1.0,
                "total_factor": 3.0,
            },
        ]
    )
    totals = {
        (1, "CA1"): {
            "items_wage": 100.0,
            "items_count": 10,
            "transit_wage": 60.0,
            "transit_bags": 6,
            "transit_weight_kg": 12.0,
        }
    }

    summary_rows, detail_rows = shift_allocation_service.allocate_office_wage_by_shift_schedule(office, 3, 2026, schedule_df, totals)

    assert len(summary_rows) == 2
    assert len(detail_rows) == 4
    assert round(sum(row["total_wage"] for row in summary_rows), 2) == 160.0
    assert round(sum(row["wage"] for row in detail_rows), 2) == 160.0
    assert {row["process_name"] for row in summary_rows} == {"Khai thác", "Quá giang"}
