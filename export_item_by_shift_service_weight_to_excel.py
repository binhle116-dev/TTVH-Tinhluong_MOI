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


SUMMARY_COLUMNS = [
    "ShiftDate",
    "WorkShift",
    "ServiceCode",
    "ServiceName",
    "WeightRange",
    "TotalItems",
    "TotalWeightGram",
    "TotalWeightKg",
    "TotalFreight",
]

DETAIL_COLUMNS = [
    "ShiftDate",
    "WorkShift",
    "AcceptancePOSCode",
    "ServiceCode",
    "ServiceName",
    "WeightRange",
    "ItemCode",
    "ItemTypeCode",
    "SendingTime",
    "Weight",
    "WeightKg",
    "TotalFreight",
    "SenderFullname",
    "ReceiverFullname",
    "ReceiverAddress",
]


def sql_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "N'" + value.replace("'", "''") + "'"


def build_common_cte(from_date: str, to_date: str, acceptance_pos: str | None, service_code: str | None) -> str:
    return f"""
SET NOCOUNT ON;

DECLARE @FromShiftDate DATE = '{from_date}';
DECLARE @ToShiftDate   DATE = '{to_date}';
DECLARE @AcceptancePOSCode NVARCHAR(20) = {sql_literal(acceptance_pos)};
DECLARE @ServiceCodeFilter  NVARCHAR(10) = {sql_literal(service_code)};

;WITH BaseData AS (
    SELECT
        CONVERT(varchar(10),
            CASE
                WHEN CAST(i.SendingTime AS time) < '05:00:00'
                    THEN DATEADD(DAY, -1, CAST(i.SendingTime AS date))
                ELSE CAST(i.SendingTime AS date)
            END,
        23) AS ShiftDate,
        CASE
            WHEN CAST(i.SendingTime AS time) >= '05:00:00'
             AND CAST(i.SendingTime AS time) <  '13:00:00' THEN N'Ca 1'
            WHEN CAST(i.SendingTime AS time) >= '13:00:00'
             AND CAST(i.SendingTime AS time) <  '21:00:00' THEN N'Ca 2'
            ELSE N'Ca 3'
        END AS WorkShift,
        i.AcceptancePOSCode,
        i.ServiceCode,
        ISNULL(s.ServiceName, N'Khong ro ten dich vu') AS ServiceName,
        CASE
            WHEN ISNULL(i.Weight, 0) <= 2000 THEN N'<=2kg'
            WHEN ISNULL(i.Weight, 0) <= 15000 THEN N'2-15kg'
            ELSE N'>15kg'
        END AS WeightRange,
        i.ItemCode,
        i.ItemTypeCode,
        CONVERT(varchar(19), i.SendingTime, 120) AS SendingTime,
        ISNULL(i.Weight, 0) AS Weight,
        CAST(ISNULL(i.Weight, 0) / 1000.0 AS DECIMAL(18, 3)) AS WeightKg,
        ISNULL(i.TotalFreight, 0) AS TotalFreight,
        i.SenderFullname,
        i.ReceiverFullname,
        i.ReceiverAddress
    FROM dbo.Item AS i
    LEFT JOIN dbo.Service AS s
        ON s.ServiceCode = i.ServiceCode
    WHERE i.SendingTime IS NOT NULL
      AND (@AcceptancePOSCode IS NULL OR i.AcceptancePOSCode = @AcceptancePOSCode)
      AND (@ServiceCodeFilter IS NULL OR i.ServiceCode = @ServiceCodeFilter)
),
FilteredData AS (
    SELECT *
    FROM BaseData
    WHERE ShiftDate >= CONVERT(varchar(10), @FromShiftDate, 23)
      AND ShiftDate <= CONVERT(varchar(10), @ToShiftDate, 23)
)
"""


def build_summary_query(from_date: str, to_date: str, acceptance_pos: str | None, service_code: str | None) -> str:
    return (
        build_common_cte(from_date, to_date, acceptance_pos, service_code)
        + """
SELECT
    ShiftDate,
    WorkShift,
    ServiceCode,
    ServiceName,
    WeightRange,
    COUNT(*) AS TotalItems,
    SUM(Weight) AS TotalWeightGram,
    CAST(SUM(Weight) / 1000.0 AS DECIMAL(18, 3)) AS TotalWeightKg,
    SUM(TotalFreight) AS TotalFreight
FROM FilteredData
GROUP BY
    ShiftDate,
    WorkShift,
    ServiceCode,
    ServiceName,
    WeightRange
ORDER BY
    ShiftDate,
    CASE WorkShift
        WHEN N'Ca 1' THEN 1
        WHEN N'Ca 2' THEN 2
        WHEN N'Ca 3' THEN 3
        ELSE 4
    END,
    ServiceCode,
    CASE WeightRange
        WHEN N'<=2kg' THEN 1
        WHEN N'2-15kg' THEN 2
        WHEN N'>15kg' THEN 3
        ELSE 4
    END;
"""
    )


