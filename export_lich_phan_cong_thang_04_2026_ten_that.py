from collections import defaultdict
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font


BASE_DIR = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\Data webapp san luong khai thac")
ANALYSIS_FILE = BASE_DIR / "phan_tich_bo_tri_lao_dong_thang_04_2026.xlsx"
OUTPUT_FILE = BASE_DIR / "lich_phan_cong_thang_04_2026_ten_that.xlsx"

STAFF = [
    "H\u1ed3 Quang V\u0169",
    "NGUY\u1ec4N KI\u00caN C\u01af\u1edcNG",
    "L\u00ea Xu\u00e2n Hi\u1ec1n",
    "Nguy\u1ec5n \u0110\u1ee9c Tu\u1ea5n",
    "H\u1ed3 V\u0103n L\u1ed9c",
    "H\u1ed3 Nh\u1eadt Quang",
    "T\u00f4n Th\u1ea5t Tu\u1ea5n",
    "Tr\u1ea7n Vi\u1ec7t \u0110\u1ee9c",
    "Tr\u01b0\u01a1ng V\u0103n D\u0169ng",
]

CA1_CORE = ["H\u1ed3 Quang V\u0169", "NGUY\u1ec4N KI\u00caN C\u01af\u1edcNG", "L\u00ea Xu\u00e2n Hi\u1ec1n"]
CA2_CORE = ["Nguy\u1ec5n \u0110\u1ee9c Tu\u1ea5n", "H\u1ed3 V\u0103n L\u1ed9c"]
CA3_CORE = ["H\u1ed3 Nh\u1eadt Quang", "T\u00f4n Th\u1ea5t Tu\u1ea5n"]
FLEX = ["Tr\u1ea7n Vi\u1ec7t \u0110\u1ee9c", "Tr\u01b0\u01a1ng V\u0103n D\u0169ng"]
OFF_ROTATION = STAFF.copy()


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


def note_for_shift(shift: str) -> str:
    return {
        "CA1": "T\u0103ng c\u01b0\u1eddng CA1 09:00-13:00, \u01b0u ti\u00ean chia ch\u1ecdn v\u00e0 qu\u00e9t \u0111\u1ebfn.",
        "CA2": "T\u0103ng c\u01b0\u1eddng CA2 13:00-21:00, \u01b0u ti\u00ean t\u00fai qu\u00e1 giang v\u00e0 \u0111\u00f3ng chuy\u1ebfn.",
        "CA3": "T\u0103ng c\u01b0\u1eddng CA3 21:00-01:00, \u01b0u ti\u00ean d\u1ecdn d\u00f2ng v\u00e0 gi\u1ea3i ph\u00f3ng t\u1ed3n cu\u1ed1i ng\u00e0y.",
    }[shift]


def assign_day(off_staff: str, support_priority: str, intensity: str) -> dict[str, str]:
    ca1 = CA1_CORE.copy()
    ca2 = CA2_CORE.copy()
    ca3 = CA3_CORE.copy()
    flex_pool = FLEX.copy()

    if off_staff in ca1:
        ca1.remove(off_staff)
        replacement = "Tr\u1ea7n Vi\u1ec7t \u0110\u1ee9c"
        ca1.append(replacement)
        if replacement in flex_pool:
            flex_pool.remove(replacement)
    elif off_staff in ca2:
        ca2.remove(off_staff)
        replacement = "Tr\u01b0\u01a1ng V\u0103n D\u0169ng"
        ca2.append(replacement)
        if replacement in flex_pool:
            flex_pool.remove(replacement)
    elif off_staff in ca3:
        ca3.remove(off_staff)
        replacement = "Tr\u1ea7n Vi\u1ec7t \u0110\u1ee9c"
        ca3.append(replacement)
        if replacement in flex_pool:
            flex_pool.remove(replacement)
    elif off_staff in flex_pool:
        flex_pool.remove(off_staff)

    support_staff = flex_pool[0] if flex_pool else ""

    if intensity in ("Cao", "Cao \u0111i\u1ec3m", "R\u1ea5t cao"):
        if support_priority == "CA1":
            ca1.append(support_staff)
            support_staff = ""
        elif support_priority == "CA2":
            ca2.append(support_staff)
            support_staff = ""
        elif support_priority == "CA3":
            ca3.append(support_staff)
            support_staff = ""

    while len(ca1) < 3:
        ca1.append("")
    while len(ca2) < 2:
        ca2.append("")
    while len(ca3) < 2:
        ca3.append("")

    return {
        "CA1_1": ca1[0],
        "CA1_2": ca1[1],
        "CA1_3": ca1[2],
        "CA1_4": ca1[3] if len(ca1) > 3 else "",
        "CA2_1": ca2[0],
        "CA2_2": ca2[1],
        "CA2_3": ca2[2] if len(ca2) > 2 else "",
        "CA3_1": ca3[0],
        "CA3_2": ca3[1],
        "CA3_3": ca3[2] if len(ca3) > 2 else "",
        "HoTro": support_staff,
        "Nghi": off_staff,
        "UuTienHoTro": support_priority,
        "GhiChu": note_for_shift(support_priority),
    }


