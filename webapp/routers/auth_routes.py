from __future__ import annotations

import secrets
from collections.abc import Callable, Mapping
from typing import Annotated, Any

from fastapi import APIRouter, Cookie, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from ..auth import (
    LoginPayload,
    UserUpsertPayload,
    clear_session_user,
    get_auth_users,
    hash_password,
    is_admin_user,
    require_admin,
    require_auth,
    sanitize_user_record,
    save_auth_users,
    set_session_user,
    verify_password,
)
from ..config import APP_COOKIE_SECURE


router = APIRouter()

_public_offices_for_user: Callable[[dict], list[dict]] | None = None
_business_offices_provider: Callable[[], Mapping[str, Mapping[str, Any]]] | None = None


def register_auth_route_dependencies(
    *,
    public_offices_for_user: Callable[[dict], list[dict]],
    business_offices_provider: Callable[[], Mapping[str, Mapping[str, Any]]],
) -> None:
    global _public_offices_for_user
    global _business_offices_provider

    _public_offices_for_user = public_offices_for_user
    _business_offices_provider = business_offices_provider


def _require_dependency(value, name: str):
    if value is None:
        raise HTTPException(status_code=500, detail=f"Auth router dependency is not configured: {name}")
    return value


def _business_offices() -> Mapping[str, Mapping[str, Any]]:
    return _require_dependency(_business_offices_provider, "business_offices_provider")()


@router.post("/api/login")
def api_login(payload: LoginPayload) -> JSONResponse:
    matched_user = next(
        (
            user
            for user in get_auth_users()
            if payload.username == user.get("username") and verify_password(payload.password, user)
        ),
        None,
    )
    if not matched_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sai tài khoản hoặc mật khẩu")

    token = secrets.token_urlsafe(24)
    session_user = {
        "username": matched_user.get("username"),
        "allowed_offices": matched_user.get("allowed_offices", []),
        "default_office": matched_user.get("default_office"),
        "is_admin": matched_user.get("username") == "admin",
    }
    set_session_user(token, session_user)
    response = JSONResponse({"ok": True, "username": session_user["username"]})
    response.set_cookie(key="auth_token", value=token, httponly=True, secure=APP_COOKIE_SECURE, samesite="lax", max_age=60 * 60 * 12)
    return response


@router.post("/api/logout")
def api_logout(auth_token: Annotated[str | None, Cookie()] = None) -> JSONResponse:
    if auth_token:
        clear_session_user(auth_token)
    response = JSONResponse({"ok": True})
    response.delete_cookie("auth_token")
    return response


@router.get("/api/session")
def api_session(user: dict = Depends(require_auth)) -> dict:
    public_offices_for_user = _require_dependency(_public_offices_for_user, "public_offices_for_user")
    return {
        "authenticated": True,
        "username": user["username"],
        "is_admin": is_admin_user(user),
        "offices": public_offices_for_user(user),
        "default_office": user.get("default_office") or (user.get("allowed_offices") or ["530100"])[0],
    }


@router.get("/api/users")
def api_users(user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    business_offices = _business_offices()
    return {
        "users": [sanitize_user_record(item) for item in get_auth_users()],
        "offices": [{"code": meta["code"], "name": meta["name"]} for meta in business_offices.values()],
    }


@router.post("/api/users")
def api_create_user(payload: UserUpsertPayload, user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    business_offices = _business_offices()
    users = get_auth_users()
    if any(item.get("username") == payload.username for item in users):
        raise HTTPException(status_code=400, detail="Username da ton tai")
    if not payload.password:
        raise HTTPException(status_code=400, detail="Can nhap mat khau")
    allowed = [code for code in payload.allowed_offices if code in business_offices]
    if not allowed:
        raise HTTPException(status_code=400, detail="Can chon it nhat 1 buu cuc")
    if payload.default_office not in allowed:
        raise HTTPException(status_code=400, detail="Buu cuc mac dinh phai nam trong danh sach duoc phep")
    users.append(
        {
            "username": payload.username.strip(),
            "password_hash": hash_password(payload.password),
            "allowed_offices": allowed,
            "default_office": payload.default_office,
        }
    )
    save_auth_users(users)
    return {"ok": True}


@router.put("/api/users/{username}")
def api_update_user(username: str, payload: UserUpsertPayload, user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    business_offices = _business_offices()
    users = get_auth_users()
    target = next((item for item in users if item.get("username") == username), None)
    if not target:
        raise HTTPException(status_code=404, detail="Khong tim thay user")
    allowed = [code for code in payload.allowed_offices if code in business_offices]
    if not allowed:
        raise HTTPException(status_code=400, detail="Can chon it nhat 1 buu cuc")
    if payload.default_office not in allowed:
        raise HTTPException(status_code=400, detail="Buu cuc mac dinh phai nam trong danh sach duoc phep")
    if username == "admin" and set(allowed) != set(business_offices.keys()):
        raise HTTPException(status_code=400, detail="Khong duoc thu hep quyen cua admin")
    target["allowed_offices"] = allowed
    target["default_office"] = payload.default_office
    if payload.password:
        target["password_hash"] = hash_password(payload.password)
        target.pop("password", None)
    save_auth_users(users)
    return {"ok": True}


@router.delete("/api/users/{username}")
def api_delete_user(username: str, user: dict = Depends(require_auth)) -> dict:
    require_admin(user)
    if username == "admin":
        raise HTTPException(status_code=400, detail="Khong duoc xoa tai khoan admin")
    users = get_auth_users()
    new_users = [item for item in users if item.get("username") != username]
    if len(new_users) == len(users):
        raise HTTPException(status_code=404, detail="Khong tim thay user")
    save_auth_users(new_users)
    return {"ok": True}
