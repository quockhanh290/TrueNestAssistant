import asyncio
import datetime as dt
import os
import re
import sqlite3
from contextlib import closing

from core import config
import db
from reminders import feat_remind_viewings
from broker_clients import feat_viewings
import pytest
from listings import write_core
from db import vntime
from reminders.feat_reminders import ReminderSender
from parity_helpers import bot_call, web_call
from reminder_helpers import FakeBot, create_broker, create_client, make_now
from test_flows import MockCallbackQuery, MockChat, MockContext, MockMessage, MockUpdate, MockUser


@pytest.fixture(autouse=True)
def reminder_db():
    db.init_db()
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        conn.execute("PRAGMA foreign_keys = OFF")
        for (name,) in tables:
            conn.execute("DELETE FROM " + name)


def _run(bot, now):
    return asyncio.run(feat_remind_viewings.run(ReminderSender(bot), now))


def _viewing(broker, when, *, status="scheduled", feedback="", listings=0):
    db.set_notify_pref(broker, "notify_viewing", True)
    client = create_client(config.DB_PATH, broker, when)
    ids = [db.create_listing(broker, raw_text="Căn " + str(i)) for i in range(listings)]
    vid = db.create_viewing(broker, client_id=client, client_name="Lan",
                            listing_ids=ids, scheduled_at=vntime.to_ts(when),
                            status=status if status in ("scheduled", "pending") else "scheduled")
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE viewings SET created_at = ? WHERE id = ?",
                     (vntime.to_ts(when) - 3600, vid))
    if status in ("done", "cancelled"):
        db.update_viewing(vid, status=status)
    if feedback:
        db.update_viewing(vid, feedback=feedback)
    return vid


def test_viewing_reminder_goes_out_once_in_the_hour_before():
    broker = 8101
    create_broker(None, broker)
    viewing = _viewing(broker, make_now(2026, 10, 20, 15, 0))
    bot = FakeBot()
    for minute in range(30, 121, 5):
        _run(bot, make_now(2026, 10, 20, 13 + minute // 60, minute % 60))
    assert len(bot.calls) == 1
    assert bot.calls[0][2].inline_keyboard[0][0].callback_data == "menu:viewings"


def test_viewing_reminder_shows_vietnam_time_not_host_time(monkeypatch):
    broker = 8102
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 10, 20, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 20, 14, 35))      # Khanh 30/11: the one reminder is ~30 min ahead
    # feat_remind_viewings.py:70-83 formats the scheduled wall-clock time.
    expected_time = vntime.from_ts(vntime.to_ts(make_now(2026, 10, 20, 15, 0))).strftime("%H:%M")
    assert expected_time in bot.calls[0][1]


def test_moving_a_viewing_re_arms_its_reminder():
    broker = 8103
    create_broker(None, broker)
    vid = _viewing(broker, make_now(2026, 10, 20, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 20, 14, 35))
    db.update_viewing(vid, scheduled_at=vntime.to_ts(make_now(2026, 10, 20, 16, 0)))
    _run(bot, make_now(2026, 10, 20, 15, 35))
    assert len(bot.calls) == 2


def test_closed_pending_and_short_notice_viewings_are_not_reminded():
    broker = 8104
    create_broker(None, broker)
    now = make_now(2026, 10, 20, 14, 0)
    for status in ("done", "cancelled", "pending"):
        _viewing(broker, make_now(2026, 10, 20, 15, 0), status=status)
    vid = _viewing(broker, make_now(2026, 10, 20, 14, 15))
    with closing(sqlite3.connect(__import__("core.config", fromlist=["x"]).DB_PATH)) as conn, conn:
        conn.execute("UPDATE viewings SET created_at=? WHERE id=?", (vntime.to_ts(now), vid))
    bot = FakeBot()
    _run(bot, now)
    assert bot.calls == []


