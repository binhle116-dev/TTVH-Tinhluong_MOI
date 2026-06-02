from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font


ITEM_FILE = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\san_luong_theo_ca_chuan_thang_03_2026_v2.xlsx")
TRANSIT_FILE = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\san_luong_qua_giang_thang_03_2026.xlsx")
OUTPUT_FILE = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\phuong_an_ca_kip_9_nguoi_thang_03_2026.xlsx")


STAFF = ["NV1", "NV2", "NV3", "NV4", "NV5", "NV6", "NV7", "NV8", "NV9"]
CA1_CORE = ["NV1", "NV2", "NV3"]
CA2_CORE = ["NV4", "NV5"]
CA3_CORE = ["NV6", "NV7"]
FLEX = ["NV8", "NV9"]
OFF_ROTATION = ["NV1", "NV2", "NV3", "NV4", "NV5", "NV6", "NV7", "NV8", "NV9"]
WEEKDAY_VN = {
    0: "Thu 2",
    1: "Thu 3",
    2: "Thu 4",
    3: "Thu 5",
    4: "Thu 6",
    5: "Thu 7",
    6: "Chu nhat",
}


def autosize_worksheet(ws) -> None:
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
        for cell in row:
            if cell.row == 1:
                cell.font = Font(bold=True)

    for column_cells in ws.columns:
        values = ["" if cell.value is None else str(cell.value) for cell in column_cells]
        max_len = max(len(v) for v in values) if values else 0
        ws.column_dimensions[column_cells[0].column_letter].width = min(max(max_len + 2, 12), 80)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def load_item_daily_shift_totals() -> dict[int, dict[str, int]]:
    wb = load_workbook(ITEM_FILE, read_only=True, data_only=True)
    ws = wb["ChiTiet"]
    totals = defaultdict(lambda: defaultdict(int))
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        _loai, ca, ngay, _thang, _nam, _weight, so_luong = row
        if ngay is None or ca is None or so_luong is None:
            continue
        totals[int(ngay)][str(ca)] += int(so_luong)
    return totals


def load_transit_daily_shift_bags() -> dict[int, dict[str, int]]:
    wb = load_workbook(TRANSIT_FILE, read_only=True, data_only=True)
    ws = wb["TongHopDichVu"]
    totals = defaultdict(lambda: defaultdict(int))
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        ngay, _thang, _nam, _ngay_ca, ca, _service, so_tui, _tong_sl, _tong_kg = row
        if ngay is None or ca is None or so_tui is None:
            continue
        totals[int(ngay)][str(ca)] += int(so_tui)
    return totals


def build_support_priority(item_totals: dict[int, dict[str, int]], transit_totals: dict[int, dict[str, int]]) -> dict[int, str]:
    priorities = {}
    item_shift_avg = {
        "CA1": sum(item_totals[d].get("CA1", 0) for d in item_totals) / max(len(item_totals), 1),
        "CA2": sum(item_totals[d].get("CA2", 0) for d in item_totals) / max(len(item_totals), 1),
        "CA3": sum(item_totals[d].get("CA3", 0) for d in item_totals) / max(len(item_totals), 1),
    }
    transit_shift_avg = {
        "CA1": sum(transit_totals[d].get("CA1", 0) for d in transit_totals) / max(len(transit_totals), 1),
        "CA2": sum(transit_totals[d].get("CA2", 0) for d in transit_totals) / max(len(transit_totals), 1),
        "CA3": sum(transit_totals[d].get("CA3", 0) for d in transit_totals) / max(len(transit_totals), 1),
    }

    for ngay in range(1, 32):
        scores = {}
        for ca in ["CA1", "CA2", "CA3"]:
            item_score = item_totals.get(ngay, {}).get(ca, 0) / item_shift_avg[ca] if item_shift_avg[ca] else 0
            transit_score = transit_totals.get(ngay, {}).get(ca, 0) / transit_shift_avg[ca] if transit_shift_avg[ca] else 0
            scores[ca] = item_score * 0.6 + transit_score * 0.4
        priorities[ngay] = max(scores, key=scores.get)
    return priorities


def assign_day(off_staff: str, support_priority: str) -> dict[str, str]:
    ca1 = CA1_CORE.copy()
    ca2 = CA2_CORE.copy()
    ca3 = CA3_CORE.copy()
    flex_pool = FLEX.copy()

    if off_staff in ca1:
        ca1.remove(off_staff)
        ca1.append("NV8")
        flex_pool.remove("NV8")
    elif off_staff in ca2:
        ca2.remove(off_staff)
        ca2.append("NV9")
        flex_pool.remove("NV9")
    elif off_staff in ca3:
        ca3.remove(off_staff)
        ca3.append("NV8")
        flex_pool.remove("NV8")
    elif off_staff in flex_pool:
        flex_pool.remove(off_staff)

    support_staff = flex_pool[0] if flex_pool else ""

    note = {
        "CA1": "Tang cuong CA1 09:00-13:00, uu tien chia chon va quet den.",
        "CA2": "Tang cuong CA2 13:00-21:00, uu tien tui qua giang va dong chuyen.",
        "CA3": "Tang cuong CA3 21:00-01:00, uu tien don dong va giai phong ton cuoi ngay.",
    }[support_priority]

    return {
        "CA1_1": ca1[0],
        "CA1_2": ca1[1],
        "CA1_3": ca1[2],
        "CA2_1": ca2[0],
        "CA2_2": ca2[1],
        "CA3_1": ca3[0],
        "CA3_2": ca3[1],
        "HoTro": support_staff,
        "Nghi": off_staff,
        "UuTienHoTro": support_priority,
        "GhiChu": note,
    }


