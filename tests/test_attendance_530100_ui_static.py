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

    assert "20260717_attendance_only_rules" in index_content
    assert "20260717_attendance_only_rules" in app_content
    assert "20260717_attendance_only_rules" in api_content


def test_attendance_wage_preview_controls_exist():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    api_content = (REPO_ROOT / "webapp" / "static" / "js" / "api.js").read_text(encoding="utf-8")

    assert "attendancePreviewBtn" in index_content
    assert "attendancePreviewExportBtn" in index_content
    assert "attendanceAllocationMethod" in index_content
    assert "attendance530100PreviewTable" in index_content
    assert "attendance530100WagePreview" in api_content
    assert "renderAttendance530100Preview" in app_content
    assert "allocationMethodLabel" in app_content


def test_attendance_allocation_comparison_controls_exist():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    api_content = (REPO_ROOT / "webapp" / "static" / "js" / "api.js").read_text(encoding="utf-8")

    assert "attendanceComparisonBtn" in index_content
    assert "attendanceComparisonExportBtn" in index_content
    assert "attendance530100ComparisonTable" in index_content
    assert "attendance530100AllocationComparison" in api_content
    assert "renderAttendance530100Comparison" in app_content
    assert "So sánh A1/A2" in index_content
    assert "ReadyForReview" in app_content


def test_attendance_wage_preview_reconciliation_copy_exists():
    app_content = (REPO_ROOT / "webapp" / "static" / "js" / "app.js").read_text(encoding="utf-8")

    assert "Attendance-only" in app_content
    assert "Payroll-only" in app_content
    assert "Payroll source status" in app_content
    assert "Unallocated" in app_content
    assert "Possible matches" in app_content
    assert "Formula status" in app_content
    assert "Reconciliation ready" in app_content
    assert "Recommendation" in app_content
    assert "Attendance-only \\u0111\\u00e3 lo\\u1ea1i tr\\u1eeb" in app_content
    assert "C\\u1ea7n ph\\u00e2n lo\\u1ea1i attendance-only tr\\u01b0\\u1edbc khi s\\u1eb5n s\\u00e0ng ch\\u1ecdn c\\u00f4ng th\\u1ee9c." in app_content
    assert "Payroll-only \\u0111\\u00e3 lo\\u1ea1i tr\\u1eeb" in app_content
    assert "Unallocated \\u0111\\u00e3 lo\\u1ea1i tr\\u1eeb" in app_content
    assert "Khong auto-match; can xac nhan nghiep vu hoac tao manual employee match rule." in app_content
    assert "\\u0110\\u00e2y l\\u00e0 preview ph\\u00e2n b\\u1ed5, ch\\u01b0a ghi v\\u00e0o l\\u01b0\\u01a1ng ch\\u00ednh." in app_content
