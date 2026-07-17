from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_layout_html_uses_local_tailwind_bundle_not_cdn():
    index_content = (REPO_ROOT / "webapp" / "static" / "index.html").read_text(encoding="utf-8")
    khl_content = (REPO_ROOT / "webapp" / "static" / "khl.html").read_text(encoding="utf-8")

    assert "cdn.tailwindcss.com" not in index_content
    assert "cdn.tailwindcss.com" not in khl_content
    assert 'type="text/tailwindcss"' not in index_content
    assert "/static/tailwind.bundle.css?v=20260717_hotfix_tailwind_console" in index_content
    assert "/static/tailwind.bundle.css?v=20260717_hotfix_tailwind_console" in khl_content


def test_tailwind_bundle_generated_and_known_runtime_error_removed():
    bundle_path = REPO_ROOT / "webapp" / "static" / "tailwind.bundle.css"
    bundle_content = bundle_path.read_text(encoding="utf-8")
    source_content = (REPO_ROOT / "webapp" / "static" / "tailwind.source.css").read_text(encoding="utf-8")

    assert bundle_path.exists()
    assert ".login-overlay" in bundle_content
    assert "text-blue-100/52" not in source_content
    assert "bg-rose-50/96" not in source_content
