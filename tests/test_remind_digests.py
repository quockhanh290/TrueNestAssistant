from contextlib import closing
import asyncio
import datetime as dt
import gc
import re
import sqlite3
from pathlib import Path
from zoneinfo import ZoneInfo

import db
from reminders import feat_remind_digests
import pytest
from db import remindlog, vntime
from reminders.feat_reminders import ReminderSender
from reminder_helpers import FakeBot, create_broker, create_client, create_viewing, make_now


@pytest.fixture(autouse=True)
def fresh_database(monkeypatch, tmp_path):
    path = str(tmp_path / "digest.db")
    monkeypatch.setattr(__import__("core.config", fromlist=["x"]), "DB_PATH", path)
    db.init_db()
    yield
    gc.collect()


def _run(bot, now):
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))


def _path():
    return __import__("core.config", fromlist=["x"]).DB_PATH


def _set(sql, values):
    with closing(sqlite3.connect(_path())) as conn, conn:
        conn.execute(sql, values)


def _viewing(broker, when, client_id=None):
    client_id = client_id or create_client(_path(), broker, when)
    return create_viewing(_path(), broker, when, client_id)


def _old_listing(broker, confirmed_at, updated_at=None, building="Foreign Building"):
    listing = db.create_listing(broker, raw_text="old")
    parsed = '{"bedrooms": 0, "building_name": "%s", "price_vnd": 10000000}' % building
    _set("UPDATE tg_listings SET status = 'submitted', confirmed_at = ?, updated_at = ?, parsed = ? WHERE id = ?",
         (vntime.to_ts(confirmed_at), vntime.to_ts(updated_at or confirmed_at), parsed, listing))
    return listing


def _status(kind, broker, day):
    with closing(sqlite3.connect(_path())) as conn, conn:
        return conn.execute("SELECT status FROM reminder_log WHERE kind = ? AND ref_id = ? AND window_key = ?",
                            (kind, broker, day)).fetchone()[0]


def test_morning_digest_goes_once_per_vietnam_day_even_after_restart_at_0830():
    broker = 8301
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 21, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 21, 8, 0))
    _run(bot, make_now(2026, 10, 21, 8, 30))
    assert len(bot.calls) == 1


def test_morning_digest_is_dropped_after_1100():
    broker = 8302
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 22, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 22, 11, 0))
    assert bot.calls == []


def test_vietnam_date_flips_at_vietnam_midnight_not_calgary_midnight():
    broker = 8303
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 22, 15, 0))
    calgary = dt.datetime(2026, 10, 21, 11, 30, tzinfo=ZoneInfo("America/Edmonton"))
    bot = FakeBot()
    asyncio.run(feat_remind_digests._send_window(
        ReminderSender(bot), calgary, "digest_morning", feat_remind_digests._morning,
    ))
    vn_day = calgary.astimezone(vntime.VN_TZ).date()
    assert remindlog.exists("digest_morning", broker, vn_day.isoformat())
    assert not remindlog.exists("digest_morning", broker,
                                (vn_day - dt.timedelta(days=1)).isoformat())


def test_midday_digest_is_sent_once_per_day():
    broker = 8304
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 23, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 23, 12, 0))
    _run(bot, make_now(2026, 10, 23, 12, 45))
    assert len(bot.calls) == 1


def test_midday_digest_is_dropped_after_1330():
    broker = 8305
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 23, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 23, 13, 30))
    assert bot.calls == []


def test_evening_digest_is_sent_once_per_day():
    broker = 8306
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 24, 18, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 24, 20, 0))
    _run(bot, make_now(2026, 10, 24, 20, 30))
    assert len(bot.calls) == 1


def test_evening_digest_is_dropped_after_2230():
    broker = 8307
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 24, 18, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 24, 21, 0))
    assert bot.calls == []


def test_evening_checklist_rows_are_absent_when_preference_send_or_window_blocks_summary():
    now = make_now(2026, 10, 25, 20, 0)
    pref_off, failed, outside = 8308, 8309, 8310
    for broker in (pref_off, failed):
        create_broker(_path(), broker)
        _viewing(broker, make_now(2026, 10, 25, 18, 0))
    db.set_notify_pref(pref_off, "notify_digest", False)
    _run(FakeBot({failed: RuntimeError("network")}), now)
    create_broker(_path(), outside)
    _viewing(outside, make_now(2026, 10, 25, 18, 0))
    _run(FakeBot(), make_now(2026, 10, 25, 21, 0))
    assert db.list_checklist(pref_off) == []
    assert db.list_checklist(failed) == []
    assert db.list_checklist(outside) == []


