"""FLOWFIX-B (Khanh 29/11): outbox retry for transient errors (F9), unknown kind marked (F10),
broker-bot texts that carry a button to the right Mini App screen (F4, F5)."""
import asyncio
import json
import logging
import os
import tempfile
from contextlib import closing
from types import SimpleNamespace

import pytest
from telegram.error import Forbidden, TimedOut

from core import config

BROKER = 991201
CLIENT_ID = "c-flowfixb-1"
BASE = "https://x.example"


@pytest.fixture
def env(monkeypatch):
    path = os.path.join(tempfile.mkdtemp(), "db.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    import db
    db.init_db()
    db.get_or_create_broker(BROKER, "ffb", "FFB")
    clock = {"t": 2_000_000_000.0}
    from db import notify
    monkeypatch.setattr(notify, "_now", lambda: clock["t"])
    monkeypatch.setattr(db.core, "_now", lambda: clock["t"])
    from db import send_queue
    monkeypatch.setattr(send_queue, "_now", lambda: clock["t"])      # imported by name: send_due reads its own copy
    return SimpleNamespace(db=db, clock=clock, path=path)


class Bot:
    """Fake Telegram bot: ``fail[chat_id]`` is an exception raised on every send to that chat."""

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


def _row(env, nid):
    with closing(env.db.core.connect()) as conn:
        return dict(conn.execute("SELECT * FROM outbox_notifications WHERE id=?", (nid,)).fetchone())


def _rows(env, ntype):
    with closing(env.db.core.connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM outbox_notifications WHERE ntype=? ORDER BY created_at, id", (ntype,))]


# ---------------------------------------------------------------- F9
def test_transient_error_keeps_the_row_and_next_tick_delivers(env):
    nid = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "hello"})
    bot = Bot()
    bot.fail[BROKER] = TimedOut("network down")
    _tick(bot)
    row = _row(env, nid)
    assert row["sent_at"] is None, "a network error must not mark the row done"
    assert json.loads(row["payload"])["_attempts"] == 1
    assert row["not_before"] > env.clock["t"]
    bot.fail.clear()
    _tick(bot)                                    # backoff not over yet: nothing sent
    assert bot.sent == []
    env.clock["t"] += 700
    _tick(bot)
    assert [(m["chat_id"], m["text"]) for m in bot.sent] == [(BROKER, "hello")]
    assert _row(env, nid)["sent_at"] is not None


def test_permanent_error_drops_the_row_with_a_reason_and_log(env, caplog):
    nid = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "hello"})
    bot = Bot()
    bot.fail[BROKER] = Forbidden("bot was blocked by the user")
    with caplog.at_level(logging.WARNING):
        _tick(bot)
    row = _row(env, nid)
    assert row["sent_at"] is not None
    assert json.loads(row["payload"])["_dropped"].startswith("Forbidden")
    assert any("failed (dropped)" in r.getMessage() for r in caplog.records)
    bot.fail.clear()
    env.clock["t"] += 5000
    _tick(bot)
    assert bot.sent == []


def test_transient_error_gives_up_after_the_cap(env):
    from db import notify
    nid = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "hello"})
    bot = Bot()
    bot.fail[BROKER] = TimedOut("still down")
    for _ in range(notify.OUTBOX_MAX_ATTEMPTS + 2):
        _tick(bot)
        env.clock["t"] += 700
    row = _row(env, nid)
    assert row["sent_at"] is not None, "the cap must end the retries"
    assert "_dropped" in json.loads(row["payload"])
    assert bot.sent == []


def test_booking_created_hand_over_failure_uses_the_same_counted_retry(env, monkeypatch):
    from db import send_queue
    nid = env.db.queue_notification("booking_created", None, {"broker_id": BROKER, "booking_id": "b1"})

    def boom(*a, **k):
        raise TimedOut("db busy")
    monkeypatch.setattr(send_queue, "enqueue", boom)
    _tick(Bot())
    row = _row(env, nid)
    assert row["sent_at"] is None and row["not_before"] > env.clock["t"]
    assert json.loads(row["payload"])["_attempts"] == 1


def test_classify_send_error():
    from db import notify
    from telegram.error import BadRequest, NetworkError, RetryAfter
    assert notify.classify_send_error(TimedOut("x")) == "transient"
    assert notify.classify_send_error(NetworkError("x")) == "transient"
    assert notify.classify_send_error(RetryAfter(3)) == "transient"
    assert notify.classify_send_error(ConnectionError("x")) == "transient"
    assert notify.classify_send_error(Exception("HTTP 502 Bad Gateway")) == "transient"
    assert notify.classify_send_error(Forbidden("blocked")) == "permanent"
    assert notify.classify_send_error(BadRequest("Chat not found")) == "permanent"     # BadRequest is a NetworkError
    assert notify.classify_send_error(KeyError("text")) == "permanent"
    assert notify.outbox_backoff_seconds(1, RetryAfter(40)) == 40


