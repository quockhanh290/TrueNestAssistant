"""OUTBOXDROP (02/12): a web->bot row that cannot be delivered is never dropped silently.
Unknown kind -> one ops signal per kind per day; Forbidden / chat gone -> broker flagged, one ops signal, later rows
skipped, flag cleared when the broker writes again; transient errors keep their retry and set no flag."""
import asyncio
import json
import os
import tempfile
from contextlib import closing
from types import SimpleNamespace

import pytest
from telegram.error import BadRequest, Forbidden, RetryAfter, TimedOut

from core import config

BROKER = 991301
OTHER = 991302
T0 = 2_000_000_000.0


@pytest.fixture
def env(monkeypatch):
    path = os.path.join(tempfile.mkdtemp(), "db.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "WEBAPP_URL", "https://x.example")
    import db
    db.init_db()
    db.get_or_create_broker(BROKER, "od1", "OD One")
    db.get_or_create_broker(OTHER, "od2", "OD Two")
    clock = {"t": T0}
    from db import notify, send_queue
    monkeypatch.setattr(notify, "_now", lambda: clock["t"])
    monkeypatch.setattr(db.core, "_now", lambda: clock["t"])
    monkeypatch.setattr(send_queue, "_now", lambda: clock["t"])
    from account import ops_act
    monkeypatch.setattr(ops_act, "MODULES", ("account.ops_signals_outbox",))
    return SimpleNamespace(db=db, clock=clock, path=path)


class Bot:
    def __init__(self):
        self.sent, self.fail = [], {}

    async def send_message(self, **kwargs):
        exc = self.fail.get(kwargs["chat_id"])
        if exc:
            raise exc
        self.sent.append(kwargs)


def _tick(bot):
    from broker_clients import feat_match
    asyncio.run(feat_match.send_outbox_notifications(SimpleNamespace(bot=bot)))


def _scan(env):
    from account import ops_act
    sent = []
    ops_act.scan(now=env.clock["t"], path=env.path, send=lambda text, buttons: sent.append((text, buttons)) or True)
    return sent


def _row(env, nid):
    with closing(env.db.core.connect()) as conn:
        return dict(conn.execute("SELECT * FROM outbox_notifications WHERE id=?", (nid,)).fetchone())


def test_unknown_kind_raises_one_ops_signal_and_a_repeat_the_same_day_none(env):
    env.db.queue_notification("zzz_new_kind", None, {"broker_id": BROKER})
    _tick(Bot())
    sent = _scan(env)
    assert len(sent) == 1
    text, buttons = sent[0]
    assert "zzz_new_kind" in text and "Nên làm" in text
    # OPSLOG 06/12: the first row is the «Xem chi tiết» row; the task button must still be there
    assert ("Xem log" in [label for row in buttons for label, _ in row]), "every ops notice carries a task button"
    assert [label for label, _ in buttons[0]] == ["Xem chi tiết"] and len(buttons) >= 2
    env.clock["t"] += 3600
    env.db.queue_notification("zzz_new_kind", None, {"broker_id": BROKER})
    _tick(Bot())
    assert _scan(env) == [], "same kind, same day: no second signal"
    env.db.queue_notification("zzz_other_kind", None, {})
    _tick(Bot())
    assert len(_scan(env)) == 1, "another kind is its own signal"


def test_unknown_kind_signal_returns_the_next_day(env):
    env.db.queue_notification("zzz_new_kind", None, {})
    _tick(Bot())
    assert len(_scan(env)) == 1
    env.clock["t"] += 86400 * 1
    env.db.queue_notification("zzz_new_kind", None, {})
    _tick(Bot())
    assert len(_scan(env)) == 1


def test_forbidden_flags_the_broker_signals_once_and_skips_the_next_row(env):
    first = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "one"})
    bot = Bot()
    bot.fail[BROKER] = Forbidden("bot was blocked by the user")
    _tick(bot)
    assert env.db.outbox_block.is_blocked(BROKER)
    assert not env.db.outbox_block.is_blocked(OTHER)
    assert "Forbidden" in json.loads(_row(env, first)["payload"])["_dropped"]
    sent = _scan(env)
    assert len(sent) == 1 and "OD One" in sent[0][0] and "/start" in sent[0][0]
    bot.fail.clear()
    second = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "two"})
    other = env.db.queue_notification("broker_text", None, {"broker_id": OTHER, "text": "three"})
    _tick(bot)
    assert [m["text"] for m in bot.sent] == ["three"], "the flagged broker gets nothing, others are untouched"
    row = _row(env, second)
    assert row["sent_at"] is not None and json.loads(row["payload"])["_dropped"] == "broker_blocked_bot"
    assert _row(env, other)["sent_at"] is not None
    assert _scan(env) == [], "one signal while the flag stands"


