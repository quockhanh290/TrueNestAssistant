"""PILOTLOG 06/12 (Khanh): which trial broker hit which error at which step, and what Daisy answered him.

Every source writes pilot_errors with the right broker_id (bot on_error, webapp answer, AI ledger, outbox drop);
a failing log write never breaks the main flow; rows older than 30 days are purged by the daily job; the bot
reply log goes through the Bot API transport (one point); the admin detail API returns the last 20 of each;
scripts/pilot_log.py prints one merged timeline in Vietnam time, oldest first, reading the DB read-only.
Each test has its own SQLite file (adminbrokers_harness.World / the outboxdrop env point config.DB_PATH at it)."""
import asyncio
import importlib.util
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_AB = _HERE / "acceptance" / "adminbrokers"
if str(_AB) not in sys.path:
    sys.path.insert(0, str(_AB))

from adminbrokers_harness import ADMIN, OTHER, app, world  # noqa: E402,F401

from db import pilot_log  # noqa: E402

M = 9201
TOKEN_LIKE = "123456789:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
pytestmark = pytest.mark.timeout(120)


def rows(path, table="pilot_errors"):
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in conn.execute("SELECT * FROM %s ORDER BY id" % table)]
        except sqlite3.OperationalError:
            return []


def broken_insert(*a, **k):
    raise sqlite3.OperationalError("disk I/O error")


# ---------------------------------------------------------------- bot: on_error
class FakeBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))


async def _answer():
    return True


def _cb_update(data, uid=M, update_id=77):
    return SimpleNamespace(update_id=update_id, callback_query=SimpleNamespace(data=data, answer=_answer),
                           effective_chat=SimpleNamespace(id=uid, type="private"),
                           effective_user=SimpleNamespace(id=uid), effective_message=None)


def _msg_update(uid=M, **msg):
    m = dict(text=None, forward_origin=None)
    m.update(msg)
    return SimpleNamespace(update_id=78, callback_query=None, effective_chat=SimpleNamespace(id=uid, type="private"),
                           effective_user=SimpleNamespace(id=uid), effective_message=SimpleNamespace(**m))


def _on_error(update, err):
    import bot
    fb = FakeBot()
    asyncio.run(bot.on_error(update, SimpleNamespace(error=err, bot=fb)))
    return fb


def test_bot_error_on_a_button_records_broker_step_kind_and_hides_token(world):
    world.broker(M, "Thử Lỗi")
    fb = _on_error(_cb_update("dup:update:9"), RuntimeError("boom " + TOKEN_LIKE))
    got = rows(world.path)
    assert len(got) == 1, got
    r = got[0]
    # bot.py on_error -> pilot_log.record_error("bot", broker_id=effective_user.id, step=update_step, kind=type name)
    assert (r["source"], r["broker_id"], r["step"], r["kind"], r["update_id"]) == ("bot", M, "nút dup", "RuntimeError", 77)
    assert TOKEN_LIKE not in r["detail"] and r["detail"].startswith("boom ***")
    assert [c for c, _ in fb.sent] == [M], "the broker still gets the apology"


@pytest.mark.parametrize("msg,step", [
    (dict(text="/macdinh@daisy_bot x"), "lệnh /macdinh"),
    (dict(text="Căn 2PN Hải Châu 8tr"), "tin chữ"),
    (dict(photo=[1], forward_origin=object()), "tin chuyển tiếp photo"),
], ids=["command", "text", "forwarded-photo"])
def test_bot_error_step_is_command_or_message_type(world, msg, step):
    world.broker(M, "Thử Lỗi")
    _on_error(_msg_update(**msg), ValueError("x"))
    assert [(r["broker_id"], r["step"]) for r in rows(world.path)] == [(M, step)]


def test_bot_error_log_failure_keeps_the_apology(world, monkeypatch):
    world.broker(M, "Thử Lỗi")
    monkeypatch.setattr(pilot_log, "_insert", broken_insert)
    import bot
    fb = _on_error(_cb_update("lst:1"), RuntimeError("boom"))
    assert fb.sent and fb.sent[0][0] == M and fb.sent[0][1].startswith("Em gặp trục trặc"), fb.sent  # bot.py ERROR_REPLY
    assert bot.ERROR_REPLY.startswith("Em gặp trục trặc")
    assert rows(world.path) == []


def test_not_modified_is_not_an_error(world):
    from telegram.error import BadRequest
    world.broker(M, "Thử Lỗi")
    _on_error(_cb_update("lst:1"), BadRequest("Message is not modified"))
    assert rows(world.path) == []


