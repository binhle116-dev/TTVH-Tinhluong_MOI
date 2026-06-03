from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse

from ..auth import require_auth
from ..config import STATIC_DIR
from ..services.khl_service import build_khl_by_bcvh, build_khl_by_province, build_khl_summary


router = APIRouter()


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
    return build_khl_summary(file_path)


@router.get("/api/khl/by-province")
def api_khl_by_province(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    return build_khl_by_province(file_path)


@router.get("/api/khl/by-bcvh")
def api_khl_by_bcvh(user: dict = Depends(require_auth), file_path: str | None = Query(default=None)) -> dict:
    _ = user
    return build_khl_by_bcvh(file_path)
