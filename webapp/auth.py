from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from collections.abc import Callable, Mapping
from typing import Annotated, Any

from fastapi import Cookie, HTTPException, status
from pydantic import BaseModel

from .config import BASE_DIR, CONFIG_FILE


class LoginPayload(BaseModel):
    username: str
    password: str


class UserUpsertPayload(BaseModel):
    username: str
    password: str | None = None
    allowed_offices: list[str]
    default_office: str


PASSWORD_HASH_PREFIX = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 260_000
AUTH_SESSIONS: dict[str, dict] = {}

_business_offices_provider: Callable[[], Mapping[str, Mapping[str, Any]]] = lambda: {}
_all_office_codes_provider: Callable[[], list[str]] | None = None


DEFAULT_CONFIG = {
    "auth": {
        "users": [
            {
                "username": "admin",
                "password_hash": "pbkdf2_sha256$260000$e5eb0b26513768ae6731fb79d0169824$03kT4srJkhHd8U8aR/K+gIAUwrHRRLFSDaESg6xhCY0=",
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["530100", "535470"],
                "default_office": "530100",
            },
            {
                "username": "bcktc1",
                "password_hash": "pbkdf2_sha256$260000$e5eb0b26513768ae6731fb79d0169824$03kT4srJkhHd8U8aR/K+gIAUwrHRRLFSDaESg6xhCY0=",
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["530100"],
                "default_office": "530100",
            },
            {
                "username": "bcvhhuongtra",
                "password_hash": "pbkdf2_sha256$260000$e5eb0b26513768ae6731fb79d0169824$03kT4srJkhHd8U8aR/K+gIAUwrHRRLFSDaESg6xhCY0=",
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["535470"],
                "default_office": "535470",
            },
        ],
    }
}


def configure_auth_context(
    business_offices_provider: Callable[[], Mapping[str, Mapping[str, Any]]],
    all_office_codes_provider: Callable[[], list[str]] | None = None,
) -> None:
    global _business_offices_provider, _all_office_codes_provider
    _business_offices_provider = business_offices_provider
    _all_office_codes_provider = all_office_codes_provider


def _business_offices() -> Mapping[str, Mapping[str, Any]]:
    return _business_offices_provider()


def _all_office_codes() -> list[str]:
    if _all_office_codes_provider:
        return _all_office_codes_provider()
    return list(_business_offices().keys())


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PASSWORD_HASH_ITERATIONS)
    return f"{PASSWORD_HASH_PREFIX}${PASSWORD_HASH_ITERATIONS}${salt}${base64.b64encode(digest).decode('ascii')}"


def verify_password(password: str, user: dict) -> bool:
    stored_hash = str(user.get("password_hash") or "")
    if stored_hash.startswith(f"{PASSWORD_HASH_PREFIX}$"):
        try:
            _, iterations, salt, expected = stored_hash.split("$", 3)
            digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations))
            actual = base64.b64encode(digest).decode("ascii")
            return hmac.compare_digest(actual, expected)
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(password, str(user.get("password") or ""))


def ensure_app_files() -> None:
    if not CONFIG_FILE.exists():
        example_file = BASE_DIR / "config.example.json"
        if example_file.exists():
            CONFIG_FILE.write_text(example_file.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False), encoding="utf-8")


def load_config() -> dict:
    ensure_app_files()
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    auth = config.get("auth", {})
    if "users" not in auth:
        username = auth.get("username", "admin")
        password = auth.get("password", "admin123")
        auth["users"] = [
            {
                "username": username,
                "password_hash": hash_password(password),
                "allowed_offices": _all_office_codes(),
                "default_office": "530100",
            },
            {
                "username": "bcktc1",
                "password_hash": hash_password("change_me_now"),
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["530100"],
                "default_office": "530100",
            },
            {
                "username": "bcvhhuongtra",
                "password_hash": hash_password("change_me_now"),
                "password_note": "Sample password is change_me_now. Change immediately after first local setup.",
                "allowed_offices": ["535470"],
                "default_office": "535470",
            },
        ]
        config["auth"] = auth
        CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    return config


def get_auth_users() -> list[dict]:
    users = load_config().get("auth", {}).get("users", [])
    business_offices = _business_offices()
    all_offices = _all_office_codes()
    normalized_users: list[dict] = []
    changed = False

    for raw in users:
        user = dict(raw)
        username = str(user.get("username") or "").strip()
        allowed = [str(code) for code in user.get("allowed_offices", []) if str(code) in business_offices]

        if user.get("password") and not user.get("password_hash"):
            user["password_hash"] = hash_password(str(user.get("password")))
            user.pop("password", None)
            changed = True

        if username == "admin":
            if set(allowed) != set(all_offices):
                allowed = all_offices.copy()
                changed = True
            default_office = user.get("default_office")
            if default_office not in allowed:
                default_office = "530100"
                changed = True
        else:
            if not allowed:
                fallback = str(user.get("default_office") or "")
                allowed = [fallback] if fallback in business_offices else ["530100"]
                changed = True
            default_office = str(user.get("default_office") or "")
            if default_office not in allowed:
                default_office = allowed[0]
                changed = True

        if username != user.get("username"):
            user["username"] = username
            changed = True
        if user.get("allowed_offices") != allowed:
            user["allowed_offices"] = allowed
            changed = True
        if user.get("default_office") != default_office:
            user["default_office"] = default_office
            changed = True

        normalized_users.append(user)

    if changed:
        save_auth_users(normalized_users)

    return normalized_users


def save_auth_users(users: list[dict]) -> None:
    config = load_config()
    config.setdefault("auth", {})["users"] = users
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


def is_admin_user(user: dict) -> bool:
    return bool(user.get("is_admin"))


def require_admin(user: dict) -> dict:
    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail="Ban khong co quyen quan tri nguoi dung")
    return user


def sanitize_user_record(user: dict) -> dict:
    business_offices = _business_offices()
    return {
        "username": user.get("username"),
        "allowed_offices": [code for code in user.get("allowed_offices", []) if code in business_offices],
        "default_office": user.get("default_office"),
        "is_admin": user.get("username") == "admin",
    }


def set_session_user(token: str, user: dict) -> None:
    AUTH_SESSIONS[token] = user


def clear_session_user(token: str) -> None:
    AUTH_SESSIONS.pop(token, None)


def require_auth(auth_token: Annotated[str | None, Cookie()] = None) -> dict:
    token = auth_token or ""
    user = AUTH_SESSIONS.get(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return user
