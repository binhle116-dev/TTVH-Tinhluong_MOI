import io
import shutil
import subprocess
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font


SERVER = "10.47.33.10"
DATABASE = "BCCP530100_2024"
USERNAME = "sa"
PASSWORD = "123"
DELIMITER = "|"

OUTPUT_PATH = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\san_luong_thang_03_2026.xlsx")


DATA_COLUMNS = ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"]
SUMMARY_COLUMNS = ["Loai", "TongSoLuong"]


QUERY_DATA = """
SET NOCOUNT ON;

;WITH BaseData AS (
    SELECT
        CASE
            WHEN CAST(i.SendingTime AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(i.SendingTime AS date))
            ELSE CAST(i.SendingTime AS date)
        END AS ShiftDate,
        CASE
            WHEN CAST(i.SendingTime AS time) >= '05:00:00'
             AND CAST(i.SendingTime AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(i.SendingTime AS time) >= '13:00:00'
             AND CAST(i.SendingTime AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END AS Ca,
        i.ServiceCode,
        CASE
            WHEN ISNULL(i.isDomestic, 0) = 1 THEN 'TN'
            ELSE 'QT'
        END AS DomesticType,
        CASE
            WHEN ISNULL(i.Weight, 0) <= 2000 THEN '<=2kg'
            ELSE '>2kg'
        END AS WeightRange
    FROM dbo.Item AS i
    WHERE i.SendingTime >= '2026-03-01'
      AND i.SendingTime <  '2026-04-01'
      AND i.ServiceCode IS NOT NULL
),
FilteredData AS (
    SELECT *
    FROM BaseData
    WHERE YEAR(ShiftDate) = 2026
      AND MONTH(ShiftDate) = 3
)
SELECT
    ServiceCode + '_' + DomesticType AS Loai,
    Ca,
    DAY(ShiftDate) AS Ngay,
    MONTH(ShiftDate) AS Thang,
    YEAR(ShiftDate) AS Nam,
    WeightRange AS Weight,
    COUNT(*) AS SoLuong
FROM FilteredData
GROUP BY
    ServiceCode,
    DomesticType,
    Ca,
    DAY(ShiftDate),
    MONTH(ShiftDate),
    YEAR(ShiftDate),
    WeightRange
ORDER BY
    ServiceCode + '_' + DomesticType,
    CASE Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    DAY(ShiftDate),
    CASE WeightRange
        WHEN '<=2kg' THEN 1
        ELSE 2
    END;
"""


QUERY_SUMMARY = """
SET NOCOUNT ON;

;WITH BaseData AS (
    SELECT
        CASE
            WHEN CAST(i.SendingTime AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(i.SendingTime AS date))
            ELSE CAST(i.SendingTime AS date)
        END AS ShiftDate,
        i.ServiceCode,
        CASE
            WHEN ISNULL(i.isDomestic, 0) = 1 THEN 'TN'
            ELSE 'QT'
        END AS DomesticType
    FROM dbo.Item AS i
    WHERE i.SendingTime >= '2026-03-01'
      AND i.SendingTime <  '2026-04-01'
      AND i.ServiceCode IS NOT NULL
)
SELECT
    ServiceCode + '_' + DomesticType AS Loai,
    COUNT(*) AS TongSoLuong
FROM BaseData
WHERE YEAR(ShiftDate) = 2026
  AND MONTH(ShiftDate) = 3
GROUP BY
    ServiceCode,
    DomesticType
ORDER BY
    Loai;
"""


def run_sqlcmd(query: str, columns: list[str]) -> pd.DataFrame:
    sqlcmd_path = shutil.which("sqlcmd")
    if not sqlcmd_path:
        raise RuntimeError("Khong tim thay lenh sqlcmd.")

    command = [
        sqlcmd_path,
        "-S",
        SERVER,
        "-U",
        USERNAME,
        "-P",
        PASSWORD,
        "-d",
        DATABASE,
        "-W",
        "-w",
        "65535",
        "-s",
        DELIMITER,
        "-h",
        "-1",
        "-f",
        "65001",
        "-Q",
        query,
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "sqlcmd bi loi.")

    lines = [line for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        return pd.DataFrame(columns=columns)

    return pd.read_csv(
        io.StringIO("\n".join(lines)),
        sep=DELIMITER,
        header=None,
        names=columns,
    )


def autosize_worksheet(worksheet) -> None:
    for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row, max_col=worksheet.max_column):
        for cell in row:
            if cell.row == 1:
                cell.font = Font(bold=True)

    for column_cells in worksheet.columns:
        values = ["" if cell.value is None else str(cell.value) for cell in column_cells]
        max_len = max(len(v) for v in values) if values else 0
        worksheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_len + 2, 10), 30)

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions


def main() -> None:
    data_df = run_sqlcmd(QUERY_DATA, DATA_COLUMNS)
    summary_df = run_sqlcmd(QUERY_SUMMARY, SUMMARY_COLUMNS)

    info_df = pd.DataFrame(
        [
            ("Thang", "03"),
            ("Nam", "2026"),
            ("Ca 1", "05:00 - 13:00"),
            ("Ca 2", "13:00 - 21:00"),
            ("Ca 3", "21:00 - 05:00 ngay hom sau"),
            ("Trong nuoc", "isDomestic = 1"),
            ("Quoc te", "isDomestic = 0"),
            ("Weight 1", "<= 2kg"),
            ("Weight 2", "> 2kg"),
            ("Tong dong", str(len(data_df))),
            ("Tong san luong", str(int(data_df["SoLuong"].sum()) if not data_df.empty else 0)),
        ],
        columns=["ThuocTinh", "GiaTri"],
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUTPUT_PATH, engine="openpyxl") as writer:
        data_df.to_excel(writer, sheet_name="SanLuong", index=False)
        summary_df.to_excel(writer, sheet_name="TongHopLoai", index=False)
        info_df.to_excel(writer, sheet_name="ThongTin", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])

    print(f"Da tao file Excel: {OUTPUT_PATH}")
    print(f"So dong du lieu: {len(data_df)}")
    print(f"Tong san luong: {int(data_df['SoLuong'].sum()) if not data_df.empty else 0}")


if __name__ == "__main__":
    main()
