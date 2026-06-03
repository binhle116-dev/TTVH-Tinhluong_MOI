from webapp.services.report_service import VALID_REPORT_KINDS, safe_payslip_name


def test_valid_report_kinds_are_unchanged():
    assert VALID_REPORT_KINDS == {
        "item",
        "transit",
        "transport",
        "collection",
        "delivery",
        "payroll",
        "payroll_v2",
        "bundle",
    }


def test_safe_payslip_name_replaces_unsafe_characters_and_limits_length():
    unsafe = "NV 001/Nguyen Van A:*?" + ("x" * 100)

    safe = safe_payslip_name(unsafe)

    assert safe.startswith("NV_001_Nguyen_Van_A_")
    assert "/" not in safe
    assert ":" not in safe
    assert "*" not in safe
    assert "?" not in safe
    assert len(safe) == 80
