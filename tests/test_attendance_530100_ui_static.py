from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_attendance_530100_menu_exists_in_index():
    content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    assert 'data-module="attendance"' in content
    assert "attendance530100Tab" in content
    assert "530100" in content


def test_attendance_cache_bust_preview_version_present():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    api_content = (REPO_ROOT / "webapp" / "static" / "js" / "api.js").read_text(encoding="utf-8")

    assert "p5a13d_reconciliation_rule_tools" in index_content
    assert "p5a13d_reconciliation_rule_tools" in app_content
    assert "p5a13d_reconciliation_rule_tools" in api_content


def test_attendance_wage_preview_controls_exist():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    api_content = (REPO_ROOT / "webapp" / "static" / "js" / "api.js").read_text(encoding="utf-8")

    assert "attendancePreviewBtn" in index_content
    assert "attendancePreviewExportBtn" in index_content
    assert "attendance530100PreviewTable" in index_content
    assert "attendance530100WagePreview" in api_content
    assert "renderAttendance530100Preview" in app_content


def test_attendance_wage_preview_reconciliation_copy_exists():
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")

    assert "Attendance-only" in app_content
    assert "Payroll-only" in app_content
    assert "Unallocated" in app_content
    assert "Formula status" in app_content
    assert "Reconciliation ready" in app_content
    assert "Payroll-only \\u0111\\u00e3 lo\\u1ea1i tr\\u1eeb" in app_content
    assert "Unallocated \\u0111\\u00e3 lo\\u1ea1i tr\\u1eeb" in app_content
    assert (
        "Cần đối soát dữ liệu trước khi chọn công thức tính tiền." in app_content
        or "C\\u1ea7n \\u0111\\u1ed1i so\\u00e1t d\\u1eef li\\u1ec7u tr\\u01b0\\u1edbc khi ch\\u1ecdn c\\u00f4ng th\\u1ee9c t\\u00ednh ti\\u1ec1n." in app_content
    )
    assert (
        "Chưa sẵn sàng chọn công thức tính tiền. Cần phân loại hết payroll-only/unallocated và khóa tháng chấm công." in app_content
        or "Ch\\u01b0a s\\u1eb5n s\\u00e0ng ch\\u1ecdn c\\u00f4ng th\\u1ee9c t\\u00ednh ti\\u1ec1n. C\\u1ea7n ph\\u00e2n lo\\u1ea1i h\\u1ebft payroll-only/unallocated v\\u00e0 kh\\u00f3a th\\u00e1ng ch\\u1ea5m c\\u00f4ng." in app_content
    )
    assert (
        "Xuất template đối soát, phân loại payroll-only/unallocated, import rule rồi kiểm tra lại." in app_content
        or "Xu\\u1ea5t template \\u0111\\u1ed1i so\\u00e1t, ph\\u00e2n lo\\u1ea1i payroll-only/unallocated, import rule r\\u1ed3i ki\\u1ec3m tra l\\u1ea1i." in app_content
    )
