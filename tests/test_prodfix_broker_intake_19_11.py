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


def _card_listing(**parsed):
    base = {"price_vnd": 10_000_000, "bedrooms": 1, "primary_phone": "0900000360"}
    base.update(parsed)
    return {"id": "tg:card", "broker_id": 1, "parsed": base, "photos": []}


def test_pet_label_vietnamese_on_every_summary_path():
    """tgweb 19/11: after a price edit the card said "Pet" — the edit path
    renders core.utils' summary directly, without intake's relabel."""
    from core import utils
    for value, word in ((True, "Cho phép"), (False, "Không cho phép")):
        text, _ = utils._confirm_summary(_card_listing(pet_friendly=value), "anh")
        assert f"🐾 Thú cưng: {word}" in text
        assert "Pet" not in text
        text, _ = feat_intake._confirm_summary(_card_listing(pet_friendly=value), "anh")
        assert f"🐾 Thú cưng: {word}" in text
    text, _ = utils._confirm_summary(
        _card_listing(availability_note="from 08/10"), "anh")
    assert "📅 Trống từ 08/10" in text


def test_t2_status_line_is_whole_on_the_card():
    """IN-22: "📅 Tình t..." was the harness cutting its own log at 160
    characters (cases.py obs(..., 160)); the card itself keeps the line."""
    from core import utils
    note = "Trống từ ngày 08/10, xem nhà buổi chiều sau 15h, báo trước 1 ngày"
    text, _ = feat_intake._confirm_summary(_card_listing(
        availability_note=note, street="Khuê Mỹ Đông 10", district="Ngũ Hành Sơn",
        floor_number=1), "anh")
    assert len(text) > 160
    assert f"📅 Tình trạng: {note}" in text.splitlines()


def test_edit_prompt_buttons_removed_after_text_answer(monkeypatch):
    """tgweb 19/11: "Giá hiện tại ... đổi thành bao nhiêu?" kept its
    "Giữ nguyên" button after the broker typed the new price."""
    from listings import feat_listings
    stripped, finished = [], []

    async def edit_markup(chat_id=None, message_id=None, reply_markup=None, **k):
        stripped.append((chat_id, message_id, reply_markup))

    async def fake_finish(*a, **k):
        finished.append(a)

    monkeypatch.setattr(feat_listings, "_finish_edit", fake_finish)
    q = _Q(5, "editfield:x")
    q.message = type("M", (), {"chat_id": 55, "message_id": 77})()
    monkeypatch.setattr(feat_listings, "usable_listing",
                        lambda uid, lid: {"id": lid, "parsed": {"price_vnd": 10_000_000}})
    monkeypatch.setattr(feat_listings, "get_pronoun", lambda uid: "anh")
    bot = type("B", (), {"edit_message_reply_markup": staticmethod(edit_markup)})()
    ctx = type("C", (), {"user_data": {}, "bot": bot})()
    asyncio.run(feat_listings._prompt_edit_field(q, "tg:1", "price_vnd", 0, "all", ctx))
    assert "Giữ nguyên" in str(q.markup)
    editing = ctx.user_data["editing"]

    replies = []

    async def reply_text(text, **k):
        replies.append(text)
    update = type("Up", (), {
        "message": type("M", (), {"reply_text": staticmethod(reply_text)})(),
        "effective_user": type("U", (), {"id": 5})()})()
    asyncio.run(feat_listings._handle_edit_answer(update, ctx, editing, "12tr"))
    assert finished
    assert stripped == [(55, 77, None)]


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
