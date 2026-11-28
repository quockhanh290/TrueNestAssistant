"""APPLINK1 (Khanh 29/11): "Sửa trong app" on Telegram client messages opens /clients/<id>/edit.

(a) the paste card "Em bóc được như này" gets "📱 Sửa trong app" (clients:pasteapp). A client has no
    draft state, so the tap saves the client (same rule as "Đúng rồi") and the saved message's FIRST
    button is the web-app button to that client's edit screen.
(b) "Đã lưu khách" (paste path and _finish_add_client) and the client card show the web-app button
    directly; the card stays at 6 buttons ("Mẫu tin nhắn" moves into Thêm thao tác).
(d) the owner broker's notice "Khách vừa đổi nhu cầu…" (renter edited the need in the renter bot)
    carries the same button.
The bot flow runs the real bot.main() through tests/bridgefix_driver.py (subprocess).
"""
import asyncio
import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from test_bridgeclient_28_11 import UID, _run, broker_path  # noqa: F401

EDIT_LABEL = "✏️ Sửa trong app"      # broker_clients/feat_clients.py EDIT_IN_APP_LABEL


def _markups(res):
    out = []
    for c in res["calls"]:
        mk = (c.get("p") or {}).get("reply_markup")
        if isinstance(mk, str):
            try:
                mk = json.loads(mk)
            except ValueError:
                mk = None
        if isinstance(mk, dict):
            out.append((c, mk))
    return out


def _cid(path):
    with closing(sqlite3.connect(path)) as c:
        rows = [r[0] for r in c.execute("SELECT id FROM clients WHERE broker_id = ?", (UID,))]
    assert len(rows) == 1, rows
    return rows[0]


def _edit_url(cid):
    from core.utils import webapp_url
    return webapp_url(f"/clients/{cid}/edit")


def test_paste_card_offers_edit_in_app():
    from broker_clients import feat_clients
    kb = feat_clients._paste_confirm_kb({})
    datas = [b.callback_data for row in kb.inline_keyboard for b in row]
    # feat_clients._paste_confirm_kb: pasteok, pastefix, pasteapp, cancel
    assert datas == ["clients:pasteok", "clients:pastefix", "clients:pasteapp", "clients:cancel"]


def test_pasteapp_saves_then_first_button_opens_edit(broker_path):  # noqa: F811
    story = [
        {"forward": {"text": "Khách cần thuê căn 2PN Hải Châu dưới 15tr", "photos": [],
                     "src_ref": "SRC_R"}},
        {"quiet": 3.0}, {"mark_sent": 1},
        {"answer": {"text": "1", "quote": "last_options", "src_ref": "R1"}},   # 1. Thêm khách
        {"mark_sent": 1}, {"quiet": 1.5},
        {"tap_data": "clients:pasteapp"},                                       # Telegram tap
        {"quiet": 1.5}, {"mark_sent": 1},
        {"answer": {"text": "Lan Anh", "quote": "none", "src_ref": "R3"}},     # Tên khách
        {"mark_sent": 1}, {"quiet": 1.5},
        {"tap_data": "clients:pasteapp"},
        {"quiet": 1.5},
    ]
    res = _run(broker_path, story, channel="zalo")
    cid = _cid(broker_path)
    saved = [(c, mk) for c, mk in _markups(res)
             if "Đã lưu khách" in str(c["p"].get("text") or "")]
    assert saved, [str(c["p"].get("text"))[:40] for c, _ in _markups(res)]
    call, mk = saved[-1]
    first = mk["inline_keyboard"][0][0]
    assert first.get("text") == EDIT_LABEL
    assert first.get("web_app", {}).get("url") == _edit_url(cid)
    # feat_clients._client_paste_confirm_impl: the app-first sentence names the button
    assert f"bấm “{EDIT_LABEL}” để sửa thông tin khách" in call["p"]["text"]
    assert mk["inline_keyboard"][1][0].get("callback_data") == f"clients:extrareq:skip:{cid}"


