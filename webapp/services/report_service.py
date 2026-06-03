from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import tempfile

import pandas as pd
from fastapi import HTTPException

from ..offices import OFFICES, OfficeConfig, normalize_business_office


VALID_REPORT_KINDS = {"item", "transit", "transport", "collection", "delivery", "payroll", "payroll_v2", "bundle"}

CURRENT_DATE_PROVIDER: Callable[[], object] | None = None
CURRENT_YEAR_PROVIDER: Callable[[], int] | None = None
NORMALIZE_MONTH_PROVIDER: Callable[[int | None], int | None] | None = None
MONTH_LABEL_PROVIDER: Callable[[int], str] | None = None
MONTH_WINDOW_PROVIDER: Callable[[int], tuple[object, object]] | None = None
MONTHS_FOR_OFFICE: Callable[[OfficeConfig], list[int]] | None = None
TRANSPORT_MONTHS_FOR_OFFICE: Callable[[str], list[int]] | None = None
COLLECTION_MONTHS_FOR_OFFICE: Callable[[str], list[int]] | None = None
DELIVERY_MONTHS_FOR_OFFICE: Callable[[str], list[int]] | None = None
FETCH_ITEM_DETAIL: Callable[..., pd.DataFrame] | None = None
FETCH_TRANSIT_SERVICE: Callable[..., pd.DataFrame] | None = None
FETCH_TRANSIT_ROUTE: Callable[..., pd.DataFrame] | None = None
TRANSPORT_DATA: Callable[..., pd.DataFrame] | None = None
TRANSPORT_BREAKDOWNS: Callable[[pd.DataFrame], tuple[dict, list[dict], list[dict], list[dict]]] | None = None
BUILD_DELIVERY: Callable[[str, int], dict] | None = None
COLLECTION_DATA: Callable[[str, int], tuple[pd.DataFrame, pd.DataFrame]] | None = None
ADD_COLLECTION_WAGES: Callable[[pd.DataFrame], pd.DataFrame] | None = None
BUILD_PAYROLL_BOARD: Callable[..., dict] | None = None
BUILD_PAYROLL_V2: Callable[..., dict] | None = None
BUILD_LABOR_DIRECTORY: Callable[[str], dict] | None = None
CLEAN_PHONE_TEXT: Callable[[object], str] | None = None
SHIFT_ORDER_PROVIDER: Callable[[], dict[str, int]] | None = None
TRANSPORT_RATE_PER_KM_PROVIDER: Callable[[], float] | None = None
TRANSPORT_RATE_PER_KG_PROVIDER: Callable[[], float] | None = None