# ---------------------------------------------------------------- webapp: one answer point (_send)
def test_webapp_403_of_a_signed_in_broker_is_recorded(app):
    status, data, _ = app.get("/api/admin/pilot", uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin"
    got = rows(app.world.path)
    assert [(r["source"], r["broker_id"], r["step"], r["kind"], r["detail"]) for r in got] == \
        [("webapp", OTHER, "GET /api/admin/pilot", "403", "not_admin")]


def test_webapp_401_and_404_are_not_recorded(app):
    assert app.call("GET", "/api/admin/pilot")[0] == 401
    assert app.get("/api/admin/pilot/%d" % OTHER)[0] == 404
    assert rows(app.world.path) == []


def test_webapp_500_records_exception_and_broker(app, monkeypatch):
    from core import pilot_progress

    def boom(*a, **k):
        raise RuntimeError("kaput")
    monkeypatch.setattr(pilot_progress, "progress", boom)     # webapp/api_admin.py get_pilot_api calls it
    status, data, _ = app.get("/api/admin/pilot", uid=ADMIN)
    assert status == 500 and data == {"error": "server_error"}
    got = rows(app.world.path)
    assert [(r["broker_id"], r["kind"], r["detail"]) for r in got] == [(ADMIN, "500", "RuntimeError: kaput")]


def test_webapp_log_failure_keeps_the_answer(app, monkeypatch):
    monkeypatch.setattr(pilot_log, "_insert", broken_insert)
    status, data, _ = app.get("/api/admin/pilot", uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin"


def test_webapp_rule():
    assert pilot_log.webapp_should_record(500, None) is True
    assert pilot_log.webapp_should_record(400, M) is True
    assert pilot_log.webapp_should_record(400, None) is False
    assert pilot_log.webapp_should_record(401, M) is False and pilot_log.webapp_should_record(404, M) is False
    assert pilot_log.webapp_should_record(200, M) is False


# ---------------------------------------------------------------- AI
def test_ai_failure_for_a_broker_is_recorded_and_not_for_others(world):
    from ai import ai_budget, ai_health
    with ai_budget.acting_as(M, "broker"):
        ai_health.failed("listing_ai", status=529)
    with ai_budget.acting_as(OTHER, "renter"):
        ai_health.failed("reply_ai", status=500)
    ai_health.failed("desc_ai", status=500)
    got = rows(world.path)
    # ai_health._BY_STATUS[529] = "overloaded_error"
    assert [(r["source"], r["broker_id"], r["step"], r["kind"], r["detail"]) for r in got] == \
        [("ai", M, "listing_ai", "overloaded_error", "status 529")]


def test_ai_cap_refusal_for_a_broker_is_recorded(world, monkeypatch):
    from ai import ai_budget
    monkeypatch.setattr(ai_budget, "_check", lambda conn, tid, role, day: "user")
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a: None)    # no Telegram notice in a test
    with ai_budget.acting_as(M, "broker"):
        assert ai_budget.reserve("line_ai") is None
    assert [(r["source"], r["broker_id"], r["step"], r["kind"]) for r in rows(world.path)] == \
        [("ai", M, "line_ai", "blocked_user")]


def test_ai_log_failure_keeps_the_block(world, monkeypatch):
    from ai import ai_budget
    monkeypatch.setattr(ai_budget, "_check", lambda conn, tid, role, day: "user")
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a: None)
    monkeypatch.setattr(pilot_log, "_insert", broken_insert)
    with ai_budget.acting_as(M, "broker"):
        assert ai_budget.reserve("line_ai") is None


# ---------------------------------------------------------------- outbox (real poller path)
from test_outboxdrop_02_12 import BROKER as OB_BROKER, Bot as OBBot, _tick, env  # noqa: E402,F401


def test_outbox_unknown_kind_records_its_broker(env):
    env.db.queue_notification("zzz_pilot_kind", None, {"broker_id": OB_BROKER})
    env.db.queue_notification("zzz_pilot_kind", None, {})
    _tick(OBBot())
    got = rows(env.path)
    assert [(r["source"], r["broker_id"], r["step"], r["kind"]) for r in got] == \
        [("outbox", OB_BROKER, "outbox zzz_pilot_kind", "unknown_kind"),
         ("outbox", None, "outbox zzz_pilot_kind", "unknown_kind")]
    with closing(sqlite3.connect(env.path)) as conn:
        assert conn.execute("SELECT n FROM outbox_drop_events WHERE kind='zzz_pilot_kind'").fetchone()[0] == 2


def test_outbox_log_failure_keeps_the_drop_event(env, monkeypatch):
    monkeypatch.setattr(pilot_log, "_insert", broken_insert)
    env.db.queue_notification("zzz_pilot_kind", None, {"broker_id": OB_BROKER})
    _tick(OBBot())
    with closing(sqlite3.connect(env.path)) as conn:
        assert conn.execute("SELECT n FROM outbox_drop_events WHERE kind='zzz_pilot_kind'").fetchone()[0] == 1


