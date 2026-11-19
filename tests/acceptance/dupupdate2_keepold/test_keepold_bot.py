"""Bot side of "Căn này vẫn còn trống?" (Khanh 20/11). Data and harness: test_keepold_server.py.

An identical repost gets the question with two answers (Còn trống / Đã thuê) instead of the update
buttons; a tap goes through review_queue.dup_keep_old, the same rule as the mini app.
Never import this file outside pytest.
"""
import asyncio
import pathlib
import sys
from types import SimpleNamespace

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from test_keepold_server import (BROKER, app, gone, identical, pair_d, sec, world)  # noqa: E402,F401
from test_l4b_bot import _Bot, _buttons  # noqa: E402


class _Q:
    def __init__(self, data):
        self.data = data
        self.from_user = SimpleNamespace(id=BROKER)
        self.message = SimpleNamespace(chat_id=BROKER, message_id=77, text="", text_html="")
        self.answers, self.edits = [], []

    async def answer(self, text=None, **kw):
        self.answers.append(text)

    async def edit_message_text(self, text, **kw):
        self.edits.append(text)

    async def edit_message_reply_markup(self, **kw):
        self.edits.append(None)


def _notice(app, token):
    from db import listing_dupupdate as dupupdate
    from intake import feat_intake
    bot = _Bot()
    asyncio.run(feat_intake.send_duplicate_notice(bot, BROKER, dupupdate.get_duplicate_hold(BROKER, token)))
    return bot.sent[0]


def test_1_identical_repost_asks_still_free(app):
    _old, _new, token = identical(app, new_status="submitted")
    sent = _notice(app, token)
    assert "Căn này vẫn còn trống phải không ạ?" in sent["text"], sent["text"]
    data = [b.callback_data for b in _buttons(sent["markup"])]
    labels = [b.text for b in _buttons(sent["markup"])]
    assert len(data) == 2 and any("Còn trống" in t for t in labels) and any("Đã thuê" in t for t in labels), labels
    assert not any("Cập nhật" in t for t in labels), labels


def test_2_a_change_keeps_the_update_buttons(app):
    _old, _new, token = pair_d(app)
    sent = _notice(app, token)
    assert "vẫn còn trống" not in sent["text"]
    assert any("Cập nhật tất cả" in (b.text or "") for b in _buttons(sent["markup"]))


def test_3_tap_rented_marks_old_and_drops_new_then_a_second_tap_does_nothing(app):
    from intake import feat_intake
    old_id, new_id, token = identical(app, new_status="submitted")
    sent = _notice(app, token)
    rented = [b.callback_data for b in _buttons(sent["markup"]) if "Đã thuê" in b.text][0]
    ctx = SimpleNamespace(user_data={}, bot=_Bot())
    q = _Q(rented)
    asyncio.run(feat_intake.dup_action_cb(SimpleNamespace(callback_query=q), ctx))
    assert app.db.get_listing(old_id, path=app.path)["status"] == "rented"
    assert gone(app, new_id)
    q2 = _Q(rented)
    asyncio.run(feat_intake.dup_action_cb(SimpleNamespace(callback_query=q2), ctx))
    assert q2.answers and "đã được trả lời" in (q2.answers[0] or ""), q2.answers
