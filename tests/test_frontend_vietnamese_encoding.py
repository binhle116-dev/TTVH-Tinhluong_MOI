from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = REPO_ROOT / "webapp" / "static"
TEXT_EXTENSIONS = {".html", ".js", ".css"}
MOJIBAKE_PATTERNS = [
    "\u00C3",
    "\u00C2",
    "\u00E1\u00BA",
    "\u00E1\u00BB",
    "\u00C6",
    "\u00C4",
    "\u00D0",
    "\u00F0",
    "\uFFFD",
]


def iter_frontend_files():
    for path in FRONTEND_ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in TEXT_EXTENSIONS:
            yield path


def test_frontend_source_has_no_common_mojibake_patterns():
    offenders = []
    for path in iter_frontend_files():
        content = path.read_text(encoding="utf-8")
        for pattern in MOJIBAKE_PATTERNS:
            if pattern in content:
                offenders.append(f"{path}: contains {pattern!r}")
                break
    assert not offenders, "Frontend source still contains mojibake markers:\n" + "\n".join(offenders)


def test_key_frontend_vietnamese_labels_are_present_in_utf8_sources():
    index_content = (FRONTEND_ROOT / "index.html").read_text(encoding="utf-8")
    app_content = (FRONTEND_ROOT / "js" / "app.js").read_text(encoding="utf-8")

    expected_pairs = [
        (index_content, "Chấm công 530100"),
        (app_content, "Trạng thái dữ liệu"),
        (index_content, "Lưu chấm công"),
        (index_content, "Khóa tháng"),
        (index_content, "Mở khóa"),
        (index_content, "Xuất Excel"),
        (app_content, "KTC1 Huế 1"),
        (app_content, "Tháng chấm công đang LOCKED, không thể lưu."),
    ]

    missing = [needle for haystack, needle in expected_pairs if needle not in haystack]
    assert not missing, "Missing expected UTF-8 frontend labels:\n" + "\n".join(missing)
