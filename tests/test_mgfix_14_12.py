"""MGFIX 14/12 (staging 15/12 thu toan bo MG): loi mang khi gui tin bao nhan anh khong duoc lam hong ca bai."""
import asyncio
import types

import pytest
from telegram.error import NetworkError
from telegram.request import HTTPXRequest

from tgkit import tg_retry


@pytest.fixture
def waits(monkeypatch):
    seen = []

    async def fake_sleep(seconds):
        seen.append(seconds)

    monkeypatch.setattr(tg_retry, "_sleep", fake_sleep)
    return seen


def _bot_like_builder():
    """The same layers, in the same order, as bot.py main()."""
    from core import group_intake
    from intake import bridge_relay
    from tgkit import lang_request, reply_log_request
    builder = types.SimpleNamespace(_request=tg_retry.make_request())
    lang_request.wrap_builder_request(builder)
    bridge_relay.wrap_builder_request(builder)
    group_intake.wrap_builder_request(builder)
    reply_log_request.wrap_builder_request(builder)
    tg_retry.wrap_builder_request(builder)
    return builder


def test_read_error_through_the_wrapper_stack_is_retried(monkeypatch, waits):
    calls = []

    async def fake(self, url, method, request_data=None, **kw):
        calls.append(1)
        if len(calls) <= 2:
            raise NetworkError("httpx.ReadError: ")
        return 200, b'{"ok": true, "result": true}'

    monkeypatch.setattr(HTTPXRequest, "do_request", fake)
    request = _bot_like_builder()._request
    assert type(request).__name__ == "OuterRetryRequest"
    result = asyncio.run(request.post("https://api.telegram.org/bot1:x/getChat", None))
    assert result is True
    assert len(calls) == 3 and waits == [1.0, 2.0]


def test_bad_gateway_answer_through_the_wrapper_stack_is_retried(monkeypatch, waits):
    calls = []

    async def fake(self, url, method, request_data=None, **kw):
        calls.append(1)
        return (502, b"Bad Gateway") if len(calls) == 1 else (200, b'{"ok": true, "result": true}')

    monkeypatch.setattr(HTTPXRequest, "do_request", fake)
    request = _bot_like_builder()._request
    assert asyncio.run(request.post("https://api.telegram.org/bot1:x/getChat", None)) is True
    assert len(calls) == 2 and waits == [1.0]


def test_bot_py_puts_the_retry_outside_every_wrapper():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[1].joinpath("bot.py").read_text(encoding="utf-8")
    assert src.index("reply_log_request.wrap_builder_request(builder)") < src.index(
        "tg_retry.wrap_builder_request(builder)")


# ---- 2b: a lost receipt must not stop the intake -------------------------------------------------
class _DeadBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append(text)
        raise NetworkError("httpx.ReadError: ")


def test_lost_photo_receipt_still_starts_the_hold_timer(monkeypatch, tmp_path):
    import db
    from core import config
    from intake import feat_intake
    path = str(tmp_path / "mgfix.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()

    async def go():
        ctx = types.SimpleNamespace(bot=_DeadBot())
        uid = 987001
        feat_intake._quiet_photos.pop(uid, None)
        await feat_intake._hold_quiet_photos(uid, ctx, 987001, ["fid1"])
        entry = feat_intake._quiet_photos.pop(uid)
        timer = entry["timer"]
        assert timer is not None, "the hold would never expire and no card would be built"
        timer.cancel()
        assert ctx.bot.sent, "the receipt was attempted"

    asyncio.run(go())


def test_polling_trouble_is_a_warning_not_an_error(caplog):
    import bot
    caplog.set_level("INFO")
    ctx = types.SimpleNamespace(error=NetworkError("Bad Gateway"))
    asyncio.run(bot.on_error(None, ctx))
    assert not [r for r in caplog.records if r.levelname == "ERROR"]
    assert [r for r in caplog.records if r.levelname == "WARNING" and "Bad Gateway" in r.getMessage()]


# ---- 3: the bot's own inline share card is not a new post ---------------------------------------
def _via_update(app, chat_type, via_id, text="Cho thue 3PN Tran Hung Dao 28tr"):
    import time
    from telegram import Update
    chat_id = 111 if chat_type == "private" else -100123
    msg = {"message_id": 7, "date": int(time.time()), "text": text,
           "chat": {"id": chat_id, "type": chat_type},
           "from": {"id": 111, "is_bot": False, "first_name": "T"},
           "via_bot": {"id": via_id, "is_bot": True, "first_name": "B", "username": "b_bot"}}
    return Update.de_json({"update_id": 1, "message": msg}, app.bot)


def _guard_app():
    from telegram.ext import Application, MessageHandler, filters
    from core import group_guard
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    calls = []
    seen = []

    async def group_message(update, ctx):
        from core import group_intake
        seen.append(group_intake.is_own_inline_message(update.message, ctx))
        return False

    group_guard.register(app, allow_group_replies=True, group_message=group_message)

    async def text(update, ctx):
        calls.append("text")
    app.add_handler(MessageHandler(filters.TEXT, text))
    return app, calls, seen


def _process(app, upd):
    async def go():
        app._initialized = True
        await app.process_update(upd)
    asyncio.run(go())


def test_private_message_via_own_inline_never_reaches_the_intake():
    app, calls, _ = _guard_app()
    _process(app, _via_update(app, "private", 123456))
    assert calls == []


def test_private_message_via_another_bot_still_reaches_the_intake():
    app, calls, _ = _guard_app()
    _process(app, _via_update(app, "private", 999999))
    assert calls == ["text"]


def test_group_relay_skips_a_post_sent_via_own_inline(monkeypatch):
    import time
    from core import group_intake
    app, _, _ = _guard_app()
    upd = _via_update(app, "supergroup", 123456)
    ctx = types.SimpleNamespace(bot=types.SimpleNamespace(id=123456))
    fed = []

    async def on_text(u, c):
        fed.append(1)

    monkeypatch.setattr(group_intake, "_registered", lambda uid: True)
    monkeypatch.setattr(group_intake, "_is_gate_group", lambda cid: False)
    assert asyncio.run(group_intake.relay(upd, ctx, on_text=on_text, on_photo=on_text)) is False
    assert fed == []


# ---- 5: an open duplicate question and the "Đúng rồi, lưu tin" button are never on screen together -----
@pytest.fixture
def h(monkeypatch, tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent / "acceptance" / "canxem"))
    from cx_harness import Harness
    return Harness(monkeypatch, tmp_path)


