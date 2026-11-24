"""Q4 (Khanh 23/11/2026): the /s/ booking message to the broker goes through the persistent send_queue
(retry, pacing) instead of the outbox path that swallowed send errors (reminders/feat_notify.py:254-255,
broker_clients/feat_match.py:1168-1177).

Spec: docs/specs/ux-fix-2026-11-23.md section 3. Rule R21: Codex must not edit this file.
Fixed by the spec: send_queue kind "share_booking_created", request_id = the booking id, broker_id = the
broker; db/send_queue.py MAX_ATTEMPTS and its 60 s retry step stay as they are; a row that ends 'failed'
writes one log line holding "share_booking_failed" and the booking id.
"""
import logging

import pytest
from telegram.error import Forbidden, TimedOut

from ux_harness import (BROKER, FlakyBot, book, outbox_rows, queue_rows, run_outbox, run_send_tick, to_broker,
                        world)

KIND = "share_booking_created"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path)


def _booking(h):
    status, out, _t, _l = book(h, channel="call")
    assert status == 200 and out.get("ok"), out
    return out["booking_id"]


def _sends(h, since=0):
    return [m for m in to_broker(h, since) if m["kind"] == "send"]


def test_outbox_hands_the_booking_to_the_send_queue(h):
    bid = _booking(h)
    run_outbox(h, FlakyBot(h, errors=[TimedOut("net down")]))
    rows = queue_rows(h, KIND)
    assert len(rows) == 1, f"booking not in send_queue: {queue_rows(h)}"
    assert rows[0]["request_id"] == bid and rows[0]["broker_id"] == BROKER
    assert all(r["sent_at"] for r in outbox_rows(h)), "outbox row left unmarked after the hand-off"


def test_a_failed_send_is_retried_and_delivered_once(h):
    bid = _booking(h)
    bot = FlakyBot(h, errors=[TimedOut("net down")])
    run_outbox(h, bot)
    h.move_clock(2)
    run_send_tick(h, bot)                         # first try fails
    rows = queue_rows(h, KIND)
    assert rows and rows[0]["status"] == "queued" and rows[0]["attempts"] == 1, rows
    assert _sends(h) == [], "nothing may be counted as delivered after a failed send"
    h.move_clock(30)
    run_send_tick(h, bot)                         # not due yet (retry step 60 s)
    assert _sends(h) == []
    h.move_clock(40)
    run_send_tick(h, bot)                         # due: delivered
    assert len(_sends(h)) == 1
    assert queue_rows(h, KIND)[0]["status"] == "sent"
    h.move_clock(120)
    run_send_tick(h, bot)
    run_outbox(h, bot)
    assert len(_sends(h)) == 1, "the booking message was sent twice"
    assert bid in {r["request_id"] for r in queue_rows(h, KIND)}


def test_outbox_replayed_after_a_crash_does_not_send_twice(h):
    _booking(h)
    bot = FlakyBot(h)
    run_outbox(h, bot)
    h.move_clock(2)
    run_send_tick(h, bot)
    assert len(_sends(h)) == 1
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(h.db_path)) as conn:      # the bot died before the outbox row was marked
        conn.execute("UPDATE outbox_notifications SET sent_at=NULL WHERE ntype='booking_created'")
        conn.commit()
    h.move_clock(5)
    run_outbox(h, bot)
    h.move_clock(2)
    run_send_tick(h, bot)
    assert len(queue_rows(h, KIND)) == 1
    assert len(_sends(h)) == 1, "a replayed outbox row produced a second message"


def test_permanent_error_stops_and_is_logged_for_ops(h, caplog):
    bid = _booking(h)
    bot = FlakyBot(h, errors=[Forbidden("bot was blocked by the user")])
    caplog.set_level(logging.INFO)
    run_outbox(h, bot)
    h.move_clock(2)
    run_send_tick(h, bot)
    row = queue_rows(h, KIND)[0]
    assert row["status"] == "failed", row
    assert any("share_booking_failed" in r.getMessage() and bid in r.getMessage()
               and r.levelno >= logging.WARNING for r in caplog.records), \
        [r.getMessage() for r in caplog.records][-10:]
    h.move_clock(300)
    run_send_tick(h, bot)
    assert bot.calls == 1, "a blocked chat must not be tried again"


def test_retries_end_after_max_attempts_and_are_logged(h, caplog):
    from db import send_queue
    bid = _booking(h)
    bot = FlakyBot(h, errors=[TimedOut("x")] * (send_queue.MAX_ATTEMPTS + 3))
    caplog.set_level(logging.INFO)
    run_outbox(h, bot)
    for _ in range(send_queue.MAX_ATTEMPTS + 2):
        h.move_clock(61)
        run_send_tick(h, bot)
    row = queue_rows(h, KIND)[0]
    assert row["status"] == "failed" and row["attempts"] == send_queue.MAX_ATTEMPTS, row
    assert bot.calls == send_queue.MAX_ATTEMPTS
    assert any("share_booking_failed" in r.getMessage() and bid in r.getMessage() for r in caplog.records)
