"""BANDHOUR acceptance (Opus round 0, 10/11/2026). Rule R21: Codex must not edit this file.

Owner decision 10/11/2026: a renter books on /s/ a day + a part of the day (morning / afternoon /
evening, db/viewing_bands.py BANDS); the BROKER picks the hour inside that part of the day.

Measured on main 35c8855 (rule R8):
  - db/share.py:252-265 pending_viewing_time puts every pending viewing at 10:00 of the chosen day,
    the band is never passed in (db/share.py:299-306);
  - write_core.py:467-487 confirm_viewing keeps that 10:00 -> one tap "Xác nhận" in the broker
    notice (feat_notify.py:235-239, callback vw:cf:<vid>) or in the mini app (pages-lists.js:270,
    POST /api/viewing/<id>/confirm with an empty body) locks 10:00 for an evening booking.
Spec: .coord/bandhour/spec.md (not committed). Meaning, not sentences (G10): hour labels HH:MM,
statuses, Vietnam wall-clock times, error codes.

Bot = web: every rule is checked through the bot notice (real bot.on_callback) and through the
mini app API; the mini app screen is run for real in node (groupb page harness).
"""
import asyncio
import datetime as dt
import re
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "groupb"))
from gb_harness import OWNER, Harness, buttons, to_user  # noqa: E402

import db  # noqa: E402
from db import vntime  # noqa: E402

XF = "BANDHOUR pre-code"
VN = vntime.VN_TZ
_REAL_TIME = time.time
HHMM = re.compile(r"\b(\d{2}):(\d{2})\b")
NOTICE = "Khách vừa đặt lịch xem"
OTHER_TIME = re.compile(r"giờ khác|đổi giờ", re.I)


# ---------------------------------------------------------------- fixtures
@pytest.fixture
def h(monkeypatch, tmp_path):
    """Fake shared clock: time.time and db.vntime.now move together (server threads included)."""
    harness = Harness(monkeypatch, tmp_path)
    clock = {"t": _REAL_TIME()}
    monkeypatch.setattr(time, "time", lambda: clock["t"])
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(clock["t"], VN))
    harness.clock = clock
    harness.lid = harness.listing(building_name="Toà Buổi")
    harness.token = db.create_share_page(OWNER, [harness.lid], lang="vi")
    yield harness
    harness.close()


@pytest.fixture
def hreal(monkeypatch, tmp_path):
    """Real clock: the node page computes 'now' with its own Date.now()."""
    harness = Harness(monkeypatch, tmp_path)
    harness.lid = harness.listing(building_name="Toà Buổi")
    harness.token = db.create_share_page(OWNER, [harness.lid], lang="vi")
    yield harness
    harness.close()


def set_clock(h, y, m, d, hh, mm=0):
    h.clock["t"] = dt.datetime(y, m, d, hh, mm, tzinfo=VN).timestamp()


def book(h, date, band=None, phone="0911222333", name="Khách Buổi"):
    import share
    share._rate_hits.clear()
    # VIEWINGTIME 1a (Khanh quyết 03/12): /s/ bắt chọn kênh, không còn mặc định «Gọi».
    body = {"listing_id": h.lid, "name": name, "phone": phone, "lang": "vi", "preferred_date": date,
            "contact_channel": "call", "consent": True}
    if band:
        body["band"] = band
    status, res = h.web("POST", f"/s/{h.token}/book", body)
    assert status == 200 and isinstance(res, dict) and res.get("ok"), (status, res)
    return res["viewing_id"]


def legacy_pending(h, date, hour=10):
    """A pending viewing with no band (a booking made before UX-FIX2 §2 made the band mandatory)."""
    at = dt.datetime.combine(dt.date.fromisoformat(date), dt.time(hour), VN).timestamp()
    return db.create_viewing(OWNER, client_name="Khách Cũ", listing_id=h.lid,
                             scheduled_at=at, status="pending")


def wall(vid):
    v = db.get_viewing(vid)
    t = dt.datetime.fromtimestamp(v["scheduled_at"], VN)
    return v["status"], t.date().isoformat(), t.strftime("%H:%M")


