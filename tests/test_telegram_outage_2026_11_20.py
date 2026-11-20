"""Owner-approved 20/11 production outage rules for both Telegram bots."""
import asyncio
import datetime as dt
import json
import sqlite3
from types import SimpleNamespace

import db
import pytest
from db import renter, vntime
from telegram.error import Forbidden, NetworkError


class RecordingBot:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    async def send_message(self, chat_id, text, **kwargs):
        self.calls.append((chat_id, text, kwargs))
        if self.error:
            raise self.error


def _row(path, sql, args=()):
    with sqlite3.connect(path) as conn:
        conn.row_factory = sqlite3.Row
        value = conn.execute(sql, args).fetchone()
        return dict(value) if value else None


def _request_and_notice(path, now, kind="notice:no_offer", payload=None):
    db.init_db(path)
    renter.migrate(path)
    rid = renter.create_request(771120, "Renter", {}, "", language="en",
                                now=now - 60, expires_at=now + 86400, path=path)
    row_id = "outage-row"
    with db.connect(path) as conn:
        conn.execute(
            "INSERT INTO renter_message_queue"
            "(id,renter_telegram_id,request_id,kind,payload,created_at,sent_at,attempts,"
            "transient_attempts,next_try_at,failed_at) VALUES (?,?,?,?,?,?,NULL,0,0,?,NULL)",
            (row_id, 771120, rid, kind, json.dumps(payload or {}), now - 1, now))
        conn.commit()
    return rid, row_id


def test_renter_transient_errors_do_not_consume_five_attempts_and_backoff_caps_at_five_minutes(
        tmp_path, monkeypatch):
    """renter_notify.py mark_failed policy: NetworkError remains pending forever, 30..300 s."""
    from core import config
    from renter import feat_renter_outbox

    path = str(tmp_path / "renter-retry.db")
    now = 2_000_000_000.0
    monkeypatch.setattr(config, "DB_PATH", path)
    _rid, row_id = _request_and_notice(path, now)
    clock = {"now": now}
    monkeypatch.setattr(feat_renter_outbox, "_now", lambda: clock["now"])
    bot = RecordingBot(NetworkError("token endpoint down"))
    ctx = SimpleNamespace(bot=bot)
    gaps = []
    for _ in range(7):
        asyncio.run(feat_renter_outbox._renter_tick(ctx))
        row = _row(path, "SELECT * FROM renter_message_queue WHERE id=?", (row_id,))
        gaps.append(row["next_try_at"] - clock["now"])
        assert row["attempts"] == 0 and row["failed_at"] is None
        clock["now"] = row["next_try_at"]
    assert gaps == [30, 60, 120, 240, 300, 300, 300]
    assert row["transient_attempts"] == 7 and len(bot.calls) == 7


def test_renter_forbidden_keeps_the_old_immediate_failure_rule(tmp_path, monkeypatch):
    """Forbidden remains permanent; it is still failed (and never retried) after five tick opportunities."""
    from core import config
    from renter import feat_renter_outbox

    path = str(tmp_path / "renter-forbidden.db")
    now = 2_000_000_000.0
    monkeypatch.setattr(config, "DB_PATH", path)
    _rid, row_id = _request_and_notice(path, now)
    monkeypatch.setattr(feat_renter_outbox, "_now", lambda: now)
    bot = RecordingBot(Forbidden("blocked"))
    ctx = SimpleNamespace(bot=bot)
    for _ in range(5):
        asyncio.run(feat_renter_outbox._renter_tick(ctx))
    row = _row(path, "SELECT * FROM renter_message_queue WHERE id=?", (row_id,))
    assert row["attempts"] == 1 and row["failed_at"] == now
    assert len(bot.calls) == 1


@pytest.mark.parametrize("kind", ["soon", "evening"])
def test_renter_prep_notice_past_viewing_is_dropped_with_reason(tmp_path, kind):
    """Both S8 preparation notices are dropped, with a reason, after their viewing time."""
    from renter import renter_notify, renter_prep

    path = str(tmp_path / "renter-expired-prep.db")
    slot = 2_000_000_000.0
    notice_kind = renter_prep.SOON_KIND if kind == "soon" else renter_prep.EVENING_KIND
    payload = ({"viewing_id": "view-1", "broker_id": 881120, "slot_at": slot}
               if kind == "soon" else {"day": renter_prep.viewing_day(slot)})
    rid, row_id = _request_and_notice(
        path, slot - 30, notice_kind, payload)
    with db.connect(path) as conn:
        conn.execute("INSERT INTO brokers(user_id,status,created_at,updated_at) VALUES (?,'active',?,?)",
                     (881120, slot - 1000, slot - 1000))
        conn.execute(
            "INSERT INTO renter_contact_intents"
            "(request_id,broker_id,status,created_at,slot_at,viewing_id,updated_at) "
            "VALUES (?,?,'booked',?,?,?,?)",
            (rid, 881120, slot - 1000, slot, "view-1", slot - 1000))
        conn.commit()
    assert renter_notify.outbox_batch(slot + 1, path=path) == []
    row = _row(path, "SELECT payload,failed_at,sent_at FROM renter_message_queue WHERE id=?", (row_id,))
    assert row["failed_at"] == slot + 1 and row["sent_at"] is None
    assert json.loads(row["payload"])["drop_reason"] == "viewing_time_passed"


