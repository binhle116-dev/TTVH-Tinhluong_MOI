from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time as dtime, timedelta

import pandas as pd
from fastapi import HTTPException

from ..offices import OFFICES, OfficeConfig, resolve_user_business_office
from ..services.availability import available_months_for_module, days_by_month_for_module, public_offices_for_user


_CURRENT_DATE_PROVIDER: Callable[[], object] | None = None
_SHIFT_LABELS_PROVIDER: Callable[[], dict[str, str]] | None = None
_ANALYSIS_DATA: Callable[[OfficeConfig], tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]] | None = None
_APPLY_FILTERS: Callable[[pd.DataFrame, int | None, int | None, str | None], pd.DataFrame] | None = None
_FETCH_META: Callable[[OfficeConfig], dict] | None = None
_MONTH_LABEL: Callable[[int], str] | None = None
_FETCH_ITEM_DETAIL_WINDOW: Callable[..., pd.DataFrame] | None = None
_FETCH_TRANSIT_SERVICE_WINDOW: Callable[..., pd.DataFrame] | None = None
_NORMALIZE_MONTH: Callable[[int | None], int | None] | None = None
_NORMALIZE_SHIFT: Callable[[str | None], str | None] | None = None


def register_dashboard_service_dependencies(
    *,
    current_date_provider: Callable[[], object],
    shift_labels_provider: Callable[[], dict[str, str]],
    analysis_data: Callable[[OfficeConfig], tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]],
    apply_filters: Callable[[pd.DataFrame, int | None, int | None, str | None], pd.DataFrame],
    fetch_meta: Callable[[OfficeConfig], dict],
    month_label: Callable[[int], str],
    fetch_item_detail_window: Callable[..., pd.DataFrame],
    fetch_transit_service_window: Callable[..., pd.DataFrame],
    normalize_month: Callable[[int | None], int | None],
    normalize_shift: Callable[[str | None], str | None],
) -> None:
    global _CURRENT_DATE_PROVIDER, _SHIFT_LABELS_PROVIDER, _ANALYSIS_DATA, _APPLY_FILTERS, _FETCH_META, _MONTH_LABEL
    global _FETCH_ITEM_DETAIL_WINDOW, _FETCH_TRANSIT_SERVICE_WINDOW, _NORMALIZE_MONTH, _NORMALIZE_SHIFT

    _CURRENT_DATE_PROVIDER = current_date_provider
    _SHIFT_LABELS_PROVIDER = shift_labels_provider
    _ANALYSIS_DATA = analysis_data
    _APPLY_FILTERS = apply_filters
    _FETCH_META = fetch_meta
    _MONTH_LABEL = month_label
    _FETCH_ITEM_DETAIL_WINDOW = fetch_item_detail_window
    _FETCH_TRANSIT_SERVICE_WINDOW = fetch_transit_service_window
    _NORMALIZE_MONTH = normalize_month
    _NORMALIZE_SHIFT = normalize_shift


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Dashboard service dependency is not configured: {name}")
    return value


def current_date():
    return _require_dependency(_CURRENT_DATE_PROVIDER, "current_date_provider")()


def shift_labels() -> dict[str, str]:
    return _require_dependency(_SHIFT_LABELS_PROVIDER, "shift_labels_provider")()


def analysis_data(office: OfficeConfig):
    return _require_dependency(_ANALYSIS_DATA, "analysis_data")(office)


def apply_filters(df: pd.DataFrame, month: int | None = None, day: int | None = None, shift: str | None = None) -> pd.DataFrame:
    return _require_dependency(_APPLY_FILTERS, "apply_filters")(df, month, day, shift)


def fetch_meta(office: OfficeConfig) -> dict:
    return _require_dependency(_FETCH_META, "fetch_meta")(office)


def month_label(month: int) -> str:
    return _require_dependency(_MONTH_LABEL, "month_label")(month)


