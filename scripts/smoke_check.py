from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request


ENDPOINTS = [
    "/api/health",
    "/api/health/config",
    "/api/health/files",
    "/api/health/warehouse",
    "/api/data-status",
]

SENSITIVE_MARKERS = [
    "password",
    "token",
    "secret",
    "sql_password",
    "authorization",
    "cookie",
]


def request_json(url: str, timeout: int) -> tuple[int, object | None, str]:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            payload = json.loads(body) if body else None
            return response.status, payload, ""
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(body) if body else None
        except json.JSONDecodeError:
            payload = None
        return exc.code, payload, ""
    except urllib.error.URLError as exc:
        return 0, None, str(exc.reason)
    except TimeoutError:
        return 0, None, "request timed out"


def payload_contains_sensitive_key(payload: object) -> bool:
    if isinstance(payload, dict):
        for key, value in payload.items():
            lowered = str(key).lower()
            if any(marker in lowered for marker in SENSITIVE_MARKERS):
                return True
            if payload_contains_sensitive_key(value):
                return True
    elif isinstance(payload, list):
        return any(payload_contains_sensitive_key(item) for item in payload)
    return False


def classify(endpoint: str, http_status: int, payload: object | None, error: str) -> tuple[str, str]:
    if http_status in {401, 403}:
        return "AUTH", "requires authenticated browser session"
    if http_status == 0:
        return "ERROR", error or "cannot connect"
    if http_status == 404:
        return "ERROR", "endpoint not found; app may be an older version"
    if http_status >= 500:
        return "ERROR", f"HTTP {http_status}"
    if http_status >= 400:
        return "WARN", f"HTTP {http_status}"
    if payload_contains_sensitive_key(payload):
        return "ERROR", "response contains sensitive-looking keys"

    if isinstance(payload, dict):
        status = str(payload.get("status") or "").upper()
        if status in {"OK", "WARN", "ERROR"}:
            return status, str(payload.get("message") or "reported by endpoint")
        if endpoint == "/api/data-status" and "rows" in payload:
            return "OK", f"{len(payload.get('rows') or [])} rows"

    return "OK", "response received"


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke check local VNPost dashboard endpoints.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8501", help="Base URL, default: http://127.0.0.1:8501")
    parser.add_argument("--timeout", type=int, default=10, help="Request timeout in seconds")
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    failures = 0

    print(f"Smoke check base URL: {base_url}")
    for endpoint in ENDPOINTS:
        url = f"{base_url}{endpoint}"
        http_status, payload, error = request_json(url, args.timeout)
        status, message = classify(endpoint, http_status, payload, error)
        print(f"{status:5} {endpoint} - {message}")
        if status == "ERROR":
            failures += 1

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
