"""TRIALFIX quote: tin tra loi trich dan phai gui duoc qua Message that cua python-telegram-bot.

Loi that 5/11 06:09: ValueError "allow_sending_without_reply and reply_parameters are mutually
exclusive" o feat_intake._handle_single_photo (nhanh "ask"), vi _quote_kwargs them
reply_to_message_id + allow_sending_without_reply vao Message.reply_text (PTB tu dung reply_parameters).
Bai kiem dung telegram.Bot / Message that, chi thay phan gui mang.
Chay: python -m pytest tests/acceptance/trialfix/test_trialfix_quote.py -q -p no:cacheprovider
"""
import asyncio
import os
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

os.environ.setdefault("LISTING_AI", "0")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import telegram  # noqa: E402
from telegram import Bot, Chat, Message, Update, User  # noqa: E402

from intake import feat_intake  # noqa: E402


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


class _Net:
    """Thay dung phan gui mang cua Bot that: ghi lai du lieu, tra ve Message hop le."""

    def __init__(self):
        self.calls = []

    def install(self, bot):
        async def _post(endpoint, data=None, *a, **k):
            self.calls.append((endpoint, dict(data or {})))
            return {"message_id": 900 + len(self.calls), "date": 1700000000,
                    "chat": {"id": 42, "type": "private"}, "text": "x"}
        bot._post = _post  # Bot.send_message -> _send_message -> _post (khong cham mang)


def _real_message(net, message_id=77):
    bot = Bot("123:ABC")
    net.install(bot)
    chat = Chat(id=42, type="private")
    msg = Message(message_id=message_id, date=None, chat=chat,
                  from_user=User(id=42, first_name="B", is_bot=False))
    msg.set_bot(bot)
    return msg, bot


def _quoted_id(data):
    rp = data.get("reply_parameters")
    if rp is not None:
        return getattr(rp, "message_id", None) or (rp.get("message_id") if isinstance(rp, dict) else None)
    return data.get("reply_to_message_id")


def test_single_photo_ask_branch_sends_question_quoting_the_photo():
    net = _Net()
    msg, bot = _real_message(net, message_id=77)
    update = Update(update_id=1, message=msg)
    ctx = SimpleNamespace(bot=bot, user_data={}, application=None)
    uid = 42
    rows = [{"id": 1, "label": "Studio Mỹ Khê"}, {"id": 2, "label": "2PN Sơn Trà"}]
    feat_intake._buffers.pop(uid, None)
    with patch.object(feat_intake.db, "list_broker_listings", return_value=[]),          patch.object(feat_intake, "get_pronoun", return_value="anh"),          patch.object(feat_intake.db, "route_photo",
                      return_value={"kind": "ask", "rows": rows}),          patch.object(feat_intake.db, "hold_photos_for_choice", return_value=5),          patch.object(feat_intake.paste_drafts, "photo_target_label",
                      side_effect=lambda r: r["label"]):
        # khong duoc nem loi (loi that: ValueError tu PTB)
        _run(feat_intake._handle_single_photo(update, ctx, uid, msg, "file_x"))
        # FIX5 (Khanh 29/11): with two kept posts the photo waits quietly 5 minutes; the question comes when the
        # window ends (the fake clock does not run loop.call_later, so call the timer's callback here).
        entry = feat_intake._quiet_photos.pop(uid, None)
        assert entry and entry["photos"] == ["file_x"], entry
        if entry.get("timer"):
            entry["timer"].cancel()
        feat_intake._quiet_photos[uid] = entry
        _run(feat_intake._quiet_photos_expired(uid, ctx, entry))
    sent = [d for ep, d in net.calls if ep == "sendMessage"]
    # Q11 20/11: biên nhận ảnh gửi trước câu hỏi
    asks = [d for d in sent if "ảnh này vào căn/bài nào" in d["text"]]
    assert len(asks) == 1, net.calls
    assert _quoted_id(asks[0]) == 77, "tin hoi phai trich dan tin anh goc"
    assert len(sent) <= 2, net.calls


@pytest.mark.parametrize("method,args", [("reply_text", ("x",))])
def test_quote_kwargs_are_accepted_by_real_message_reply(method, args):
    """Moi cho truyen _quote_kwargs vao phuong thuc cua Message deu phai chay duoc."""
    net = _Net()
    msg, _ = _real_message(net)
    sender = getattr(msg, method)
    kwargs = feat_intake._quote_kwargs(5, sender)
    _run(sender(*args, **kwargs))
    sent = [d for ep, d in net.calls if ep == "sendMessage"]
    assert len(sent) == 1
    assert _quoted_id(sent[0]) == 5


def test_quote_kwargs_still_fine_for_bot_send_message():
    """Doi chung: ctx.bot.send_message nhan ca hai kwargs, giu nguyen."""
    net = _Net()
    _, bot = _real_message(net)
    kwargs = feat_intake._quote_kwargs(5, bot.send_message)
    _run(bot.send_message(42, "x", **kwargs))
    assert _quoted_id([d for ep, d in net.calls][0]) == 5
