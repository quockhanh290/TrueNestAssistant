"""PRODFIX bot moi gioi, phan nhan tin (Khanh 19/11).

K4: trang "▸" cua bang ghep anh song sot khi khoi dong lai (bo nho trong).
"""
import asyncio
import time

import db
from core import config
from intake import feat_intake


class _Q:
    def __init__(self, uid, data):
        self.from_user = type("U", (), {"id": uid})()
        self.data = data
        self.text = None
        self.markup = None
        self.message = type("M", (), {"chat_id": uid, "message_id": 1})()

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text="", **kwargs):
        self.text, self.markup = text, kwargs.get("reply_markup")

    async def edit_message_reply_markup(self, reply_markup=None, **kwargs):
        self.markup = reply_markup


def _setup(tmp_path, monkeypatch, uid=701):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "k4.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, "k4", "Anh K4")
    db.update_broker(uid, pronoun="anh")
    return uid


def _targets(n):
    return [{"kind": "draft", "id": f"d{i}", "label": f"Căn {i} An Hải"}
            for i in range(n)]


def _press(uid, data):
    q = _Q(uid, data)
    update = type("Up", (), {"callback_query": q})()
    asyncio.run(feat_intake.kept_paste_callback(
        update, type("C", (), {"user_data": {}})()))
    return q


def _ids(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row]


def test_k4_page_survives_restart_when_photos_still_held(tmp_path, monkeypatch):
    uid = _setup(tmp_path, monkeypatch)
    hold = db.hold_photos_for_choice(uid, ["p1", "p2"])
    buttons, body = feat_intake._photo_choice_rows(_targets(9), hold, new_button=True)
    first = [b.callback_data for row in buttons for b in row]
    nxt = [c for c in first if c.startswith("paste:pg:")][0]
    feat_intake._CHOICE_PAGES.clear()  # restart / deploy
    q = _press(uid, nxt)
    assert q.text is None, q.text  # not replaced by "gui lai anh"
    ids = _ids(q.markup)
    assert any(c.startswith("paste:pick:d4:") for c in ids)  # page 2
    assert "paste:new:" + hold in ids


def test_k4_page_of_other_broker_or_gone_hold_still_told(tmp_path, monkeypatch):
    uid = _setup(tmp_path, monkeypatch)
    hold = db.hold_photos_for_choice(uid, ["p1"])
    buttons, _ = feat_intake._photo_choice_rows(_targets(9), hold, new_button=True)
    nxt = [b.callback_data for row in buttons for b in row
           if b.callback_data.startswith("paste:pg:")][0]
    feat_intake._CHOICE_PAGES.clear()
    db.get_or_create_broker(702, "k4b", "Anh B")
    assert "đã cũ" in (_press(702, nxt).text or "")
    db.take_held_photos(uid, hold)
    assert "đã cũ" in (_press(uid, nxt).text or "")
