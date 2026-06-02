import argparse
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


def build_common_cte(
    tu_ngay: str,
    den_ngay: str,
    pos_code: str,
    ten_may_loai_tru: str,
    loai_trung_trong_ca: int = 1,
) -> str:
    return f"""
SET NOCOUNT ON;

DECLARE @TuNgay DATE = '{tu_ngay}';
DECLARE @DenNgay DATE = '{den_ngay}';
DECLARE @PosCode VARCHAR(6) = '{pos_code}';
DECLARE @TenMayLoaiTru VARCHAR(30) = '{ten_may_loai_tru}';
DECLARE @LoaiTrungTrongCa BIT = {loai_trung_trong_ca};

;WITH TraceBase AS (
    SELECT
        t.ItemCode,
        t.TraceDate,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE
                    WHEN CAST(t.TraceDate AS time) < '05:00:00'
                        THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
                    ELSE CAST(t.TraceDate AS date)
                END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00'
                     AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00'
                     AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = @PosCode
      AND ISNULL(t.TransferMachine, '') <> @TenMayLoaiTru
      AND t.TraceDate >= @TuNgay
      AND t.TraceDate <  @DenNgay
),
TraceFiltered AS (
    SELECT
        ItemCode,
        TraceDate,
        NgayCa,
        Ca
    FROM TraceBase
    WHERE @LoaiTrungTrongCa = 0
       OR rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'

    UNION

    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        Ngay = DAY(tf.NgayCa),
        Thang = MONTH(tf.NgayCa),
        Nam = YEAR(tf.NgayCa),
        tf.Ca,
        a.ItemCode,
        a.ServiceCode,
        a.ItemTypeCode,
        ISNULL(a.isDomestic, 0) AS IsDomestic,
        IsCOD = CASE WHEN c.ItemCode IS NOT NULL THEN 1 ELSE 0 END,
        RawWeight = a.Weight,
        NhomDichVu = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') THEN 'R'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' THEN 'E'
            WHEN a.ServiceCode = 'C' THEN 'C'
            WHEN a.ServiceCode IN ('U', 'P') THEN 'U'
            ELSE NULL
        END,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'
            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
"""


def build_chitiet_query(common_cte: str) -> str:
    return common_cte + """
SELECT
    Loai,
    Ca,
    Ngay,
    Thang,
    Nam,
    Weight,
    COUNT(*) AS SoLuong
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY
    Loai, Ca, Ngay, Thang, Nam, Weight
ORDER BY
    Nam, Thang, Ngay,
    CASE Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    Loai,
    CASE Weight
        WHEN '<=2kg' THEN 1
        WHEN '>2kg' THEN 2
        WHEN '>2kg - <=10kg' THEN 3
        WHEN '>10kg' THEN 4
        ELSE 5
    END;
"""


