from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_attendance_530100_menu_exists_in_index():
    content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'data-module="attendance"' in content
    assert 'attendance530100Tab' in content
    assert "Chấm công 530100" in content or "Cháº¥m cÃ´ng 530100" in content


def test_attendance_cache_bust_preview_version_present():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")

    assert "p5a13_attendance_preview" in index_content
    assert "p5a13_attendance_preview" in app_content


def test_attendance_wage_preview_controls_exist():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    api_content = (REPO_ROOT / "webapp" / "static" / "js" / "api.js").read_text(encoding="utf-8")

    assert "attendancePreviewBtn" in index_content
    assert "attendancePreviewExportBtn" in index_content
    assert "attendance530100PreviewTable" in index_content
    assert "attendance530100WagePreview" in api_content
    assert "renderAttendance530100Preview" in app_content
