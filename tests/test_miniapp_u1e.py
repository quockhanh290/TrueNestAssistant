"""Tĩnh quy tắc U1e: các API mới phải được màn mini app sử dụng đúng lớp."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_posts_chips_wrap_and_failed_load_is_not_empty():
    css = read("webapp/static/v2/app2.css")
    tools = read("webapp/static/v2/pages-tools.js")
    assert ".tn-pp__langs" in css and "flex-wrap: wrap" in css
    assert "UI.failKind(e)" in tools
    assert "errorHtml: function (e)" in tools


def test_notification_screen_uses_server_label_only():
    page = read("webapp/static/v2/pages-more.js")
    assert "var PREF_LABELS" not in page
    assert "UI.cleanLabel(p.label || p.key)" in page


def test_hold_uses_api_layer_and_idempotency_key():
    api = read("webapp/static/v2/api2.js")
    page = read("webapp/static/v2/pages-lists.js")
    assert "holdXbroker" in api and "Idempotency-Key" in api
    assert "API.holdXbroker" in page and "Giữ chỗ" in page


def test_upgrade_prompt_reads_required_tier():
    ui = read("webapp/static/v2/ui2.js")
    assert "d.required_tier" in ui
    assert "Cần gói" in ui


def test_propose_renders_upfront_refusal_instead_of_form():
    page = read("webapp/static/v2/pages-more.js")
    assert "GET /api/propose có thể từ chối ngay" in page
    assert "d.error_vi" in page
    assert "errorHtml: function (e)" in page
