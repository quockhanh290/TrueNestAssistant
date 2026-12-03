"""VIEWINGTIME 1b follow-up (Khanh 03/12): bot add-client source + the "Thêm nhu cầu" button."""
import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import db
from broker_clients import feat_clients
from parity_helpers import bot_call


def setup_function():
    db.init_db()


def broker(uid):
    db.get_or_create_broker(uid, username=f"u{uid}")
    return uid


def _add(uid):
    async def add(update, ctx):
        await feat_clients._finish_add_client(update.message, ctx, uid,
            {"name": "Khach Nguon", "requirements": {}}, "normal", "anh")
    asyncio.run(bot_call(add, uid, text="go"))
    rows = [c for c in db.list_clients(uid) if c["name"] == "Khach Nguon"]
    assert len(rows) == 1
    return db.get_client(rows[0]["id"])["source"]


def test_bot_own_chat_is_manual():
    assert _add(broker(9101)) == "manual"


def test_bot_through_bridge_session_is_bridge():
    uid = broker(9102)
    with patch("db.bridge.active_channel", return_value={"channel": "zalo"}):
        assert _add(uid) == "bridge"


def test_group_chat_is_group_and_wins_over_bridge():
    group_msg = SimpleNamespace(chat=SimpleNamespace(type="supergroup"))
    private_msg = SimpleNamespace(chat=SimpleNamespace(type="private"))
    with patch("db.bridge.active_channel", return_value=None):
        assert feat_clients._new_client_source(1, group_msg) == "group"
        assert feat_clients._new_client_source(1, private_msg) == "manual"
    with patch("db.bridge.active_channel", return_value={"channel": "wa"}):
        assert feat_clients._new_client_source(1, group_msg) == "group"
        assert feat_clients._new_client_source(1, private_msg) == "bridge"


def _urls(kb):
    return [(b.text, getattr(getattr(b, "web_app", None), "url", "") or "", b.callback_data)
            for row in kb for b in row]


def test_no_needs_client_gets_add_requirements_web_app_button_not_xpost():
    uid = broker(9103)
    cid = db.create_client(uid, name="Khach Trong")
    c = db.get_client(cid)
    _text, kb = feat_clients._nomatch_content(uid, cid, c, "anh")
    buttons = _urls(kb.inline_keyboard if hasattr(kb, "inline_keyboard") else kb)
    add = [b for b in buttons if b[0] == "Thêm nhu cầu"]
    assert len(add) == 1 and add[0][1].endswith(f"/clients/{cid}/edit")
    assert not any((b[2] or "").startswith("client:xpost:") for b in buttons)


def test_client_with_needs_keeps_xpost_and_no_add_button():
    uid = broker(9104)
    cid = db.create_client(uid, name="Khach Co", requirements={"bedrooms": 2, "max_price": 9_000_000})
    c = db.get_client(cid)
    _text, kb = feat_clients._nomatch_content(uid, cid, c, "anh")
    buttons = _urls(kb.inline_keyboard if hasattr(kb, "inline_keyboard") else kb)
    assert any((b[2] or "").startswith("client:xpost:") for b in buttons)
    assert not any(b[0] == "Thêm nhu cầu" for b in buttons)
