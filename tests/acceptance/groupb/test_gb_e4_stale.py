"""GROUPB item E4: confirming a 14-day-old listing from the reminder.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8):
  - the only live reminder for old listings is one line of the morning brief,
    "• Tin cần làm mới — N căn quá 14 ngày" (db/remind_digests.py:77-80), with
    the button "Xử lý tin cũ" (stale:more:0, db/remind_digests.py:93-94), as the
    owner decided on 21/10 ("mỗi sáng một dòng trong mục Hôm nay, kèm nút Xử lý
    tin cũ"). The brief already carries 6 buttons: up to 5 specs
    (db/remind_digests.py:105) plus Dashboard (feat_remind_digests.py:142-143);
  - "Xử lý tin cũ" opens one listing at a time with "1 ✅ / 1 ❌ / 1 ❓ / ➡️ Bỏ qua"
    (feat_stale.py:255-272): 2 taps for the first listing, 1 for each next one;
    the line names no listing;
  - the weekly sweep feat_notify.sweep_stale_listings (feat_notify.py:264) is
    not scheduled anywhere (only tests/test_backend_hardening.py:941 calls it)
    and counts with its own 14-day rule, not db.today.
Owner question Q3 (spec part 5): one tap per listing inside the reminder is not
possible without breaking the 21/10 decision or the 6-button rule. These tests
encode option A (proposal): keep the flow, name the oldest listings in the line.
"""
import time

import pytest

import db
from db import today, vntime
from gb_harness import OWNER, XF, Harness, button_with, buttons, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.stale = []
    for name, days in (("Toà Cũ A", 20), ("Toà Cũ B", 17), ("Toà Cũ C", 15)):
        lid = harness.listing(building_name=name)
        harness.set_confirmed(lid, days)
        harness.stale.append(lid)
    harness.fresh = harness.listing(building_name="Toà Mới D")
    harness.set_confirmed(harness.fresh, 10)
    yield harness
    harness.close()


def _brief(h):
    text, markup, _extra = h.morning_brief(OWNER, vntime.now())
    flat = [b for row in markup.inline_keyboard for b in row]
    return text, flat


def test_brief_line_names_the_old_listings_oldest_first(h):
    text, _ = _brief(h)
    line = next((ln for ln in text.splitlines() if "Tin cần làm mới" in ln), "")
    assert "Toà Cũ A" in line and "Toà Cũ B" in line and "Toà Cũ C" in line, line
    assert line.index("Toà Cũ A") < line.index("Toà Cũ B") < line.index("Toà Cũ C"), line
    assert "Toà Mới D" not in text


def test_brief_counts_three_and_keeps_at_most_six_buttons(h):
    """Control (green on main): db.today is the one count; 6-button rule."""
    assert today.stale_listing_count(OWNER) == 3
    text, flat = _brief(h)
    assert "3 căn quá 14 ngày" in text
    assert len(flat) <= 6
    assert any(getattr(b, "callback_data", "") == "stale:more:0" for b in flat)


def test_one_tap_confirms_the_shown_listing_and_drops_the_count(h):
    """Control (green on main): after "Xử lý tin cũ", one ✅ per listing."""
    out = to_user(h.tap(OWNER, "stale:more:0"))
    ok = next(b for e in out for b in buttons(e)
              if (getattr(b, "callback_data", "") or "").startswith("stale:ok:"))
    lid = ok.callback_data[len("stale:ok:"):]
    assert lid == h.stale[0], "the oldest listing comes first"
    h.tap(OWNER, ok.callback_data)
    assert today.stale_listing_count(OWNER) == 2
    assert time.time() - db.confirmed_ts(db.get_listing(lid)) < 120


def test_bot_confirm_and_web_refresh_give_the_same_count(h):
    """Control (bot = mini app, green on main): the bot ✅ and
    POST /api/listing/<id>/refresh {"status": "available"} use refresh_listing."""
    h.tap(OWNER, f"stale:more:0")
    h.tap(OWNER, f"stale:ok:{h.stale[0]}")
    status, body = h.web("POST", f"/api/listing/{h.stale[1]}/refresh", {"status": "available"})
    assert status == 200, body
    assert today.stale_listing_count(OWNER) == 1
    status, body = h.web("GET", "/api/today")
    assert status == 200 and body["stale_listings"]["count"] == 1, body
