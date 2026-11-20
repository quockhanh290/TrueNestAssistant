"""Khanh 20/11 (TK3 staging): the name question printed the template word '(tên Telegram)'
instead of the real name; the 'send photos' line sat above 'kept 5 days' and both said 5."""
import inspect
import re

import bot
from intake import feat_intake


def test_name_question_uses_real_telegram_name_not_template():
    q = bot._dname_question("anh", {"username": None, "display_name": "Test Abc"})
    assert "(Test Abc)" in q and "(tên Telegram)" not in q


def test_name_question_prefers_username_then_name_field():
    assert "(@kevin)" in bot._dname_question("anh", {"username": "kevin", "display_name": "K"})
    assert "(Test Abc)" in bot._dname_question("chị", {"name": "Test Abc"})


def test_name_question_without_any_name_drops_the_brackets():
    q = bot._dname_question("anh", {})
    assert "(" not in q and "bằng tên Telegram nhé" in q
    assert "(" not in bot._dname_question("anh", None)


def test_photo_wait_line_says_after_this_post_and_five_seconds():
    src = inspect.getsource(feat_intake)
    m = re.search(r"Em nhận bài mới rồi! \{pn\.capitalize\(\)\} (gửi ảnh[^\"]*)📥", src)
    assert m, "câu chờ ảnh không tìm thấy"
    assert "ngay sau tin này" in m.group(1) and "5 giây" in m.group(1)
    assert "5s" not in m.group(1)