def _match_close_row(env, brokers):
    notices = [{"kind": "closed", "broker_id": b, "request_id": "mr:77", "summary": "s",
                "text_vi": "closed for %s" % b, "reason": "closed"} for b in brokers]
    for b in brokers:
        env.db.get_or_create_broker(b, "mc%s" % b, "MC%s" % b)
    return env.db.queue_notification("match_close", "mr:77", {"notices": notices})


def test_match_close_one_failed_notice_does_not_cost_the_next_ones(env):
    a, b, c = BROKER + 1, BROKER + 2, BROKER + 3
    nid = _match_close_row(env, [a, b, c])
    bot = Bot()
    bot.fail[a] = TimedOut("net")
    _tick(bot)
    assert [m["chat_id"] for m in bot.sent] == [b, c]
    # F5: every notice opens the request in the Mini App
    button = bot.sent[0]["reply_markup"].inline_keyboard[0][0]
    assert button.web_app.url == BASE + "/v3/xbroker/mr:77"
    assert _row(env, nid)["sent_at"] is not None
    again = [r for r in _rows(env, "match_close") if r["id"] != nid]
    assert len(again) == 1 and again[0]["sent_at"] is None
    payload = json.loads(again[0]["payload"])
    assert [n["broker_id"] for n in payload["notices"]] == [a] and payload["_attempts"] == 1
    bot.fail.clear()
    env.clock["t"] += 700
    _tick(bot)
    assert [m["chat_id"] for m in bot.sent] == [b, c, a]


def test_match_close_permanent_failure_is_not_requeued(env):
    a, b = BROKER + 1, BROKER + 2
    nid = _match_close_row(env, [a, b])
    bot = Bot()
    bot.fail[a] = Forbidden("blocked")
    _tick(bot)
    assert [m["chat_id"] for m in bot.sent] == [b]
    assert [r["id"] for r in _rows(env, "match_close")] == [nid]


# ---------------------------------------------------------------- F10
def test_unknown_kind_is_logged_once_marked_and_does_not_starve_the_next(env, caplog):
    unknown = env.db.queue_notification("zz_never_heard_of_it", None, {})
    known = env.db.queue_notification("broker_text", None, {"broker_id": BROKER, "text": "after"})
    bot = Bot()
    with caplog.at_level(logging.ERROR):
        _tick(bot)
        _tick(bot)
    errors = [r for r in caplog.records if "unknown kind" in r.getMessage()]
    assert len(errors) == 1, "the unknown kind is read once, not on every tick"
    row = _row(env, unknown)
    assert row["sent_at"] is not None
    assert json.loads(row["payload"])["_dropped"] == "unknown_kind:zz_never_heard_of_it"
    assert [m["text"] for m in bot.sent] == ["after"] and _row(env, known)["sent_at"] is not None


# ---------------------------------------------------------------- F4 / F5 (send_queue lane)
def _send(env, kind, payload, request_id="rr:ffb"):
    from db import send_queue
    from renter import feat_renter_dispatch as dispatch
    env.clock["t"] += 5                           # send_due paces one message per broker per second
    assert send_queue.enqueue(kind, request_id, BROKER, payload, now=env.clock["t"])
    bot = Bot()
    asyncio.run(dispatch.send_tick(SimpleNamespace(bot=bot)))
    assert len(bot.sent) == 1, bot.sent
    return bot.sent[0]


def _buttons(msg):
    return [(b.text, b.web_app.url) for row in msg["reply_markup"].inline_keyboard for b in row]


def test_debrief_summary_opens_the_client_and_the_result_screen(env):
    msg = _send(env, "renter_debrief_summary",
                {"text": "summary", "viewing_id": "v-1", "client_id": CLIENT_ID})
    assert msg["text"] == "summary"
    assert _buttons(msg) == [("\U0001F440 Xem khách", BASE + "/v3/clients/" + CLIENT_ID),
                             ("\U0001F4F1 Mở trong app", BASE + "/v3/viewings/v-1/outcome")]


def test_debrief_summary_without_a_client_keeps_the_result_button_only(env):
    msg = _send(env, "renter_debrief_summary", {"text": "summary", "viewing_id": "v-1", "client_id": None})
    assert _buttons(msg) == [("\U0001F4F1 Mở trong app", BASE + "/v3/viewings/v-1/outcome")]


def test_debrief_summary_old_row_without_ids_has_no_button(env):
    msg = _send(env, "renter_debrief_summary", {"text": "summary"})
    assert msg["reply_markup"] is None


LIST_URL = BASE + "/v3/viewings"
LIST_LABEL = "Mở lịch xem trong app"


