"""TOASTEN 12/12 (Khanh duyet ca bang): the toast of a tapped button (answerCallbackQuery) speaks the broker's language.

answerCallbackQuery has no chat_id: bot.install_early_handlers remembers callback_query.id -> from_user.id for any
callback, group and inline included since ENALL3 (tgkit.lang_request.remember), and lang_request.rewrite looks the broker up by the id. TABLE is the table
Khanh approved word for word on 12/12 (A = English already approved, B = new): every row must come out of to_en in
exactly that English once the address word / number is filled in, as the code fills it.
"""
import pathlib
import sqlite3
import sys
from contextlib import closing
from types import SimpleNamespace as NS

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "consent"))

from consent_harness import NEWB, rw  # noqa: E402,F401

# (row, Vietnamese as the code writes it, approved English)
TABLE = [
    ("A1", "Nút này đã cũ, {pn} bấm Menu để làm tiếp giúp em nhé.", "This button is out of date. Tap Menu to carry on."),
    ("A2", "Đã quá 10 phút, không thể chọn lại.", "It's been more than 10 minutes, so this can't be changed any more."),
    ("A3", "Không thể chuyển tin sang trạng thái này.", "This listing can't be moved to that status."),
    ("A4", "Tin còn thiếu thông tin bắt buộc, {pn} bổ sung giúp em nhé.", "The listing is missing required info. Please add it."),
    ("A5", "Em chưa đăng lại tin này được: {pn} còn phí quá {n} ngày chưa thanh toán. Thanh toán xong, em đăng tiếp.", "This listing can't be reposted yet: you have fees over {n} days overdue. Once they are paid, you can repost it."),
    ("A6", "Tin cũ không còn nữa.", "The old post no longer exists."),
    ("A7", "Đã lưu khách ✓", "Client saved ✓"),
    ("B1", "Không có quyền.", "You don't have permission."),
    ("B2", "Báo cáo này không còn lượt phạt để gỡ.", "This report has no penalty left to remove."),
    ("B3", "Đã gỡ phạt ✓", "Penalty removed ✓"),
    ("B4", "Đã bỏ qua báo cáo.", "Report dismissed."),
    ("B5", "Báo cáo đã xử lý hoặc không thể phạt.", "This report was already handled or can't be penalised."),
    ("B6", "Đã phạt môi giới.", "Broker penalised."),
    ("B7", "Chỉ admin mới xác nhận được ạ.", "Only an admin can confirm this."),
    ("B8", "Lệnh này chỉ dành cho admin ạ.", "This command is for admins only."),
    ("B9", "Đã xử lý rồi", "Already handled"),
    ("B10", "Đã gửi rồi", "Already sent"),
    ("B11", "Đã xoá rồi", "Already deleted"),
    ("B12", "Lựa chọn này không còn dùng được.", "This option isn't available any more."),
    ("B13", "Đã xong rồi ạ.", "That's already done."),
    ("B14", "Nút này không dành cho {pn}.", "This button isn't for you."),
    ("B15", "Yêu cầu này đã đóng, không kết nối được nữa.", "This request is closed, so it can't be connected any more."),
    ("B16", "{Pn} đã gửi rồi, đang chờ bên kia phản hồi ạ.", "Already sent. Waiting for the other side to reply."),
    ("B17", "Tối đa 3 căn thôi ạ!", "Up to 3 listings only!"),
    ("B17", "Tối đa {n} căn thôi ạ!", "Up to {n} listings only!"),
    ("B18", "Tin này không nằm trong danh sách chọn.", "This listing isn't in the list to pick from."),
    ("B19", "{Pn} tích ít nhất 1 căn nhé!", "Tick at least 1 listing!"),
    ("B20", "Đã gửi rồi.", "Already sent."),
    ("B21", "Em đã tắt chế độ thư ký và xóa dữ liệu kết nối. Bấm Bật chế độ thư ký để dùng lại. Muốn gỡ hẳn bot: Cài đặt > Chat Automation.", "I've turned secretary mode off and deleted the connection data. Tap Turn on secretary mode to use it again. To remove the bot completely: Settings > Chat Automation."),
    ("B22", "Chế độ thư ký đang tắt.", "Secretary mode is off."),
    ("B23", "Chế độ thư ký đang thử nội bộ, em sẽ báo {pn} khi mở rộng.", "Secretary mode is in internal testing. I'll let you know when it opens up."),
    ("B24", "Đã bật chế độ thư ký ✅", "Secretary mode is on ✅"),
    ("B25", "Thẻ này không còn khả dụng.", "This card is no longer available."),
    ("B26", "Để bật xong chế độ thư ký, {pn} vào Cài đặt > Chat Automation và thêm bot này.", "To finish turning on secretary mode, go to Settings > Chat Automation and add this bot."),
    ("B27", "Chế độ thư ký đang bật.", "Secretary mode is on."),
    ("B28", "Chưa gửi được cho khách. Nội dung đã được soạn sẵn ở trên.", "Couldn't send to the client. The text is ready above."),
    ("B29", "Đã bỏ qua.", "Skipped."),
    ("B30", "Hiện không còn căn nào của {pn} phù hợp với khách này.", "None of your listings match this client right now."),
    ("B31", "Em chưa soạn được tin nhắn.", "I couldn't draft the message."),
    ("B32", "Khách đã cung cấp đủ thông tin cần thiết.", "The client gave all the details needed."),
    ("B33", "Chưa có nội dung để gửi.", "Nothing to send yet."),
    ("B34", "{Pn} đã có khách cùng tên trong mục Quản lý khách.", "You already have a client with this name in Clients."),
    ("B35", "Em chưa lưu được khách này. {Pn} có thể thêm khách trực tiếp trong mục Quản lý khách nhé.", "Couldn't save this client. You can add them directly in Clients."),
    ("B36", "Mục này đã được xử lý rồi ạ.", "This item has already been handled."),
    ("B37", "Em đã bỏ qua phần này rồi ạ.", "This part is already skipped."),
    ("B38", "{Pn} xác nhận tin đang hiện trước nhé 🙏", "Please confirm the post on screen first 🙏"),
    ("B39", "Câu hỏi này đã được trả lời rồi ạ ✓", "This question has already been answered ✓"),
    ("B40", "{Pn} chọn giúp em nhé 👆", "Please pick one 👆"),
    ("B41", "Lựa chọn này không còn nữa ạ.", "This option no longer exists."),
    ("B42", "Lựa chọn này không hợp lệ ạ.", "This option isn't valid."),
    ("B43", "Câu hỏi này đã hết hạn sau 3 ngày ạ. {Pn} gửi lại tin nếu vẫn cần nhé.", "This question expired after 3 days. Send the post again if you still need it."),
    ("B44", "Câu hỏi này đã được xử lý rồi ạ ✓", "This question has already been handled ✓"),
    ("B45", "Tin này đã xử lý rồi ạ", "This post has already been handled."),
    ("B46", "Em không tìm thấy tin này.", "Couldn't find this listing."),
    ("B46", "Chọn loại căn trước ạ.", "Pick the property type first."),
    ("B47", "Câu hỏi này đã hết hạn ạ.", "This question has expired."),
    ("B48", "Trường này đã được trả lời rồi ạ.", "This field is already answered."),
    ("B49", "Phiên cập nhật tin cũ đã hết hoặc tin không còn nữa.", "This update session has ended or the listing no longer exists."),
    ("B50", "Tin này không thuộc về {pn} hoặc không còn nữa.", "This listing isn't yours or no longer exists."),
    ("B51", "Em chưa cập nhật được tin này, {pn} mở tin trong app kiểm tra lại giúp em nhé.", "Couldn't update this listing. Please open it in the app and check."),
    ("B52", "Tin này không còn nữa.", "This listing no longer exists."),
    ("B53", "Tin này đã thay đổi ở nơi khác, em chuyển sang tin tiếp theo nhé.", "This listing was changed elsewhere, so I'm moving on to the next one."),
    ("B54", "Đã cập nhật: vẫn còn trống ✓", "Updated: still available ✓"),
    ("B55", "Không thể cập nhật tin này vì tin không còn tồn tại hoặc đã thay đổi.", "Can't update this listing because it no longer exists or has changed."),
    ("B56", "Đã đánh dấu đã cho thuê ✓ Chúc mừng {pn}!", "Marked as rented ✓ Congrats!"),
    ("B57", "Đã đánh dấu chưa chắc. Khi chắc căn còn trống, bấm Còn trống.", "Marked as unsure. When you're sure it's still available, tap Available."),
    ("B58", "Chưa ghi được, thử lại sau ạ.", "Couldn't save that. Please try again later."),
    ("B59", "Câu hỏi này không gửi cho tài khoản này ạ.", "This question wasn't sent to this account."),
    ("B60", "Câu hỏi này không còn hiệu lực ạ.", "This question is no longer valid."),
]

