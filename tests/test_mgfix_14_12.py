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
