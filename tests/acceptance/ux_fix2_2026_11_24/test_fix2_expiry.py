"""UX-FIX2 muc 3 (Khanh 24/11/2026): a /s/ booking still pending when its part of the day is over expires.

Deadline = the start of the LAST hour of the renter's band on the renter's day (morning 11:00, afternoon 16:00,
evening 19:00, Vietnam time): after it no hour can be confirmed any more. A booking without a band (made before
UX-FIX2) uses its stored time. db.share.expire_share_bookings(now) closes such viewings (no longer pending),
stamps share_bookings.expired_at and queues ONE broker message (send_queue kind "share_booking_expired",
quiet hours kept). The status route reads "expired" from the deadline itself, even before the job ran.
The Q5 6-hour reminder is never sent for an expired booking.

Spec: docs/specs/ux-fix2-2026-11-24.md section 3. Rule R21: Codex must not edit this file.
"""
import time

import pytest

from fix2_harness import (BROKER, booked, drain, expire, leaks, prod_attr, q, queue_rows, run_dispatch,
                          sends_since, set_vn_clock, state_of, vn_ts, world)
import db

KIND = "share_booking_expired"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)          # Tue 10/11 08:00 VN; DAY = Wed 11/11 afternoon


def _open(vid):
    return db.get_viewing(vid)["status"] in ("pending", "scheduled")


def test_pending_booking_expires_once_the_last_hour_of_its_band_has_passed(h):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 11, 15, 59)
    expire()
    assert db.get_viewing(b["viewing_id"])["status"] == "pending", "expired before the band was over"
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    assert expire() == 1
    assert not _open(b["viewing_id"]), "an expired booking still waits for the broker"
    row = q(h, "SELECT expired_at FROM share_bookings WHERE id=?", b["booking_id"])[0]
    assert row["expired_at"] and abs(row["expired_at"] - vn_ts(2026, 11, 11, 16, 2)) < 5
    out = state_of(b)
    assert out.get("state") == "expired", out
    assert (out.get("text") or "").strip() and (out.get("call_hint") or "").strip()


def test_status_reads_expired_from_the_deadline_even_before_the_job_runs(h):
    """Server clock decides (a late job or a wrong phone clock never shows 'waiting' after the band)."""
    b = booked(h)
    set_vn_clock(h, 2026, 11, 11, 16, 1)
    assert state_of(b).get("state") == "expired"


def test_broker_gets_exactly_one_message_when_it_expires(h):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    since = len(h.outbox)
    for _ in range(3):
        expire()
        drain(h)
        h.move_clock(600)
    got = sends_since(h, since)
    assert len(got) == 1, [m["text"][:80] for m in got]
    assert len(queue_rows(h, KIND)) == 1
    text = got[0]["text"]
    assert "Khach Thu" in text, text
    assert any(w in text.lower() for w in ("hết hạn", "quá buổi", "chưa phản hồi")), text
    assert not leaks(text), "the expiry message shows the number of a renter the broker never confirmed"


def test_tapping_an_hour_after_expiry_is_refused_and_stays_expired(h):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    expire()
    h.tap(BROKER, f"vw:cfh:16:{b['viewing_id']}")
    assert not _open(b["viewing_id"])
    assert state_of(b).get("state") == "expired"


def test_a_confirmed_booking_never_expires(h):
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    set_vn_clock(h, 2026, 11, 11, 16, 30)
    assert expire() == 0
    assert db.get_viewing(b["viewing_id"])["status"] == "scheduled"
    assert state_of(b).get("state") == "confirmed"
    assert queue_rows(h, KIND) == []