def _labels(markup):
    return [b.text for row in markup.inline_keyboard for b in row]


def test_duplicate_notice_takes_the_save_button_off_the_card(h):
    import db
    from cx_harness import OWNER
    from intake import feat_intake
    from test_fixpack import EditBot
    bot = EditBot()
    old = h.listing()
    new = h.listing(status="draft", price_vnd=12_500_000)
    row = db.get_listing(new)
    text, kb = feat_intake._confirm_summary(row, "anh")
    card = asyncio.run(bot.send_message(chat_id=OWNER, text=text, reply_markup=kb))
    db.remember_summary_card_link(OWNER, OWNER, card.message_id, new)
    assert any("lưu tin" in t for t in _labels(kb)), "the card starts with its save button"
    hold = db.create_duplicate_hold(OWNER, new, "listing", [old])
    asyncio.run(feat_intake.send_duplicate_notice(bot, OWNER, hold))
    final = bot.state[(OWNER, card.message_id)]["markup"]
    labels = _labels(final)
    assert labels and not any("lưu tin" in t for t in labels), labels
    assert any("Sửa" in t for t in labels), "the other buttons of the card stay"


# ---- 6: a building written "<Name> Tower" that the catalog does not hold --------------------------
_MYKHE = "Cho thuê 2PN Mỹ Khê Tower, giá 14tr, cọc 1 tháng, thuê tối thiểu 6 tháng, full nội thất, 65m2, SĐT 0900000099"


def test_unlisted_tower_name_is_the_building():
    from intake import parser
    assert parser.parse_listing(_MYKHE)["fields"].get("building_name") == "Mỹ Khê Tower"
    assert parser.parse_listing("Căn hộ Mỹ Khê Tower 2PN 14tr")["fields"].get("building_name") == "Mỹ Khê Tower"


def test_tower_the_post_is_only_near_is_not_the_building():
    from intake import parser
    assert "building_name" not in parser.parse_listing("Cho thuê 2PN gần Mỹ Khê Tower 14tr")["fields"]
    assert "building_name" not in parser.parse_listing("Cho thuê 2PN Sơn Trà 14tr view biển")["fields"]


# ---- 7: outside Telegram "Gửi cho khách" never ends in silence --------------------------------
def _post3_source():
    from pathlib import Path
    return Path(__file__).resolve().parents[1].joinpath("webapp", "static", "v3", "pages-post3.js").read_text(encoding="utf-8")


def test_copy_that_never_settles_falls_back_to_the_manual_copy_box():
    src = _post3_source()
    i = src.index("else if (copied) {")
    block = src[i:i + 900]
    assert "setTimeout(manual, 3000)" in block, "a clipboard write that hangs must not leave the screen silent"
    assert "U3.copySheet(" in block and "clearTimeout(wait)" in block
    assert block.count("manual()") >= 1


# ---- 9: market_ai read failure must say WHY in the journal ---------------------------------------
from test_market_ai_12_12 import snap, out, enabled, alerts, NOW  # noqa: E402,F401  (fixtures + fixed clock)


def test_market_ai_read_failure_names_the_cause_and_the_code_line(monkeypatch, snap, out, enabled, alerts, caplog):
    import logging
    import sqlite3
    from db.market import ai_reader

    def boom(*a, **k):
        raise sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(ai_reader, "_source_posts", boom)
    caplog.set_level(logging.DEBUG)
    assert ai_reader.run(snap.dir, out, now=NOW) == 4
    rec = [r for r in caplog.records if "market_ai read failed" in r.getMessage()]
    assert rec, caplog.text
    assert "unable to open database file" in rec[0].getMessage()
    assert rec[0].exc_info is not None, "the traceback shows which line failed"
