from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[1]
JS_ROOT = REPO_ROOT / "webapp" / "static" / "js"
ALLOWED_DIRECT_STORAGE_FILES = {
    JS_ROOT / "storage.js",
}


def iter_js_files():
    yield from JS_ROOT.rglob("*.js")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def strip_comments(content: str) -> str:
    content = re.sub(r"/\*.*?\*/", "", content, flags=re.S)
    content = re.sub(r"//.*?$", "", content, flags=re.M)
    return content


def test_only_storage_wrapper_touches_browser_storage_directly():
    offenders = []
    direct_patterns = [
        r"\blocalStorage\b",
        r"\bsessionStorage\b",
        r"\bwindow\.localStorage\b",
        r"\bwindow\.sessionStorage\b",
    ]

    for path in iter_js_files():
        if path in ALLOWED_DIRECT_STORAGE_FILES:
            continue
        content = strip_comments(read_text(path))
        for pattern in direct_patterns:
            if re.search(pattern, content):
                offenders.append(str(path))
                break

    assert not offenders, "Direct browser storage access found outside storage wrapper:\n" + "\n".join(offenders)


def test_storage_wrapper_exports_safe_helpers():
    content = read_text(JS_ROOT / "storage.js")
    required_exports = [
        "safeGetLocalStorage",
        "safeGetSessionStorage",
        "safeLocalStorageGet",
        "safeLocalStorageSet",
        "safeLocalStorageRemove",
        "safeSessionStorageGet",
        "safeSessionStorageSet",
        "safeSessionStorageRemove",
    ]
    for export_name in required_exports:
        assert f"export function {export_name}" in content, export_name