def test_chat_not_found_flags_too_but_other_bad_requests_do_not(env):
    env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "x"})
    env.db.queue_notification("broker_text", None, {"broker_id": OTHER, "text": "y"})
    bot = Bot()
    bot.fail[BROKER] = BadRequest("Chat not found")
    bot.fail[OTHER] = BadRequest("Can't parse entities")
    _tick(bot)
    assert env.db.outbox_block.is_blocked(BROKER)
    assert not env.db.outbox_block.is_blocked(OTHER)


def test_a_broker_message_clears_the_flag_and_the_signal_ends(env):
    env.db.outbox_block.mark_blocked(BROKER, "Forbidden")
    assert len(_scan(env)) == 1
    import bot as bot_module
    user = SimpleNamespace(id=BROKER, is_bot=False)
    chat = SimpleNamespace(type="private", id=BROKER)
    block_update = SimpleNamespace(effective_user=user, effective_chat=chat, message=None, callback_query=None,
                                   my_chat_member=object())
    asyncio.run(bot_module.record_last_seen(block_update, None))
    assert env.db.outbox_block.is_blocked(BROKER), "the block event itself must not clear the flag"
    update = SimpleNamespace(effective_user=user, effective_chat=chat, message=object(), callback_query=None)
    asyncio.run(bot_module.record_last_seen(update, None))
    assert not env.db.outbox_block.is_blocked(BROKER)
    bot = Bot()
    env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "again"})
    _tick(bot)
    assert [m["text"] for m in bot.sent] == ["again"]


@pytest.mark.parametrize("exc", [RetryAfter(30), TimedOut("network")])
def test_retryable_errors_still_retry_and_set_no_flag(env, exc):
    nid = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "hello"})
    bot = Bot()
    bot.fail[BROKER] = exc
    _tick(bot)
    row = _row(env, nid)
    assert row["sent_at"] is None and json.loads(row["payload"])["_attempts"] == 1
    assert not env.db.outbox_block.is_blocked(BROKER)
    assert _scan(env) == []


def test_send_queue_forbidden_flags_the_broker_and_skips_the_next_row(env):
    from db import send_queue
    send_queue.enqueue("renter_home_reply", "rr:a", BROKER, {"text": "a"}, now=T0, path=env.path)
    calls = []

    async def sender(chat_id, payload):
        calls.append(chat_id)
        raise Forbidden("bot was blocked by the user")
    asyncio.run(send_queue.send_due(sender, now=T0, path=env.path))
    assert calls == [BROKER] and env.db.outbox_block.is_blocked(BROKER)
    send_queue.enqueue("renter_home_reply", "rr:b", BROKER, {"text": "b"}, now=T0 + 5, path=env.path)
    asyncio.run(send_queue.send_due(sender, now=T0 + 5, path=env.path))
    assert calls == [BROKER], "the flagged broker is not tried again"
    with closing(env.db.core.connect()) as conn:
        status = conn.execute("SELECT status FROM send_queue WHERE request_id='rr:b'").fetchone()[0]
    assert status == "failed"
    assert len(_scan(env)) == 1


def test_a_flagged_broker_does_not_stop_admin_notices_or_referral_steps(env, monkeypatch):
    env.db.outbox_block.mark_blocked(BROKER, "Forbidden")
    nid = env.db.queue_notification("premium_request", None, {"broker_id": BROKER, "tier": "premium",
                                                              "request_id": "r1", "broker_name": "OD One"})
    ref = env.db.queue_notification("referral_check", None, {"broker_id": BROKER})
    from tgkit import admin_notify
    from account import feat_referral
    monkeypatch.setattr(admin_notify, "admin_id", lambda: 777)
    admin_sent, checked = [], []

    async def fake_send(text, **kw):
        admin_sent.append(text)
    monkeypatch.setattr(admin_notify, "send", fake_send)

    async def fake_check(ctx, broker_id):
        checked.append(broker_id)
    monkeypatch.setattr(feat_referral, "on_listing_submitted", fake_check)
    _tick(Bot())
    assert len(admin_sent) == 1 and "/approve" in admin_sent[0]
    assert checked == [BROKER]
    for n in (nid, ref):
        assert "_dropped" not in json.loads(_row(env, n)["payload"])
