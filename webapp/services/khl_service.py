from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd
from fastapi import HTTPException

from ..config import KHL_DEFAULT_FILE


CACHE_TTL_SECONDS = 120
_KHL_CACHE: dict[tuple, tuple[float, pd.DataFrame]] = {}


def _safe_str(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def cached_dataframe(cache_key: tuple, loader: Callable[[], pd.DataFrame]) -> pd.DataFrame:
    now = time.time()
    cached = _KHL_CACHE.get(cache_key)
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        return cached[1].copy(deep=True)
    data = loader()
    _KHL_CACHE[cache_key] = (now, data)
    return data.copy(deep=True)


def khl_file_path(file_path: str | None) -> Path:
    if file_path:
        return Path(file_path)
    return KHL_DEFAULT_FILE


def load_khl_dataframe(file_path: str | None = None) -> pd.DataFrame:
    path = khl_file_path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Khong tim thay file Excel: {path}")

    stat = path.stat()
    cache_key = ("khl", str(path.resolve()), stat.st_mtime_ns, stat.st_size)

    def _load() -> pd.DataFrame:
        # The workbook has a metadata row, then a header row.
        df = pd.read_excel(path, sheet_name="Chi tiet", header=1, engine="openpyxl")
        df = df.dropna(how="all")
        df.columns = [str(c).strip() for c in df.columns]
        return df

    return cached_dataframe(cache_key, _load)


def khl_normalize(df: pd.DataFrame) -> pd.DataFrame:
    frame = df.copy()
    # Normalize common columns
    for col in ("Số hiệu BG", "Mã BCVH", "BCVH", "Tỉnh", "Kết quả phát lần 1", "Kết quả phát lần 2", "Tình trạng BCVH"):
        if col in frame.columns:
            frame[col] = frame[col].map(_safe_str)

    # Dates/times can be mixed formats in the sheet
    for col in ("Ngày chấp nhận", "Ngày phát lần 1", "Ngày phát lần 2"):
        if col in frame.columns:
            frame[col] = pd.to_datetime(frame[col], errors="coerce", dayfirst=True)

    # J+3 columns
    if "Ngày (J+3)" in frame.columns:
        frame["Ngày (J+3)"] = pd.to_numeric(frame["Ngày (J+3)"], errors="coerce")
    if "Toàn trình (h)\nJ+3" in frame.columns:
        frame["Toàn trình (h)\nJ+3"] = pd.to_numeric(frame["Toàn trình (h)\nJ+3"], errors="coerce")

    # Compute final delivery result
    if "Kết quả phát lần 2" in frame.columns:
        frame["_final_result"] = frame["Kết quả phát lần 2"].where(frame["Kết quả phát lần 2"] != "", frame.get("Kết quả phát lần 1", ""))
    else:
        frame["_final_result"] = frame.get("Kết quả phát lần 1", "")

    frame["_is_delivered"] = frame["_final_result"].eq("Đã phát thành công")

    # J+3 compliance: use days if available; fallback to hours <= 72.
    if "Ngày (J+3)" in frame.columns:
        frame["_j3_ok"] = frame["Ngày (J+3)"].le(3)
    elif "Toàn trình (h)\nJ+3" in frame.columns:
        frame["_j3_ok"] = frame["Toàn trình (h)\nJ+3"].le(72)
    else:
        frame["_j3_ok"] = pd.NA

    return frame


def load_normalized_khl(file_path: str | None = None) -> pd.DataFrame:
    return khl_normalize(load_khl_dataframe(file_path))


def build_khl_summary(file_path: str | None = None) -> dict:
    df = load_normalized_khl(file_path)

    total = int(len(df))
    delivered = int(df["_is_delivered"].sum())
    delivered_rate = (delivered / total) if total else 0.0

    status_counts = df["_final_result"].value_counts(dropna=False).to_dict()
    bcvh_health = df["Tình trạng BCVH"].value_counts(dropna=False).to_dict() if "Tình trạng BCVH" in df.columns else {}

    j3_available = int(df["_j3_ok"].notna().sum())
    j3_ok = int(df["_j3_ok"].fillna(False).sum()) if j3_available else 0
    j3_rate = (j3_ok / j3_available) if j3_available else None

    avg_days = float(df["Ngày (J+3)"].mean()) if "Ngày (J+3)" in df.columns else None
    avg_hours = float(df["Toàn trình (h)\nJ+3"].mean()) if "Toàn trình (h)\nJ+3" in df.columns else None

    payload = {
        "file": str(khl_file_path(file_path)),
        "total": total,
        "delivered": delivered,
        "delivered_rate": delivered_rate,
        "status_counts": status_counts,
        "bcvh_health_counts": bcvh_health,
        "j3_available": j3_available,
        "j3_ok": j3_ok,
        "j3_rate": j3_rate,
        "avg_days_j3": avg_days,
        "avg_hours_j3": avg_hours,
    }
    if total == 0:
        payload["warning"] = "File KHL khong co dong du lieu hop le cho dashboard."
    return payload


def build_khl_by_province(file_path: str | None = None) -> dict:
    df = load_normalized_khl(file_path)
    if "Tỉnh" not in df.columns:
        return {"rows": [], "warning": "Khong co du lieu KHL cho bo loc hien tai."}

    rows = []
    for key, grp in df.groupby("Tỉnh", dropna=False):
        total = int(len(grp))
        delivered = int(grp["_is_delivered"].sum())
        j3_avail = int(grp["_j3_ok"].notna().sum())
        j3_ok = int(grp["_j3_ok"].fillna(False).sum()) if j3_avail else 0
        rows.append(
            {
                "province": key or "(Blank)",
                "total": total,
                "delivered": delivered,
                "delivered_rate": (delivered / total) if total else 0.0,
                "j3_available": j3_avail,
                "j3_ok": j3_ok,
                "j3_rate": (j3_ok / j3_avail) if j3_avail else None,
                "avg_days_j3": float(grp["Ngày (J+3)"].mean()) if "Ngày (J+3)" in grp.columns else None,
            }
        )

    rows.sort(key=lambda r: (-(r["total"] or 0), r["province"]))
    payload = {"rows": rows}
    if not rows:
        payload["warning"] = "Khong co du lieu KHL theo tinh."
    return payload


def build_khl_by_bcvh(file_path: str | None = None) -> dict:
    df = load_normalized_khl(file_path)
    label_col = "BCVH" if "BCVH" in df.columns else ("Mã BCVH" if "Mã BCVH" in df.columns else None)
    if not label_col:
        return {"rows": [], "warning": "Khong co du lieu KHL cho bo loc hien tai."}

    rows = []
    for key, grp in df.groupby(label_col, dropna=False):
        total = int(len(grp))
        delivered = int(grp["_is_delivered"].sum())
        health = ""
        if "Tình trạng BCVH" in grp.columns and total:
            try:
                health = grp["Tình trạng BCVH"].mode().iloc[0]
            except Exception:
                health = ""
        rows.append(
            {
                "bcvh": key or "(Blank)",
                "total": total,
                "delivered": delivered,
                "delivered_rate": (delivered / total) if total else 0.0,
                "health": health,
                "avg_days_j3": float(grp["Ngày (J+3)"].mean()) if "Ngày (J+3)" in grp.columns else None,
            }
        )

    rows.sort(key=lambda r: (-(r["total"] or 0), r["bcvh"]))
    payload = {"rows": rows}
    if not rows:
        payload["warning"] = "Khong co du lieu KHL theo BCVH."
    return payload
