from pathlib import Path
import re


REPO_ROOT = Path(__file__).resolve().parents[1]
WEBAPP_ROOT = REPO_ROOT / "webapp"
TEXT_EXTENSIONS = {".html", ".css", ".js"}
ALLOWED_FONT_DECLARATIONS = {
    '"Times New Roman", Times, serif',
    "var(--app-font-family)",
}


def iter_source_files():
    for path in WEBAPP_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        yield path


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def normalize_font_value(value: str) -> str:
    normalized = value.strip()
    normalized = normalized.split(">", 1)[0]
    normalized = normalized.rstrip("\"'")
    normalized = normalized.rstrip(";")
    return " ".join(normalized.split())


def test_html_files_use_utf8_meta_charset():
    for path in WEBAPP_ROOT.rglob("*.html"):
        content = read_text(path)
        assert '<meta charset="UTF-8">' in content, f"Missing UTF-8 meta charset in {path}"


def test_no_external_font_links():
    offenders = []
    for path in iter_source_files():
        content = read_text(path)
        if "fonts.googleapis.com" in content or "fonts.gstatic.com" in content:
            offenders.append(str(path))
    assert not offenders, f"External font links are not allowed: {offenders}"


def test_font_family_policy():
    offenders = []
    pattern = re.compile(r"font-family\s*:\s*([^;}{]+)")

    for path in iter_source_files():
        content = read_text(path)
        for match in pattern.finditer(content):
            value = normalize_font_value(match.group(1))
            if value not in ALLOWED_FONT_DECLARATIONS:
                offenders.append(f"{path}: {value}")

    assert not offenders, "Non-standard font-family declarations found:\n" + "\n".join(offenders)


def test_disallowed_font_names_do_not_appear_in_webapp_sources():
    offenders = []
    disallowed_patterns = [
        "Arial",
        "Roboto",
        "Inter",
        "Segoe UI",
    ]

    for path in iter_source_files():
        content = read_text(path)
        for pattern in disallowed_patterns:
            if pattern in content:
                offenders.append(f"{path}: contains {pattern}")

    assert not offenders, "Disallowed font names found:\n" + "\n".join(offenders)