# B18, B21, B23, B25, B28, B31, B32: ENALL (approved earlier) already had an English for the same key; ENALL2 merge 12/12
# kept the ENALL English (one key, one English) and dropped the TOASTEN row from the data file.
# A5 already had an approved bot English (dot 1) before this table; the data file keeps it (one key, one English).
A5_BOT_EN = "I can't repost this listing yet: you have a fee more than 7 days overdue. Once it's paid, I'll post it again."


def _set_lang(uid, value):
    from core import config, broker_lang
    from db.core import _migrate_broker_ui_lang
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        _migrate_broker_ui_lang(conn)
        conn.execute("UPDATE brokers SET ui_lang = ? WHERE user_id = ?", (value, uid))
        conn.commit()
    broker_lang.forget(uid)


def _tap(cq_id, uid, chat_type="private", message=True):
    msg = NS(chat=NS(type=chat_type)) if message else None
    return NS(callback_query=NS(id=cq_id, from_user=NS(id=uid), message=msg))


def _answer(cq_id, text):
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter as R
    return RequestData([R.from_input("callback_query_id", cq_id), R.from_input("text", text),
                        R.from_input("show_alert", True)])


def _text(rd):
    return {p.name: p.value for p in rd._parameters}["text"]


def _fill(vi, word="chị"):
    return vi.replace("{pn}", word).replace("{Pn}", word.capitalize()).replace("{n}", "7")


