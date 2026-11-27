"""BRIDGEBLANK 27/11: tin chép sang Zalo/WA không có hai dòng trống liền nhau.

Lỗi thật (staging 26-27/11, 4/5 thẻ): thẻ tóm tắt có dòng "↗️ (chuyển tiếp từ …)" kẹp giữa hai dòng
trống; cầu bỏ dòng đó nhưng giữ cả hai dòng trống -> "Em tóm tắt lại tin này nhé:" + 2 dòng trống.
"""
import re

from core.utils import _confirm_summary
from intake.bridge_relay import build_bridge_text


def _no_double_blank(text):
    assert not re.search(r"\n[ \t]*\n[ \t]*\n", text), repr(text)


def test_forwarded_summary_card_has_one_blank_line_after_head():
    listing = {"id": "L1", "broker_id": 1, "parsed": {"property_type": "apartment", "bedrooms": 1,
                                         "district": "Cẩm Lệ", "price_vnd": 6_000_000}}
    html_text, _ = _confirm_summary(listing, pn="anh", forward_source="Zalo")
    assert "chuyển tiếp từ" in html_text           # thẻ Telegram vẫn giữ dòng nguồn
    text, _ = build_bridge_text(html_text, [{"label": "Đúng rồi, lưu tin", "data": "cfm:save:x"}])
    assert "chuyển tiếp từ" not in text
    lines = text.split("\n")
    assert lines[0] == "Em tóm tắt lại tin này nhé:", lines[:3]
    assert lines[1] == "" and lines[2].strip(), lines[:3]   # đúng một dòng trống rồi tới nội dung
    _no_double_blank(text)


def test_dropped_line_between_blanks_mid_message_collapses_to_one():
    html_text = "Câu đầu\n\nMở mini app Telegram để xem\n\nCâu cuối\n\n\nHết"
    text, _ = build_bridge_text(html_text, [])
    assert "Câu đầu\n\nCâu cuối" in text, repr(text)
    assert "Câu cuối\n\nHết" in text, repr(text)
    _no_double_blank(text)
