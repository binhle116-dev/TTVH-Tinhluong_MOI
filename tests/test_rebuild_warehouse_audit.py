import pandas as pd

import scripts.rebuild_warehouse as rebuild_warehouse


def test_sanitize_load_audit_note_handles_quotes_newlines_unicode():
    message = "Loi 'SQL' \"warning\"\nDong 2\nTiếng Việt Hương Trà"

    result = rebuild_warehouse.sanitize_load_audit_note(message, limit=500)

    assert "'" in result
    assert '"' in result
    assert "\n" not in result
    assert " | " in result
    assert "Tiếng Việt" in result


def test_sanitize_load_audit_note_truncates_long_text():
    message = "SELECT * FROM very_long_table " * 80

    result = rebuild_warehouse.sanitize_load_audit_note(message, limit=120)

    assert len(result) <= 120
    assert result.endswith("... [truncated]")


def test_build_load_audit_statements_escapes_warning_text():
    table_map = {"meta.pricing_khaithac": pd.DataFrame([{"a": 1}, {"a": 2}])}
    warnings = ["Bao loi 'quote'\nnewline\nUnicode Huế"]

    statements = rebuild_warehouse.build_load_audit_statements(table_map, warnings)
    joined = "\n".join(statements)

    assert statements[0] == "TRUNCATE TABLE meta.load_audit;"
    assert "meta.pricing_khaithac" in joined
    assert "''quote''" in joined
    assert "newline" in joined
    assert "Huế" in joined


def test_write_load_audit_does_not_raise_with_complex_warnings(monkeypatch):
    captured = {}

    def fake_run_sql_statements_via_file(statements):
        captured["statements"] = statements

    monkeypatch.setattr(rebuild_warehouse, "run_sql_statements_via_file", fake_run_sql_statements_via_file)
    table_map = {"meta.office": pd.DataFrame([{"office_code": "530100"}])}
    warnings = [
        "SQL 'abc'\nTrace \"long\"\nTiếng Việt",
        "SELECT top 1 * FROM some_table WHERE note = 'x'" * 30,
    ]

    ok, message = rebuild_warehouse.write_load_audit(table_map, warnings)

    assert ok is True
    assert message == ""
    assert captured["statements"]


def test_write_load_audit_returns_warning_instead_of_raising(monkeypatch):
    monkeypatch.setattr(rebuild_warehouse, "run_sql_statements_via_file", lambda statements: (_ for _ in ()).throw(RuntimeError("Loi 'audit'\nnewline")))
    table_map = {"meta.office": pd.DataFrame([{"office_code": "530100"}])}

    ok, message = rebuild_warehouse.write_load_audit(table_map, ["abc"])

    assert ok is False
    assert "audit_write_failed" in message
    assert "\n" not in message
