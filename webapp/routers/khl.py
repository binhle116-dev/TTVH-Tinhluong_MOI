from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse

from ..auth import require_auth
from ..config import STATIC_DIR


router = APIRouter()

_load_khl_dataframe: Callable[[str | None], object] | None = None
_khl_normalize: Callable[[object], object] | None = None
_khl_file_path: Callable[[str | None], Path] | None = None


def register_khl_dependencies(
    *,
    load_khl_dataframe: Callable[[str | None], object],
    khl_normalize: Callable[[object], object],
    khl_file_path: Callable[[str | None], Path],
) -> None:
    global _load_khl_dataframe
    global _khl_normalize
    global _khl_file_path

    _load_khl_dataframe = load_khl_dataframe
    _khl_normalize = khl_normalize
    _khl_file_path = khl_file_path


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"KHL dependency is not configured: {name}")
    return value


def _load_normalized_khl(file_path: str | None):
    load_khl_dataframe = _require_dependency(_load_khl_dataframe, "load_khl_dataframe")
    khl_normalize = _require_dependency(_khl_normalize, "khl_normalize")
    return khl_normalize(load_khl_dataframe(file_path))


@router.get("/khl", response_class=HTMLResponse)
def khl_page(user: dict = Depends(require_auth)) -> HTMLResponse:
    _ = user
    html_path = STATIC_DIR / "khl.html"
    if not html_path.exists():
        raise HTTPException(status_code=500, detail="Missing static/khl.html")
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@router.get("/api/khl/summary")
def api_khl_summary(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    df = _load_normalized_khl(file_path)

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

    return {
        "file": str(_require_dependency(_khl_file_path, "khl_file_path")(file_path)),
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


@router.get("/api/khl/by-province")
def api_khl_by_province(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    df = _load_normalized_khl(file_path)
    if "Tỉnh" not in df.columns:
        return {"rows": []}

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
    return {"rows": rows}


@router.get("/api/khl/by-bcvh")
def api_khl_by_bcvh(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    df = _load_normalized_khl(file_path)
    label_col = "BCVH" if "BCVH" in df.columns else ("Mã BCVH" if "Mã BCVH" in df.columns else None)
    if not label_col:
        return {"rows": []}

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
    return {"rows": rows}