def fetch_item_detail_window(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(_FETCH_ITEM_DETAIL_WINDOW, "fetch_item_detail_window")(*args, **kwargs)


def fetch_transit_service_window(*args, **kwargs) -> pd.DataFrame:
    return _require_dependency(_FETCH_TRANSIT_SERVICE_WINDOW, "fetch_transit_service_window")(*args, **kwargs)


def normalize_dashboard_month(month: int | None) -> int | None:
    return _require_dependency(_NORMALIZE_MONTH, "normalize_month")(month)


def normalize_dashboard_shift(shift: str | None) -> str | None:
    return _require_dependency(_NORMALIZE_SHIFT, "normalize_shift")(shift)


def build_filters(user: dict, office: str | None = None, module: str | None = None) -> dict:
    business = resolve_user_business_office(user, office)
    months = available_months_for_module(business["code"], module)
    sql_available = bool(business.get("sql_code"))
    labels = shift_labels()
    today = current_date()
    return {
        "office": business["code"],
        "office_name": business["name"],
        "months": months,
        "preferred_month": today.month if today.month in months else (months[-1] if months else None),
        "days_by_month": days_by_month_for_module(business["code"], module),
        "shifts": [{"code": code, "label": label} for code, label in labels.items()] if sql_available and module in {None, "overview", "production", "transit", "today", "wages", "downloads", "data"} else [],
        "offices": public_offices_for_user(user),
    }


def build_today_for_user(user: dict, office: str | None = None) -> dict:
    business = resolve_user_business_office(user, office)
    sql_code = business.get("sql_code")
    if not sql_code or sql_code not in OFFICES:
        return {
            "office_name": business["name"],
            "date_label": current_date().strftime("%d/%m/%Y"),
            "item_total": 0,
            "transit_bags": 0,
            "transit_items": 0,
            "latest_item_relevant": "",
            "latest_item_any": "",
            "latest_transit_relevant": "",
            "latest_transit_any": "",
            "shifts": [],
            "warning": f"{business['name']} chÃ†Â°a cÃƒÂ³ Database cho cÃƒÂ´ng Ã„â€˜oÃ¡ÂºÂ¡n hÃƒÂ´m nay",
        }
    return build_today(OFFICES[sql_code])


def build_summary(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> dict:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month, day, shift)
    transit = apply_filters(transit, month, day, shift)

    top_item = None
    if not item.empty:
        row = item.groupby("Loai", as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False).iloc[0]
        top_item = {"label": str(row["Loai"]), "value": int(row["SoLuong"])}

    top_transit = None
    if not transit.empty:
        row = transit.groupby("ServiceCode", as_index=False)["SoTui"].sum().sort_values("SoTui", ascending=False).iloc[0]
        top_transit = {"label": str(row["ServiceCode"]), "value": int(row["SoTui"])}

    scope = [office.name, month_label(month) if month else "Tất cả tháng", f"Ngày {day}" if day else "Toàn tháng", shift_labels().get(shift, "Tất cả ca")]
    return {
        "office_name": office.name,
        "scope_label": " / ".join(scope),
        "item_total": int(item["SoLuong"].sum()) if not item.empty else 0,
        "transit_bags": int(transit["SoTui"].sum()) if not transit.empty else 0,
        "transit_items": int(transit["TongSoLuongBuuGui"].sum()) if not transit.empty else 0,
        "transit_weight": round(float(transit["TongKhoiLuongKg"].sum()), 3) if not transit.empty else 0.0,
        "top_item_type": top_item,
        "top_transit_service": top_transit,
    }


def build_overview(office: OfficeConfig, month: int | None) -> dict:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month=month)
    transit = apply_filters(transit, month=month)
    meta = fetch_meta(office)

    item_total = int(item["SoLuong"].sum()) if not item.empty else 0
    transit_bags = int(transit["SoTui"].sum()) if not transit.empty else 0
    shift_cards = []
    for shift in ["CA1", "CA2", "CA3"]:
        item_value = int(item.loc[item["Ca"] == shift, "SoLuong"].sum()) if not item.empty else 0
        transit_value = int(transit.loc[transit["Ca"] == shift, "SoTui"].sum()) if not transit.empty else 0
        transit_items = int(transit.loc[transit["Ca"] == shift, "TongSoLuongBuuGui"].sum()) if not transit.empty else 0
        shift_cards.append(
            {
                "code": shift,
                "label": shift_labels()[shift],
                "item_volume": item_value,
                "item_share": round(item_value * 100 / item_total, 1) if item_total else 0,
                "transit_bags": transit_value,
                "transit_bag_share": round(transit_value * 100 / transit_bags, 1) if transit_bags else 0,
                "transit_items": transit_items,
            }
        )

    top_item_days = (
        item.groupby(["Thang", "Ngay", "Ca"], as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False).head(6).to_dict(orient="records")
        if not item.empty
        else []
    )
    top_transit_days = (
        transit.groupby(["Thang", "Ngay", "Ca"], as_index=False)["SoTui"].sum().sort_values("SoTui", ascending=False).head(6).to_dict(orient="records")
        if not transit.empty
        else []
    )

    return {
        "office_name": office.name,
        "kpis": {
            "item_total": item_total,
            "transit_bags": transit_bags,
            "transit_items": int(transit["TongSoLuongBuuGui"].sum()) if not transit.empty else 0,
            "transit_weight": round(float(transit["TongKhoiLuongKg"].sum()), 3) if not transit.empty else 0.0,
            "latest_item_relevant": meta["latest_item_relevant"],
            "latest_transit_relevant": meta["latest_transit_relevant"],
        },
        "shift_cards": shift_cards,
        "top_item_days": top_item_days,
        "top_transit_days": top_transit_days,
    }


