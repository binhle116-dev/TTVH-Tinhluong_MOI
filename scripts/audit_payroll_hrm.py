from __future__ import annotations

import pandas as pd
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from webapp.main import BUSINESS_OFFICES, build_payroll_v2, cached_labor_directory, normalize_text


AUDIT_MONTHS = [1, 2, 3, 4]


def main() -> None:
    labor = pd.DataFrame(cached_labor_directory().get("rows", []))
    if labor.empty:
        print("LABOR: no data")
        return

    labor_bad = labor[
        labor["employee_code"].astype(str).ne("")
        & ~labor["employee_code"].astype(str).str.fullmatch(r"\d{8}")
    ]
    labor_dup_code = (
        labor[labor["employee_code"].astype(str).ne("")]
        .groupby(["office_code", "employee_code"])
        .size()
        .reset_index(name="n")
        .query("n > 1")
    )
    labor["name_norm"] = labor["employee_name"].map(normalize_text)
    labor_dup_name = (
        labor[labor["office_code"].ne("UNMAPPED")]
        .groupby(["office_code", "name_norm"])
        .agg(codes=("employee_code", lambda s: sorted(set(str(x) for x in s if str(x)))), n=("employee_key", "count"))
        .reset_index()
        .query("n > 1")
    )

    print(f"LABOR rows={len(labor)} bad_hrm={len(labor_bad)} dup_hrm_office={len(labor_dup_code)} dup_name_office={len(labor_dup_name)}")
    if len(labor_bad):
        print(labor_bad[["office_code", "employee_code", "employee_name"]].to_string(index=False))
    if len(labor_dup_code):
        print(labor_dup_code.to_string(index=False))
    if len(labor_dup_name):
        print(labor_dup_name.to_string(index=False))

    for month in AUDIT_MONTHS:
        print(f"\nMONTH {month:02d}")
        for office_code in BUSINESS_OFFICES:
            try:
                payload = build_payroll_v2(office_code, month)
            except Exception as exc:
                print(f"{office_code}: ERROR {exc}")
                continue
            rows = pd.DataFrame(payload.get("payroll_rows", []))
            if rows.empty:
                print(f"{office_code}: payroll_rows=0")
                continue
            rows["name_norm"] = rows["employee_name"].map(normalize_text)
            bad = rows[
                rows["employee_code"].astype(str).ne("")
                & ~rows["employee_code"].astype(str).str.fullmatch(r"\d{8}")
            ]
            active = rows[rows["total_wage"].astype(float).ne(0) | rows["previous_total_wage"].astype(float).ne(0)]
            dup_active_hrm = (
                active[active["employee_code"].astype(str).ne("")]
                .groupby("employee_code")
                .size()
                .reset_index(name="n")
                .query("n > 1")
            )
            multi_name = (
                active[active["employee_name"].astype(str).ne("")]
                .groupby("name_norm")
                .agg(
                    names=("employee_name", "first"),
                    codes=("employee_code", lambda s: sorted(set(str(x) for x in s if str(x)))),
                    n=("employee_key", "count"),
                )
                .reset_index()
            )
            multi_name = multi_name[multi_name["codes"].map(len) > 1]
            print(
                f"{office_code}: payroll_rows={len(rows)} active={len(active)} "
                f"bad_hrm={len(bad)} dup_active_hrm={len(dup_active_hrm)} multi_name_codes={len(multi_name)}"
            )
            if len(bad):
                print(bad[["employee_code", "employee_name", "total_wage", "previous_total_wage"]].to_string(index=False))
            if len(dup_active_hrm):
                print(dup_active_hrm.to_string(index=False))
            if len(multi_name):
                print(multi_name[["names", "codes", "n"]].to_string(index=False))


if __name__ == "__main__":
    main()