# ---------------------------------------------------------------- bot replies: one transport point
from telegram.request import BaseRequest  # noqa: E402


class FakeTransport(BaseRequest):
    """Answers like the Bot API; `refuse` endpoints answer 400."""

    def __init__(self, refuse=()):
        self.refuse = set(refuse)

    @property
    def read_timeout(self):
        return 5

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, **kw):
        endpoint = url.rsplit("/", 1)[-1]
        p = request_data.parameters if request_data else {}
        if endpoint in self.refuse:
            return 400, b'{"ok":false,"error_code":400,"description":"Bad Request: refused"}'
        if endpoint == "getMe":
            res = {"id": 1, "is_bot": True, "first_name": "Daisy", "username": "daisy_test_bot"}
        else:
            res = {"message_id": 5, "date": 0, "chat": {"id": int(p.get("chat_id", 0)), "type": "private"},
                   "text": p.get("text") or ""}
        return 200, json.dumps({"ok": True, "result": res}).encode()


def _app(transport):
    from telegram.ext import Application
    from tgkit import reply_log_request
    builder = Application.builder().token("1:" + "A" * 35).request(transport).get_updates_request(FakeTransport())
    reply_log_request.wrap_builder_request(builder)           # what bot.main does (bot.py, PILOTLOG)
    return builder.build()


def test_reply_log_records_sends_and_edits_in_private_chats_only(world):
    from telegram.error import BadRequest
    app_ = _app(FakeTransport(refuse={"sendPhoto"}))
    long_text = "Dài " + "x" * 1500

    async def go():
        async with app_.bot as b:
            await b.send_message(chat_id=M, text="<b>Chào</b> anh")
            await b.edit_message_text(chat_id=M, message_id=5, text="Đã lưu căn")
            await b.send_message(chat_id=-100123, text="nhóm")                       # a group: not a reply to a broker
            await b.send_message(chat_id=M, text="khách", business_connection_id="bc1")  # secretary: a customer's chat
            await b.send_message(chat_id=M, text=long_text)
            with pytest.raises(BadRequest):
                await b.send_photo(chat_id=M, photo="AgACAgIAAx", caption="không tới")
            await b.answer_callback_query("q1")
    asyncio.run(go())
    got = rows(world.path, "bot_reply_log")
    assert [(r["broker_id"], r["chat_id"], r["kind"], r["text"]) for r in got[:2]] == \
        [(M, M, "send", "<b>Chào</b> anh"), (M, M, "edit", "Đã lưu căn")]
    assert len(got) == 3 and got[2]["text"] == long_text[:1000] and len(got[2]["text"]) == 1000


def test_reply_log_failure_keeps_the_send(world, monkeypatch):
    monkeypatch.setattr(pilot_log, "_insert", broken_insert)
    app_ = _app(FakeTransport())

    async def go():
        async with app_.bot as b:
            return await b.send_message(chat_id=M, text="vẫn gửi")
    msg = asyncio.run(go())
    assert msg.message_id == 5 and msg.chat.id == M


def test_reply_rule_album_caption():
    hit = pilot_log.reply_from_request("sendMediaGroup", {"chat_id": M, "media": [{"caption": "Căn A"}, {}]})
    assert hit == (M, "send_album", "[2 ảnh] Căn A")
    assert pilot_log.reply_from_request("setMessageReaction", {"chat_id": M}) is None


# ---------------------------------------------------------------- 30-day purge (daily job of bot.py)
def test_daily_job_purges_rows_older_than_30_days(world):
    import bot
    now = time.time()
    for age in (31, 29):
        pilot_log.record_error("bot", broker_id=M, step="s%d" % age, at=now - age * 86400)
        pilot_log.record_reply(M, M, "send", "r%d" % age, at=now - age * 86400)
    asyncio.run(bot._purge_intake_events_job(None))
    assert [r["step"] for r in rows(world.path)] == ["s29"]
    assert [r["text"] for r in rows(world.path, "bot_reply_log")] == ["r29"]


def test_purge_boundary_exactly_30_days_stays(world):
    now = 2_000_000_000.0
    pilot_log.record_error("ai", broker_id=M, step="edge", at=now - 30 * 86400)
    pilot_log.record_error("ai", broker_id=M, step="old", at=now - 30 * 86400 - 1)
    assert pilot_log.purge(now=now) == (1, 0)
    assert [r["step"] for r in rows(world.path)] == ["edge"]