def build_daily(office: OfficeConfig, month: int | None) -> list[dict]:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month=month)
    transit = apply_filters(transit, month=month)
    days = sorted(set(item.get("Ngay", pd.Series(dtype=int)).tolist()) | set(transit.get("Ngay", pd.Series(dtype=int)).tolist()))

    rows: list[dict] = []
    for day in days:
        row = {"day": int(day), "item_total": 0, "transit_bags_total": 0}
        for shift in ["CA1", "CA2", "CA3"]:
            item_value = int(item[(item["Ngay"] == day) & (item["Ca"] == shift)]["SoLuong"].sum()) if not item.empty else 0
            transit_value = int(transit[(transit["Ngay"] == day) & (transit["Ca"] == shift)]["SoTui"].sum()) if not transit.empty else 0
            row[f"{shift}_item"] = item_value
            row[f"{shift}_transit_bags"] = transit_value
            row["item_total"] += item_value
            row["transit_bags_total"] += transit_value
        rows.append(row)
    return rows


def build_mix(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> dict:
    item, transit, _ = analysis_data(office)
    item = apply_filters(item, month, day, shift)
    transit = apply_filters(transit, month, day, shift)
    item_mix = (
        item.groupby("Loai", as_index=False)["SoLuong"].sum().sort_values("SoLuong", ascending=False).head(12).to_dict(orient="records")
        if not item.empty
        else []
    )
    transit_mix = (
        transit.groupby("ServiceCode", as_index=False)[["SoTui", "TongSoLuongBuuGui"]].sum().sort_values("SoTui", ascending=False).head(12).to_dict(orient="records")
        if not transit.empty
        else []
    )
    return {"item_mix": item_mix, "transit_mix": transit_mix}


def build_routes(office: OfficeConfig, month: int | None, day: int | None, shift: str | None) -> list[dict]:
    _, _, routes = analysis_data(office)
    routes = apply_filters(routes, month, day, shift)
    if routes.empty:
        return []
    grouped = (
        routes.groupby(["Tuyen", "ServiceCode"], as_index=False)[["SoTui", "TongSoLuongBuuGui", "TongKhoiLuongKg"]]
        .sum()
        .sort_values(["SoTui", "TongSoLuongBuuGui"], ascending=False)
        .head(20)
    )
    grouped["TongKhoiLuongKg"] = grouped["TongKhoiLuongKg"].round(3)
    return grouped.to_dict(orient="records")


def build_monthly_comparison(office: OfficeConfig) -> list[dict]:
    item, transit, _ = analysis_data(office)
    if item.empty and transit.empty:
        return []

    item_month = item.groupby("Thang", as_index=False)["SoLuong"].sum().rename(columns={"SoLuong": "item_total"})
    transit_month = (
        transit.groupby("Thang", as_index=False)[["SoTui", "TongSoLuongBuuGui"]]
        .sum()
        .rename(columns={"SoTui": "transit_bags", "TongSoLuongBuuGui": "transit_items"})
    )
    merged = item_month.merge(transit_month, on="Thang", how="outer").fillna(0).sort_values("Thang")
    merged["item_total"] = merged["item_total"].astype(int)
    merged["transit_bags"] = merged["transit_bags"].astype(int)
    merged["transit_items"] = merged["transit_items"].astype(int)
    merged["item_change_pct"] = merged["item_total"].pct_change().fillna(0) * 100
    merged["transit_change_pct"] = merged["transit_bags"].pct_change().fillna(0) * 100
    return merged.round({"item_change_pct": 1, "transit_change_pct": 1}).to_dict(orient="records")


def build_today(office: OfficeConfig) -> dict:
    now = datetime.now()
    # "Ngày khai thác" chạy từ 05:00 đến 05:00 hôm sau.
    operating_day = current_date() if now.time() >= dtime(5, 0) else (current_date() - timedelta(days=1))
    start_dt = datetime.combine(operating_day, dtime(5, 0, 0))
    end_dt = start_dt + timedelta(days=1)
    item = fetch_item_detail_window(office, start_dt, end_dt)
    transit = fetch_transit_service_window(office, start_dt, end_dt)
    meta = fetch_meta(office)

    shifts = []
    for shift in ["CA1", "CA2", "CA3"]:
        item_value = int(item.loc[item["Ca"] == shift, "SoLuong"].sum()) if not item.empty else 0
        transit_value = int(transit.loc[transit["Ca"] == shift, "SoTui"].sum()) if not transit.empty else 0
        transit_items = int(transit.loc[transit["Ca"] == shift, "TongSoLuongBuuGui"].sum()) if not transit.empty else 0
        shifts.append({"code": shift, "label": shift_labels()[shift], "item_total": item_value, "transit_bags": transit_value, "transit_items": transit_items})

    return {
        "office_name": office.name,
        "date_label": operating_day.strftime("%d/%m/%Y"),
        "item_total": int(item["SoLuong"].sum()) if not item.empty else 0,
        "transit_bags": int(transit["SoTui"].sum()) if not transit.empty else 0,
        "transit_items": int(transit["TongSoLuongBuuGui"].sum()) if not transit.empty else 0,
        "latest_item_relevant": meta["latest_item_relevant"],
        "latest_item_any": meta["latest_item_any"],
        "latest_transit_relevant": meta["latest_transit_relevant"],
        "latest_transit_any": meta["latest_transit_any"],
        "shifts": shifts,
    }