@pytest.mark.parametrize("kind,payload", [
    ("renter_request_ended", {"name": "An", "status": "closed"}),
    ("renter_viewing_cancelled", {"slot_at": 2_000_100_000.0, "revoked": False}),
    ("renter_viewing_cancelled", {"slot_at": 2_000_100_000.0, "closed": True, "name": "An",
                                  "slots": [2_000_100_000.0]}),
    ("renter_viewing_closed", {"titles": ["Căn A"]}),
])
def test_text_only_notices_open_the_viewings_screen(env, kind, payload):
    msg = _send(env, kind, payload)
    assert _buttons(msg) == [(LIST_LABEL, LIST_URL)]


def test_s12_cancel_text_still_names_no_reason(env):
    msg = _send(env, "renter_viewing_cancelled", {"slot_at": 2_000_100_000.0, "revoked": False})
    from renter import renter_text
    # renter/renter_text.py BROKER_VIEWING_TEXT["cancelled"]: the time only, never a reason
    at = msg["text"].split("lúc ")[1].split(" đã")[0]
    assert msg["text"] == renter_text.broker_viewing_text("cancelled", BROKER, at=at)


def _booking(env, viewing_id):
    with closing(env.db.core.connect()) as conn:
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(share_bookings)")}
        values = {"id": "sb1", "broker_id": BROKER, "viewing_id": viewing_id, "name": "Khach",
                  "created_at": env.clock["t"]}
        for name, info in cols.items():            # any other NOT NULL column without a default gets a filler
            if name not in values and info[3] and info[4] is None:
                values[name] = 0 if "REAL" in (info[2] or "") or "INT" in (info[2] or "") else "x"
        use = [c for c in cols if c in values]
        conn.execute("INSERT INTO share_bookings (%s) VALUES (%s)" % (",".join(use), ",".join("?" * len(use))),
                     [values[c] for c in use])
        conn.commit()


def test_share_booking_cancelled_and_expired_open_that_viewing(env):
    _booking(env, "v-9")
    cancelled = _send(env, "share_booking_cancelled",
                      {"booking_id": "sb1", "slot_at": 2_000_100_000.0, "revoked": False}, request_id="sb1")
    assert _buttons(cancelled) == [("\U0001F4F1 Mở buổi xem trong app", BASE + "/v3/viewings/v-9")]
    expired = _send(env, "share_booking_expired", {"booking_id": "sb1"}, request_id="sb1x")
    assert _buttons(expired) == [("\U0001F4F1 Mở buổi xem trong app", BASE + "/v3/viewings/v-9")]


def test_v2_falls_back_to_the_viewings_list(env, monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v2")
    _booking(env, "v-9")
    msg = _send(env, "share_booking_cancelled",
                {"booking_id": "sb1", "slot_at": 2_000_100_000.0}, request_id="sb1")
    assert _buttons(msg) == [(LIST_LABEL, BASE + "/v2/viewings")]
    summary = _send(env, "renter_debrief_summary", {"text": "s", "viewing_id": "v-1", "client_id": CLIENT_ID})
    assert _buttons(summary) == [("\U0001F440 Xem khách", BASE + "/v2/clients/" + CLIENT_ID)]


def test_summary_queue_row_carries_viewing_and_client_ids(env):
    """F4 producer side: _broker_summary stores the ids the sender needs."""
    from renter import renter_debrief
    from db import renter
    renter.migrate()
    now = env.clock["t"]
    with closing(env.db.core.connect()) as conn:
        conn.execute("INSERT INTO viewings (id, broker_id, client_id, client_name, scheduled_at, created_at,"
                     " updated_at) VALUES ('v-1', ?, ?, 'An', ?, ?, ?)", (BROKER, CLIENT_ID, now, now, now))
        conn.execute("INSERT INTO tg_listings (id, broker_id, parsed, created_at, updated_at)"
                     " VALUES ('tg:l1', ?, '{}', ?, ?)", (BROKER, now, now))
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(renter_requests)")}
        values = {"id": "rr:ffb", "name": "An Nguyen", "status": "chosen", "created_at": now, "updated_at": now}
        for name, info in cols.items():
            if name not in values and info[3] and info[4] is None:
                values[name] = 0 if "REAL" in (info[2] or "") or "INT" in (info[2] or "") else "x"
        use = [c for c in cols if c in values]
        conn.execute("INSERT INTO renter_requests (%s) VALUES (%s)" % (",".join(use), ",".join("?" * len(use))),
                     [values[c] for c in use])
        conn.execute("INSERT INTO renter_shortlist (request_id, broker_id, listing_id, created_at)"
                     " VALUES ('rr:ffb', ?, 'tg:l1', ?)", (BROKER, now))
        renter_debrief._broker_summary(conn, {"id": "rr:ffb", "name": "An Nguyen"}, "v-1", BROKER, now, now=now)
        conn.commit()
        row = conn.execute("SELECT payload FROM send_queue WHERE kind='renter_debrief_summary'").fetchone()
    payload = json.loads(row[0])
    assert payload["viewing_id"] == "v-1" and payload["client_id"] == CLIENT_ID and payload["text"]
