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

TU_NGAY = "2026-03-01"
DEN_NGAY = "2026-04-01"
POS_CODE = "530100"
STATUS_QUA_GIANG = 4


def build_common_cte() -> str:
    return f"""
SET NOCOUNT ON;

DECLARE @TuNgay DATE = '{TU_NGAY}';
DECLARE @DenNgay DATE = '{DEN_NGAY}';
DECLARE @PosCode VARCHAR(6) = '{POS_CODE}';
DECLARE @StatusQuaGiang INT = {STATUS_QUA_GIANG};

;WITH TransitBase AS (
    SELECT
        tp.PostBagIndex,
        tp.FromPOSCode,
        tp.ToPOSCode,
        tp.MailTripType,
        tp.ServiceCode,
        tp.Year,
        tp.MailTripNumber,
        tp.TraceDate,
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00'
             AND CAST(tp.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00'
             AND CAST(tp.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.Status,
        ISNULL(tp.StatusDescription, '') AS StatusDescription,
        ISNULL(pb.Quantity, 0) AS Quantity,
        ISNULL(pb.Weight, 0) AS Weight,
        pb.PostBagNumber,
        pb.PostBagCode,
        CONVERT(varchar(19), pb.PackagingTime, 120) AS PackagingTime,
        CONVERT(varchar(19), pb.OpeningTime, 120) AS OpeningTime
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = @PosCode
      AND tp.Status = @StatusQuaGiang
      AND tp.TraceDate >= @TuNgay
      AND tp.TraceDate <  DATEADD(DAY, 1, @DenNgay)
      AND tp.FromPOSCode <> @PosCode
      AND tp.ToPOSCode   <> @PosCode
),
TransitFiltered AS (
    SELECT *
    FROM TransitBase
    WHERE NgayCa >= @TuNgay
      AND NgayCa <  @DenNgay
)
"""


COMMON_CTE = build_common_cte()


def build_tonghop_dichvu_query() -> str:
    return COMMON_CTE + """
SELECT
    DAY(NgayCa) AS Ngay,
    MONTH(NgayCa) AS Thang,
    YEAR(NgayCa) AS Nam,
    CONVERT(varchar(10), NgayCa, 23) AS NgayCa,
    Ca,
    ServiceCode,
    COUNT(*) AS SoTui,
    SUM(Quantity) AS TongSoLuongBuuGui,
    CAST(SUM(Weight) AS DECIMAL(18, 3)) AS TongKhoiLuongKg
FROM TransitFiltered
GROUP BY
    NgayCa,
    Ca,
    ServiceCode
ORDER BY
    NgayCa,
    CASE Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    ServiceCode;
"""


def build_tonghop_tuyen_query() -> str:
    return COMMON_CTE + """
SELECT
    DAY(NgayCa) AS Ngay,
    MONTH(NgayCa) AS Thang,
    YEAR(NgayCa) AS Nam,
    CONVERT(varchar(10), NgayCa, 23) AS NgayCa,
    Ca,
    FromPOSCode,
    ToPOSCode,
    ServiceCode,
    COUNT(*) AS SoTui,
    SUM(Quantity) AS TongSoLuongBuuGui,
    CAST(SUM(Weight) AS DECIMAL(18, 3)) AS TongKhoiLuongKg
FROM TransitFiltered
GROUP BY
    NgayCa,
    Ca,
    FromPOSCode,
    ToPOSCode,
    ServiceCode
ORDER BY
    NgayCa,
    CASE Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    FromPOSCode,
    ToPOSCode,
    ServiceCode;
"""


def build_chitiet_query() -> str:
    return COMMON_CTE + """
SELECT
    DAY(NgayCa) AS Ngay,
    MONTH(NgayCa) AS Thang,
    YEAR(NgayCa) AS Nam,
    CONVERT(varchar(10), NgayCa, 23) AS NgayCa,
    Ca,
    CONVERT(varchar(19), TraceDate, 120) AS TraceDate,
    FromPOSCode,
    ToPOSCode,
    ServiceCode,
    PostBagIndex,
    MailTripType,
    Year,
    MailTripNumber,
    ISNULL(PostBagNumber, 0) AS PostBagNumber,
    ISNULL(PostBagCode, '') AS PostBagCode,
    Quantity AS SoLuongBuuGui,
    CAST(Weight AS DECIMAL(18, 3)) AS KhoiLuongKg,
    Status,
    StatusDescription,
    ISNULL(PackagingTime, '') AS PackagingTime,
    ISNULL(OpeningTime, '') AS OpeningTime
FROM TransitFiltered
ORDER BY
    NgayCa,
    CASE Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    TraceDate,
    FromPOSCode,
    ToPOSCode,
    ServiceCode,
    MailTripNumber,
    PostBagIndex;
"""