def build_schedule() -> pd.DataFrame:
    forecast = pd.read_excel(ANALYSIS_FILE, sheet_name="DuBao_14_30_04")
    rows = []
    for idx, row in forecast.reset_index(drop=True).iterrows():
        off_staff = OFF_ROTATION[idx % len(OFF_ROTATION)]
        assignment = assign_day(str(off_staff), str(row["Ca c\u1ea7n \u01b0u ti\u00ean"]), str(row["M\u1ee9c t\u1ea3i"]))
        rows.append(
            {
                "Ng\u00e0y": pd.to_datetime(row["Date"]).strftime("%Y-%m-%d"),
                "Th\u1ee9": row["Th\u1ee9"],
                "M\u1ee9c t\u1ea3i": row["M\u1ee9c t\u1ea3i"],
                "\u0110i\u1ec3m t\u1ea3i d\u1ef1 b\u00e1o": row["\u0110i\u1ec3m t\u1ea3i d\u1ef1 b\u00e1o"],
                "Ph\u01b0\u01a1ng \u00e1n b\u1ed1 tr\u00ed": row["Ph\u01b0\u01a1ng \u00e1n b\u1ed1 tr\u00ed"],
                **assignment,
            }
        )
    return pd.DataFrame(rows)


def build_guidance() -> pd.DataFrame:
    rows = [
        ("Nguy\u00ean t\u1eafc g\u00e1n t\u00ean", "Theo th\u1ee9 t\u1ef1 danh s\u00e1ch b\u1ea1n cung c\u1ea5p, thay tr\u1ef1c ti\u1ebfp cho NV1..NV9."),
        ("Nh\u00f3m core CA1", ", ".join(CA1_CORE)),
        ("Nh\u00f3m core CA2", ", ".join(CA2_CORE)),
        ("Nh\u00f3m core CA3", ", ".join(CA3_CORE)),
        ("Nh\u00f3m linh ho\u1ea1t", ", ".join(FLEX)),
        ("M\u00f4 h\u00ecnh chu\u1ea9n", "3 ng\u01b0\u1eddi CA1 + 2 ng\u01b0\u1eddi CA2 + 2 ng\u01b0\u1eddi CA3 + 1 ng\u01b0\u1eddi h\u1ed7 tr\u1ee3 + 1 ng\u01b0\u1eddi ngh\u1ec9."),
        ("Ng\u00e0y cao / cao \u0111i\u1ec3m", "\u0110\u1ea9y ng\u01b0\u1eddi h\u1ed7 tr\u1ee3 v\u00e0o ca \u01b0u ti\u00ean; c\u00f3 th\u1ec3 ph\u00e1t sinh CA1_4 ho\u1eb7c CA2_3 ho\u1eb7c CA3_3."),
        ("Ng\u00e0y th\u1ea5p", "Gi\u1eef 3-2-2 + 1 h\u1ed7 tr\u1ee3 + 1 ngh\u1ec9, \u01b0u ti\u00ean ngh\u1ec9 b\u00f9 v\u00e0 x\u1eed l\u00fd t\u1ed3n."),
    ]
    return pd.DataFrame(rows, columns=["N\u1ed9i dung", "Chi ti\u1ebft"])


