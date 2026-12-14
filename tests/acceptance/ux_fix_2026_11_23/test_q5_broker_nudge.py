"""Q5 (Khanh 23/11/2026): a /s/ booking still pending 2 AWAKE hours after it was made gets ONE reminder to the broker,
(BOOKALL 08/12, commit 7038ec25: db/share.py NUDGE_AFTER_SECONDS = 2 awake hours, was 6 wall-clock hours; the
broker's night window RENTER_QUIET 23:00-06:00 (KHOINVITE 09/12) does not count. Times below follow the new rule.)
Original text: a booking still pending 6 hours after it was made gets ONE reminder to the broker,
with the same Xác nhận / Đổi giờ / Từ chối buttons as the first message; never a second one; never when the
viewing is already scheduled, declined or cancelled; never inside the quiet hours (settings RENTER_QUIET_START /
RENTER_QUIET_END, default 22:00-07:00 Vietnam), it goes out when they end.

Spec: docs/specs/ux-fix-2026-11-23.md section 4. Rule R21: Codex must not edit this file.
Fixed by the spec: db.share.queue_share_booking_nudges(now) queues send_queue kind "share_booking_nudge"
(called by renter.feat_renter_dispatch.dispatch_tick next to renter.queue_viewing_nudges); send_tick delivers it.
Time = the shared fake clock.
"""
import time

import pytest

from ux_harness import (BROKER, book, callbacks, deliver, leaks, prod_attr, queue_rows, run_send_tick,
                        to_broker, world)
import db

KIND = "share_booking_nudge"
H = 3600


def _nudge_round(h):
    fn = prod_attr("db.share", "queue_share_booking_nudges")
    fn(time.time())
    h.move_clock(2)
    run_send_tick(h)
    h.move_clock(2)


def _booked(h):
    status, out, _t, _l = book(h, channel="zalo")
    assert status == 200 and out.get("ok"), out
    deliver(h)
    sent = [m for m in to_broker(h) if m["kind"] == "send"]
    assert len(sent) == 1, "the first booking message did not reach the broker"
    return out["booking_id"], out["viewing_id"], len(h.outbox)


def _new_sends(h, since):
    return [m for m in to_broker(h, since) if m["kind"] == "send"]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)         # booking at 08:00 Vietnam -> 2 awake h = 10:00


def test_one_reminder_after_two_awake_hours_with_the_three_actions(h):
    _bid, vid, since = _booked(h)
    h.move_clock(2 * H - 5 * 60)
    _nudge_round(h)
    assert _new_sends(h, since) == [], "reminded before 2 awake hours"
    h.move_clock(10 * 60)
    _nudge_round(h)
    got = _new_sends(h, since)
    assert len(got) == 1, [m["text"][:80] for m in got]
    datas = callbacks(got)
    assert any(d.startswith("vw:cfh:") and d.endswith(vid) or d == f"vw:cf:{vid}" for d in datas), datas
    assert f"vw:rs:{vid}" in datas and f"vw:dc:{vid}" in datas, datas
    assert not leaks(got[0]["text"]), "the reminder shows the number before Xác nhận"
    assert len(queue_rows(h, KIND)) == 1


def test_never_a_second_reminder(h):
    _bid, _vid, since = _booked(h)
    h.move_clock(2 * H + 60)
    _nudge_round(h)
    for _ in range(4):
        h.move_clock(6 * H)
        _nudge_round(h)
    assert len(_new_sends(h, since)) == 1


def test_no_reminder_once_confirmed(h):
    _bid, vid, since = _booked(h)
    h.move_clock(2 * H)
    h.tap(BROKER, f"vw:cfh:14:{vid}")
    assert db.get_viewing(vid)["status"] == "scheduled"
    since = len(h.outbox)
    h.move_clock(5 * H)
    _nudge_round(h)
    assert _new_sends(h, since) == [] and queue_rows(h, KIND) == []


def test_no_reminder_once_declined(h):
    _bid, vid, since = _booked(h)
    h.move_clock(H)
    h.tap(BROKER, f"vw:dc:{vid}")
    since = len(h.outbox)
    h.move_clock(6 * H)
    _nudge_round(h)
    assert _new_sends(h, since) == [] and queue_rows(h, KIND) == []


def test_reminder_waits_for_the_end_of_quiet_hours(monkeypatch, tmp_path):
    h = world(monkeypatch, tmp_path, hour=22)          # 22:00: 1 awake h before 23:00, the 2nd one ends 07:00
    _bid, _vid, since = _booked(h)
    h.move_clock(2 * H + 5 * 60)                       # 00:05, inside 23:00-06:00
    _nudge_round(h)
    assert _new_sends(h, since) == [], "a reminder went out at night"
    h.move_clock(7 * H)                                # 07:05
    _nudge_round(h)
    assert len(_new_sends(h, since)) == 1


def test_reminder_reads_the_booking_now_not_when_queued(h):
    """Queued at 2 awake h inside a send_queue row, but the broker confirms before the queue sends it: nothing goes."""
    _bid, vid, since = _booked(h)
    h.move_clock(2 * H + 60)
    prod_attr("db.share", "queue_share_booking_nudges")(time.time())
    assert len(queue_rows(h, KIND)) == 1
    h.tap(BROKER, f"vw:cfh:14:{vid}")
    since = len(h.outbox)
    h.move_clock(5)
    run_send_tick(h)
    assert _new_sends(h, since) == [], "a reminder for an already confirmed viewing was sent"
