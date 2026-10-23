"""REGEN acceptance: the mini app setting screen, real v2 scripts in node (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
Lane REGEN-A (template + setting), see _spec_regen.md "Lanes".

Contract (_spec_regen.md section B6):
  /settings            has a row "Bài đăng hiện gì" going to /settings/post.
  /settings/post       shows the 4 levels and 4 switches; a tap saves at once
                       through PUT /api/post-settings; no bottom button.
"""
import pytest

from regen_harness import DEFAULT_SETTINGS, LEVEL_LABELS, SWITCH_LABELS, Harness

pytestmark = []


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _page_ok(res):
    assert res.get("ok"), res.get("error")
    assert not res.get("loadErrors"), res["loadErrors"]
    return res


def test_settings_has_a_row_for_the_post_setting(h):
    uid = h.broker(55003)
    res = _page_ok(h.run_page(uid, "/settings", {}, []))
    html = res["snapshots"][0]["html"]
    assert "Bài đăng hiện gì" in html, html[:2000]
    assert 'data-go="/settings/post"' in html


def test_post_setting_screen_shows_and_saves_every_choice(h):
    uid = h.broker(55004)
    res = _page_ok(h.run_page(uid, "/settings/post", {}, [
        {"click": LEVEL_LABELS["district"]},
        {"click": SWITCH_LABELS["show_costs"]},
    ]))
    html = res["snapshots"][0]["html"]
    for label in list(LEVEL_LABELS.values()) + list(SWITCH_LABELS.values()):
        assert label in html, (label, html[:2000])
    puts = [r for r in res["requests"] if r["method"] == "PUT" and "/api/post-settings" in r["url"]]
    assert len(puts) == 2, res["requests"]
    status, body = h.web_settings(uid)
    assert status == 200 and body.get("settings") == dict(
        DEFAULT_SETTINGS, location_level="district", show_costs=False), body
    assert res["snapshots"][-1]["buttons"] == [], "a setting list has no bottom button"