def test_a_declined_booking_is_not_turned_into_expired(h):
    b = booked(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    set_vn_clock(h, 2026, 11, 11, 16, 30)
    assert expire() == 0
    assert state_of(b).get("state") == "declined"
    assert queue_rows(h, KIND) == []


def test_evening_band_expires_at_seven_pm_the_same_day(monkeypatch, tmp_path):
    h = world(monkeypatch, tmp_path, hour=14)            # booked 14:00 for this evening (18:00-19:00): last hour 19:00
    b = booked(h, date="2026-11-10", band="evening")
    set_vn_clock(h, 2026, 11, 10, 18, 59)
    assert expire() == 0
    set_vn_clock(h, 2026, 11, 10, 19, 1)
    assert expire() == 1 and state_of(b).get("state") == "expired"


def test_queued_q5_reminder_is_dropped_when_the_booking_expires_first(monkeypatch, tmp_path):
    """Booked 07:30 for this afternoon: the 6-hour reminder is queued at 13:31, the band ends 16:00 before the
    queue sends it. Only the expiry message goes out."""
    h = world(monkeypatch, tmp_path, hour=7)
    h.move_clock(30 * 60)
    b = booked(h, date="2026-11-10", band="afternoon")
    set_vn_clock(h, 2026, 11, 10, 13, 31)
    prod_attr("db.share", "queue_share_booking_nudges")(time.time())
    assert len(queue_rows(h, "share_booking_nudge")) == 1
    since = len(h.outbox)
    set_vn_clock(h, 2026, 11, 10, 16, 2)
    expire()
    drain(h, rounds=4)
    got = sends_since(h, since)
    assert not any("6 giờ" in m["text"] for m in got), "a 6-hour reminder went out for an expired booking"
    assert len(got) == 1, [m["text"][:80] for m in got]
    assert state_of(b).get("state") == "expired"


def test_q5_reminder_is_not_queued_after_the_booking_expired(monkeypatch, tmp_path):
    """Booked 10:30 for this afternoon (first hour 15:00): band over at 16:00, 6 hours = 16:30."""
    h = world(monkeypatch, tmp_path, hour=10)
    h.move_clock(30 * 60)
    booked(h, date="2026-11-10", band="afternoon")
    set_vn_clock(h, 2026, 11, 10, 16, 2)
    expire()
    set_vn_clock(h, 2026, 11, 10, 16, 35)
    prod_attr("db.share", "queue_share_booking_nudges")(time.time())
    assert queue_rows(h, "share_booking_nudge") == []


def test_old_booking_without_a_band_expires_after_its_time_and_waits_for_the_quiet_hours(h):
    """Made before UX-FIX2 (no band, stored time 23:30): expires after 23:30, the message waits for the morning.
    The expiry message goes to the BROKER: since BOOKALL 08/12 (2debc7ed) it follows only the broker's own quiet
    hours (not the renter-bot ones), so the broker here has picked «ban đêm», 23:00-06:00 since KHOINVITE 09/12
    (0d47262c); the scene moved from 22:30 to 23:30 to stay inside them."""
    from db import notify
    notify.set_quiet_hours(BROKER, {"mode": "night"}, path=h.db_path)
    b = booked(h)
    late = vn_ts(2026, 11, 10, 23, 30)
    with __import__("contextlib").closing(__import__("sqlite3").connect(h.db_path)) as conn:
        conn.execute("UPDATE viewings SET preferred_band=NULL, scheduled_at=? WHERE id=?", (late, b["viewing_id"]))
        conn.execute("UPDATE share_bookings SET preferred_band=NULL WHERE id=?", (b["booking_id"],))
        conn.commit()
    set_vn_clock(h, 2026, 11, 10, 23, 20)
    assert expire() == 0
    set_vn_clock(h, 2026, 11, 10, 23, 35)
    since = len(h.outbox)
    assert expire() == 1
    drain(h)
    assert sends_since(h, since) == [], "the expiry message went out at night"
    set_vn_clock(h, 2026, 11, 11, 7, 5)
    drain(h)
    assert len(sends_since(h, since)) == 1


def test_old_pending_booking_more_than_48_hours_past_its_deadline_closes_with_the_late_message(h):
    """Khanh 24/11 Q4-A closed it silently; VIEWFIX 12/12 (Khanh «Báo cả hai bên») replaces that: deadline Wed
    11/11 16:00, the job first runs Fri 13/11 16:01 (48 h 1 min later). The booking is closed, reads 'expired', and
    the broker gets ONE late message (its own words, with the date)."""
    assert prod_attr("db.share", "EXPIRE_NOTICE_MAX_AGE") == 48 * 3600
    b = booked(h)
    set_vn_clock(h, 2026, 11, 13, 16, 1)
    since = len(h.outbox)
    assert expire() == 1
    drain(h)
    assert not _open(b["viewing_id"])
    assert state_of(b).get("state") == "expired"
    assert len(queue_rows(h, KIND)) == 1
    got = sends_since(h, since)
    assert len(got) == 1 and "đã tự hủy" in got[0]["text"] and "Khach Thu" in got[0]["text"], got
    assert not leaks(got[0]["text"])


def test_old_pending_booking_at_most_48_hours_past_its_deadline_still_tells_the_broker_once(h):
    """Same booking, the job first runs Fri 13/11 15:59 (47 h 59 min after the 16:00 deadline): one message."""
    b = booked(h)
    set_vn_clock(h, 2026, 11, 13, 15, 59)
    since = len(h.outbox)
    assert expire() == 1
    drain(h)
    assert not _open(b["viewing_id"])
    assert len(queue_rows(h, KIND)) == 1
    got = sends_since(h, since)
    assert len(got) == 1 and "Khach Thu" in got[0]["text"], [m["text"][:80] for m in got]
    assert not leaks(got[0]["text"])


def test_the_bot_dispatch_job_runs_the_expiry(h):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    run_dispatch(h)
    assert not _open(b["viewing_id"]), "dispatch_tick does not call expire_share_bookings"
    assert len(queue_rows(h, KIND)) == 1