def test_evening_checklist_is_idempotent_across_two_runs():
    broker = 8311
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 26, 18, 0))
    now = make_now(2026, 10, 26, 20, 0)
    _run(FakeBot(), now)
    first = db.list_checklist(broker)
    _run(FakeBot(), now)
    assert first
    assert db.list_checklist(broker) == first


def test_morning_cleanup_runs_once_per_day_not_once_per_broker(monkeypatch):
    brokers = (8312, 8313, 8314)
    for broker in brokers:
        create_broker(_path(), broker)
        _viewing(broker, make_now(2026, 10, 27, 15, 0))
    calls = []
    original = db.clear_old_checklist
    monkeypatch.setattr(db, "clear_old_checklist", lambda days=2: calls.append(days) or original(days))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 27, 8, 0))
    _run(bot, make_now(2026, 10, 27, 8, 30))
    assert calls == [2]
    assert len(bot.calls) == len(brokers)


def test_broker_with_nothing_to_say_gets_nothing():
    broker = 8315
    create_broker(_path(), broker)
    client = create_client(_path(), broker, make_now(2026, 10, 28, 8, 0))
    _set("UPDATE clients SET created_at = ?, last_contact_at = ? WHERE id = ?",
         (vntime.to_ts(make_now(2026, 10, 28, 8, 0)), vntime.to_ts(make_now(2026, 10, 28, 8, 0)), client))
    _viewing(broker, make_now(2026, 10, 29, 15, 0), client)
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 28, 8, 0))
    _run(bot, make_now(2026, 10, 28, 12, 0))
    _run(bot, make_now(2026, 10, 28, 20, 0))
    assert bot.calls == []


def test_inactive_broker_after_31_days_gets_nothing_but_viewing_change_five_days_ago_gets_digest():
    now = make_now(2026, 10, 29, 8, 0)
    inactive, active = 8316, 8317
    for broker in (inactive, active):
        create_broker(_path(), broker)
        _viewing(broker, make_now(2026, 10, 29, 15, 0))
        old = vntime.to_ts(now - dt.timedelta(days=31))
        _set("UPDATE brokers SET last_seen_at = ?, updated_at = ? WHERE user_id = ?", (old, old, broker))
        _set("UPDATE clients SET updated_at = ? WHERE broker_id = ?", (old, broker))
        _set("UPDATE viewings SET updated_at = ? WHERE broker_id = ?", (old, broker))
    changed = vntime.to_ts(now - dt.timedelta(days=5))
    _set("UPDATE viewings SET updated_at = ? WHERE broker_id = ?", (changed, active))
    bot = FakeBot()
    _run(bot, now)
    assert [call[0] for call in bot.calls] == [active]


def test_listing_age_uses_confirmed_at_not_updated_at():
    broker = 8318
    create_broker(_path(), broker)
    now = make_now(2026, 10, 30, 8, 0)
    _old_listing(broker, now - dt.timedelta(days=15), now)
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 1
    # feat_remind_digests.py:118-125 renders the confirmed listing age and label.
    assert "quá 14 ngày" in bot.calls[0][1]
    assert "Foreign Building" in bot.calls[0][1]


def test_noon_digest_is_skipped_when_nothing_is_new():
    broker = 8319
    create_broker(_path(), broker)
    _viewing(broker, make_now(2026, 10, 31, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 10, 31, 8, 0))
    _run(bot, make_now(2026, 10, 31, 12, 0))
    _run(bot, make_now(2026, 10, 31, 20, 0))
    assert len(bot.calls) == 2
    assert bot.calls[0][1] != bot.calls[1][1]


def test_digest_uses_the_recipients_pronoun():
    broker = 8320
    create_broker(_path(), broker)
    db.update_broker(broker, pronoun="chị")
    _viewing(broker, make_now(2026, 11, 1, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 11, 1, 8, 0))
    assert "chị" in bot.calls[0][1]
    assert "anh" not in bot.calls[0][1]