def notice(h):
    cursor = len(h.outbox)
    h.flush_outbox()
    from renter import feat_renter_dispatch
    asyncio.run(feat_renter_dispatch.send_tick(h.ctx(0)))
    entries = [e for e in to_user(h.outbox[cursor:]) if NOTICE in (e.get("text") or "")]
    assert len(entries) == 1, [e.get("text") for e in to_user(h.outbox)]
    return entries[0]


def hour_buttons(entry):
    out = {}
    for b in buttons(entry):
        if getattr(b, "web_app", None) or not getattr(b, "callback_data", None):
            continue
        m = HHMM.search(b.text or "")
        if m:
            out[m.group(0)] = b
    return out


def other_time_button(entry):
    found = [b for b in buttons(entry)
             if getattr(b, "callback_data", None) and OTHER_TIME.search(b.text or "")]
    assert len(found) == 1, [b.text for b in buttons(entry)]
    return found[0]


def api_item(h, vid):
    status, body = h.web("GET", "/api/viewings?scope=upcoming")
    assert status == 200, body
    items = [v for v in body["viewings"] if v["id"] == vid]
    assert len(items) == 1, body
    return items[0]


# ---------------------------------------------------------------- 1. pending time = first valid hour of the band
@pytest.mark.parametrize("clock, date, band, expect", [
    pytest.param((2026, 11, 10, 8, 0), "2026-11-12", "evening", "18:00",
                 id="evening-later-day"),
    pytest.param((2026, 11, 10, 10, 30), "2026-11-10", "afternoon", "15:00",
                 id="afternoon-today-4h-notice"),
    pytest.param((2026, 11, 10, 8, 0), "2026-11-12", "afternoon", "13:00",
                 id="afternoon-later-day"),
    # control: morning from 05:30 -> 09:00 too soon, 10:00 first valid; equals today's fixed 10:00
    pytest.param((2026, 11, 10, 5, 30), "2026-11-10", "morning", "10:00", id="morning-from-ten"),
])
def test_pending_viewing_starts_at_first_valid_hour_of_band(h, clock, date, band, expect):
    set_clock(h, *clock)
    vid = book(h, date, band)
    assert wall(vid) == ("pending", date, expect)


def test_date_only_booking_is_refused_band_required(h):
    """UX-FIX2 §2: bắt chọn buổi (date only used to keep 10:00 of the day; now 400 band_required, nothing stored)."""
    import share
    share._rate_hits.clear()
    set_clock(h, 2026, 11, 10, 8, 0)
    status, res = h.web("POST", f"/s/{h.token}/book", {
        "listing_id": h.lid, "name": "Khách Buổi", "phone": "0911222333", "lang": "vi",
        "preferred_date": "2026-11-12", "contact_channel": "call", "consent": True})  # kênh đủ để chỉ thiếu buổi
    assert status == 400 and res.get("error") == "band_required", (status, res)
    assert db.list_viewings(OWNER, upcoming_only=False) == []


def test_api_viewing_item_carries_band_and_valid_hours(h):
    set_clock(h, 2026, 11, 10, 10, 30)
    vid = book(h, "2026-11-10", "afternoon")
    item = api_item(h, vid)
    assert item.get("preferred_band") == "afternoon"
    # 10/11 owner decision: the 4 h notice is for the renter only; the broker may confirm any hour not yet passed
    assert item.get("band_hours") == ["13:00", "14:00", "15:00", "16:00"], item
    set_clock(h, 2026, 11, 10, 13, 30)                           # later: 13:00 has passed
    assert api_item(h, vid).get("band_hours") == ["14:00", "15:00", "16:00"]


# ---------------------------------------------------------------- 2. broker notice: one button per valid hour
def test_notice_has_one_button_per_hour_of_band_and_other_time(h):
    """Q4 commit 876f4aac: run send_tick before reading the queued broker notice."""
    set_clock(h, 2026, 11, 10, 8, 0)
    book(h, "2026-11-12", "evening")
    entry = notice(h)
    assert sorted(hour_buttons(entry)) == ["18:00", "19:00"], [b.text for b in buttons(entry)]
    one_tap = [b.text for b in buttons(entry) if "Xác nhận" in (b.text or "") and not HHMM.search(b.text)]
    assert one_tap == [], one_tap       # no one-tap confirm of the placeholder hour any more
    other_time_button(entry)