def test_late_pre_reminder_uses_real_minutes_and_retries_only_three_times():
    broker = 8105
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 10, 20, 15, 0))
    bot = FakeBot({broker: RuntimeError("network")})
    now = make_now(2026, 10, 20, 14, 20)
    for minute in (30, 35, 40, 45):
        _run(bot, make_now(2026, 10, 20, 14, minute))
    assert len(bot.calls) == 3
    assert "30 phút" in bot.calls[0][1]


def test_pre_reminder_lists_three_and_more_and_uses_broker_pronoun():
    broker = 8106
    create_broker(None, broker)
    db.update_broker(broker, pronoun="chị")
    _viewing(broker, make_now(2026, 10, 20, 15, 0), listings=5)
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 20, 14, 35))
    assert "và 2 căn nữa" in bot.calls[0][1]
    assert "anh" not in bot.calls[0][1].lower()


def test_every_viewing_reminder_uses_a_capitalized_sentence_start_pronoun():
    now = make_now(2026, 10, 20, 14, 0)
    lower_sentence_start = re.compile(
        r"(?:^|[\n.!?]\s*|[\u2300-\U0001FAFF]\s)(?:anh|chị)\b")
    for broker, pronoun in ((8120, "anh"), (8121, "chị")):
        create_broker(None, broker)
        db.update_broker(broker, pronoun=pronoun)
        viewing = {"broker_id": broker, "scheduled_at": vntime.to_ts(
            make_now(2026, 10, 20, 15, 0)), "client_name": "Lan", "listing_ids": []}
        texts = (
            feat_remind_viewings._pre_text(viewing, now),
            feat_remind_viewings._feedback_text(viewing, now),
        )
        assert all(not lower_sentence_start.search(text) for text in texts)
        assert "⏰ " + pronoun.capitalize() + " ơi" in texts[0]
        assert "Chiều nay " + pronoun + " dẫn" in texts[1]


def test_viewing_feedback_nudge_obeys_window_once_and_limits_each_broker():
    broker = 8107
    create_broker(None, broker)
    now = make_now(2026, 10, 21, 10, 0)
    for _ in range(6):
        _viewing(broker, make_now(2026, 10, 21, 7, 30))
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 5
    _run(bot, now)
    assert len(bot.calls) == 6


def test_feedback_nudge_waits_for_morning_and_excludes_feedback_or_old():
    broker = 8108
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 10, 20, 20, 0))
    _viewing(broker, make_now(2026, 10, 18, 8, 0), feedback="saved")
    _viewing(broker, make_now(2026, 10, 17, 7, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 20, 22, 30))
    assert bot.calls == []
    _run(bot, make_now(2026, 10, 21, 8, 0))
    assert len(bot.calls) == 1
    assert "Hôm qua" in bot.calls[0][1]


def test_reminder_callbacks_are_short_and_routed():
    callbacks = feat_remind_viewings.callback_samples("vw:123456789012")
    assert callbacks
    assert all(not value.startswith("vw:fb:") for value in callbacks)
    source = open("bot.py", encoding="utf-8").read()
    assert all(len(value.encode()) <= 64 and "act == \"" + value.split(":")[1] + "\"" in source
               for value in callbacks)


def test_feedback_nudge_has_three_actions_and_no_duplicate_feedback_button():
    markup = feat_remind_viewings._feedback_markup("vw:123456789012")
    callbacks = [button.callback_data for row in markup.inline_keyboard
                 for button in row]
    assert callbacks == [
        "vw:seen:vw:123456789012",
        "vw:liked:vw:123456789012",
        "vw:noshow:vw:123456789012",
        "vw:cancelrem:vw:123456789012",
        "notify:off:notify_viewing",
    ]