def register_report_service_dependencies(
    *,
    current_date_provider: Callable[[], object],
    current_year_provider: Callable[[], int],
    normalize_month: Callable[[int | None], int | None],
    month_label_provider: Callable[[int], str],
    month_window_provider: Callable[[int], tuple[object, object]],
    months_for_office: Callable[[OfficeConfig], list[int]],
    transport_months_for_office: Callable[[str], list[int]],
    collection_months_for_office: Callable[[str], list[int]],
    delivery_months_for_office: Callable[[str], list[int]],
    fetch_item_detail: Callable[..., pd.DataFrame],
    fetch_transit_service: Callable[..., pd.DataFrame],
    fetch_transit_route: Callable[..., pd.DataFrame],
    transport_data: Callable[..., pd.DataFrame],
    transport_breakdowns: Callable[[pd.DataFrame], tuple[dict, list[dict], list[dict], list[dict]]],
    build_delivery: Callable[[str, int], dict],
    collection_data: Callable[[str, int], tuple[pd.DataFrame, pd.DataFrame]],
    add_collection_wages: Callable[[pd.DataFrame], pd.DataFrame],
    build_payroll_board: Callable[..., dict],
    build_payroll_v2: Callable[..., dict],
    build_labor_directory: Callable[[str], dict],
    clean_phone_text: Callable[[object], str],
    shift_order_provider: Callable[[], dict[str, int]],
    transport_rate_per_km_provider: Callable[[], float],
    transport_rate_per_kg_provider: Callable[[], float],
) -> None:
    global CURRENT_DATE_PROVIDER, CURRENT_YEAR_PROVIDER, NORMALIZE_MONTH_PROVIDER, MONTH_LABEL_PROVIDER, MONTH_WINDOW_PROVIDER
    global MONTHS_FOR_OFFICE, TRANSPORT_MONTHS_FOR_OFFICE, COLLECTION_MONTHS_FOR_OFFICE, DELIVERY_MONTHS_FOR_OFFICE
    global FETCH_ITEM_DETAIL, FETCH_TRANSIT_SERVICE, FETCH_TRANSIT_ROUTE
    global TRANSPORT_DATA, TRANSPORT_BREAKDOWNS, BUILD_DELIVERY, COLLECTION_DATA, ADD_COLLECTION_WAGES
    global BUILD_PAYROLL_BOARD, BUILD_PAYROLL_V2, BUILD_LABOR_DIRECTORY, CLEAN_PHONE_TEXT
    global SHIFT_ORDER_PROVIDER, TRANSPORT_RATE_PER_KM_PROVIDER, TRANSPORT_RATE_PER_KG_PROVIDER

    CURRENT_DATE_PROVIDER = current_date_provider
    CURRENT_YEAR_PROVIDER = current_year_provider
    NORMALIZE_MONTH_PROVIDER = normalize_month
    MONTH_LABEL_PROVIDER = month_label_provider
    MONTH_WINDOW_PROVIDER = month_window_provider
    MONTHS_FOR_OFFICE = months_for_office
    TRANSPORT_MONTHS_FOR_OFFICE = transport_months_for_office
    COLLECTION_MONTHS_FOR_OFFICE = collection_months_for_office
    DELIVERY_MONTHS_FOR_OFFICE = delivery_months_for_office
    FETCH_ITEM_DETAIL = fetch_item_detail
    FETCH_TRANSIT_SERVICE = fetch_transit_service
    FETCH_TRANSIT_ROUTE = fetch_transit_route
    TRANSPORT_DATA = transport_data
    TRANSPORT_BREAKDOWNS = transport_breakdowns
    BUILD_DELIVERY = build_delivery
    COLLECTION_DATA = collection_data
    ADD_COLLECTION_WAGES = add_collection_wages
    BUILD_PAYROLL_BOARD = build_payroll_board
    BUILD_PAYROLL_V2 = build_payroll_v2
    BUILD_LABOR_DIRECTORY = build_labor_directory
    CLEAN_PHONE_TEXT = clean_phone_text
    SHIFT_ORDER_PROVIDER = shift_order_provider
    TRANSPORT_RATE_PER_KM_PROVIDER = transport_rate_per_km_provider
    TRANSPORT_RATE_PER_KG_PROVIDER = transport_rate_per_kg_provider


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Report service dependency is not configured: {name}")
    return value


def current_date():
    return _require_dependency(CURRENT_DATE_PROVIDER, "current_date_provider")()


def current_year() -> int:
    return _require_dependency(CURRENT_YEAR_PROVIDER, "current_year_provider")()


def normalize_report_month(month: int | None) -> int | None:
    return _require_dependency(NORMALIZE_MONTH_PROVIDER, "normalize_month")(month)


def month_label(month: int) -> str:
    return _require_dependency(MONTH_LABEL_PROVIDER, "month_label_provider")(month)


def month_window(month: int):
    return _require_dependency(MONTH_WINDOW_PROVIDER, "month_window_provider")(month)


def months_for_office(office: OfficeConfig) -> list[int]:
    return _require_dependency(MONTHS_FOR_OFFICE, "months_for_office")(office)


def transport_months_for_office(office_code: str) -> list[int]:
    return _require_dependency(TRANSPORT_MONTHS_FOR_OFFICE, "transport_months_for_office")(office_code)


def collection_months_for_office(office_code: str) -> list[int]:
    return _require_dependency(COLLECTION_MONTHS_FOR_OFFICE, "collection_months_for_office")(office_code)


def delivery_months_for_office(office_code: str) -> list[int]:
    return _require_dependency(DELIVERY_MONTHS_FOR_OFFICE, "delivery_months_for_office")(office_code)


