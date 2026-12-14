"""SAVEMSG 12/12 (Khanh «Sửa đi»): bấm «✅ Đúng rồi, lưu tin» không còn thay tin tóm tắt căn bằng «Đã lưu ✅».

Lưu thành công qua nút: tin tóm tắt chỉ bị gỡ hàng nút (giữ nguyên chữ), «Đã lưu ✅ … Nhập tiếp căn nữa không?»
+ nút Nhập tiếp/Xong là TIN MỚI trong cùng chat (như đường gõ chữ). Câu báo lỗi/chặn ngắn vẫn sửa tại chỗ.
Mọi đường lưu qua nút (bấm Lưu, «vẫn lưu» sau hỏi trùng, điền trường thiếu bằng nút, nút số từ cầu Zalo/WA)
đi qua cùng một chỗ: feat_intake._try_final_submit_in_channel.
"""
import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from intake import feat_intake

UID = 97120
LISTING = {"id": "L-savemsg", "broker_id": UID, "parsed": {
    "electricity_price": 3500, "electricity_unit": "kwh", "water_price": 100000,
    "water_unit": "person", "management_fee": 200000}, "content_hash": None,
    "photo_file_ids": ["p1"], "raw_text": "căn test"}


class Bot:
    def __init__(self, fail_send=False):
        self.sent, self.fail_send = [], fail_send

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        if self.fail_send:
            raise RuntimeError("send failed")
        self.sent.append(SimpleNamespace(chat_id=chat_id, text=text, reply_markup=reply_markup, kw=kw))
        return SimpleNamespace(message_id=555)


class Query:
    """The tapped summary card (CallbackQuery)."""

    def __init__(self, fail_markup=False):
        self.edits, self.markups, self.fail_markup = [], [], fail_markup

    async def edit_message_text(self, text, reply_markup=None, **kw):
        self.edits.append(SimpleNamespace(text=text, reply_markup=reply_markup, kw=kw))

    async def edit_message_reply_markup(self, reply_markup=None, **kw):
        if self.fail_markup:
            raise RuntimeError("Message can't be edited")
        self.markups.append(reply_markup)


class Message:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append(SimpleNamespace(text=text, reply_markup=reply_markup, kw=kw))


def _ctx(bot):
    return SimpleNamespace(bot=bot, user_data={"dup_confirmed": True})


def _run(update_or_q, ctx, via_callback, listing=LISTING):
    async def _false(*a, **k):
        return False

    async def _none(*a, **k):
        return None

    with patch.object(feat_intake.db, "get_listing", return_value=listing), \
         patch.object(feat_intake.photo_rules, "can_save", return_value=(True, None)), \
         patch.object(feat_intake.write_core, "submit_listing", return_value={"submitted": True}), \
         patch.object(feat_intake.listing_photos, "list_entries", return_value=[]), \
         patch("listings.feat_write._maybe_write_post_finish", _false), \
         patch.object(feat_intake, "listing_line", return_value="Căn Sơn Trà"), \
         patch.object(feat_intake.db, "count_broker_listings", return_value=3), \
         patch.object(feat_intake.bridge_db, "active_channel", return_value=None), \
         patch.object(feat_intake, "_promote_next_confirming", _none):
        return asyncio.run(feat_intake._try_final_submit_in_channel(
            update_or_q, ctx, UID, LISTING["id"], UID, "anh", via_callback))


def _buttons(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row]


def _assert_save_message(msg):
    assert msg.text.startswith("Đã lưu ✅ (Căn Sơn Trà)")
    assert "Nhập tiếp căn nữa không?" in msg.text
    assert msg.kw.get("parse_mode") == "HTML"
    assert _buttons(msg.reply_markup) == ["batch:more", "batch:done"]


def test_tap_save_keeps_card_and_sends_one_new_save_message():
    bot, q = Bot(), Query()
    assert _run(q, _ctx(bot), via_callback=True) is True
    assert q.edits == []                    # the summary text is never replaced
    assert q.markups == [None]              # only its buttons are removed
    assert len(bot.sent) == 1 and bot.sent[0].chat_id == UID
    _assert_save_message(bot.sent[0])


def test_tap_from_missing_field_button_update_form_same_rule():
    # _handle_answer / form path: an Update carrying callback_query (no message)
    bot, q = Bot(), Query()
    update = SimpleNamespace(callback_query=q, message=None)
    assert _run(update, _ctx(bot), via_callback=True) is True
    assert q.edits == [] and q.markups == [None]
    assert len(bot.sent) == 1
    _assert_save_message(bot.sent[0])


def test_typed_confirm_unchanged_reply_text():
    bot, msg = Bot(), Message()
    assert _run(SimpleNamespace(message=msg), _ctx(bot), via_callback=False) is True
    assert bot.sent == []
    assert len(msg.replies) == 1
    _assert_save_message(msg.replies[0])


def test_short_error_via_button_still_edits_in_place():
    bot, q = Bot(), Query()
    assert _run(q, _ctx(bot), via_callback=True, listing=None) is False
    assert [e.text for e in q.edits] == ["Tin này không còn nữa."]
    assert q.markups == [] and bot.sent == []


def test_blocked_save_via_button_still_edits_in_place():
    bot, q = Bot(), Query()
    with patch.object(feat_intake.photo_rules, "can_save", return_value=(False, "no_photo")):
        async def _go():
            return await feat_intake._try_final_submit_in_channel(
                q, _ctx(bot), UID, LISTING["id"], UID, "anh", True)
        with patch.object(feat_intake.db, "get_listing", return_value=LISTING):
            assert asyncio.run(_go()) is False
    assert [e.text for e in q.edits] == [feat_intake.photo_rules.REASON_MESSAGES["no_photo"]]
    assert bot.sent == []


def test_button_removal_failure_still_sends_new_message():
    bot, q = Bot(), Query(fail_markup=True)
    assert _run(q, _ctx(bot), via_callback=True) is True
    assert q.edits == []
    assert len(bot.sent) == 1
    _assert_save_message(bot.sent[0])


def test_send_failure_is_logged_and_falls_back_to_edit(caplog):
    bot, q = Bot(fail_send=True), Query()
    with caplog.at_level("WARNING"):
        assert _run(q, _ctx(bot), via_callback=True) is True
    assert "SAVEMSG" in caplog.text
    assert len(q.edits) == 1                # never silent: the old in-place answer
    assert q.edits[0].text.startswith("Đã lưu ✅")
