from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_attendance_530100_menu_exists_in_index():
    content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'data-module="attendance"' in content
    assert 'attendance530100Tab' in content
    assert "Chấm công 530100" in content or "Cháº¥m cÃ´ng 530100" in content


def test_attendance_cache_bust_storage_security_version_present():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")

    assert "hotfix_frontend_mojibake" in index_content
    assert "hotfix_frontend_mojibake" in app_content