def build_month_schedule() -> pd.DataFrame:
    item_totals = load_item_daily_shift_totals()
    transit_totals = load_transit_daily_shift_bags()
    priorities = build_support_priority(item_totals, transit_totals)

    start_date = date(2026, 3, 1)
    end_date = date(2026, 3, 31)

    rows = []
    current = start_date
    idx = 0
    while current <= end_date:
        off_staff = OFF_ROTATION[idx % len(OFF_ROTATION)]
        assignment = assign_day(off_staff, priorities[current.day])
        rows.append(
            {
                "Ngay": current.isoformat(),
                "Thu": WEEKDAY_VN[current.weekday()],
                **assignment,
            }
        )
        current += timedelta(days=1)
        idx += 1

    return pd.DataFrame(rows)


def build_guidance_sheet() -> pd.DataFrame:
    rows = [
        ("Nhan dinh chinh", "9 nguoi khong du de duy tri 4-2-3 moi ngay neu van phai co nghi phep/nghi bu."),
        ("Phuong an van hanh de xuat", "3 nguoi CA1 + 2 nguoi CA2 + 2 nguoi CA3 + 1 nguoi ho tro + 1 nguoi nghi."),
        ("Khi cao diem CA1", "Nguoi ho tro day vao CA1, thanh 4-2-2."),
        ("Khi cao diem qua giang CA2", "Nguoi ho tro day vao CA2, thanh 3-3-2."),
        ("Khi cao diem CA3", "Nguoi ho tro day vao CA3, thanh 3-2-3."),
        ("Dinh bien ly tuong", "Neu muon duy tri co dinh 4-2-3 va van co nghi hop ly, nen co toi thieu 11 nguoi."),
        ("Khung gio CA1", "05:00 - 13:00"),
        ("Khung gio CA2", "13:00 - 21:00"),
        ("Khung gio CA3", "21:00 - 05:00 ngay hom sau"),
        ("Phan cong nhom", "NV1-NV3 core CA1, NV4-NV5 core CA2, NV6-NV7 core CA3, NV8-NV9 linh hoat."),
        ("Luu y", "Thay NV1..NV9 bang ten that. Nguoi linh hoat phai duoc dao tao du ca 3 khau: buu gui, qua giang, dong chuyen."),
    ]
    return pd.DataFrame(rows, columns=["NoiDung", "ChiTiet"])


def build_slots_sheet() -> pd.DataFrame:
    rows = [
        ("CA1_1", "05:00-13:00", "Nhan/chia chon buu gui", "Co mat dau ca"),
        ("CA1_2", "05:00-13:00", "Quet/phan huong", "Co mat dau ca"),
        ("CA1_3", "05:00-13:00", "Tui/chuyen/noi bo", "Co mat dau ca"),
        ("CA2_1", "13:00-21:00", "Buu gui va ton chieu", "Co mat dau ca"),
        ("CA2_2", "13:00-21:00", "Qua giang, tui, dong chuyen", "Co mat dau ca"),
        ("CA3_1", "21:00-05:00", "Don den, khai thac, giai phong ton", "Co mat dau ca"),
        ("CA3_2", "21:00-05:00", "Tui/chuyen/qua giang dem", "Co mat dau ca"),
        ("HoTro", "Linh hoat", "Day vao ca cao diem", "Uu tien theo cot UuTienHoTro"),
        ("Nghi", "Nghi", "Nghi luan phien", "1 nguoi/ngay theo vong 9 ngay"),
    ]
    return pd.DataFrame(rows, columns=["ViTri", "KhungGio", "NhiemVu", "GhiChu"])


def build_summary_sheet(schedule_df: pd.DataFrame) -> pd.DataFrame:
    counts = defaultdict(int)
    for col in ["CA1_1", "CA1_2", "CA1_3", "CA2_1", "CA2_2", "CA3_1", "CA3_2", "HoTro", "Nghi"]:
        for name in schedule_df[col]:
            counts[name] += 1
    rows = [(name, counts.get(name, 0)) for name in STAFF]
    return pd.DataFrame(rows, columns=["NhanSu", "SoLanXuatHienTrongLich"])


def main() -> None:
    schedule_df = build_month_schedule()
    guidance_df = build_guidance_sheet()
    slots_df = build_slots_sheet()
    summary_df = build_summary_sheet(schedule_df)

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        guidance_df.to_excel(writer, sheet_name="KhuyenNghi", index=False)
        slots_df.to_excel(writer, sheet_name="CauTrucNgay", index=False)
        schedule_df.to_excel(writer, sheet_name="LichThang03_2026", index=False)
        summary_df.to_excel(writer, sheet_name="TongHopPhanCong", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])

    print(f"Da tao file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
