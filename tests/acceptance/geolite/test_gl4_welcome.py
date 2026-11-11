"""GEOLITE item 4 (Khanh 10/11): a registered broker who opens /welcome is sent to the hub, never shown
"Không tìm thấy mục này"; a broker who has not registered still sees the welcome card.
Today pages-hub.js:90-97 returns UI.errorState({status: 404}) for registered brokers. Spec section 4.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real path (R7): the real /welcome route of pages-hub.js in node against the real server (gl_page.js
records App.go / App.replace / App.back in out.nav).
"""
import pytest

import db
from gl_harness import OWNER, Harness

NOT_FOUND = "Không tìm thấy"
STRANGER = 7899


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _to_hub(nav):
    return [n for n in nav if n["fn"] in ("replace", "go") and n["path"].split("?")[0] in ("/", "")]


def test_gl4_registered_broker_goes_to_hub(h):
    # blocks: the 404 branch at pages-hub.js:95 (UI.errorState({status: 404}, 'màn chào')).
    res = h.run_page("/welcome", {}, [])
    html = res["snapshots"][-1]["html"]
    assert NOT_FOUND not in html, html[:1500]
    assert _to_hub(res["nav"]), res["nav"]
    # replace, not go: Back must not return to the welcome page (router.js:334-341)
    assert _to_hub(res["nav"])[0]["fn"] == "replace", res["nav"]


def test_gl4_registered_free_broker_goes_to_hub_too(h):
    # edge: the plan does not matter (blocks a redirect tied to Pro/trial fields of /api/today).
    h.broker(OWNER, tier="free")
    res = h.run_page("/welcome", {}, [])
    assert NOT_FOUND not in res["snapshots"][-1]["html"]
    assert _to_hub(res["nav"]), res["nav"]


def test_gl4_unregistered_still_sees_welcome(h):
    # must-stay (green on main): /api/today says registered=false (webapp/api.py:1561-1564) -> welcome card
    # with the bot button, no redirect. blocks: a redirect that ignores "registered".
    assert db.get_broker(STRANGER) is None
    res = h.run_page("/welcome", {}, [], uid=STRANGER)
    html = res["snapshots"][-1]["html"]
    assert "Mở chat bot" in html and "data-open-bot" in html, html[:1500]
    assert not _to_hub(res["nav"]), res["nav"]
