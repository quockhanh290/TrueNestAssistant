"""REDFIX4 13/12: regressions for the real bugs found while sorting the nightly reds.

1. The Vietnamese star question (review_ask / review_thanks) was stored with a raw "[[you]]" in _TEXT["vi"]
   (PUBRATE 50cc805e rendered it only inside renter_text.get). The web debrief step reads _TEXT raw through
   broker_review.texts(), so a Vietnamese renter on the mini app read "Nếu [[you]] thuê căn...".
2. The kho funnel's first step kept the label "Xem kho" after KHOCAN2 (a468437e) renamed it to "Xem danh mục".
"""
import re

from renter import broker_review, renter_text

_RAW = re.compile(r"\[\[[Yy]ou\]\]")


def test_web_review_texts_have_no_raw_address_word():
    texts = broker_review.texts("vi")
    raw = {k: v for k, v in texts.items() if _RAW.search(v)}
    assert not raw, raw
    assert "bạn thuê căn" in texts["review_ask"], texts["review_ask"]


def test_no_vietnamese_renter_text_keeps_a_raw_address_word():
    raw = [k for k, v in renter_text._TEXT["vi"].items() if isinstance(v, str) and _RAW.search(v)]
    assert raw == [], raw


def test_bot_review_ask_is_unchanged():
    got = renter_text.get("review_ask", "vi", broker="Linh", at="09:00")
    assert got == ("Linh hỗ trợ buổi xem lúc 09:00 thế nào? Nếu bạn thuê căn qua môi giới này, "
                   "số sao bạn chấm sẽ được gộp ẩn danh vào điểm công khai của họ."), got


def test_kho_funnel_first_step_says_danh_muc():
    from db import kho_metrics
    assert kho_metrics.FUNNEL[0] == ("view", "Xem danh mục"), kho_metrics.FUNNEL[0]
    assert not any("kho" in label.lower() for _key, label in kho_metrics.FUNNEL)