# ---------------------------------------------------------------- admin detail API
def _member(world, uid):
    from db import group_status
    group_status.record(uid, True, now=time.time() - 60, path=world.path)


def test_detail_api_returns_last_20_newest_first(app):
    app.world.broker(M, "Thử Lỗi")
    _member(app.world, M)
    t0 = time.time() - 3600
    for i in range(25):
        pilot_log.record_error("webapp", broker_id=M, step="GET /api/x%d" % i, kind="500", at=t0 + i)
        pilot_log.record_reply(M, M, "send", "câu %d" % i, at=t0 + i)
    pilot_log.record_error("bot", broker_id=OTHER, step="khác", at=t0 + 99)
    status, data, raw = app.get("/api/admin/pilot/%d" % M)
    assert status == 200, raw[:300]
    assert [e["step"] for e in data["errors"]] == ["GET /api/x%d" % i for i in range(24, 4, -1)]
    assert [r["text"] for r in data["replies"]][:2] == ["câu 24", "câu 23"] and len(data["replies"]) == 20


def test_detail_api_unreadable_part_is_null_not_500(app, monkeypatch):
    app.world.broker(M, "Thử Lỗi")
    _member(app.world, M)

    def bad(*a, **k):
        raise sqlite3.DatabaseError("database disk image is malformed")
    monkeypatch.setattr(pilot_log, "recent_errors", bad)
    status, data, _ = app.get("/api/admin/pilot/%d" % M)
    assert status == 200 and data["errors"] is None and data["replies"] == []


# ---------------------------------------------------------------- scripts/pilot_log.py
def _script():
    spec = importlib.util.spec_from_file_location("pilot_log_script", _HERE.parent / "scripts" / "pilot_log.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_prints_merged_timeline_in_vietnam_time(world, capsys):
    import db
    # 2026-12-06 20:30:00 UTC = 07/12 03:30:00 in Vietnam: the host date (06/12 UTC) differs from the VN date.
    t = 1796589000.0
    db.record_intake_event(broker_id=M, kind="text", chat_id=M, update_id=501, message_id=1, received_at=t,
                           text="Căn 2PN 8tr")
    pilot_log.record_reply(M, M, "send", "Em đã đọc bài", at=t)                    # same second: after the broker
    pilot_log.record_error("ai", broker_id=M, step="listing_ai", kind="overloaded_error", at=t)   # then the error
    db.record_intake_event(broker_id=M, kind="callback", chat_id=M, update_id=502, received_at=t + 5,
                           callback_data="dup:update:9")
    pilot_log.record_reply(M, M, "edit", "Đã cập nhật", at=t + 6)
    pilot_log.record_error("bot", broker_id=OTHER, step="nút x", at=t + 2)           # another broker: not shown
    db.record_intake_event(broker_id=M, kind="text", chat_id=M, update_id=500, received_at=t - 7200, text="cũ")
    mod = _script()
    assert mod.main(["--broker", str(M), "--since", "2026-12-07 03:00", "--db", world.path]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("Môi giới %d từ 07/12 03:00:00" % M), out[0]
    body = out[1:]
    assert [line[:14] for line in body] == ["07/12 03:30:00"] * 3 + ["07/12 03:30:05", "07/12 03:30:06"], body
    assert [line[16:19] for line in body] == ["MG ", "BOT", "LOI", "MG ", "BOT"], body
    assert body[0].endswith("| Căn 2PN 8tr") and body[3].endswith("| dup:update:9") and "ai · listing_ai" in body[2]


def test_script_reads_without_writing(world, tmp_path, capsys):
    path = str(tmp_path / "ro.db")
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE intake_events (id INTEGER PRIMARY KEY, broker_id INTEGER, received_at REAL,"
                     " kind TEXT, text TEXT, caption TEXT, callback_data TEXT, door TEXT, status TEXT)")
        conn.execute("INSERT INTO intake_events (broker_id, received_at, kind, text) VALUES (?, ?, 'text', 'xin chào')",
                     (M, time.time() - 60))
        conn.commit()
    mod = _script()
    assert mod.main(["--broker", str(M), "--since", "1", "--db", path]) == 0
    out = capsys.readouterr().out
    assert "MG   text  | xin chào" in out
    with closing(sqlite3.connect(path)) as conn:
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert names == {"intake_events"}, "mode=ro: no table created"
    with closing(mod.open_ro(path)) as conn:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("INSERT INTO intake_events (broker_id) VALUES (1)")


def test_script_since_rejects_garbage():
    mod = _script()
    with pytest.raises(ValueError):
        mod.parse_since("hôm qua")
    assert mod.parse_since("2", now=10_000.0) == 10_000.0 - 7200
