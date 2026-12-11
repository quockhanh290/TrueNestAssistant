"""Khanh 11/12 (replaces OFFTOPICLANG 16/11): a broker's one-line reply language = the typed text, then the language
picked in the app (ui_lang), then 'vi'.  The Telegram language_code is never read.  Three places in intake/feat_intake:
(a) off-topic redirect, (b) the refusal beside a post, (c) the daily photo-limit notice."""
import asyncio
from types import SimpleNamespace

import pytest

from core import broker_lang as bl
from moderation import broker_offtopic
from media import photo_budget

UID = 7811
OFFTOPIC = "bitcoin"          # takes the off-topic door; plain ASCII, no language sign
KOREAN = "오늘 날씨 어때요?"
ENGLISH = "what is the weather like today please tell me"


@pytest.fixture(autouse=True)
def _ui(monkeypatch):
    """ui_lang per uid from a dict (None = no broker row -> 'vi'); the 60 s cache is bypassed."""
    table = {}
    monkeypatch.setattr(bl, "broker_lang", lambda uid, path=None: table.get(uid, "vi"))
    return table


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append(text)


class _Msg:
    def __init__(self, caption=None):
        self.caption = caption
        self.sent = []
        self.chat = SimpleNamespace(id=1)

    async def reply_text(self, text, **kw):
        self.sent.append(text)


def _update(code, caption=None):
    user = SimpleNamespace(id=UID, language_code=code)
    return SimpleNamespace(effective_user=user, message=_Msg(caption), update_id=1)


def _setup(monkeypatch):
    from intake import feat_intake as fi

    async def _nd(update):
        return None

    monkeypatch.setattr(fi, "natural_delay", _nd)
    monkeypatch.setattr(fi.db, "offtopic_strike", lambda uid: None)
    monkeypatch.setattr(fi.db, "refusal_opens_photo_window", lambda *a, **k: False)
    monkeypatch.setattr(fi, "_incoming_reply_target", lambda update, uid: None)
    return fi


def _redirect_lang(monkeypatch, code, text):
    fi = _setup(monkeypatch)
    ctx = SimpleNamespace(bot=_Bot(), user_data={})
    upd = _update(code)
    assert asyncio.run(fi.maybe_offtopic_redirect(upd, ctx, UID, text)) is True
    return ctx.bot.sent[-1]


def _beside_lang(monkeypatch, code, text):
    fi = _setup(monkeypatch)
    ctx = SimpleNamespace(bot=_Bot(), user_data={})
    asyncio.run(fi.redirect_beside_post(_update(code), ctx, UID, text))
    return ctx.bot.sent[-1]


def _photo_lang(monkeypatch, code, caption):
    fi = _setup(monkeypatch)
    monkeypatch.setattr(photo_budget, "take", lambda uid, src="bot": False)
    monkeypatch.setattr(photo_budget, "notice_due", lambda uid: True)
    monkeypatch.setattr(fi, "_album_early_reply_due", lambda *a, **k: True)
    monkeypatch.setattr(fi.listing_rules, "listing_create_gate", lambda *a, **k: None)

    async def _noop(*a, **k):
        return None

    async def _false(*a, **k):
        return False

    monkeypatch.setattr(fi, "react_heart", _noop)
    from account import feat_hotro, feat_pilotbug
    monkeypatch.setattr(feat_hotro, "photo_while_waiting", _false)
    monkeypatch.setattr(feat_pilotbug, "photo_while_waiting", _false)
    upd = _update(code, caption)
    upd.message.media_group_id = None
    upd.message.photo = [SimpleNamespace(file_id="f", file_unique_id="u")]
    ctx = SimpleNamespace(bot=_Bot(), user_data={})
    asyncio.run(fi.on_photo.__wrapped__(upd, ctx))
    return upd.message.sent[-1]


def _expect(kind, lang):
    if kind == "redirect":
        return broker_offtopic.redirect_text(lang)
    if kind == "beside":
        return broker_offtopic.redirect_beside_text(lang)
    return photo_budget.notice_text(lang)


def _run(kind, monkeypatch, code, text):
    if kind == "redirect":
        return _redirect_lang(monkeypatch, code, text)
    if kind == "beside":
        return _beside_lang(monkeypatch, code, text)
    return _photo_lang(monkeypatch, code, text)


KINDS = ["redirect", "beside", "photo"]


@pytest.mark.parametrize("kind", KINDS)
def test_typed_text_wins_over_ui_lang(monkeypatch, _ui, kind):
    _ui[UID] = "vi"
    assert _run(kind, monkeypatch, "en", KOREAN) == _expect(kind, "ko")
    _ui[UID] = "vi"
    assert _run(kind, monkeypatch, "vi", ENGLISH) == _expect(kind, "en")


@pytest.mark.parametrize("kind", KINDS)
def test_no_sign_in_text_uses_ui_lang_en(monkeypatch, _ui, kind):
    _ui[UID] = "en"
    assert _run(kind, monkeypatch, "vi", OFFTOPIC) == _expect(kind, "en")


@pytest.mark.parametrize("kind", KINDS)
def test_default_vi_ignores_telegram_en(monkeypatch, _ui, kind):
    _ui[UID] = "vi"
    assert _run(kind, monkeypatch, "en", OFFTOPIC) == _expect(kind, "vi")


@pytest.mark.parametrize("kind", KINDS)
def test_no_broker_row_ignores_telegram_ko(monkeypatch, _ui, kind):
    _ui.clear()                      # no row -> broker_lang gives 'vi'
    assert _run(kind, monkeypatch, "ko", OFFTOPIC) == _expect(kind, "vi")


def test_real_broker_lang_without_row_is_vi(monkeypatch):
    monkeypatch.undo()               # use the real function, not the dict stub
    from core.broker_lang import broker_lang
    bl.forget(987654321)
    assert broker_lang(987654321) == "vi"
