"""GROUPGUARD 29/11: the bots stay silent in groups (a group-admin bot receives every message)."""
import asyncio
import logging
import time

import pytest
from telegram import Update, User
from telegram.ext import Application, MessageHandler, filters


@pytest.fixture(autouse=True)
def _own_db(monkeypatch, tmp_path):
    # REDFIX 15/12: the group intake path reads `brokers`; own temp DB so the file passes alone, not only after other tests built a DB.
    from core import config
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "gg.db"))
    db.init_db()


def _update(app, chat_type, text="Cho thue can ho 2PN gia 10tr", reply=False, photo=False,
            edited=False, command=False):
    msg = {"message_id": 7, "date": int(time.time()),
           "chat": {"id": -100123 if chat_type != "private" else 111, "type": chat_type},
           "from": {"id": 111, "is_bot": False, "first_name": "T"}}
    if photo:
        msg["photo"] = [{"file_id": "a", "file_unique_id": "b", "width": 9, "height": 9}]
        msg["caption"] = text
    else:
        msg["text"] = text
    if command:
        msg["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text)}]
    if reply:
        msg["reply_to_message"] = {"message_id": 3, "date": int(time.time()),
                                   "chat": msg["chat"], "text": "broadcast"}
    return Update.de_json({"update_id": 1, ("edited_message" if edited else "message"): msg}, app.bot)


def _build():
    import bot
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    calls = []

    def mk(name):
        async def h(update, ctx):
            calls.append(name)
        return h
    bot.install_early_handlers(app)
    # same filters and order as bot.main(); the callbacks are recorders
    app.add_handler(MessageHandler(filters.COMMAND, mk("start")))
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & filters.REPLY, mk("group_reply")))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mk("text")))
    app.add_handler(MessageHandler(filters.PHOTO, mk("photo")))
    return app, calls


def _run(app, upd, command_check=False):
    async def go():
        app._initialized = True
        # T2RED8 15/12: a CommandHandler (SECEMBER /thukyauto, group -5) reads bot.username while checking a command; the real
        # app has initialised its bot, this harness only flips _initialized, so for a command give the bot the identity
        # initialize() would (other updates keep the old, uninitialised bot: the group intake path depends on it).
        if command_check and not getattr(app.bot, "_initialized", False):
            app.bot._bot_user = User(id=123456, first_name="T", is_bot=True, username="test_bot")
            app.bot._initialized = True
        await app.process_update(upd)
    asyncio.run(go())


def test_group_text_with_price_is_ignored(caplog):
    app, calls = _build()
    with caplog.at_level(logging.INFO):
        _run(app, _update(app, "supergroup"))
    assert calls == []
    msgs = [r.getMessage() for r in caplog.records if "group message ignored" in r.getMessage()]
    assert msgs == ["group message ignored chat_type=supergroup chat_id=-100123"]


def test_group_photo_edit_command_channel_ignored():
    app, calls = _build()
    _run(app, _update(app, "supergroup", photo=True))
    _run(app, _update(app, "group", edited=True))
    _run(app, _update(app, "supergroup", text="/start", command=True), command_check=True)
    _run(app, _update(app, "channel"))
    assert calls == []


def test_group_reply_still_reaches_on_group_reply():
    app, calls = _build()
    _run(app, _update(app, "supergroup", text="Con khong anh", reply=True))
    assert calls == ["group_reply"]


def test_private_message_still_handled():
    app, calls = _build()
    _run(app, _update(app, "private"))
    _run(app, _update(app, "private", photo=True))
    _run(app, _update(app, "private", text="/start", command=True))
    assert calls == ["text", "photo", "start"]


def test_renter_bot_group_message_ignored():
    from core import group_guard
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    calls = []

    async def h(update, ctx):
        calls.append(1)
    group_guard.register(app)
    app.add_handler(MessageHandler(filters.TEXT, h))
    _run(app, _update(app, "supergroup"))
    _run(app, _update(app, "supergroup", reply=True))
    assert calls == []
    _run(app, _update(app, "private"))
    assert calls == [1]