def test_notice_keeps_hours_less_than_four_hours_away(h):
    """Owner decision 10/11 stays pinned after Q4 commit 876f4aac moved delivery to send_tick."""
    set_clock(h, 2026, 11, 10, 10, 30)
    book(h, "2026-11-10", "afternoon")
    assert sorted(hour_buttons(notice(h))) == ["13:00", "14:00", "15:00", "16:00"]


def test_hour_under_four_hours_away_confirms_in_bot_and_api(h):
    """Q4 commit 876f4aac: deliver via send_tick, then keep the bot/API time assertions strict."""
    set_clock(h, 2026, 11, 10, 10, 30)
    vid_bot = book(h, "2026-11-10", "afternoon", phone="0911222333", name="Khách Bot")
    entry = notice(h)
    vid_web = book(h, "2026-11-10", "afternoon", phone="0922333444", name="Khách Web")
    h.flush_outbox()
    h.tap(OWNER, hour_buttons(entry)["13:00"].callback_data)      # 2.5 h away
    assert wall(vid_bot) == ("scheduled", "2026-11-10", "13:00")
    status, body = h.web("POST", f"/api/viewing/{vid_web}/confirm", {"time": "14:00"})   # 3.5 h away
    assert status == 200 and body.get("status") == "scheduled", body
    assert wall(vid_web) == ("scheduled", "2026-11-10", "14:00")


def test_tap_hour_schedules_exactly_that_hour(h):
    """Q4 commit 876f4aac: deliver via send_tick before tapping the exact-hour button."""
    set_clock(h, 2026, 11, 10, 8, 0)
    vid = book(h, "2026-11-12", "evening")
    h.tap(OWNER, hour_buttons(notice(h))["19:00"].callback_data)
    assert wall(vid) == ("scheduled", "2026-11-12", "19:00")


def test_other_time_button_opens_reschedule_and_keeps_pending(h):
    """Q4 commit 876f4aac: deliver via send_tick; the existing other-hour control stays strict."""
    set_clock(h, 2026, 11, 10, 8, 0)
    vid = book(h, "2026-11-12", "evening")
    h.tap(OWNER, other_time_button(notice(h)).callback_data)
    assert (h.ctx(OWNER).user_data.get("scheduling") or {}).get("reschedule_id") == vid
    assert db.get_viewing(vid)["status"] == "pending"


def test_old_one_tap_confirm_does_not_lock_placeholder_hour(h):
    """A notice sent before the change still carries vw:cf:<vid>; it must not schedule the placeholder."""
    from listings import write_core
    set_clock(h, 2026, 11, 10, 8, 0)
    vid = book(h, "2026-11-12", "evening")
    h.flush_outbox()
    h.tap(OWNER, f"vw:cf:{vid}")
    assert db.get_viewing(vid)["status"] == "pending"
    res = write_core.confirm_viewing(OWNER, vid, source="bot")
    assert not res.get("ok") and res.get("kind") == "hour_required", res
    assert db.get_viewing(vid)["status"] == "pending"


def test_tap_hour_that_has_passed_is_refused(h):
    """Q4 commit 876f4aac: deliver via send_tick before testing the stale-hour refusal."""
    set_clock(h, 2026, 11, 10, 8, 0)
    vid = book(h, "2026-11-10", "afternoon")
    btns = hour_buttons(notice(h))
    assert sorted(btns) == ["13:00", "14:00", "15:00", "16:00"]
    set_clock(h, 2026, 11, 10, 13, 30)
    h.tap(OWNER, btns["13:00"].callback_data)
    assert db.get_viewing(vid)["status"] == "pending"
    status, body = h.web("POST", f"/api/viewing/{vid}/confirm", {"time": "13:00"})
    assert status == 400 and body.get("error") in ("hour_too_soon", "bad_field"), body
    assert db.get_viewing(vid)["status"] == "pending"