def test_seen_opens_feedback_for_owner_and_refuses_another_broker():
    broker, other = 8109, 8110
    create_broker(None, broker)
    create_broker(None, other)
    vid = _viewing(broker, make_now(2026, 10, 20, 10, 0))
    outbox = []
    message = MockMessage(outbox, MockChat(broker), MockUser(broker))
    query = MockCallbackQuery(outbox, "vw:seen:" + vid, MockUser(broker), message)
    ctx = MockContext(outbox)
    asyncio.run(feat_viewings.vw_seen(MockUpdate(callback_query=query), ctx))
    assert db.get_viewing(vid)["status"] == "scheduled"
    assert ctx.user_data["viewing_feedback"]["viewing_id"] == vid
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 20, 14, 0))
    assert len(bot.calls) == 1
    foreign_outbox = []
    foreign_message = MockMessage(foreign_outbox, MockChat(other), MockUser(other))
    foreign_query = MockCallbackQuery(foreign_outbox, "vw:seen:" + vid, MockUser(other), foreign_message)
    foreign_ctx = MockContext(foreign_outbox)
    asyncio.run(feat_viewings.vw_seen(MockUpdate(callback_query=foreign_query), foreign_ctx))
    assert db.get_viewing(vid)["status"] == "scheduled"
    assert "viewing_feedback" not in foreign_ctx.user_data
    assert "Lịch xem" in foreign_outbox[-1]["text"]
    assert "không còn" in foreign_outbox[-1]["text"]


def test_seen_uses_existing_flow_and_saves_done_feedback():
    broker = 8111
    create_broker(None, broker)
    vid = _viewing(broker, make_now(2026, 10, 20, 10, 0))
    outbox = []
    ctx = MockContext(outbox)
    query_message = MockMessage(outbox, MockChat(broker), MockUser(broker))
    query = MockCallbackQuery(outbox, "vw:seen:" + vid, MockUser(broker), query_message)
    asyncio.run(feat_viewings.vw_seen(MockUpdate(callback_query=query), ctx))
    assert ctx.user_data["viewing_feedback"]["viewing_id"] == vid
    feedback_message = MockMessage(outbox, MockChat(broker), MockUser(broker), text="Khách thích căn này")
    asyncio.run(feat_viewings._handle_viewing_feedback(
        MockUpdate(message=feedback_message), ctx, ctx.user_data["viewing_feedback"],
        "Khách thích căn này"))
    saved = db.get_viewing(vid)
    assert saved["status"] == "done"
    assert "Khách thích căn này" in saved["feedback"]


def test_no_show_and_cancel_buttons_close_once_through_shared_rule():
    broker = 8112
    create_broker(None, broker)
    for action, expected_status, expected_note in (
            ("noshow", "cancelled", "Khách không đến"),
            ("cancelrem", "cancelled", "")):
        vid = _viewing(broker, make_now(2026, 10, 20, 10, 0))
        outbox = []
        message = MockMessage(outbox, MockChat(broker), MockUser(broker))
        query = MockCallbackQuery(outbox, "vw:" + action + ":y:" + vid,
                                  MockUser(broker), message)
        handler = getattr(feat_viewings, "vw_" + action)
        asyncio.run(handler(MockUpdate(callback_query=query), MockContext(outbox)))
        first = db.get_viewing(vid)
        assert first["status"] == expected_status
        assert expected_note in (first["notes"] or "")
        asyncio.run(handler(MockUpdate(callback_query=query), MockContext(outbox)))
        assert db.get_viewing(vid)["status"] == expected_status


def test_no_show_button_matches_the_web_close_route():
    broker = 8113
    create_broker(None, broker)
    when = make_now(2026, 10, 20, 10, 0)
    bot_viewing = _viewing(broker, when)
    web_viewing = _viewing(broker, when)
    asyncio.run(bot_call(feat_viewings.vw_noshow, broker,
                         callback="vw:noshow:y:" + bot_viewing))
    status, body = web_call("POST", "/api/viewing/" + web_viewing + "/cancel",
                            {"no_show": True}, broker)
    bot_row = db.get_viewing(bot_viewing)
    web_row = db.get_viewing(web_viewing)
    assert (status, body["status"], body["changed"]) == (200, "cancelled", True)
    assert (bot_row["status"], bot_row["notes"]) == (
        web_row["status"], web_row["notes"])
