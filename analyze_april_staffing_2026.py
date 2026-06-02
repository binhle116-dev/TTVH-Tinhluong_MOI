from pathlib import Path

import pandas as pd
from openpyxl.styles import Font


BASE_DIR = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\Data webapp san luong khai thac")
OUTPUT_PATH = BASE_DIR / "phan_tich_bo_tri_lao_dong_thang_04_2026.xlsx"

ITEM_FILES = [
    BASE_DIR / "san_luong_theo_ca_chuan_thang_01_2026.xlsx",
    BASE_DIR / "san_luong_theo_ca_chuan_thang_02_2026.xlsx",
    BASE_DIR / "san_luong_theo_ca_chuan_thang_03_2026.xlsx",
    BASE_DIR / "san_luong_theo_ca_chuan_tu_2026_04_01_den_2026_04_13.xlsx",
]

TRANSIT_FILES = [
    BASE_DIR / "san_luong_qua_giang_thang_01_2026.xlsx",
    BASE_DIR / "san_luong_qua_giang_thang_02_2026.xlsx",
    BASE_DIR / "san_luong_qua_giang_thang_03_2026.xlsx",
    BASE_DIR / "san_luong_qua_giang_tu_2026_04_01_den_2026_04_13.xlsx",
]

WEEKDAY_VI = {
    "Monday": "Thứ 2",
    "Tuesday": "Thứ 3",
    "Wednesday": "Thứ 4",
    "Thursday": "Thứ 5",
    "Friday": "Thứ 6",
    "Saturday": "Thứ 7",
    "Sunday": "Chủ nhật",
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


def load_item_shift() -> pd.DataFrame:
    parts = []
    for path in ITEM_FILES:
        df = pd.read_excel(path, sheet_name="ChiTiet")
        df["Date"] = pd.to_datetime(
            df[["Nam", "Thang", "Ngay"]].rename(columns={"Nam": "year", "Thang": "month", "Ngay": "day"})
        )
        parts.append(df)
    item = pd.concat(parts, ignore_index=True)
    item = item[item["Date"] >= pd.Timestamp("2026-01-01")].copy()
    return (
        item.groupby(["Date", "Ca"], as_index=False)["SoLuong"]
        .sum()
        .rename(columns={"SoLuong": "ItemQty"})
    )


def load_transit_shift() -> pd.DataFrame:
    parts = []
    for path in TRANSIT_FILES:
        df = pd.read_excel(path, sheet_name="TongHopDichVu")
        df["Date"] = pd.to_datetime(df["NgayCa"])
        parts.append(df)
    transit = pd.concat(parts, ignore_index=True)
    return (
        transit.groupby(["Date", "Ca"], as_index=False)["SoTui"]
        .sum()
        .rename(columns={"SoTui": "TransitBags"})
    )


def build_daily_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    item_shift = load_item_shift()
    transit_shift = load_transit_shift()

    shift = item_shift.merge(transit_shift, on=["Date", "Ca"], how="outer").fillna(0)
    shift = shift[shift["Date"] >= pd.Timestamp("2026-01-01")].copy()
    shift["Score"] = shift["ItemQty"] + 0.7 * shift["TransitBags"]
    shift["WeekdayEN"] = shift["Date"].dt.day_name()
    shift["Weekday"] = shift["WeekdayEN"].map(WEEKDAY_VI)
    shift["Month"] = shift["Date"].dt.month
    shift["Segment"] = pd.cut(
        shift["Date"].dt.day,
        bins=[0, 10, 20, 31],
        labels=["Đầu tháng", "Giữa tháng", "Cuối tháng"],
    )

    daily = (
        shift.groupby("Date", as_index=False)[["ItemQty", "TransitBags", "Score"]]
        .sum()
        .rename(columns={"ItemQty": "Sản lượng", "TransitBags": "Túi quá giang", "Score": "Điểm tải"})
    )
    daily["WeekdayEN"] = daily["Date"].dt.day_name()
    daily["Thứ"] = daily["WeekdayEN"].map(WEEKDAY_VI)
    daily["Ngày"] = daily["Date"].dt.day
    daily["Tháng"] = daily["Date"].dt.month
    daily["Segment"] = pd.cut(
        daily["Date"].dt.day,
        bins=[0, 10, 20, 31],
        labels=["Đầu tháng", "Giữa tháng", "Cuối tháng"],
    )

    return shift, daily


def build_forecast(shift: pd.DataFrame, daily: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    train_shift = shift[(shift["Date"] >= pd.Timestamp("2026-01-01")) & (shift["Date"] < pd.Timestamp("2026-04-01"))].copy()
    train_daily = daily[(daily["Date"] >= pd.Timestamp("2026-01-01")) & (daily["Date"] < pd.Timestamp("2026-04-01"))].copy()

    apr_observed = daily[(daily["Date"] >= pd.Timestamp("2026-04-01")) & (daily["Date"] < pd.Timestamp("2026-04-03"))].copy()
    ref = train_daily[
        (train_daily["Segment"] == "Đầu tháng")
        & (train_daily["WeekdayEN"].isin(apr_observed["WeekdayEN"]))
    ].copy()

    april_factor = float(apr_observed["Điểm tải"].mean() / ref.groupby("WeekdayEN")["Điểm tải"].median().mean())

    thresholds = train_daily["Điểm tải"].quantile([0.25, 0.75, 0.90, 0.95]).to_dict()

    shift_ref = (
        train_shift.groupby(["Segment", "WeekdayEN", "Weekday", "Ca"], as_index=False)[["ItemQty", "TransitBags", "Score"]]
        .median()
    )

    forecast_rows = []
    for dt in pd.date_range("2026-04-14", "2026-04-30", freq="D"):
        segment = "Giữa tháng" if dt.day <= 20 else "Cuối tháng"
        weekday_en = dt.day_name()
        weekday_vi = WEEKDAY_VI[weekday_en]

        shift_rows = shift_ref[
            (shift_ref["Segment"] == segment)
            & (shift_ref["WeekdayEN"] == weekday_en)
        ].copy()
        if shift_rows.empty:
            continue

        shift_rows[["ItemQty", "TransitBags", "Score"]] = shift_rows[["ItemQty", "TransitBags", "Score"]] * april_factor

        support_shift = str(shift_rows.sort_values("Score", ascending=False).iloc[0]["Ca"])
        total_score = float(shift_rows["Score"].sum())
        predicted_item = float(shift_rows["ItemQty"].sum())
        predicted_transit = float(shift_rows["TransitBags"].sum())

        if total_score >= thresholds[0.95]:
            level = "Rất cao"
            pattern = "4-3-2, không bố trí nghỉ, cần mượn người hoặc làm thêm"
        elif total_score >= thresholds[0.90]:
            level = "Cao điểm"
            pattern = {
                "CA1": "4-2-2 + 1 nghỉ",
                "CA2": "3-3-2 + 1 nghỉ",
                "CA3": "3-2-3 + 1 nghỉ",
            }[support_shift]
        elif total_score >= thresholds[0.75]:
            level = "Cao"
            pattern = {
                "CA1": "4-2-2 + 1 nghỉ",
                "CA2": "3-3-2 + 1 nghỉ",
                "CA3": "3-2-3 + 1 nghỉ",
            }[support_shift]
        elif total_score <= thresholds[0.25]:
            level = "Thấp"
            pattern = f"3-2-2 + 1 hỗ trợ {support_shift} + 1 nghỉ"
        else:
            level = "Bình thường"
            pattern = f"3-2-2 + 1 hỗ trợ {support_shift} + 1 nghỉ"

        forecast_rows.append(
            {
                "Date": dt,
                "Ngày": dt.day,
                "Thứ": weekday_vi,
                "Phân đoạn tháng": segment,
                "Dự báo sản lượng": round(predicted_item),
                "Dự báo túi quá giang": round(predicted_transit),
                "Điểm tải dự báo": round(total_score, 1),
                "Ca cần ưu tiên": support_shift,
                "Mức tải": level,
                "Phương án bố trí": pattern,
                "Điểm tải CA1": round(float(shift_rows.loc[shift_rows["Ca"] == "CA1", "Score"].sum()), 1),
                "Điểm tải CA2": round(float(shift_rows.loc[shift_rows["Ca"] == "CA2", "Score"].sum()), 1),
                "Điểm tải CA3": round(float(shift_rows.loc[shift_rows["Ca"] == "CA3", "Score"].sum()), 1),
            }
        )

    forecast_df = pd.DataFrame(forecast_rows)
    return forecast_df, train_daily, april_factor


def main() -> None:
    shift, daily = build_daily_tables()
    forecast_df, train_daily, april_factor = build_forecast(shift, daily)

    top_days = daily[daily["Date"] < pd.Timestamp("2026-04-01")].nlargest(12, "Điểm tải").copy()
    low_days = daily[daily["Date"] < pd.Timestamp("2026-04-01")].nsmallest(12, "Điểm tải").copy()

    weekday_summary = (
        train_daily.groupby("Thứ", as_index=False)[["Sản lượng", "Túi quá giang", "Điểm tải"]]
        .mean()
        .round(1)
        .sort_values("Điểm tải", ascending=False)
    )

    april_observed = daily[(daily["Date"] >= pd.Timestamp("2026-04-01")) & (daily["Date"] <= pd.Timestamp("2026-04-03"))].copy()

    high_days = forecast_df[forecast_df["Mức tải"].isin(["Cao", "Cao điểm", "Rất cao"])].copy()
    low_forecast = forecast_df[forecast_df["Mức tải"] == "Thấp"].copy()

    khuyen_nghi_df = pd.DataFrame(
        [
            ("Phạm vi dữ liệu huấn luyện", "Từ 2026-01-01 đến 2026-03-31."),
            ("Dữ liệu đầu tháng 4 dùng hiệu chỉnh", "Chỉ dùng 2026-04-01 và 2026-04-02 để hiệu chỉnh vì 2026-04-03 có dấu hiệu thiếu ngày."),
            ("Hệ số hiệu chỉnh đầu tháng 4", round(april_factor, 3)),
            ("Mô hình bố trí cơ sở", "3 người CA1 + 2 người CA2 + 2 người CA3 + 1 người hỗ trợ + 1 người nghỉ."),
            ("Nguyên tắc ngày cao", "Dồn người hỗ trợ vào ca ưu tiên. Nếu mức tải cao/cao điểm thì chuyển sang 4-2-2 hoặc 3-3-2 hoặc 3-2-3."),
            ("Ngày cần tăng cường mạnh", ", ".join(d.strftime("%d/%m") for d in high_days["Date"]) if not high_days.empty else "Không có"),
            ("Ngày thấp điểm", ", ".join(d.strftime("%d/%m") for d in low_forecast["Date"]) if not low_forecast.empty else "Không có"),
            ("Ca thường xuyên ưu tiên", "CA1 là ca nặng nhất, CA3 đứng thứ hai, CA2 thấp hơn nhưng có ngày cần hỗ trợ khi quá giang dồn."),
        ],
        columns=["Nội dung", "Giá trị"],
    )

    output_daily = daily.copy()
    output_daily["Date"] = output_daily["Date"].dt.strftime("%Y-%m-%d")
    top_days["Date"] = top_days["Date"].dt.strftime("%Y-%m-%d")
    low_days["Date"] = low_days["Date"].dt.strftime("%Y-%m-%d")
    april_observed["Date"] = april_observed["Date"].dt.strftime("%Y-%m-%d")
    forecast_out = forecast_df.copy()
    forecast_out["Date"] = forecast_out["Date"].dt.strftime("%Y-%m-%d")

    with pd.ExcelWriter(OUTPUT_PATH, engine="openpyxl") as writer:
        output_daily.to_excel(writer, sheet_name="TongHopNgay", index=False)
        top_days.to_excel(writer, sheet_name="NgayCaoDiem", index=False)
        low_days.to_excel(writer, sheet_name="NgayThapDiem", index=False)
        weekday_summary.to_excel(writer, sheet_name="TheoThu", index=False)
        april_observed.to_excel(writer, sheet_name="DauThang4_QuanSat", index=False)
        forecast_out.to_excel(writer, sheet_name="DuBao_14_30_04", index=False)
        khuyen_nghi_df.to_excel(writer, sheet_name="KhuyenNghi", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])

    print(f"Da tao file phan tich: {OUTPUT_PATH}")
    print(f"So ngay du bao: {len(forecast_df)}")
    print("Ngay cao du bao:", ", ".join(d.strftime("%d/%m") for d in high_days["Date"]) if not high_days.empty else "Khong co")


if __name__ == "__main__":
    main()
