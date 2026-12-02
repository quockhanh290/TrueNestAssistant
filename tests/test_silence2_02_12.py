"""SILENCE2 (02/12): the "typing" signal must go out BEFORE a slow model call the broker is waiting on.
A10 (off-topic AI pass beside a post) and the post-writing buttons.  The model is FAKED and slow (order only).

Run: python -m pytest tests/test_silence2_02_12.py --timeout=120 -q
"""
import asyncio
from types import SimpleNamespace

import pytest

import bot
import db
from core import config
from listings import feat_write
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser

UNSURE = "mọi người ơi hôm nay vui ghê nha"          # no rule places it (same line as tests/test_r20_beside_ai.py)


class OrderedChat(MockChat):
    def __init__(self, chat_id, log):
        super().__init__(chat_id)
        self._log = log

    async def send_action(self, action):
        self._log.append(action)


def _setup(tmp_path, monkeypatch, uid):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "s2.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, "s2", "Anh s2")
    log = []
    ctx = MockContext([])

    async def send_chat_action(chat_id, action):
        log.append(action)
    ctx.bot.send_chat_action = send_chat_action
    return ctx, log


def test_a10_typing_goes_out_before_the_offtopic_model_pass(tmp_path, monkeypatch):
    uid = 990100
    ctx, log = _setup(tmp_path, monkeypatch, uid)
    from ai import offtopic_ai

    def slow_model(text, **_kw):
        log.append("AI")
        return False
    monkeypatch.setattr(offtopic_ai, "classify", slow_model)
    msg = MockMessage([], MockChat(uid), MockUser(uid), text=UNSURE)
    out = asyncio.run(bot._offtopic_beside_post(
        MockUpdate(message=msg), ctx, uid, UNSURE, buf={"texts": ["Cho thuê căn hộ 2PN"], "photos": []},
        confirming=None, photo_first={"kind": "none"}, answering=False))
    assert out is False
    assert log == ["typing", "AI"], log


def test_a10_mutation_without_the_signal_the_order_test_goes_red(tmp_path, monkeypatch):
    uid = 990101
    ctx, log = _setup(tmp_path, monkeypatch, uid)
    from ai import offtopic_ai
    from core import utils

    async def mute(kind, target):
        return None
    monkeypatch.setattr(utils, "send_soft_signal", mute)
    monkeypatch.setattr(offtopic_ai, "classify", lambda text, **_kw: log.append("AI") or False)
    msg = MockMessage([], MockChat(uid), MockUser(uid), text=UNSURE)
    asyncio.run(bot._offtopic_beside_post(
        MockUpdate(message=msg), ctx, uid, UNSURE, buf={"texts": ["Cho thuê căn hộ 2PN"], "photos": []},
        confirming=None, photo_first={"kind": "none"}, answering=False))
    assert log == ["AI"]            # no "typing" first: exactly what the A10 test above would catch


class _Q:
    def __init__(self, data, chat):
        self.data = data
        self.message = SimpleNamespace(chat=chat)
        self.from_user = SimpleNamespace(id=1)

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, *a, **k):
        return None


def _call(handler, data, log, monkeypatch, patch_target, patch_name):
    def slow(*a, **k):
        log.append("AI")
        return {"ok": False, "kind": "x", "error_vi": "x"}
    monkeypatch.setattr(patch_target, patch_name, slow)
    q = _Q(data, OrderedChat(1, log))
    asyncio.run(handler(SimpleNamespace(callback_query=q), SimpleNamespace(user_data={}, bot=None)))


@pytest.mark.parametrize("handler,data,target,name", [
    ("on_post_regenerate", "postregen:L1:vi", "db.listing_rules", "regenerate_posts"),
    ("on_post_regenerate_confirm", "postregenok:L1:vi", "db.listing_rules", "regenerate_posts"),
    ("on_write_gen_lang", "writegenlang:L1:en", "db.listing_rules", "generate_post_for"),
])
def test_post_buttons_show_typing_before_the_model_call(monkeypatch, handler, data, target, name):
    import importlib
    log = []
    _call(getattr(feat_write, handler), data, log, monkeypatch, importlib.import_module(target), name)
    assert log[:2] == ["typing", "AI"], log


def test_post_buttons_mutation_red_without_the_signal(monkeypatch):
    import importlib
    log = []

    async def mute(q):
        return None
    monkeypatch.setattr(feat_write, "_typing_before_model", mute)
    _call(feat_write.on_post_regenerate, "postregen:L1:vi", log, monkeypatch,
          importlib.import_module("db.listing_rules"), "regenerate_posts")
    assert log == ["AI"]