# ---------------------------------------------------------------- 3. API = bot
def test_api_confirm_needs_an_hour_inside_the_band(h):
    set_clock(h, 2026, 11, 10, 8, 0)
    vid = book(h, "2026-11-12", "evening")
    refusals = [h.web("POST", f"/api/viewing/{vid}/confirm", body)
                for body in ({}, {"time": "13:00"}, {"time": "19:30"}, {"time": "20:00"})]
    assert [s for s, _ in refusals] == [400] * 4, refusals
    codes = [b.get("error") for _, b in refusals]
    assert codes[0] == "hour_required" and set(codes[1:]) == {"hour_outside_band"}, codes
    assert all(re.search("[à-ỹ]", b.get("error_vi") or "") for _, b in refusals), refusals
    assert db.get_viewing(vid)["status"] == "pending"
    status, body = h.web("POST", f"/api/viewing/{vid}/confirm", {"time": "18:00"})
    assert status == 200 and body.get("status") == "scheduled", body
    assert wall(vid) == ("scheduled", "2026-11-12", "18:00")


def test_bot_and_api_schedule_same_hour_and_share_overlap_rule(h):
    """Q4 commit 876f4aac: deliver via send_tick, preserving bot/API overlap parity assertions."""
    set_clock(h, 2026, 11, 10, 8, 0)
    vid_bot = book(h, "2026-11-12", "evening", phone="0911222333", name="Khách Bot")
    entry = notice(h)
    vid_web = book(h, "2026-11-12", "evening", phone="0922333444", name="Khách Web")
    h.flush_outbox()
    h.tap(OWNER, hour_buttons(entry)["19:00"].callback_data)
    status, body = h.web("POST", f"/api/viewing/{vid_web}/confirm", {"time": "19:00"})
    assert status == 200, body
    assert wall(vid_bot) == wall(vid_web) == ("scheduled", "2026-11-12", "19:00")
    assert [w.get("viewing_id") for w in body.get("warnings") or []
            if w.get("code") == "time_overlap"] == [vid_bot], body


def test_api_confirm_without_band_keeps_one_tap(h):
    """Control: an old pending viewing without a band still confirms its pending time with {}."""
    # UX-FIX2 §2: bắt chọn buổi (/s/ không còn tạo lịch không buổi; dữ liệu cũ được dựng thẳng trong DB).
    set_clock(h, 2026, 11, 10, 8, 0)
    vid = legacy_pending(h, "2026-11-12")
    status, body = h.web("POST", f"/api/viewing/{vid}/confirm", {})
    assert status == 200 and body.get("status") == "scheduled", body
    assert wall(vid) == ("scheduled", "2026-11-12", "10:00")


# ---------------------------------------------------------------- 4. mini app screen (node, real clock)
def _vn_day(days):
    return (dt.datetime.now(VN).date() + dt.timedelta(days=days)).isoformat()


def test_mini_app_confirm_asks_hour_of_band(hreal):
    day = _vn_day(2)
    vid = book(hreal, day, "evening")
    res = hreal.run_page("/viewings", {}, [{"click": "Xác nhận"}, {"click": "19:00"}])
    posts = [r for r in res["requests"]
             if r["method"] == "POST" and r["url"].split("?")[0] == f"/api/viewing/{vid}/confirm"]
    assert len(posts) == 1 and (posts[0].get("body") or {}).get("time") == "19:00", res["requests"]
    assert wall(vid) == ("scheduled", day, "19:00")


def test_mini_app_confirm_without_band_is_one_tap(hreal):
    """Control: an old pending viewing without a band is still one tap."""
    # UX-FIX2 §2: bắt chọn buổi (/s/ không còn tạo lịch không buổi; dữ liệu cũ được dựng thẳng trong DB).
    day = _vn_day(2)
    vid = legacy_pending(hreal, day)
    res = hreal.run_page("/viewings", {}, [{"click": "Xác nhận"}])
    posts = [r for r in res["requests"]
             if r["method"] == "POST" and r["url"].split("?")[0] == f"/api/viewing/{vid}/confirm"]
    assert len(posts) == 1, res["requests"]
    assert wall(vid) == ("scheduled", day, "10:00")