def test_every_digest_uses_a_capitalized_sentence_start_pronoun():
    now = make_now(2026, 11, 1, 20, 0)
    start_ts, noon_ts, end_ts = feat_remind_digests._bounds(now)
    lower_sentence_start = re.compile(
        r"(?:^|[\n.!?]\s*|[\u2300-\U0001FAFF]\s)(?:anh|chị)\b")
    for broker, pronoun in ((8325, "anh"), (8326, "chị")):
        create_broker(_path(), broker)
        db.update_broker(broker, pronoun=pronoun)
        _viewing(broker, make_now(2026, 11, 1, 15, 0))
        texts = tuple(builder(broker, now, start_ts, noon_ts, end_ts)[0]
                      for builder in (feat_remind_digests._morning,
                                      feat_remind_digests._midday,
                                      feat_remind_digests._evening))
        assert all(not lower_sentence_start.search(text) for text in texts)
        # feat_remind_digests.py:178-198 keeps the three digest templates distinct.
        assert "Chào buổi sáng " in texts[0] and pronoun in texts[0]
        assert "Nghỉ trưa thôi " in texts[1] and pronoun in texts[1]
        assert "Tổng kết hôm nay" in texts[2] and pronoun in texts[2]
        assert "xử lý ngay hay để mai?" in texts[2]


def test_notify_digest_off_removes_only_today_part():
    broker = 8321
    create_broker(_path(), broker)
    client = create_client(_path(), broker, make_now(2026, 11, 2, 15, 0))
    _set("UPDATE clients SET created_at = ? WHERE id = ?",
         (vntime.to_ts(make_now(2026, 10, 28, 8, 0)), client))
    _viewing(broker, make_now(2026, 11, 2, 15, 0), client)
    db.set_notify_pref(broker, "notify_digest", False)
    bot = FakeBot()
    _run(bot, make_now(2026, 11, 2, 8, 0))
    assert len(bot.calls) == 1
    assert "Hôm nay:" not in bot.calls[0][1]
    assert "Việc khách hàng:" in bot.calls[0][1]


def test_digest_callback_data_is_at_most_64_bytes_and_every_eve_prefix_is_routed():
    broker = 8322
    create_broker(_path(), broker)
    db.add_checklist_item(broker, "call", "client:" + "x" * 100, "Khách dài")
    _viewing(broker, make_now(2026, 11, 3, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 11, 3, 8, 0))
    callbacks = [button.callback_data for row in bot.calls[0][2].inline_keyboard for button in row
                 if button.callback_data]
    assert callbacks
    assert all(len(value.encode("utf-8")) <= 64 for value in callbacks)
    scanned = [Path("bot.py")]
    assert scanned[0].exists()
    prefixes = ["eve:now", "eve:later", "eve:go:"]
    routes = [path for path in scanned if re.search(r"startswith\([\"']eve:", path.read_text(encoding="utf-8"))]
    assert routes
    route_source = "\n".join(path.read_text(encoding="utf-8") for path in routes)
    assert all(prefix.startswith("eve:") and "startswith(\"eve:\")" in route_source
               for prefix in prefixes)


def test_no_digest_includes_another_brokers_client_viewing_or_listing():
    first, second = 8323, 8324
    now = make_now(2026, 11, 4, 20, 0)
    for broker in (first, second):
        create_broker(_path(), broker)
    first_client = db.create_client(first, name="First Client")
    second_client = db.create_client(second, name="Second Client")
    _viewing(first, make_now(2026, 11, 4, 15, 0), first_client)
    _viewing(second, make_now(2026, 11, 4, 16, 0), second_client)
    _old_listing(first, now - dt.timedelta(days=15), building="First Building")
    _old_listing(second, now - dt.timedelta(days=15), building="Second Building")
    bot = FakeBot()
    _run(bot, make_now(2026, 11, 4, 8, 0))
    _run(bot, make_now(2026, 11, 4, 12, 0))
    _run(bot, now)
    first_text = "\n".join(call[1] for call in bot.calls if call[0] == first)
    second_text = "\n".join(call[1] for call in bot.calls if call[0] == second)
    assert "Second Client" not in first_text
    assert "Second Building" not in first_text
    assert "First Client" not in second_text
    assert "First Building" not in second_text
