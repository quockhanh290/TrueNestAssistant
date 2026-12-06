from contextlib import closing
import asyncio
import ast
import sqlite3
import threading
from types import SimpleNamespace

import db
from db import remindlog, vntime
import bot
from reminders import feat_reminders
from reminders.feat_reminders import ReminderSender, in_quiet_hours, off_button
from telegram.error import Forbidden
from telegram.ext import Application
from reminder_helpers import FakeBot, create_broker, create_viewing, make_now


def test_claiming_same_key_twice_returns_true_then_false(tmp_path):
    path = str(tmp_path / "reminders.db")
    db.init_db(path)
    assert remindlog.claim("x", "1", "a", 1, 1, path=path)
    assert not remindlog.claim("x", "1", "a", 1, 1, path=path)


def test_claim_many_is_all_or_nothing(tmp_path):
    path = str(tmp_path / "reminders.db")
    db.init_db(path)
    assert remindlog.claim("x", "taken", "a", 1, 1, path=path)
    assert not remindlog.claim_many([("x", "fresh", "a"), ("x", "taken", "a")], 1, 1, path=path)
    assert not remindlog.exists("x", "fresh", "a", path=path)


def test_two_threads_claiming_one_key_have_exactly_one_owner(tmp_path):
    path = str(tmp_path / "reminders.db")
    db.init_db(path)
    gate = threading.Barrier(2)
    results = []

    def worker():
        gate.wait()
        results.append(remindlog.claim("x", "race", "a", 1, 1, path=path))

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results.count(True) == 1
    assert results.count(False) == 1


def test_failed_claim_retries_only_below_max_attempts(tmp_path):
    path = str(tmp_path / "reminders.db")
    db.init_db(path)
    assert remindlog.claim("x", "retry", "a", 1, 1, path=path)
    remindlog.mark_failed("x", "retry", "a", "network", path=path)
    assert remindlog.claim("x", "retry", "a", 1, 2, max_attempts=2, path=path)
    remindlog.mark_failed("x", "retry", "a", "network", path=path)
    assert not remindlog.claim("x", "retry", "a", 1, 3, max_attempts=2, path=path)


