"""Viec 2: bot khach co ham bat loi chung (nhu bot.py on_error cua bot moi gioi): ghi log, tra 1 cau xin loi
theo ngon ngu khach (5 ngon ngu, en truoc), khong bao gio tu nem loi."""
import asyncio
import logging
import types

from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser


def _handler():
    from renter import feat_renter
    app = feat_renter.build_application("123456:TEST-not-a-real-token")
    assert app.error_handlers, "bot khach chua dang ky error handler"
    return next(iter(app.error_handlers))


def _ctx(env, err):
    return types.SimpleNamespace(bot=FakeBot(env), error=err, user_data={}, chat_data={}, args=[])


def test_error_text_exists_in_five_languages():
    from renter import renter_text
    # TGFIX 07/12: câu en đổi theo đợt câu chữ bot khách 07/12 (Khanh duyệt); không ghim nguyên văn, chỉ giữ ý gốc:
    # câu lỗi có đủ 5 tiếng, không rỗng, không lấy nhầm tên khoá, mỗi tiếng một câu.
    texts = {lang: renter_text.get("error_generic", lang) for lang in ("en", "vi", "ru", "zh", "ko")}
    assert all(t and t.strip() and t != "error_generic" for t in texts.values()), texts
    assert len(set(texts.values())) == 5


def test_error_in_private_chat_apologises_in_renter_language_and_logs(env, caplog):
    from renter import renter_text
    handler = _handler()
    user, chat = FakeUser(771001, "ko"), FakeChat(771001)
    upd = FakeUpdate(user, chat, message=FakeMessage(env, chat, user, text="hi"))
    with caplog.at_level(logging.ERROR):
        asyncio.run(handler(upd, _ctx(env, RuntimeError("boom"))))
    assert [o["text"] for o in env.out] == [renter_text.get("error_generic", "ko")]
    assert any("boom" in r.getMessage() or (r.exc_info and "boom" in str(r.exc_info[1])) for r in caplog.records)


def test_error_on_button_answers_the_query(env):
    handler = _handler()
    user, chat = FakeUser(771002, "en"), FakeChat(771002)
    msg = FakeMessage(env, chat, user, text="old")
    upd = FakeUpdate(user, chat, query=FakeQuery(env, "rb:x", user, msg))
    asyncio.run(handler(upd, _ctx(env, ValueError("x"))))
    assert env.answers, "nut bam khong duoc answer -> Telegram quay mai"
    assert len(env.out) == 1


def test_group_chat_and_no_update_stay_silent(env):
    handler = _handler()
    user, chat = FakeUser(771003, "vi"), FakeChat(-100, "group")
    upd = FakeUpdate(user, chat, message=FakeMessage(env, chat, user, text="hi"))
    asyncio.run(handler(upd, _ctx(env, RuntimeError("x"))))
    asyncio.run(handler(None, _ctx(env, RuntimeError("x"))))
    assert env.out == []


def test_message_not_modified_is_ignored(env):
    from telegram.error import BadRequest
    handler = _handler()
    user, chat = FakeUser(771004, "vi"), FakeChat(771004)
    upd = FakeUpdate(user, chat, message=FakeMessage(env, chat, user, text="hi"))
    asyncio.run(handler(upd, _ctx(env, BadRequest("Message is not modified"))))
    assert env.out == []
