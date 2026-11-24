"""GROUPE item S7: a client with no matching listing gets next steps on the bot screen,
like the mini app page already has.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), client wants 6 bedrooms under 2 million, one 2PN
listing exists:
  - bot "client:match:<id>" -> _nomatch_content (feat_clients.py:1546) has the sentence
    "Em chưa tìm thấy tin nào ... Thử nới nhu cầu ra nhé?" and ONE button, Back;
  - web GET /api/send/listings?client_id= -> empty_state "no_match";
  - mini app /clients/<id>/matches (pages-more.js:193, :210) shows "Sửa nhu cầu" and the
    list "Tất cả căn còn trống".
Rule (plan row S7): the empty screen has a way to change the need and a way to see every
free listing; the bot offers the same two steps (bot = mini app). Tests check buttons and
callback data, not sentences.
"""
import pytest

from ge_harness import OWNER, XF, GCHarness, buttons, labels, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    harness.listing()                       # one free 2PN listing
    harness.cid = harness.client(name="Khách Không Hợp", bedrooms=6, max_price=2_000_000)
    yield harness
    harness.close()


def _datas(entry):
    return [getattr(b, "callback_data", "") or "" for b in buttons(entry)]


def _screen(h):
    out = to_user(h.tap(OWNER, f"client:match:{h.cid}"))
    assert out, "no screen for client:match"
    return out[-1]


def test_no_match_screen_has_an_edit_need_step(h):
    screen = _screen(h)
    assert any(d.startswith(f"client:edit:{h.cid}") for d in _datas(screen)), \
        f"no step to change the need: {labels(screen)} {_datas(screen)}"


def test_no_match_screen_has_a_step_to_see_every_free_listing(h):
    screen = _screen(h)
    assert any(d.startswith("send2client:start:") for d in _datas(screen)), \
        f"no step to the free listings: {labels(screen)} {_datas(screen)}"


def test_all_listings_step_opens_the_picker_with_the_free_listing(h):
    screen = _screen(h)
    step = next((b for b in buttons(screen)
                 if (b.callback_data or "").startswith("send2client:start:")), None)
    assert step is not None, labels(screen)
    nxt = to_user(h.tap(OWNER, step.callback_data))
    toggles = [d for e in nxt for d in _datas(e) if d.startswith("send2client:toggle:")]
    assert len(toggles) == 1, [labels(e) for e in nxt]


def test_screen_stays_within_six_buttons_when_the_group_is_set(h, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "BROKER_GROUP_ID", -100123)
    screen = _screen(h)
    d = _datas(screen)
    assert any(x.startswith(f"client:xpost:{h.cid}") for x in d), d         # 24/11: broadcast deleted, xpost kept
    assert any(x.startswith(f"client:edit:{h.cid}") for x in d), d          # added
    assert len(d) <= 6, labels(screen)


def test_group_post_step_is_kept_today(h, monkeypatch):
    """24/11 (UX-BROKER-REST item 8): the group post (client:broadcast) was deleted; the cross-broker post stays."""
    from core import config
    monkeypatch.setattr(config, "BROKER_GROUP_ID", -100123)
    assert any(x.startswith(f"client:xpost:{h.cid}") for x in _datas(_screen(h)))


def test_web_reports_the_same_empty_state_as_a_fact(h):
    """Control (green): the server tells the mini app 'no_match' for this client."""
    status, body = h.web("GET", f"/api/send/listings?client_id={h.cid}")
    assert status == 200 and body.get("empty_state") == "no_match", body


def test_mini_app_empty_page_has_both_steps(h):
    """Control (green), real page in node: the two steps the bot must match."""
    res = h.run_page("/clients/:id/matches", {"id": h.cid}, [])
    html = res["snapshots"][-1]["html"]
    assert "Sửa nhu cầu" in html and "/edit" in html, html[:500]
    assert "Tất cả căn còn trống" in html, html[:500]