def test_pasteok_saved_message_has_edit_button_last(broker_path):  # noqa: F811
    from test_bridgeclient_28_11 import _STORY
    res = _run(broker_path, _STORY, channel="zalo")
    cid = _cid(broker_path)
    saved = [mk for c, mk in _markups(res) if "Đã lưu khách" in str(c["p"].get("text") or "")]
    rows = saved[-1]["inline_keyboard"]
    assert rows[0][0].get("callback_data") == f"clients:extrareq:skip:{cid}"
    assert rows[-1][0].get("web_app", {}).get("url") == _edit_url(cid)


def _fake_q(uid=UID):
    sent = {}

    async def edit(text, **kw):
        sent.update(text=text, **kw)

    async def answer(*a, **k):
        return None
    return SimpleNamespace(answer=answer, edit_message_text=edit, from_user=SimpleNamespace(id=uid),
                           message=SimpleNamespace(chat_id=uid)), sent


def test_finish_add_client_message_has_edit_button(broker_path):  # noqa: F811
    from broker_clients import feat_clients
    q, sent = _fake_q()
    addc = {"name": "Minh", "phone": "", "requirements_raw": "2PN Hải Châu dưới 15tr",
            "requirements": {"bedrooms": 2}}
    ctx = SimpleNamespace(user_data={"adding_client": addc}, bot=None)
    asyncio.run(feat_clients._finish_add_client(q, ctx, UID, addc, "normal", "anh"))
    cid = _cid(broker_path)
    buttons = [b for row in sent["reply_markup"].inline_keyboard for b in row]
    edit = [b for b in buttons if b.web_app]
    assert [(b.text, b.web_app.url) for b in edit] == [(EDIT_LABEL, _edit_url(cid))]
    assert len(buttons) <= 6


def test_client_card_shows_edit_in_app_within_six_buttons():
    from broker_clients import feat_clients
    c = {"id": "cli:0123456789ab", "status": "new"}
    rows = feat_clients._client_detail_kb(c, 0, "a", "a").inline_keyboard
    buttons = [b for row in rows for b in row]
    assert len(buttons) == 6
    assert [b.web_app.url for b in buttons if b.web_app] == [_edit_url(c["id"])]
    more = [b.callback_data for row in feat_clients._client_more_kb(c).inline_keyboard for b in row]
    # Mẫu tin nhắn stays reachable (card -> Thêm thao tác)
    assert f"tpl:list:{c['id']}" in more and len(more) <= 6


def test_owner_requirement_change_notice_has_edit_button(monkeypatch):
    from broker_clients import feat_match
    cid = "cli:00aa11bb22cc"
    notice = {"kind": "sync_owner", "broker_id": UID, "request_id": "mr:1",
              "text_vi": "Khách vừa đổi nhu cầu; cập nhật nhu cầu lần 1/3: 2PN",
              "summary": "2PN", "urgency": "normal", "urgency_changed": False,
              "group_message_id": None, "client_id": cid}
    monkeypatch.setattr(feat_match.db, "list_open_requests", lambda: [{"id": "mr:1"}])
    monkeypatch.setattr(feat_match.db.match, "sync_requirement_change", lambda rid: [notice])
    monkeypatch.setattr(feat_match.db.match, "pending_close_notices", lambda: [])
    monkeypatch.setattr(feat_match.db.match, "expire_old_requests", lambda: None)
    from db import renter_owner
    monkeypatch.setattr(renter_owner, "sync_closed", lambda: None)
    monkeypatch.setattr(feat_match.config, "BROKER_GROUP_ID", None)
    sent = []

    async def send_message(**kw):
        sent.append(kw)
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=send_message))
    asyncio.run(feat_match.outbox_housekeeping(ctx, _release_expired=False))
    assert [m["chat_id"] for m in sent] == [UID]
    btn = sent[0]["reply_markup"].inline_keyboard[0][0]
    assert (btn.text, btn.web_app.url) == (EDIT_LABEL, _edit_url(cid))