def test_broker_reminder_network_error_does_not_consume_attempt_limit(tmp_path, monkeypatch):
    """db/remindlog.py + ReminderSender: broker reminder retries transient errors forever too."""
    from core import config
    from reminders.feat_reminders import ReminderSender

    path = str(tmp_path / "broker-reminder.db")
    db.init_db(path)
    monkeypatch.setattr(config, "DB_PATH", path)
    bot = RecordingBot(NetworkError("down"))
    sender = ReminderSender(bot)
    first = dt.datetime(2026, 11, 20, 12, 0, tzinfo=vntime.VN_TZ)
    assert asyncio.run(sender.send("viewing_pre", 88, [("v1", "w")], "remind",
                                   max_attempts=3, now=first)) == "failed"
    assert asyncio.run(sender.send("viewing_pre", 88, [("v1", "w")], "remind",
                                   max_attempts=3, now=first + dt.timedelta(seconds=29))) == "duplicate"
    assert asyncio.run(sender.send("viewing_pre", 88, [("v1", "w")], "remind",
                                   max_attempts=3, now=first + dt.timedelta(seconds=30))) == "failed"
    row = _row(path, "SELECT * FROM reminder_log WHERE kind='viewing_pre' AND ref_id='v1'")
    assert row["attempts"] == 0 and row["transient_attempts"] == 2
    assert row["status"] == "failed" and len(bot.calls) == 2


def _update(chat_id, age_minutes, lang="en"):
    now = dt.datetime(2026, 11, 20, 12, 0, tzinfo=dt.timezone.utc)
    chat = SimpleNamespace(id=chat_id, type="private")
    message = SimpleNamespace(date=now - dt.timedelta(minutes=age_minutes))
    user = SimpleNamespace(id=chat_id, is_bot=False, language_code=lang)
    return now, SimpleNamespace(message=message, effective_message=message, effective_chat=chat,
                                effective_user=user, callback_query=None)


def test_renter_update_eleven_minutes_old_apologises_once_per_thirty_minutes(
        tmp_path, monkeypatch):
    """renter_text.py late_reply_apology: exact English source copy, exact recipient, one claim."""
    from core import config
    from renter import feat_renter, renter_text

    path = str(tmp_path / "late-renter.db")
    db.init_db(path)
    renter.migrate(path)
    monkeypatch.setattr(config, "DB_PATH", path)
    now, update = _update(771121, 11, "en")
    monkeypatch.setattr(vntime, "now", lambda: now.astimezone(vntime.VN_TZ))
    bot = RecordingBot()
    ctx = SimpleNamespace(bot=bot)
    asyncio.run(feat_renter.apologize_for_late_update(update, ctx))
    asyncio.run(feat_renter.apologize_for_late_update(update, ctx))
    # renter/renter_text.py:2636 is the approved English source copy; the handler targets effective_chat.id.
    assert bot.calls == [(771121, renter_text.get("late_reply_apology", "en"), {})]
    assert bot.calls[0][1] == "Sorry for the late reply."


def test_renter_update_five_minutes_old_has_no_apology(tmp_path, monkeypatch):
    from core import config
    from renter import feat_renter

    path = str(tmp_path / "fresh-renter.db")
    db.init_db(path)
    renter.migrate(path)
    monkeypatch.setattr(config, "DB_PATH", path)
    now, update = _update(771122, 5, "vi")
    monkeypatch.setattr(vntime, "now", lambda: now.astimezone(vntime.VN_TZ))
    bot = RecordingBot()
    asyncio.run(feat_renter.apologize_for_late_update(update, SimpleNamespace(bot=bot)))
    assert bot.calls == []


def test_broker_update_eleven_minutes_old_apologises_once_and_fresh_update_does_not(
        tmp_path, monkeypatch):
    """bot.py broker copy follows its persisted pronoun rule; exact recipient and text."""
    import bot as broker_bot
    from core import config
    from db import brokers

    path = str(tmp_path / "late-broker.db")
    db.init_db(path)
    monkeypatch.setattr(config, "DB_PATH", path)
    brokers.get_or_create_broker(881121, path=path)
    brokers.update_broker(881121, path=path, pronoun="anh")
    now, late = _update(881121, 11, "vi")
    _now2, fresh = _update(881121, 5, "vi")
    monkeypatch.setattr(vntime, "now", lambda: now.astimezone(vntime.VN_TZ))
    bot = RecordingBot()
    ctx = SimpleNamespace(bot=bot)
    asyncio.run(broker_bot.apologize_for_late_update(late, ctx))
    asyncio.run(broker_bot.apologize_for_late_update(late, ctx))
    asyncio.run(broker_bot.apologize_for_late_update(fresh, ctx))
    # bot.py:183 formats the persisted broker pronoun and sends to effective_chat.id.
    assert bot.calls == [(881121, "Xin lỗi anh, em trả lời muộn ạ.", {})]


def test_renter_late_apology_has_five_distinct_localized_copies():
    from renter import renter_text

    copies = [renter_text.get("late_reply_apology", lang) for lang in ("en", "vi", "ru", "zh", "ko")]
    # renter/renter_text.py:2636 defines English as the standard copy.
    assert copies[0] == "Sorry for the late reply."
    assert len(set(copies)) == 5 and all(copies)


def test_button_tap_on_old_message_does_not_apologise(tmp_path, monkeypatch):
    """A callback tap has update.message None; the old message date it carries must not trigger the apology."""
    from core import config
    from renter import feat_renter

    path = str(tmp_path / "tap.db")
    db.init_db(path)
    renter.migrate(path)
    monkeypatch.setattr(config, "DB_PATH", path)
    now, update = _update(771123, 30, "en")
    update.message = None
    monkeypatch.setattr(vntime, "now", lambda: now.astimezone(vntime.VN_TZ))
    bot = RecordingBot()
    asyncio.run(feat_renter.apologize_for_late_update(update, SimpleNamespace(bot=bot)))
    assert bot.calls == []
