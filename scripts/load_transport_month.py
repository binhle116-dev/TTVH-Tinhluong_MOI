from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.main import (  # noqa: E402
    WAREHOUSE_DB_NAME,
    empty_transport_df,
    normalize_hrm_code,
    read_transport_compact_report_file,
    read_transport_file,
)


TRANSPORT_COLUMNS = [
    "DonVi",
    "TenTuyen",
    "TenLaiXe",
    "MaHRM",
    "LoaiHDLD",
    "SoChuyen",
    "CuLyKm",
    "KhoiLuongKg",
    "TienKm",
    "TienKg",
    "TongTien",
    "Thang",
    "Nam",
    "FileName",
]


def connect():
    import pyodbc

    return pyodbc.connect(f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE={WAREHOUSE_DB_NAME};Trusted_Connection=yes;")


def prepare_transport_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=TRANSPORT_COLUMNS)
    prepared = frame.copy()
    for column in TRANSPORT_COLUMNS:
        if column not in prepared.columns:
            prepared[column] = 0 if column in {"SoChuyen", "CuLyKm", "KhoiLuongKg", "TienKm", "TienKg", "TongTien", "Thang", "Nam"} else ""
    prepared = prepared[TRANSPORT_COLUMNS].copy()
    prepared["MaHRM"] = prepared["MaHRM"].map(normalize_hrm_code)
    for column in ["DonVi", "TenTuyen", "TenLaiXe", "LoaiHDLD", "FileName"]:
        prepared[column] = prepared[column].fillna("").astype(str).str.strip()
    prepared["SoChuyen"] = pd.to_numeric(prepared["SoChuyen"], errors="coerce").fillna(0).astype(int)
    for column in ["CuLyKm", "KhoiLuongKg", "TienKm", "TienKg", "TongTien"]:
        prepared[column] = pd.to_numeric(prepared[column], errors="coerce").fillna(0.0)
    prepared["Thang"] = pd.to_numeric(prepared["Thang"], errors="coerce").fillna(0).astype(int)
    prepared["Nam"] = pd.to_numeric(prepared["Nam"], errors="coerce").fillna(0).astype(int)
    return prepared


def read_source(path: Path, month: int, year: int) -> pd.DataFrame:
    if path.name.lower().startswith("baocaochiphirutgon"):
        return read_transport_compact_report_file(path, month, year)
    return read_transport_file(path, month)


def backup_existing_month(month: int, year: int, backup_dir: Path) -> Path | None:
    with connect() as connection:
        current = pd.read_sql(
            """
            SELECT DonVi, TenTuyen, TenLaiXe, MaHRM, LoaiHDLD, SoChuyen, CuLyKm, KhoiLuongKg,
                   TienKm, TienKg, TongTien, Thang, Nam, FileName
            FROM ops.transport_detail
            WHERE Thang = ? AND Nam = ?
            ORDER BY DonVi, TenTuyen, TenLaiXe;
            """,
            connection,
            params=[month, year],
        )
    if current.empty:
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / f"backup_transport_{year}_{month:02d}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    current.to_csv(backup_path, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_MINIMAL)
    return backup_path


def replace_month(frame: pd.DataFrame, month: int, year: int) -> None:
    with connect() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM ops.transport_detail WHERE Thang = ? AND Nam = ?", month, year)
        if not frame.empty:
            cursor.fast_executemany = True
            placeholders = ",".join(["?"] * len(TRANSPORT_COLUMNS))
            columns_sql = ",".join(TRANSPORT_COLUMNS)
            cursor.executemany(
                f"INSERT INTO ops.transport_detail ({columns_sql}) VALUES ({placeholders})",
                frame.values.tolist(),
            )
        cursor.execute(
            """
            INSERT INTO meta.load_audit(dataset_name, row_count, note)
            VALUES (N'ops.transport_detail', ?, ?);
            """,
            int(len(frame)),
            f"load_transport_month.py {year}-{month:02d}",
        )
        connection.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Nap rieng du lieu van chuyen theo thang vao DB warehouse.")
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--month", required=True, type=int)
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--backup-dir", type=Path, default=Path(r"C:\Users\TTVH-LeThanhBinh\Desktop\Data webapp san luong khai thac"))
    args = parser.parse_args()

    if not args.file.exists():
        raise FileNotFoundError(args.file)
    if not 1 <= args.month <= 12:
        raise ValueError("month phai tu 1 den 12")

    frame = prepare_transport_frame(read_source(args.file, args.month, args.year))
    if frame.empty:
        raise RuntimeError(f"Khong doc duoc dong van chuyen hop le tu file: {args.file}")

    backup_path = backup_existing_month(args.month, args.year, args.backup_dir)
    replace_month(frame, args.month, args.year)

    summary = frame.agg({"SoChuyen": "sum", "CuLyKm": "sum", "KhoiLuongKg": "sum", "TongTien": "sum"}).to_dict()
    print(f"Loaded ops.transport_detail {args.year}-{args.month:02d}: {len(frame)} rows")
    print(
        "Summary: "
        f"SoChuyen={int(summary['SoChuyen'])}, "
        f"CuLyKm={summary['CuLyKm']:.3f}, "
        f"KhoiLuongKg={summary['KhoiLuongKg']:.3f}, "
        f"TongTien={summary['TongTien']:.3f}"
    )
    if backup_path:
        print(f"Backup old month data: {backup_path}")


if __name__ == "__main__":
    main()