def build_doichieu_query() -> str:
    return COMMON_CTE + """
SELECT
    COUNT(*) AS TongSoTuiQuaGiang,
    SUM(Quantity) AS TongSoLuongBuuGui,
    CAST(SUM(Weight) AS DECIMAL(18, 3)) AS TongKhoiLuongKg
FROM TransitFiltered;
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


def autosize_worksheet(ws) -> None:
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
        for cell in row:
            if cell.row == 1:
                cell.font = Font(bold=True)

    for column_cells in ws.columns:
        values = ["" if cell.value is None else str(cell.value) for cell in column_cells]
        max_len = max(len(v) for v in values) if values else 0
        ws.column_dimensions[column_cells[0].column_letter].width = min(max(max_len + 2, 10), 80)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def main() -> None:
    output_path = Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\san_luong_qua_giang_thang_03_2026.xlsx")

    tonghop_dichvu_df = run_sqlcmd(
        build_tonghop_dichvu_query(),
        ["Ngay", "Thang", "Nam", "NgayCa", "Ca", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
    )
    tonghop_tuyen_df = run_sqlcmd(
        build_tonghop_tuyen_query(),
        ["Ngay", "Thang", "Nam", "NgayCa", "Ca", "FromPOSCode", "ToPOSCode", "ServiceCode", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
    )
    chitiet_df = run_sqlcmd(
        build_chitiet_query(),
        ["Ngay", "Thang", "Nam", "NgayCa", "Ca", "TraceDate", "FromPOSCode", "ToPOSCode", "ServiceCode", "PostBagIndex", "MailTripType", "Year", "MailTripNumber", "PostBagNumber", "PostBagCode", "SoLuongBuuGui", "KhoiLuongKg", "Status", "StatusDescription", "PackagingTime", "OpeningTime"],
    )
    doichieu_df = run_sqlcmd(
        build_doichieu_query(),
        ["TongSoTuiQuaGiang", "TongSoLuongBuuGui", "TongKhoiLuongKg"],
    )

    thongtin_df = pd.DataFrame(
        [
            ("TuNgay", TU_NGAY),
            ("DenNgay", DEN_NGAY),
            ("PosCode", POS_CODE),
            ("DinhNghiaQuaGiang", "FromPOSCode <> 530100 va ToPOSCode <> 530100"),
            ("StatusSuDung", str(STATUS_QUA_GIANG)),
            ("CA1", "05:00 - 13:00"),
            ("CA2", "13:00 - 21:00"),
            ("CA3", "21:00 - 05:00 ngay hom sau"),
            ("SoDongTongHopDichVu", str(len(tonghop_dichvu_df))),
            ("SoDongTongHopTuyen", str(len(tonghop_tuyen_df))),
            ("SoDongChiTiet", str(len(chitiet_df))),
        ],
        columns=["ThuocTinh", "GiaTri"],
    )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        tonghop_dichvu_df.to_excel(writer, sheet_name="TongHopDichVu", index=False)
        tonghop_tuyen_df.to_excel(writer, sheet_name="TongHopTuyen", index=False)
        chitiet_df.to_excel(writer, sheet_name="ChiTiet", index=False)
        doichieu_df.to_excel(writer, sheet_name="DoiChieu", index=False)
        thongtin_df.to_excel(writer, sheet_name="ThongTin", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])

    print(f"Da tao file Excel: {output_path}")
    print(f"So dong TongHopDichVu: {len(tonghop_dichvu_df)}")
    print(f"So dong TongHopTuyen: {len(tonghop_tuyen_df)}")
    print(f"So dong ChiTiet: {len(chitiet_df)}")


if __name__ == "__main__":
    main()