def build_detail_query(from_date: str, to_date: str, acceptance_pos: str | None, service_code: str | None) -> str:
    return (
        build_common_cte(from_date, to_date, acceptance_pos, service_code)
        + """
SELECT
    ShiftDate,
    WorkShift,
    AcceptancePOSCode,
    ServiceCode,
    ServiceName,
    WeightRange,
    ItemCode,
    ItemTypeCode,
    SendingTime,
    Weight,
    WeightKg,
    TotalFreight,
    SenderFullname,
    ReceiverFullname,
    ReceiverAddress
FROM FilteredData
ORDER BY
    ShiftDate,
    CASE WorkShift
        WHEN N'Ca 1' THEN 1
        WHEN N'Ca 2' THEN 2
        WHEN N'Ca 3' THEN 3
        ELSE 4
    END,
    ServiceCode,
    SendingTime,
    ItemCode;
"""
    )


def run_sqlcmd(query: str, columns: list[str]) -> pd.DataFrame:
    sqlcmd_path = shutil.which("sqlcmd")
    if not sqlcmd_path:
        raise RuntimeError("Khong tim thay lenh sqlcmd trong may.")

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

    dataframe = pd.read_csv(
        io.StringIO("\n".join(lines)),
        sep=DELIMITER,
        header=None,
        names=columns,
        dtype=str,
    )
    return dataframe


def autosize_worksheet(worksheet) -> None:
    for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row, max_col=worksheet.max_column):
        for cell in row:
            if cell.row == 1:
                cell.font = Font(bold=True)

    for column_cells in worksheet.columns:
        values = ["" if cell.value is None else str(cell.value) for cell in column_cells]
        max_len = max(len(v) for v in values) if values else 0
        worksheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_len + 2, 12), 60)

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions


def write_excel(summary_df: pd.DataFrame, detail_df: pd.DataFrame, output_path: Path, metadata: pd.DataFrame) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        metadata.to_excel(writer, sheet_name="ThongTin", index=False)
        summary_df.to_excel(writer, sheet_name="TongHop", index=False)
        detail_df.to_excel(writer, sheet_name="ChiTiet", index=False)

        for sheet_name in writer.book.sheetnames:
            autosize_worksheet(writer.book[sheet_name])


def build_metadata(args: argparse.Namespace, summary_df: pd.DataFrame, detail_df: pd.DataFrame) -> pd.DataFrame:
    rows = [
        ("Server", SERVER),
        ("Database", DATABASE),
        ("Tu ngay ca", args.from_date),
        ("Den ngay ca", args.to_date),
        ("AcceptancePOSCode", args.acceptance_pos or "Tat ca"),
        ("ServiceCode", args.service_code or "Tat ca"),
        ("Ca 1", "05:00 - 13:00"),
        ("Ca 2", "13:00 - 21:00"),
        ("Ca 3", "21:00 - 05:00 ngay hom sau"),
        ("Nac <=2kg", "Weight <= 2000 gram"),
        ("Nac 2-15kg", "2000 < Weight <= 15000 gram"),
        ("Nac >15kg", "Weight > 15000 gram"),
        ("So dong TongHop", str(len(summary_df))),
        ("So dong ChiTiet", str(len(detail_df))),
    ]
    return pd.DataFrame(rows, columns=["ThuocTinh", "GiaTri"])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Xuat du lieu Item theo ca, dich vu va nac trong luong ra file Excel.")
    parser.add_argument("--from-date", required=True, help="Ngay bat dau theo ngay ca, dinh dang YYYY-MM-DD")
    parser.add_argument("--to-date", required=True, help="Ngay ket thuc theo ngay ca, dinh dang YYYY-MM-DD")
    parser.add_argument("--acceptance-pos", help="Loc theo ma buu cuc chap nhan, vi du 530100")
    parser.add_argument("--service-code", help="Loc theo ma dich vu, vi du E")
    parser.add_argument(
        "--output",
        help="Duong dan file Excel dau ra. Neu bo qua se tu tao ten file trong thu muc hien tai.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
    else:
        suffix_parts = [args.from_date, args.to_date]
        if args.acceptance_pos:
            suffix_parts.append(args.acceptance_pos)
        if args.service_code:
            suffix_parts.append(args.service_code)
        output_name = "item_by_shift_service_weight_" + "_".join(suffix_parts) + ".xlsx"
        output_path = Path.cwd() / output_name

    summary_df = run_sqlcmd(
        build_summary_query(args.from_date, args.to_date, args.acceptance_pos, args.service_code),
        SUMMARY_COLUMNS,
    )
    detail_df = run_sqlcmd(
        build_detail_query(args.from_date, args.to_date, args.acceptance_pos, args.service_code),
        DETAIL_COLUMNS,
    )

    metadata_df = build_metadata(args, summary_df, detail_df)
    write_excel(summary_df, detail_df, output_path, metadata_df)

    print(f"Da tao file Excel: {output_path}")
    print(f"So dong TongHop: {len(summary_df)}")
    print(f"So dong ChiTiet: {len(detail_df)}")


if __name__ == "__main__":
    main()