def build_structure() -> pd.DataFrame:
    rows = [
        ("CA1_1", "05:00-13:00", "Nh\u1eadn/chia ch\u1ecdn b\u01b0u g\u1eedi", "Nh\u00e2n s\u1ef1 core ca 1"),
        ("CA1_2", "05:00-13:00", "Qu\u00e9t/\u0111\u1ed1i so\u00e1t", "Nh\u00e2n s\u1ef1 core ca 1"),
        ("CA1_3", "05:00-13:00", "T\u00fai/chuy\u1ebfn/n\u1ed9i b\u1ed9", "Nh\u00e2n s\u1ef1 core ca 1"),
        ("CA1_4", "05:00-13:00", "T\u0103ng c\u01b0\u1eddng cao \u0111i\u1ec3m", "Ch\u1ec9 c\u00f3 \u1edf ng\u00e0y cao khi \u01b0u ti\u00ean CA1"),
        ("CA2_1", "13:00-21:00", "B\u01b0u g\u1eedi v\u00e0 t\u1ed3n chi\u1ec1u", "Nh\u00e2n s\u1ef1 core ca 2"),
        ("CA2_2", "13:00-21:00", "Qu\u00e1 giang/t\u00fai/\u0111\u00f3ng chuy\u1ebfn", "Nh\u00e2n s\u1ef1 core ca 2"),
        ("CA2_3", "13:00-21:00", "T\u0103ng c\u01b0\u1eddng cao \u0111i\u1ec3m", "Ch\u1ec9 c\u00f3 \u1edf ng\u00e0y cao khi \u01b0u ti\u00ean CA2"),
        ("CA3_1", "21:00-05:00", "\u0110\u00f3n \u0111\u1ebfn/khai th\u00e1c", "Nh\u00e2n s\u1ef1 core ca 3"),
        ("CA3_2", "21:00-05:00", "T\u00fai/chuy\u1ebfn/qu\u00e1 giang \u0111\u00eam", "Nh\u00e2n s\u1ef1 core ca 3"),
        ("CA3_3", "21:00-05:00", "T\u0103ng c\u01b0\u1eddng cao \u0111i\u1ec3m", "Ch\u1ec9 c\u00f3 \u1edf ng\u00e0y cao khi \u01b0u ti\u00ean CA3"),
        ("HoTro", "Linh ho\u1ea1t", "\u0110\u1ea9y v\u00e0o ca \u01b0u ti\u00ean khi c\u1ea7n", "Ng\u00e0y b\u00ecnh th\u01b0\u1eddng s\u1ebd gi\u1eef v\u1ecb tr\u00ed h\u1ed7 tr\u1ee3"),
        ("Nghi", "Ngh\u1ec9", "Lu\u00e2n phi\u00ean ngh\u1ec9", "1 ng\u01b0\u1eddi/ng\u00e0y"),
    ]
    return pd.DataFrame(rows, columns=["V\u1ecb tr\u00ed", "Khung gi\u1edd", "Nhi\u1ec7m v\u1ee5", "Ghi ch\u00fa"])


def build_summary(schedule_df: pd.DataFrame) -> pd.DataFrame:
    counts = defaultdict(int)
    for col in ["CA1_1", "CA1_2", "CA1_3", "CA1_4", "CA2_1", "CA2_2", "CA2_3", "CA3_1", "CA3_2", "CA3_3", "HoTro", "Nghi"]:
        for name in schedule_df[col]:
            if isinstance(name, str) and name.strip():
                counts[name] += 1
    rows = [(name, counts.get(name, 0)) for name in STAFF]
    return pd.DataFrame(rows, columns=["Nh\u00e2n s\u1ef1", "S\u1ed1 l\u1ea7n xu\u1ea5t hi\u1ec7n trong l\u1ecbch"])


def main() -> None:
    schedule_df = build_schedule()
    guidance_df = build_guidance()
    structure_df = build_structure()
    summary_df = build_summary(schedule_df)

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        guidance_df.to_excel(writer, sheet_name="KhuyenNghi", index=False)
        structure_df.to_excel(writer, sheet_name="CauTrucNgay", index=False)
        schedule_df.to_excel(writer, sheet_name="Lich_14_30_04_2026", index=False)
        summary_df.to_excel(writer, sheet_name="TongHopPhanCong", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])

    print(f"Da tao file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
