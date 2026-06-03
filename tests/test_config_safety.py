from pathlib import Path

from webapp.db import build_sqlcmd_command, redact_secret, redact_text, safe_command_for_log
from webapp.offices import OfficeConfig


ROOT_DIR = Path(__file__).resolve().parents[1]


def env_example_values() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in (ROOT_DIR / ".env.example").read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def test_env_example_does_not_contain_common_real_password_values():
    blocked_values = {"123", "sa", "password", "mat_khau_that"}
    values = env_example_values()

    sensitive_values = [
        value.lower()
        for key, value in values.items()
        if any(token in key.upper() for token in ("PASSWORD", "USERNAME"))
    ]
    assert not blocked_values.intersection(sensitive_values)


def test_redact_helpers_mask_sample_password():
    secret = "sample-secret-123"

    assert redact_secret(secret) == "***REDACTED***"
    assert secret not in redact_text(f"password={secret}", secret)


def test_safe_sqlcmd_command_does_not_expose_password():
    office = OfficeConfig(
        code="999999",
        name="Test office",
        database="TEST_DB",
        pos_code="999999",
        server="TEST_SERVER",
        username="test_user",
        password="sample-secret-123",
        trusted_connection=False,
    )

    _command, safe_command = build_sqlcmd_command("sqlcmd", office, "SELECT 1")
    assert "sample-secret-123" not in " ".join(safe_command)
    assert "***REDACTED***" in safe_command

    unsafe_command = ["sqlcmd", "-S", "TEST_SERVER", "-U", "test_user", "-P", "sample-secret-123"]
    assert "sample-secret-123" not in " ".join(safe_command_for_log(unsafe_command))
