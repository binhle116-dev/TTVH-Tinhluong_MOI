from __future__ import annotations

import pandas as pd

from ..config import KTC1_SHIFT_SCHEDULE_FILE
from ..offices import BUSINESS_OFFICES, OfficeConfig
from ..services.labor_service import cached_labor_directory, labor_employee_key, normalize_hrm_code
from ..utils.dataframe import clean_cell_text, normalize_text


def round_money(value: float) -> float:
    return round(float(value or 0.0), 2)


def read_ktc1_shift_schedule(month: int, year: int) -> pd.DataFrame:
    if month != 3 or year != 2026 or not KTC1_SHIFT_SCHEDULE_FILE.exists():
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])
    try:
        raw = pd.read_excel(KTC1_SHIFT_SCHEDULE_FILE, sheet_name=0, header=1).dropna(how="all")
    except (PermissionError, OSError, ValueError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    expected = ["NGÀY", "CÔNG VIỆC", "TÊN", "HỆ SỐ HDC", "CA", "Tổng hệ số ca"]
    if any(col not in raw.columns for col in expected):
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    df = raw[expected].copy()
    df["NGÀY"] = pd.to_numeric(df["NGÀY"], errors="coerce")
    df["CA"] = pd.to_numeric(df["CA"], errors="coerce")
    df["HỆ SỐ HDC"] = pd.to_numeric(df["HỆ SỐ HDC"], errors="coerce")
    df["Tổng hệ số ca"] = pd.to_numeric(df["Tổng hệ số ca"], errors="coerce")
    df = df[df["NGÀY"].notna() & df["CA"].notna()].copy()
    if df.empty:
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    df["day"] = df["NGÀY"].astype(int)
    df["shift_code"] = df["CA"].astype(int).map(lambda value: f"CA{value}" if value in (1, 2, 3) else "")
    df["employee_name"] = df["TÊN"].fillna("").map(clean_cell_text)
    df["job"] = df["CÔNG VIỆC"].fillna("").map(clean_cell_text)
    df["factor"] = df["HỆ SỐ HDC"].fillna(0.0).astype(float)
    df["total_factor"] = df["Tổng hệ số ca"].fillna(0.0).astype(float)
    df = df[df["shift_code"].ne("")].copy()
    df = df[df["employee_name"].ne("") & (df["factor"] > 0)].copy()
    if df.empty:
        return pd.DataFrame(columns=["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"])

    labor_rows = cached_labor_directory().get("rows", [])
    labor = pd.DataFrame([row for row in labor_rows if row.get("office_code") == "530100"])
    if not labor.empty and {"employee_code", "employee_name"}.issubset(labor.columns):
        labor["employee_code"] = labor["employee_code"].map(normalize_hrm_code)
        labor["name_norm"] = labor["employee_name"].map(normalize_text)
        unique_map = (
            labor[labor["employee_code"].ne("") & labor["name_norm"].ne("")]
            .drop_duplicates(["name_norm"], keep=False)[["name_norm", "employee_code", "employee_name"]]
            .rename(columns={"employee_code": "employee_code_mapped", "employee_name": "employee_name_mapped"})
        )
        df["name_norm"] = df["employee_name"].map(normalize_text)
        df = df.merge(unique_map, on="name_norm", how="left")
        df["employee_code"] = df["employee_code_mapped"].fillna("").astype(str)
        has_name = df["employee_name_mapped"].fillna("").ne("")
        df.loc[has_name, "employee_name"] = df.loc[has_name, "employee_name_mapped"]
        df = df.drop(columns=["name_norm", "employee_code_mapped", "employee_name_mapped"], errors="ignore")
    else:
        df["employee_code"] = ""

    return df[["day", "shift_code", "employee_name", "employee_code", "job", "factor", "total_factor"]].reset_index(drop=True)


def allocate_office_wage_by_shift_schedule(
    office: OfficeConfig,
    month: int,
    year: int,
    schedule_df: pd.DataFrame,
    day_shift_totals: dict[tuple[int, str], dict],
) -> tuple[list[dict], list[dict]]:
    summary_rows: list[dict] = []
    detail_rows: list[dict] = []
    if schedule_df.empty:
        return summary_rows, detail_rows

    schedule_df = schedule_df.copy()
    schedule_df["factor"] = pd.to_numeric(schedule_df["factor"], errors="coerce").fillna(0.0)
    schedule_df = schedule_df[schedule_df["factor"] > 0].copy()
    if schedule_df.empty:
        return summary_rows, detail_rows

    groups = schedule_df.groupby(["day", "shift_code"], as_index=False)
    employee_process_totals: dict[str, dict[str, dict]] = {}
    employee_counts: dict[str, set[str]] = {"Khai thác": set(), "Quá giang": set()}
    output_totals = {"Khai thác": {"output": 0, "weight": 0.0}, "Quá giang": {"output": 0, "weight": 0.0}}

    for _, group in groups:
        day_value = int(group["day"].iloc[0])
        shift_code = str(group["shift_code"].iloc[0])
        total = day_shift_totals.get((day_value, shift_code), {})
        items_wage = float(total.get("items_wage", 0.0) or 0.0)
        items_count = int(total.get("items_count", 0) or 0)
        transit_wage = float(total.get("transit_wage", 0.0) or 0.0)
        transit_bags = int(total.get("transit_bags", 0) or 0)
        transit_weight = float(total.get("transit_weight_kg", 0.0) or 0.0)

        factor_sum = float(group["factor"].sum())
        if factor_sum <= 0:
            continue

        for process_name, proc_wage, proc_output, proc_weight in [
            ("Khai thác", items_wage, items_count, 0.0),
            ("Quá giang", transit_wage, transit_bags, transit_weight),
        ]:
            if proc_wage <= 0 and proc_output <= 0 and proc_weight <= 0:
                continue
            output_totals[process_name]["output"] += int(proc_output or 0)
            output_totals[process_name]["weight"] = round(float(output_totals[process_name]["weight"]) + float(proc_weight or 0.0), 3)

            remaining_wage = proc_wage
            remaining_output = float(proc_output or 0)
            remaining_weight = float(proc_weight or 0.0)
            rounded_rows: list[tuple[str, str, float, int, float]] = []
            for row in group.to_dict(orient="records"):
                employee_name = clean_cell_text(row.get("employee_name", "")) or "Chưa rõ"
                employee_code = normalize_hrm_code(row.get("employee_code", ""))
                employee_key = labor_employee_key(employee_code, employee_name, office.code)
                share = float(row.get("factor", 0.0) or 0.0) / factor_sum
                wage_share = round_money(proc_wage * share)
                output_share = int(round(float(proc_output or 0) * share)) if proc_output else 0
                weight_share = round(float(proc_weight or 0.0) * share, 3) if proc_weight else 0.0
                rounded_rows.append((employee_key, employee_name, wage_share, output_share, weight_share))
                remaining_wage = round_money(remaining_wage - wage_share)
                remaining_output = float(remaining_output - output_share)
                remaining_weight = round(float(remaining_weight - weight_share), 3)
                employee_counts[process_name].add(employee_key)

            if rounded_rows and (abs(remaining_wage) >= 0.01 or abs(remaining_output) >= 0.5 or abs(remaining_weight) >= 0.5):
                key0, name0, wage0, out0, w0 = rounded_rows[0]
                rounded_rows[0] = (
                    key0,
                    name0,
                    round_money(wage0 + remaining_wage),
                    int(out0 + int(round(remaining_output))) if proc_output else out0,
                    round(float(w0 + remaining_weight), 3) if proc_weight else w0,
                )

            for employee_key, employee_name, wage_share, out_share, w_share in rounded_rows:
                if wage_share == 0 and out_share == 0 and abs(w_share) < 0.001:
                    continue
                entry = employee_process_totals.setdefault(employee_key, {}).setdefault(
                    process_name,
                    {"wage": 0.0, "output_count": 0, "weight_kg": 0.0},
                )
                entry["wage"] = round_money(float(entry["wage"]) + float(wage_share))
                entry["output_count"] += int(out_share or 0)
                entry["weight_kg"] = round(float(entry["weight_kg"]) + float(w_share or 0.0), 3)

    for employee_key, processes in employee_process_totals.items():
        code = employee_key.split("::", 1)[1] if employee_key.startswith("HRM::") else ""
        name = ""
        for row in schedule_df.to_dict(orient="records"):
            guess_key = labor_employee_key(row.get("employee_code", ""), row.get("employee_name", ""), office.code)
            if guess_key == employee_key:
                name = clean_cell_text(row.get("employee_name", "")) or name
                break
        if not name:
            name = "Chưa rõ"
        for process_name, meta in processes.items():
            wage_value = float(meta.get("wage", 0.0) or 0.0)
            detail_rows.append(
                {
                    "office_code": office.code,
                    "office_name": BUSINESS_OFFICES.get(office.code, {}).get("name", office.name),
                    "process_name": process_name,
                    "employee_name": name,
                    "employee_code": code,
                    "contract_type": "",
                    "vehicle": "",
                    "output_count": int(meta.get("output_count", 0) or 0),
                    "weight_kg": round(float(meta.get("weight_kg", 0.0) or 0.0), 3),
                    "trip_count": 0,
                    "bag_count": int(meta.get("output_count", 0) or 0) if process_name == "Quá giang" else 0,
                    "wage": round_money(wage_value),
                    "note": f"Phân bổ theo bảng chấm công ca tháng {month:02d}/{year}.",
                    "granularity": "employee",
                }
            )

    for process_name in ["Khai thác", "Quá giang"]:
        total_wage = round_money(
            sum(float((processes.get(process_name) or {}).get("wage", 0.0) or 0.0) for processes in employee_process_totals.values())
        )
        if total_wage <= 0 and output_totals[process_name]["output"] <= 0 and output_totals[process_name]["weight"] <= 0:
            continue
        summary_rows.append(
            {
                "office_code": office.code,
                "office_name": BUSINESS_OFFICES.get(office.code, {}).get("name", office.name),
                "process_name": process_name,
                "employee_count": len(employee_counts[process_name]),
                "total_output": int(output_totals[process_name]["output"] or 0),
                "total_weight_kg": round(float(output_totals[process_name]["weight"] or 0.0), 3),
                "total_trips": 0,
                "total_wage": round_money(total_wage),
                "note": f"Đã phân bổ theo bảng chấm công ca tháng {month:02d}/{year}.",
            }
        )

    return summary_rows, detail_rows