def build_tonghop_query(common_cte: str) -> str:
    return common_cte + """
, BangDuLieuChiTiet AS (
    SELECT
        Loai,
        Ca,
        Ngay,
        Thang,
        Nam,
        Weight,
        COUNT(*) AS SoLuong
    FROM Classified
    WHERE Loai IS NOT NULL
    GROUP BY
        Loai, Ca, Ngay, Thang, Nam, Weight
),
Grouped AS (
    SELECT
        Nam,
        Thang,
        Ca,
        Ngay,
        STT_Loai = CASE
            WHEN Weight = '<=2kg' AND Loai IN ('R_TN', 'C_TN', 'C_COD', 'U_TN') THEN 1
            WHEN Loai = 'R_QT' THEN 2
            WHEN Weight IN ('>2kg', '>2kg - <=10kg')
                 AND Loai IN ('C_TN', 'C_COD', 'U_TN', 'E_TN', 'E_COD', 'E_QT') THEN 3
            WHEN Loai = 'C_QT' THEN 4
            WHEN Weight = '<=2kg'
                 AND Loai IN ('E_TN', 'E_COD', 'E_QT', 'HT') THEN 5
            WHEN Weight = '>10kg' AND Loai = 'U_TN' THEN 6
            WHEN Loai = 'KT1' THEN 7
            ELSE NULL
        END,
        SoLuong
    FROM BangDuLieuChiTiet
)
SELECT
    Nam,
    Thang,
    Ca,
    STT_Loai,
    CASE
        WHEN STT_Loai = 1 THEN N'BPBD TN / BK TN <=2kg / BK COD TN <=2kg / Logistic <=2kg'
        WHEN STT_Loai = 2 THEN N'BPBD QT'
        WHEN STT_Loai = 3 THEN N'BK TN >2kg / BK COD TN >2kg / Logistic >2kg-<=10kg / EMS TN-QT-COD >2kg'
        WHEN STT_Loai = 4 THEN N'BK QT'
        WHEN STT_Loai = 5 THEN N'EMS TN / EMS COD TN / EMS QT <=2kg / Hoa toc noi tinh'
        WHEN STT_Loai = 6 THEN N'Logistic >10kg'
        WHEN STT_Loai = 7 THEN N'KT1'
    END AS TenLoai,
    Ngay,
    SUM(SoLuong) AS SL
FROM Grouped
WHERE STT_Loai IS NOT NULL
GROUP BY
    Nam, Thang, Ca, STT_Loai, Ngay
ORDER BY
    Nam, Thang, Ngay,
    CASE Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    STT_Loai;
"""


def build_doichieu_query(common_cte: str) -> str:
    return common_cte + """
SELECT
    COUNT(*) AS TongSoDongTracePhuHop,
    COUNT(DISTINCT ItemCode) AS TongItemKhacNhau,
    COUNT(DISTINCT ItemCode + '|' + CONVERT(VARCHAR(10), NgayCa, 23) + '|' + Ca) AS TongItemNgayCaKhacNhau
FROM TraceBase;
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-date", required=True)
    parser.add_argument("--to-date", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--pos-code", default="530100")
    parser.add_argument("--machine", default="530100-HUE")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    common_cte = build_common_cte(args.from_date, args.to_date, args.pos_code, args.machine, 1)

    chitiet_df = run_sqlcmd(
        build_chitiet_query(common_cte),
        ["Loai", "Ca", "Ngay", "Thang", "Nam", "Weight", "SoLuong"],
    )
    tonghop_df = run_sqlcmd(
        build_tonghop_query(common_cte),
        ["Nam", "Thang", "Ca", "STT_Loai", "TenLoai", "Ngay", "SL"],
    )
    doichieu_df = run_sqlcmd(
        build_doichieu_query(common_cte),
        ["TongSoDongTracePhuHop", "TongItemKhacNhau", "TongItemNgayCaKhacNhau"],
    )

    thongtin_df = pd.DataFrame(
        [
            ("TuNgay", args.from_date),
            ("DenNgay", args.to_date),
            ("PosCode", args.pos_code),
            ("MayLoaiTru", args.machine),
            ("CA1", "05:00 - 13:00"),
            ("CA2", "13:00 - 21:00"),
            ("CA3", "21:00 - 05:00 ngay hom sau"),
            ("LoaiTrungTrongCa", "1"),
            ("SoDongChiTiet", str(len(chitiet_df))),
            ("TongSoLuongChiTiet", str(int(pd.to_numeric(chitiet_df["SoLuong"]).sum()) if not chitiet_df.empty else 0)),
        ],
        columns=["ThuocTinh", "GiaTri"],
    )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        chitiet_df.to_excel(writer, sheet_name="ChiTiet", index=False)
        tonghop_df.to_excel(writer, sheet_name="TongHopNhom", index=False)
        doichieu_df.to_excel(writer, sheet_name="DoiChieu", index=False)
        thongtin_df.to_excel(writer, sheet_name="ThongTin", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])

    print(f"Da tao file Excel: {output_path}")
    print(f"So dong ChiTiet: {len(chitiet_df)}")
    print(f"So dong TongHopNhom: {len(tonghop_df)}")


if __name__ == "__main__":
    main()
