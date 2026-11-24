"""Decision 79 on /kho: the detail page tells the renter that the request goes to the brokers with the lowest market
price written in it. Spec .coord/kho-r2/spec.md. Vietnamese words are Khanh's (decision 78, 23/11)."""
import os
import re

from test_kho_v3 import _card_id, page, web  # noqa: F401
from kho_public_harness import db  # noqa: F401

NOTE_VI = "Yêu cầu xem căn gửi đến môi giới sẽ ghi rõ giá thấp nhất trên thị trường hiện có"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def test_the_note_is_on_the_detail_page(page):
    page.goto(page.base + "/kho/" + _card_id(page))
    page.wait_for_selector(".bar")
    assert NOTE_VI in page.inner_text("body")


def test_the_note_is_translated_in_every_language():
    src = open(os.path.join(ROOT, "webapp", "static", "kho", "kho-i18n.js"), encoding="utf-8").read()
    assert NOTE_VI in src
    key = re.search(r"'([\w.]+)':\s*'%s'" % re.escape(NOTE_VI), src)
    assert key, "the note has its own key"
    assert len(re.findall(r"'%s':\s*'[^']+'" % re.escape(key.group(1)), src)) == 5, "vi, en, ko, zh, ru"
