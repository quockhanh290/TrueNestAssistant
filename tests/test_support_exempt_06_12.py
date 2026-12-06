"""06/12: a banned account may still use /hotro (command, reply flag, hotro: buttons); nothing else is lifted."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import bot
from core.support_exempt import is_support_exempt
from intake import feat_intake


def _msg(text):
    return SimpleNamespace(text=text, reply_text=AsyncMock(), media_group_id=None)


def _upd(text=None, cb=None, uid=777):
    return SimpleNamespace(message=_msg(text) if text is not None else None,
                           callback_query=SimpleNamespace(data=cb) if cb is not None else None,
                           effective_user=SimpleNamespace(id=uid))


def _ctx(**ud):
    return SimpleNamespace(user_data=dict(ud), bot=SimpleNamespace())


@pytest.mark.parametrize("text", ["/hotro", "/HOTRO@truenest_bot x", "/hotro abc", "  /Hotro  "])
def test_hotro_command_is_exempt(text):
    assert is_support_exempt(_upd(text), _ctx()) is True


@pytest.mark.parametrize("text", ["/start", "hotro", "/hotroX", "xin chao", "", None, "/hotro_x"])
def test_other_text_is_not_exempt(text):
    upd = _upd(text) if text is not None else SimpleNamespace(message=SimpleNamespace(text=None))
    assert is_support_exempt(upd, _ctx()) is False


def test_flag_and_callback_are_exempt():
    assert is_support_exempt(_upd("tin thuong"), _ctx(hotro_active=True)) is True
    assert is_support_exempt(_upd("tin thuong"), _ctx(hotro_active=False)) is False
    assert is_support_exempt(_upd(cb="hotro:send"), _ctx()) is True
    assert is_support_exempt(_upd(cb="other:send"), _ctx()) is False


def test_never_raises_on_missing_things():
    assert is_support_exempt(None) is False
    assert is_support_exempt(None, None) is False
    assert is_support_exempt(SimpleNamespace(), SimpleNamespace()) is False
    assert is_support_exempt(_upd("x"), SimpleNamespace(user_data=None)) is False


BAN = {"kind": "banned", "limit": 0, "text_vi": "BAN-TEXT"}


class _Stop(Exception):
    pass


def _run_text(monkeypatch, upd, ctx):
    monkeypatch.setattr(bot.listing_rules, "listing_create_gate", lambda uid, source: BAN)
    monkeypatch.setattr(bot, "react_heart", AsyncMock())
    monkeypatch.setattr(bot, "describe", lambda m: "x")

    def stop(_text):          # first statement after the ban gate
        raise _Stop
    monkeypatch.setattr(bot.pending_ask, "is_skip_word", stop)
    try:
        asyncio.run(bot.on_text(upd, ctx))
        passed = False
    except _Stop:
        passed = True
    return passed


def test_text_gate_banned_plain_text_is_blocked(monkeypatch):
    upd = _upd("xin chao")
    assert _run_text(monkeypatch, upd, _ctx()) is False
    assert upd.message.reply_text.await_args.args[0] == "BAN-TEXT"


@pytest.mark.parametrize("text,ud", [("/hotro", {}), ("em muon nhan tin", {"hotro_active": True})])
def test_text_gate_banned_support_passes(monkeypatch, text, ud):
    upd = _upd(text)
    assert _run_text(monkeypatch, upd, _ctx(**ud)) is True
    upd.message.reply_text.assert_not_awaited()


def _run_photo(monkeypatch, upd, ctx):
    monkeypatch.setattr(feat_intake.listing_rules, "listing_create_gate", lambda uid, source: BAN)
    monkeypatch.setattr(feat_intake, "react_heart", AsyncMock())
    monkeypatch.setattr(feat_intake, "describe", lambda m: "x")
    monkeypatch.setattr(feat_intake, "_album_early_reply_due", lambda *a, **k: True)

    def stop(*a, **k):
        raise _Stop
    monkeypatch.setattr(feat_intake.photo_budget, "take", stop)
    try:
        asyncio.run(feat_intake.on_photo(upd, ctx))
        return False
    except _Stop:
        return True


def test_photo_gate_banned_blocked_and_flag_passes(monkeypatch):
    upd = _upd("")
    assert _run_photo(monkeypatch, upd, _ctx()) is False
    assert upd.message.reply_text.await_args.args[0] == "BAN-TEXT"
    upd2 = _upd("")
    assert _run_photo(monkeypatch, upd2, _ctx(hotro_active=True)) is True
