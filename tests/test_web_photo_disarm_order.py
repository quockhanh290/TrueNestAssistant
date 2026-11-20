"""A command typed while the mini-app photo handoff is armed must switch the handoff off.

The disarm handler used to share group -1 with record_last_seen (matches every update);
a group runs only its first match, so the disarm never ran.
"""
import asyncio

from telegram import Update
from telegram.ext import Application, MessageHandler, TypeHandler, filters


def _update(app, text, command=True, uid=111):
    data = {"update_id": 1, "message": {
        "message_id": 1, "date": 1700000000, "text": text,
        "chat": {"id": uid, "type": "private"},
        "from": {"id": uid, "is_bot": False, "first_name": "T"}}}
    if command:
        data["message"]["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text)}]
    return Update.de_json(data, app.bot)


def _run(app, text, command=True, uid=111):
    async def go():
        app._initialized = True   # process_update only checks the flag; no network start-up needed
        app.user_data[uid]["web_photo_target"] = {"listing_id": 5}
        await app.process_update(_update(app, text, command, uid))
    asyncio.run(go())
    return app.user_data[uid]


def _app():
    import bot
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot.install_flood_gate(app)
    bot.install_early_handlers(app)
    return app


def test_command_disarms_web_photo_target():
    assert "web_photo_target" not in _run(_app(), "/x")


def test_old_shared_group_registration_is_what_failed():
    """Pins the cause: same group as the match-all handler -> disarm never runs."""
    import bot
    from intake import feat_intake
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    app.add_handler(TypeHandler(Update, bot.record_last_seen), group=-1)
    app.add_handler(MessageHandler(filters.COMMAND, feat_intake.disarm_web_photo_target_on_command), group=-1)
    assert "web_photo_target" in _run(app, "/x")


def test_plain_text_keeps_target():
    assert "web_photo_target" in _run(_app(), "hello", command=False)
