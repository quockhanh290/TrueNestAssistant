"""Cổng tĩnh cho Dashboard: dữ liệu Free không bị chặn bởi biểu đồ Pro."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HUB = (ROOT / "webapp" / "static" / "v2" / "pages-hub.js").read_text(encoding="utf-8")
UI = (ROOT / "webapp" / "static" / "v2" / "ui2.js").read_text(encoding="utf-8")


def dashboard_body():
    return HUB[HUB.index("App.route('/dashboard'"):]


def test_dashboard_keeps_free_overview_outside_pro_week_request():
    body = dashboard_body()
    assert "UI.load(body, function () { return API.today(); }" in body
    assert "dashboardToday(d) + stats(d) + overview(d)" in body
    assert "data-week-chart" in body
    assert "UI.load(week, function () { return API.viewings(); }" in body
    assert "Promise.all([API.today(), API.viewings()])" not in body


def test_week_chart_uses_compact_tier_block_and_keeps_normal_error_rules():
    body = dashboard_body()
    assert "errorHtml: function (e) { return UI.blockError(e); }" in body
    assert "what: 'biểu đồ tuần'" in body
    assert "function blockError(e)" in UI
    assert "e && e.status === 401" in UI
    assert "data-retry" in UI


def test_background_ui_load_does_not_leave_an_unhandled_rejection():
    load = UI[UI.index("function load(el,"):UI.index("/** Bấm [data-call]")]
    assert "fresh.reload(false).catch(function () {});" in load


def test_initial_load_is_marked_before_router_can_request_quiet_reload():
    watch = UI[UI.index("function watch("):UI.index("function reloadStale")]
    assert "seen = started;" in watch
    assert watch.index("seen = started;") < watch.index("Promise.resolve(reload(!!quiet))")