def test_dry_run_writes_no_rows_and_sends_nothing(tmp_path, monkeypatch):
    path = str(tmp_path / "reminders.db")
    db.init_db(path)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    bot = FakeBot()
    result = asyncio.run(ReminderSender(bot, dry_run=True).send("x", 1, [("1", "a")], "hello"))
    with closing(sqlite3.connect(path)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM reminder_log").fetchone()[0] == 0
    assert result == "planned"
    assert not bot.calls


def test_quiet_hours_uses_vietnam_time():
    assert in_quiet_hours(make_now(2026, 10, 18, 7, 59))
    assert not in_quiet_hours(make_now(2026, 10, 18, 8, 0))


def test_a_reminder_is_sent_once_when_the_tick_runs_twice(tmp_path, monkeypatch):
    path = str(tmp_path / "tick.db")
    db.init_db(path)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    bot_fake = FakeBot()

    async def run(sender, now):
        await sender.send("tick", 17, [("one", "window")], "hello", now=now)

    monkeypatch.setattr(feat_reminders, "HANDLERS", [("one", run)])
    ctx = SimpleNamespace(bot=bot_fake)
    now = make_now(2026, 10, 18, 10, 0)
    asyncio.run(feat_reminders.reminder_tick(ctx, now))
    asyncio.run(feat_reminders.reminder_tick(ctx, now))
    assert len(bot_fake.calls) == 1


def test_failed_broker_does_not_stop_next_broker(tmp_path, monkeypatch):
    path = str(tmp_path / "failed.db")
    db.init_db(path)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    bot_fake = FakeBot({1: RuntimeError("network")})
    sender = ReminderSender(bot_fake)
    now = make_now(2026, 10, 18, 10, 0)

    async def run():
        first = await sender.send("x", 1, [("a", "w")], "a", now=now)
        second = await sender.send("x", 2, [("b", "w")], "b", now=now)
        return first, second

    assert asyncio.run(run()) == ("failed", "sent")
    with closing(sqlite3.connect(path)) as conn, conn:
        assert conn.execute("SELECT status FROM reminder_log WHERE ref_id = 'a'").fetchone()[0] == "failed"


def test_forbidden_marks_blocked_and_a_second_tick_does_not_resend(tmp_path, monkeypatch):
    path = str(tmp_path / "blocked.db")
    db.init_db(path)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    bot_fake = FakeBot({5: Forbidden("blocked")})
    sender = ReminderSender(bot_fake)
    now = make_now(2026, 10, 18, 10, 0)
    assert asyncio.run(sender.send("x", 5, [("a", "w")], "a", now=now)) == "skipped_blocked"
    assert asyncio.run(sender.send("x", 5, [("a", "w")], "a", now=now)) == "duplicate"
    assert len(bot_fake.calls) == 1


def test_raising_handler_does_not_stop_the_next_handler(monkeypatch):
    seen = []

    async def bad(sender, now):
        raise RuntimeError("bad handler")

    async def good(sender, now):
        seen.append(now)

    monkeypatch.setattr(feat_reminders, "HANDLERS", [("bad", bad), ("good", good)])
    now = make_now(2026, 10, 18, 10, 0)
    asyncio.run(feat_reminders.reminder_tick(SimpleNamespace(bot=FakeBot()), now))
    assert seen == [now]


@__import__("pytest").mark.real_init_db
def test_init_db_twice_keeps_schema_and_row_counts_unchanged(tmp_path):
    path = str(tmp_path / "idempotent.db")
    db.init_db(path)
    create_broker(path, 30)
    with closing(sqlite3.connect(path)) as conn, conn:
        schema = conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name").fetchall()
        counts = {name: conn.execute("SELECT COUNT(*) FROM " + name).fetchone()[0]
                  for name, in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    db.init_db(path)
    with closing(sqlite3.connect(path)) as conn, conn:
        assert conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name").fetchall() == schema
        assert {name: conn.execute("SELECT COUNT(*) FROM " + name).fetchone()[0]
                for name, in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")} == counts


@__import__("pytest").mark.real_init_db
def test_migration_adds_new_preferences_enabled_for_existing_broker(tmp_path, monkeypatch):
    path = str(tmp_path / "migration.db")
    old = db.core.NOTIFY_PREFS
    monkeypatch.setattr(db.core, "NOTIFY_PREFS", old[:4])
    db.init_db(path)
    create_broker(path, 41)
    monkeypatch.setattr(db.core, "NOTIFY_PREFS", old)
    db.init_db(path)
    with closing(sqlite3.connect(path)) as conn, conn:
        row = conn.execute("SELECT notify_viewing, notify_digest, notify_followup FROM brokers WHERE user_id = 41").fetchone()
    assert row == (1, 1, 1)


def test_active_brokers_include_viewing_change_and_exclude_idle(tmp_path):
    path = str(tmp_path / "active.db")
    db.init_db(path)
    now = make_now(2026, 10, 18, 10, 0)
    current = vntime.to_ts(now)
    create_broker(path, 51)
    create_broker(path, 52)
    create_viewing(path, 51, now)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE brokers SET last_seen_at = ? WHERE user_id = 52", (current - 31 * 86400,))
    assert remindlog.active_broker_ids(current, path=path) == {51}


def test_no_hardcoded_host_clock_in_reminder_files():
    files = ["reminders/feat_reminders.py", "reminders/feat_remind_viewings.py", "reminders/feat_remind_digests.py",
             "reminders/feat_remind_backlog.py", "db/remindlog.py"]
    assert files
    for name in files:
        tree = ast.parse(open(name, encoding="utf-8").read(), filename=name)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            base = node.func.value
            assert not (isinstance(base, ast.Name) and base.id in {"datetime", "date", "time"}
                        and node.func.attr in {"now", "today", "time", "fromtimestamp"})


def test_off_button_callbacks_fit_telegram_limit_and_bot_handles_notify_prefix():
    for pref in ("notify_viewing", "notify_digest", "notify_followup"):
        assert len(off_button(pref).callback_data.encode("utf-8")) <= 64
    source = open("bot.py", encoding="utf-8").read()
    assert "data.startswith(\"notify:\")" in source


def test_last_seen_handler_throttles_database_writes(tmp_path, monkeypatch):
    path = str(tmp_path / "seen.db")
    db.init_db(path)
    create_broker(path, 61)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)
    bot._last_seen_writes.clear()
    first = make_now(2026, 10, 18, 10, 0)
    later = make_now(2026, 10, 18, 10, 4)      # ADMINBROKERS 05/12: the gap is 5 minutes now (was 10)
    update = SimpleNamespace(effective_user=SimpleNamespace(id=61))
    monkeypatch.setattr(bot.vntime, "now", lambda: first)
    asyncio.run(bot.record_last_seen(update, None))
    with closing(sqlite3.connect(path)) as conn, conn:
        stored = conn.execute("SELECT last_seen_at FROM brokers WHERE user_id = 61").fetchone()[0]
    monkeypatch.setattr(bot.vntime, "now", lambda: later)
    asyncio.run(bot.record_last_seen(update, None))
    with closing(sqlite3.connect(path)) as conn, conn:
        assert conn.execute("SELECT last_seen_at FROM brokers WHERE user_id = 61").fetchone()[0] == stored


def test_register_jobs_adds_reminder_and_existing_jobs():
    app = Application.builder().token("123:abc").build()
    bot.register_jobs(app)
    jobs = app.job_queue.jobs()
    names = {job.name for job in jobs}
    assert {"reminder_tick", "purge_share_bookings", "purge_reminder_log"} <= names
    reminder = next(job for job in jobs if job.name == "reminder_tick")
    assert reminder.job.trigger.interval.total_seconds() == 300
    outbox = next(job for job in jobs if job.callback is bot._outbox_poller)
    assert outbox.job.trigger.interval.total_seconds() == 30
    share_purge = next(job for job in jobs if job.name == "purge_share_bookings")
    reminder_purge = next(job for job in jobs if job.name == "purge_reminder_log")
    assert "hour='3', minute='15'" in str(share_purge.job.trigger)
    assert "hour='3', minute='20'" in str(reminder_purge.job.trigger)