def fetch_item_detail(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(FETCH_ITEM_DETAIL, "fetch_item_detail")(*args, **kwargs)


def fetch_transit_service(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(FETCH_TRANSIT_SERVICE, "fetch_transit_service")(*args, **kwargs)


def fetch_transit_route(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(FETCH_TRANSIT_ROUTE, "fetch_transit_route")(*args, **kwargs)


def transport_data(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(TRANSPORT_DATA, "transport_data")(*args, **kwargs)


def transport_breakdowns(data: pd.DataFrame):
    return _require_dependency(TRANSPORT_BREAKDOWNS, "transport_breakdowns")(data)


def build_delivery(office_code: str, month: int) -> dict:
    return _require_dependency(BUILD_DELIVERY, "build_delivery")(office_code, month)


def collection_data(office_code: str, month: int):
    return _require_dependency(COLLECTION_DATA, "collection_data")(office_code, month)


def add_collection_wages(data: pd.DataFrame) -> pd.DataFrame:
    return _require_dependency(ADD_COLLECTION_WAGES, "add_collection_wages")(data)


def build_payroll_board(*args, **kwargs) -> dict:
    return _require_dependency(BUILD_PAYROLL_BOARD, "build_payroll_board")(*args, **kwargs)


def build_payroll_v2(*args, **kwargs) -> dict:
    return _require_dependency(BUILD_PAYROLL_V2, "build_payroll_v2")(*args, **kwargs)


def build_labor_directory(office_code: str) -> dict:
    return _require_dependency(BUILD_LABOR_DIRECTORY, "build_labor_directory")(office_code)


def clean_phone_text(value) -> str:
    return _require_dependency(CLEAN_PHONE_TEXT, "clean_phone_text")(value)


def shift_order() -> dict[str, int]:
    return _require_dependency(SHIFT_ORDER_PROVIDER, "shift_order_provider")()


def transport_rate_per_km() -> float:
    return _require_dependency(TRANSPORT_RATE_PER_KM_PROVIDER, "transport_rate_per_km_provider")()


def transport_rate_per_kg() -> float:
    return _require_dependency(TRANSPORT_RATE_PER_KG_PROVIDER, "transport_rate_per_kg_provider")()


def safe_payslip_name(employee_key: str) -> str:
    import re

    return re.sub(r"[^a-zA-Z0-9_\-]+", "_", employee_key)[:80]


def build_downloads(office_code: str) -> list[dict]:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    months: set[int] = set()
    if sql_code and sql_code in OFFICES:
        months.update(months_for_office(OFFICES[sql_code]))
    months.update(transport_months_for_office(business["code"]))
    months.update(collection_months_for_office(business["code"]))
    months.update(delivery_months_for_office(business["code"]))

    downloads = []
    for month in sorted(months):
        processes = []
        if sql_code and sql_code in OFFICES and month in months_for_office(OFFICES[sql_code]):
            processes.extend(["Khai thác", "Quá giang"])
        if month in collection_months_for_office(business["code"]):
            processes.append("Thu gom")
        if month in transport_months_for_office(business["code"]):
            processes.append("Vận chuyển")
        if month in delivery_months_for_office(business["code"]):
            processes.append("Phát")
        downloads.append(
            {
                "kind": "bundle",
                "kind_label": "Báo cáo tổng hợp bưu cục",
                "month": month,
                "period_label": month_label(month),
                "count": len(processes),
                "count_note": " / ".join(processes) if processes else "Không có công đoạn",
                "download_url": f"/api/download-report?office={business['code']}&kind=bundle&month={month}",
            }
        )
    return downloads

def create_item_report(office: OfficeConfig, month: int) -> Path:
    start, end = month_window(month)
    item = fetch_item_detail(office, start, end)
    summary_by_shift = (
        item.groupby("Ca", as_index=False)["SoLuong"].sum().sort_values("Ca", key=lambda s: s.map(shift_order()))
        if not item.empty
        else pd.DataFrame(columns=["Ca", "SoLuong"])
    )
    summary_by_type = (
        item.groupby("Loai", as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False)
        if not item.empty
        else pd.DataFrame(columns=["Loai", "SoLuong"])
    )
    info = pd.DataFrame(
        [["Bưu cục", office.name], ["Database", office.database], ["POS", office.pos_code], ["Kỳ", month_label(month)], ["Loại báo cáo", "Sản lượng theo ca"]],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"item_{office.code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        item.sort_values(["Nam", "Thang", "Ngay", "CaSort", "Loai"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="ChiTiet", index=False)
        summary_by_shift.to_excel(writer, sheet_name="TongHopTheoCa", index=False)
        summary_by_type.to_excel(writer, sheet_name="TongHopLoai", index=False)
    return temp_path


def create_transit_report(office: OfficeConfig, month: int) -> Path:
    start, end = month_window(month)
    transit = fetch_transit_service(office, start, end)
    routes = fetch_transit_route(office, start, end)
    summary_by_shift = (
        transit.groupby("Ca", as_index=False)[["SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]].sum().sort_values("Ca", key=lambda s: s.map(shift_order()))
        if not transit.empty
        else pd.DataFrame(columns=["Ca", "SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"])
    )
    info = pd.DataFrame(
        [["Bưu cục", office.name], ["Database", office.database], ["POS", office.pos_code], ["Kỳ", month_label(month)], ["Loại báo cáo", "Quá giang"]],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"transit_{office.code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        transit.sort_values(["Nam", "Thang", "Ngay", "CaSort", "ServiceCode"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="TongHopDichVu", index=False)
        routes.sort_values(["Nam", "Thang", "Ngay", "CaSort", "FromPOSCode", "ToPOSCode"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="TongHopTuyen", index=False)
        summary_by_shift.to_excel(writer, sheet_name="TongHopTheoCa", index=False)
    return temp_path


def create_transport_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    data = transport_data(month, office_code=business["code"])
    summary, by_unit, by_route, by_driver = transport_breakdowns(data)
    info = pd.DataFrame(
        [
            ["Nguồn", "Thong ke VCC2"],
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Đơn giá km", transport_rate_per_km()],
            ["Đơn giá kg", transport_rate_per_kg()],
            ["Tổng km", summary["total_km"]],
            ["Tổng kg", summary["total_weight_kg"]],
            ["Tiền km", summary["km_wage"]],
            ["Tiền kg", summary["weight_wage"]],
            ["Tổng tiền", summary["grand_total"]],
            ["Số đơn vị", summary["unit_count"]],
            ["Số đường thư", summary["route_count"]],
            ["Số lái xe", summary["driver_count"]],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"transport_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        data.sort_values(["DonVi", "TenTuyen", "TenLaiXe"]).to_excel(writer, sheet_name="ChiTiet", index=False)
        pd.DataFrame(by_unit).to_excel(writer, sheet_name="TongHopDonVi", index=False)
        pd.DataFrame(by_route).to_excel(writer, sheet_name="TongHopDuongThu", index=False)
        pd.DataFrame(by_driver).to_excel(writer, sheet_name="TongHopLaiXe", index=False)
    return temp_path


def create_delivery_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    payload = build_delivery(office_code, month)
    summary = payload.get("summary", {})
    info = pd.DataFrame(
        [
            ["Nguồn", "File XLSB cơ chế phát"],
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Sản lượng phát", summary.get("item_total", 0)],
            ["Khối lượng quy đổi (kg)", summary.get("total_weight_kg", 0)],
            ["Tiền lương phát", summary.get("total_wage", 0)],
            ["Số lao động", summary.get("employee_count", 0)],
            ["Số tuyến", summary.get("route_count", 0)],
            ["Số dòng điều chỉnh", summary.get("adjustment_count", 0)],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"delivery_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        pd.DataFrame(payload.get("by_service", [])).to_excel(writer, sheet_name="TongHopDichVu", index=False)
        pd.DataFrame(payload.get("by_route", [])).to_excel(writer, sheet_name="TongHopTuyen", index=False)
        pd.DataFrame(payload.get("by_employee", [])).to_excel(writer, sheet_name="TongHopBuuTa", index=False)
        pd.DataFrame(payload.get("details", [])).to_excel(writer, sheet_name="ChiTietPhat", index=False)
    return temp_path


def create_collection_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    summary_df, detail_df = collection_data(office_code, month)
    priced_detail_df = add_collection_wages(detail_df)
    route_detail_df = priced_detail_df[priced_detail_df.get("RowType", "").fillna("").eq("route")].copy() if not priced_detail_df.empty and "RowType" in priced_detail_df.columns else priced_detail_df.copy()
    total_wage = round(float(route_detail_df["TongTienCong"].sum()), 2) if not route_detail_df.empty and "TongTienCong" in route_detail_df.columns else 0.0
    total_items = int(round(float(route_detail_df["TongSanLuong"].sum()), 0)) if not route_detail_df.empty else 0
    total_under_2kg = int(round(float(route_detail_df["Den2kgTong"].sum()), 0)) if not route_detail_df.empty else 0
    total_over_2kg = int(round(float((route_detail_df["Tren2Den5kg"] + route_detail_df["Tren5Den10kg"] + route_detail_df["Tren10kg"]).sum()), 0)) if not route_detail_df.empty else 0
    info = pd.DataFrame(
        [
            ["Nguồn", "Google Sheets"],
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Tổng sản lượng", total_items],
            ["<=2kg", total_under_2kg],
            [">2kg", total_over_2kg],
            ["Tổng tiền công", total_wage],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"collection_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        summary_df.sort_values(["OfficeName", "TongSanLuong"], ascending=[True, False]).to_excel(writer, sheet_name="TongHopBuuCuc", index=False)
        route_detail_df.sort_values(["OfficeName", "TongSanLuong"], ascending=[True, False]).to_excel(writer, sheet_name="ChiTiet", index=False)
        route_detail_df.sort_values(["TongTienCong", "OfficeName", "EmployeeName"], ascending=[False, True, True]).to_excel(writer, sheet_name="TienCongThuGom", index=False)
    return temp_path


def create_payroll_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    payroll_payload = build_payroll_board([business["code"]], month, None, None)
    summary_rows = payroll_payload.get("summary_rows", [])
    detail_rows = payroll_payload.get("detail_rows", [])
    info = pd.DataFrame(
        [
            ["Bưu cục", business["name"]],
            ["Kỳ", month_label(month)],
            ["Số dòng tổng hợp", len(summary_rows)],
            ["Số dòng chi tiết", len(detail_rows)],
            ["Số lao động có dữ liệu", payroll_payload.get("employee_count", 0)],
            ["Tổng tiền lương", payroll_payload.get("grand_total", 0)],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"payroll_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="ThongTin", index=False)
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="TongHopCongDoan", index=False)
        pd.DataFrame(detail_rows).to_excel(writer, sheet_name="ChiTietLaoDong", index=False)
    return temp_path


def create_payroll_v2_report(month: int, office_code: str) -> Path:
    payload = build_payroll_v2(office_code, month)
    summary = payload.get("summary", {})
    info = pd.DataFrame(
        [
            ["Bưu cục", payload.get("office_name", office_code)],
            ["Kỳ lương", month_label(month)],
            ["Tổng lao động danh mục", summary.get("total_labor", 0)],
            ["Lao động có phát sinh lương", summary.get("active_payroll_labor", 0)],
            ["Tổng tiền lương", summary.get("grand_total_wage", 0)],
            ["Lương chưa phân bổ cá nhân", summary.get("unallocated_total_wage", 0)],
        ],
        columns=["Chỉ tiêu", "Giá trị"],
    )

    directory_df = pd.DataFrame(payload.get("labor_directory", []))
    if not directory_df.empty:
        directory_df = directory_df.rename(
            columns={
                "employee_code": "Mã nhân sự",
                "employee_name": "Tên người lao động",
                "office_name": "Bưu cục",
                "phone": "Di động",
                "job_title": "Chức danh",
                "contract_type": "Loại hợp đồng",
                "process_guess": "Công đoạn chuẩn",
                "is_unallocated": "Là dòng chưa phân bổ",
            }
        )[
            ["Mã nhân sự", "Tên người lao động", "Bưu cục", "Di động", "Chức danh", "Loại hợp đồng", "Công đoạn chuẩn", "Là dòng chưa phân bổ"]
        ]

    process_names = [row.get("name", "") for row in payload.get("process_catalog", [])]
    payroll_export_rows = []
    for row in payload.get("payroll_rows", []):
        export_row = {
            "Mã nhân sự": row.get("employee_code", ""),
            "Tên người lao động": row.get("employee_name", ""),
            "Bưu cục": row.get("office_name", ""),
            "Di động": row.get("phone", ""),
            "Chức danh": row.get("job_title", ""),
            "Loại hợp đồng": row.get("contract_type", ""),
            "Công đoạn chuẩn": row.get("process_guess", ""),
        }
        for process_name in process_names:
            process_summary = row.get("process_summary", {}).get(process_name, {})
            export_row[f"{process_name} - Sản lượng"] = process_summary.get("output_count", 0)
            export_row[f"{process_name} - Kg"] = process_summary.get("total_weight_kg", 0)
            export_row[f"{process_name} - Chuyến"] = process_summary.get("total_trips", 0)
            export_row[f"{process_name} - Tiền lương"] = process_summary.get("wage", 0)
        export_row["Tổng tiền lương"] = row.get("total_wage", 0)
        export_row["Tổng lương kỳ trước"] = row.get("previous_total_wage", 0)
        export_row["Chênh lệch"] = row.get("delta_wage", 0)
        export_row["Tỷ lệ chênh lệch (%)"] = row.get("delta_pct", 0)
        export_row["Giải thích"] = row.get("explanation", "")
        payroll_export_rows.append(export_row)
    payroll_df = pd.DataFrame(payroll_export_rows)

    variance_df = pd.DataFrame(payload.get("variance_rows", [])).rename(
        columns={
            "employee_code": "Mã nhân sự",
            "employee_name": "Tên người lao động",
            "office_name": "Bưu cục",
            "process_guess": "Công đoạn chuẩn",
            "total_wage": "Tổng lương tháng này",
            "previous_total_wage": "Tổng lương tháng trước",
            "delta_wage": "Chênh lệch",
            "delta_pct": "Tỷ lệ chênh lệch (%)",
            "explanation": "Nguyên nhân",
            "is_unallocated": "Là dòng chưa phân bổ",
        }
    )

    handle = tempfile.NamedTemporaryFile(prefix=f"payroll_v2_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        info.to_excel(writer, sheet_name="Tổng quan", index=False)
        directory_df.to_excel(writer, sheet_name="Danh mục lao động", index=False)
        payroll_df.to_excel(writer, sheet_name="Bảng lương lao động", index=False)
        variance_df.to_excel(writer, sheet_name="Biến động lương", index=False)
    return temp_path


def create_employee_payslip_report(month: int, office_code: str, employee_key: str) -> Path:
    payload = build_payroll_v2(office_code, month, employee_key=employee_key)
    payslip = payload.get("selected_payslip") or {}
    if not payslip:
        raise HTTPException(status_code=404, detail="Khong tim thay phieu luong lao dong")

    handle = tempfile.NamedTemporaryFile(prefix=f"phieu_luong_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Phiếu lương"

    thin = Side(style="thin", color="6B7280")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    title_font = Font(name="Times New Roman", size=14, bold=True)
    normal_font = Font(name="Times New Roman", size=12)
    bold_font = Font(name="Times New Roman", size=12, bold=True)
    header_fill = PatternFill("solid", fgColor="EAF2FF")
    total_fill = PatternFill("solid", fgColor="FFF3D6")

    def write_cell(row: int, col: int, value, font=normal_font, fill=None, align="left"):
        cell = ws.cell(row=row, column=col, value=value)
        cell.font = font
        cell.border = border
        cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
        if fill:
            cell.fill = fill
        return cell

    for col in range(1, 9):
        ws.column_dimensions[get_column_letter(col)].width = [8, 22, 18, 16, 18, 18, 18, 28][col - 1]

    ws.merge_cells("A1:H1")
    write_cell(1, 1, "Bưu điện thành phố Huế", bold_font)
    ws.merge_cells("A2:H2")
    write_cell(2, 1, "Địa chỉ: 08 Hoàng Hoa Thám, Phường Thuận Hóa, TP Huế", normal_font)
    ws.merge_cells("A3:H3")
    write_cell(3, 1, "PHIẾU LƯƠNG", title_font, align="center")
    ws.merge_cells("A4:H4")
    write_cell(4, 1, f"Ngày in phiếu lương: {current_date().strftime('%d/%m/%Y')}    Kỳ lương: {month_label(month)}", normal_font)

    info_rows = [
        ("Mã nhân viên", payslip.get("employee_code", ""), "Lương đóng BHBB", ""),
        ("Họ và tên", payslip.get("employee_name", ""), "Ngày công đi làm", ""),
        ("Chức danh", payslip.get("job_title", ""), "Ngày công chuẩn", ""),
        ("Bưu cục", payload.get("office_name", office_code), "Loại hợp đồng", payslip.get("contract_type", "")),
    ]
    start = 5
    for idx, (left_label, left_value, right_label, right_value) in enumerate(info_rows, start=start):
        write_cell(idx, 1, left_label, bold_font, header_fill)
        write_cell(idx, 2, left_value)
        write_cell(idx, 3, "")
        write_cell(idx, 4, "")
        write_cell(idx, 5, right_label, bold_font, header_fill)
        write_cell(idx, 6, right_value)
        write_cell(idx, 7, "")
        write_cell(idx, 8, "")

    row_idx = start + len(info_rows) + 1
    ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=4)
    write_cell(row_idx, 1, "Các khoản thu nhập", bold_font, header_fill, align="center")
    ws.merge_cells(start_row=row_idx, start_column=5, end_row=row_idx, end_column=8)
    write_cell(row_idx, 5, "Các khoản trừ vào lương", bold_font, header_fill, align="center")

    row_idx += 1
    for col, label in enumerate(["STT", "Công đoạn", "Sản lượng/Kg/Chuyến", "Thành tiền", "STT", "Khoản trừ", "Tỷ lệ", "Số tiền"], start=1):
        write_cell(row_idx, col, label, bold_font, header_fill, align="center")

    income_rows = [row for row in payslip.get("process_rows", []) if float(row.get("wage", 0) or 0) > 0]
    if not income_rows:
        income_rows = [{"process_name": "Chưa phát sinh tiền lương", "output_count": 0, "total_weight_kg": 0, "total_trips": 0, "wage": 0}]

    deduction_rows = [
        ("1", "Bảo hiểm bắt buộc", "", ""),
        ("1.1", "Bảo hiểm xã hội", "8%", ""),
        ("1.2", "Bảo hiểm y tế", "1,5%", ""),
        ("1.3", "Bảo hiểm thất nghiệp", "1%", ""),
        ("2", "Thuế thu nhập cá nhân", "", ""),
        ("3", "Tạm ứng", "", ""),
        ("4", "Khác", "", ""),
    ]
    detail_start = row_idx + 1
    max_rows = max(len(income_rows), len(deduction_rows))
    for offset in range(max_rows):
        row_idx = detail_start + offset
        income = income_rows[offset] if offset < len(income_rows) else {}
        metric_bits = []
        if int(income.get("output_count", 0) or 0):
            metric_bits.append(f"{int(income.get('output_count', 0) or 0):,} SL")
        if float(income.get("total_weight_kg", 0) or 0):
            metric_bits.append(f"{float(income.get('total_weight_kg', 0) or 0):,.3f} kg")
        if int(income.get("total_trips", 0) or 0):
            metric_bits.append(f"{int(income.get('total_trips', 0) or 0):,} chuyến")
        deduction = deduction_rows[offset] if offset < len(deduction_rows) else ("", "", "", "")
        write_cell(row_idx, 1, offset + 1 if income else "")
        write_cell(row_idx, 2, income.get("process_name", ""))
        write_cell(row_idx, 3, " / ".join(metric_bits))
        write_cell(row_idx, 4, float(income.get("wage", 0) or 0))
        write_cell(row_idx, 5, deduction[0])
        write_cell(row_idx, 6, deduction[1])
        write_cell(row_idx, 7, deduction[2])
        write_cell(row_idx, 8, deduction[3])

    total_row = detail_start + max_rows
    total_wage = float(payslip.get("total_wage", 0) or 0)
    write_cell(total_row, 1, "Tổng cộng", bold_font, total_fill)
    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=3)
    write_cell(total_row, 4, total_wage, bold_font, total_fill)
    write_cell(total_row, 5, "Tổng cộng", bold_font, total_fill)
    ws.merge_cells(start_row=total_row, start_column=5, end_row=total_row, end_column=7)
    write_cell(total_row, 8, 0, bold_font, total_fill)

    net_row = total_row + 1
    ws.merge_cells(start_row=net_row, start_column=1, end_row=net_row, end_column=3)
    write_cell(net_row, 1, "Tổng số tiền lương thực nhận", bold_font, total_fill)
    ws.merge_cells(start_row=net_row, start_column=4, end_row=net_row, end_column=8)
    write_cell(net_row, 4, total_wage, bold_font, total_fill)

    words_row = net_row + 1
    ws.merge_cells(start_row=words_row, start_column=1, end_row=words_row, end_column=8)
    write_cell(words_row, 1, "Bằng chữ:", normal_font)

    sign_row = words_row + 2
    ws.merge_cells(start_row=sign_row, start_column=1, end_row=sign_row, end_column=4)
    write_cell(sign_row, 1, "Người lập phiếu", bold_font, align="center")
    ws.merge_cells(start_row=sign_row, start_column=5, end_row=sign_row, end_column=8)
    write_cell(sign_row, 5, "Người nhận tiền", bold_font, align="center")
    ws.merge_cells(start_row=sign_row + 1, start_column=1, end_row=sign_row + 1, end_column=4)
    write_cell(sign_row + 1, 1, "Ký và ghi rõ họ tên", normal_font, align="center")
    ws.merge_cells(start_row=sign_row + 1, start_column=5, end_row=sign_row + 1, end_column=8)
    write_cell(sign_row + 1, 5, "Ký và ghi rõ họ tên", normal_font, align="center")

    for row in ws.iter_rows(min_row=1, max_row=sign_row + 1, min_col=1, max_col=8):
        for cell in row:
            cell.border = border
    ws.freeze_panes = "A10"
    wb.save(temp_path)
    return temp_path


def create_bundle_report(month: int, office_code: str) -> Path:
    business = normalize_business_office(office_code)
    sql_code = business.get("sql_code")
    office = OFFICES[sql_code] if sql_code and sql_code in OFFICES else None
    info_rows = [
        ["Bưu cục", business["name"]],
        ["Kỳ báo cáo", month_label(month)],
    ]

    handle = tempfile.NamedTemporaryFile(prefix=f"bundle_{office_code}_{month:02d}_", suffix=".xlsx", delete=False)
    handle.close()
    temp_path = Path(handle.name)
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        if office:
            item = fetch_item_detail(office, *month_window(month))
            transit = fetch_transit_service(office, *month_window(month))
            if not item.empty:
                info_rows.append(["Khai thác", int(item["SoLuong"].sum())])
                item.sort_values(["Nam", "Thang", "Ngay", "CaSort", "Loai"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="Khai thác", index=False)
            if not transit.empty:
                info_rows.append(["Quá giang", int(transit["SoTui"].sum())])
                transit.sort_values(["Nam", "Thang", "Ngay", "CaSort", "ServiceCode"]).drop(columns=["CaSort"], errors="ignore").to_excel(writer, sheet_name="Quá giang", index=False)

        transport_df = transport_data(month, office_code=business["code"])
        if not transport_df.empty:
            info_rows.append(["Vận chuyển", int(transport_df["SoChuyen"].sum())])
            transport_df.sort_values(["DonVi", "TenTuyen", "TenLaiXe"]).to_excel(writer, sheet_name="Vận chuyển", index=False)

        _, collection_detail = collection_data(business["code"], month)
        if not collection_detail.empty:
            collection_priced = add_collection_wages(collection_detail)
            collection_priced.sort_values(["OfficeName", "TongSanLuong"], ascending=[True, False]).to_excel(writer, sheet_name="Thu gom", index=False)
            info_rows.append(["Thu gom", int(round(float(collection_priced.get("TongSanLuong", pd.Series(dtype=float)).sum()), 0))])

        delivery_payload = build_delivery(business["code"], month)
        if delivery_payload.get("by_employee"):
            pd.DataFrame(delivery_payload.get("by_employee", [])).to_excel(writer, sheet_name="Phat", index=False)
            info_rows.append(["Phát", int(delivery_payload.get("summary", {}).get("item_total", 0) or 0)])

        payroll_v2 = build_payroll_v2(business["code"], month)
        payroll_rows = payroll_v2.get("payroll_rows", [])
        if payroll_rows:
            payroll_df = pd.DataFrame(
                [
                    {
                        "Mã HRM": row.get("employee_code", ""),
                        "Tên lao động": row.get("employee_name", ""),
                        "Bưu cục": row.get("office_name", ""),
                        "Chức danh": row.get("job_title", ""),
                        "Công đoạn chuẩn": row.get("process_guess", ""),
                        "Tổng lương": row.get("total_wage", 0),
                        "Lương kỳ trước": row.get("previous_total_wage", 0),
                        "Chênh lệch": row.get("delta_wage", 0),
                        "Giải thích": row.get("explanation", ""),
                    }
                    for row in payroll_rows
                ]
            )
            payroll_df.to_excel(writer, sheet_name="Tiền lương", index=False)
            info_rows.append(["Tiền lương", payroll_v2.get("summary", {}).get("grand_total_wage", 0)])

        labor_payload = build_labor_directory(business["code"])
        labor_rows = labor_payload.get("rows", [])
        if labor_rows:
            pd.DataFrame(
                [
                    {
                        "Tên BCVH": row.get("office_name", ""),
                        "Mã HRM": row.get("employee_code", ""),
                        "Tên lao động": row.get("employee_name", ""),
                        "Số điện thoại": clean_phone_text(row.get("phone", "")),
                        "Chức danh": row.get("job_title", ""),
                    }
                    for row in labor_rows
                ]
            ).to_excel(writer, sheet_name="Lao động", index=False)
            info_rows.append(["Lao động", len(labor_rows)])

        pd.DataFrame(info_rows, columns=["Chỉ tiêu", "Giá trị"]).to_excel(writer, sheet_name="Tổng hợp", index=False)

    return temp_path