@pytest.fixture(autouse=True)
def _fresh_map():
    from tgkit import lang_request
    lang_request._cq_users.clear()
    yield
    lang_request._cq_users.clear()


@pytest.fixture
def broker(rw):
    rw.named_broker(NEWB)
    return NEWB


def test_en_broker_toast_goes_out_in_english(broker):
    from tgkit import lang_request
    _set_lang(broker, "en")
    lang_request.remember(_tap("cq-en", broker))
    vi = _fill("Nút này không dành cho {pn}.")
    new = lang_request.rewrite("answerCallbackQuery", _answer("cq-en", vi))
    assert new is not None and _text(new) == "This button isn't for you."
    params = {p.name: p.value for p in new._parameters}
    assert params["callback_query_id"] == "cq-en" and params["show_alert"] is True


def test_vi_broker_toast_is_unchanged(broker):
    from tgkit import lang_request
    _set_lang(broker, "vi")
    lang_request.remember(_tap("cq-vi", broker))
    assert lang_request.rewrite("answerCallbackQuery", _answer("cq-vi", "Đã gửi rồi.")) is None


def test_group_chat_and_inline_message_toast_follow_the_tapper(broker):
    """ENALL3 12/12: the toast is shown only to the tapper, so a tap in a group or on an inline message is English
    for an English broker too; an unknown id still stays Vietnamese."""
    from tgkit import lang_request
    _set_lang(broker, "en")
    lang_request.remember(_tap("cq-grp", broker, chat_type="supergroup"))
    lang_request.remember(_tap("cq-inline", broker, message=False))
    assert set(lang_request._cq_users) == {"cq-grp", "cq-inline"}
    vi = _fill("Nút này không dành cho {pn}.")
    for cq in ("cq-grp", "cq-inline"):
        new = lang_request.rewrite("answerCallbackQuery", _answer(cq, vi))
        assert new is not None and _text(new) == "This button isn't for you."
    assert lang_request.rewrite("answerCallbackQuery", _answer("cq-never-seen", vi)) is None
    lang_request._cq_users.clear()
    lang_request.remember(NS(callback_query=None))          # a message update: nothing, no error
    lang_request.remember(None)
    lang_request.remember(NS(callback_query=NS(id="cq-x", from_user=None, message=None)))
    assert lang_request._cq_users == {}


def test_map_is_bounded_and_drops_the_oldest(broker):
    from tgkit import lang_request
    for i in range(lang_request._CQ_MAX + 5):
        lang_request.remember(_tap(f"cq{i}", broker))
    assert len(lang_request._cq_users) == lang_request._CQ_MAX
    assert "cq0" not in lang_request._cq_users and f"cq{lang_request._CQ_MAX + 4}" in lang_request._cq_users


@pytest.mark.parametrize("row,vi,en", TABLE, ids=[f"{r}-{i}" for i, (r, _, _) in enumerate(TABLE)])
def test_every_table_row_has_its_approved_english(row, vi, en):
    from core.bot_text_en import to_en
    got = to_en(_fill(vi))
    if row == "A5":
        assert got == A5_BOT_EN
    else:
        assert got == en.replace("{n}", "7"), (row, vi)


def test_table_size():
    rows = {r for r, _, _ in TABLE}
    assert len([r for r in rows if r.startswith("B")]) == 60 and len([r for r in rows if r.startswith("A")]) == 7


def test_secretary_not_allowed_message_is_translated_on_send_message_too(broker):
    """T_NOT_ALLOWED is also sent with send_message: the same table entry turns it English there."""
    from broker_clients import feat_secretary
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter as R
    from tgkit import lang_request
    _set_lang(broker, "en")
    vi = feat_secretary.T_NOT_ALLOWED.format(pn="chị") if "{pn}" in feat_secretary.T_NOT_ALLOWED \
        else feat_secretary.T_NOT_ALLOWED
    new = lang_request.rewrite("sendMessage", RequestData([R.from_input("chat_id", broker), R.from_input("text", vi)]))
    assert new is not None and _text(new) == "Secretary mode is in internal testing. I'll let you know when it opens up."


@pytest.mark.parametrize("kind,en", [("A", "Already chosen"), ("G", "Already sent"), ("K", "Already deleted")])
def test_choice_lock_toast_has_english_for_every_kind(kind, en):
    import bot
    assert bot._BrokerLockTexts.toast(kind, "en") == en
    assert bot._BrokerLockTexts.toast(kind, None) == bot.CHOICE_LOCK_TOASTS[kind]


def test_remember_handler_runs_in_its_own_group_before_every_other():
    import bot
    from tgkit import lang_request
    added = []
    app = NS(add_handler=lambda h, group=0: added.append((h, group)))
    bot.install_early_handlers(app)
    mine = [g for h, g in added if getattr(h, "callback", None) is lang_request.remember_callback]
    assert mine == [lang_request.REMEMBER_GROUP]
    others = [g for h, g in added if getattr(h, "callback", None) is not lang_request.remember_callback]
    assert lang_request.REMEMBER_GROUP < min(others)
