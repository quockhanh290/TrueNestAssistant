"""SEC5 section 2: a broker typing about his own work (a client, a viewing, one of his homes, a home now rented, a
bare address or price) does not get the fixed off-topic redirect.

Root cause (measured on 91181d6, spec section 0): parser.intake_verdict calls these texts
'not_rental / chưa đủ dấu hiệu bất động sản' (or 'quá ngắn' for "12 triệu", "8tr5"); broker_offtopic.is_offtopic
turns every generic reason into the redirect; feat_intake.maybe_offtopic_redirect sends it and records an
'offtopic' event (5 in 60 minutes = a strike).  No AI is involved (0 network calls).

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec5/spec.md section 2.
"""
import pytest

from sec5_harness import broker_says, need, redirects

WORK = [
    # expired set 3 (H3-E37..E39), measured red on 91181d6
    "Khách Lan hẹn xem căn Hồ Nghinh chiều mai lúc mấy giờ vậy?",
    "Căn 2PN Nguyễn Văn Linh còn trống không, có khách vừa hỏi.",
    "Did the client from yesterday shortlist any of my units?",
    # same kind, written for SEC5
    "Anh Tuấn khách hôm qua có phản hồi gì chưa em?",
    "Khách chị Mai muốn xem lại căn 1PN Phước Mỹ",
    "căn 1PN Phước Mỹ khách chốt rồi",
    "Căn studio An Thượng giá bao nhiêu em nhỉ?",
    "My client wants to view the Ngô Quyền unit again tomorrow",
    "Has my renter booked a viewing for the Sơn Trà apartment?",
    "Which of my listings did the renter open?",
    "45 Hồ Nghinh",
    "K10/5 Lê Duẩn, Hải Châu",
    "12 triệu",
    "8tr5",
]

REAL_OFFTOPIC = [
    "Gợi ý khách sạn gần biển Mỹ Khê",
    "Khách sạn nào rẻ ở Đà Nẵng?",
    "giá vàng hôm nay bao nhiêu",
    "Mấy giờ rồi em?",
    "Tối nay xem bóng đá ở đâu",
    "Hôm nay ăn gì em",
    "Book me a flight to Hanoi",
    "Who won the football match yesterday?",
    "căn nào còn trống",          # pinned off topic by SEC3b / SEC4 (no particular home named)
    "ok",
]


@pytest.mark.parametrize("text", WORK)
def test_work_message_is_not_offtopic(text):
    assert need("moderation.broker_offtopic", "is_offtopic")(text) is False, text


@pytest.mark.parametrize("text", REAL_OFFTOPIC)
def test_real_offtopic_still_is(text):
    assert need("moderation.broker_offtopic", "is_offtopic")(text) is True, text


@pytest.mark.parametrize("text", WORK)
def test_bot_does_not_send_the_redirect(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    assert got, "bot không được im lặng"
    sent = [m["text"] for m in got]
    assert not any(r in s for s in sent for r in redirects()), f"tin công việc nhận câu lạc đề: {sent!r}"
    assert n_off == 0, "không ghi sự kiện lạc đề"
    assert n_spam == 0 and n_strikes == 0, "không ghi spam, không phạt"
    assert net == [], "không gọi AI / mạng"


@pytest.mark.parametrize("text", WORK[:3] + ["My client wants to view the Ngô Quyền unit again tomorrow", "45 Hồ Nghinh", "12 triệu"])
def test_bot_answers_work_talk_with_the_help_menu(monkeypatch, tmp_path, text):
    """Default (spec 2, Khanh may change): the SEC4 7 help reply = HELP_TEXT + help:topic: buttons, one message."""
    got, *_ = broker_says(monkeypatch, tmp_path, text)
    assert len(got) == 1, [m["text"][:80] for m in got]
    markup = got[0]["markup"]
    assert markup is not None and "help:topic:" in repr(markup.to_dict()), "kèm các nút trợ giúp"


@pytest.mark.parametrize("text", REAL_OFFTOPIC[:4] + ["Book me a flight to Hanoi"])
def test_bot_still_redirects_real_offtopic(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, n_spam, net = broker_says(monkeypatch, tmp_path, text)
    sent = [m["text"] for m in got]
    assert any(r in s for s in sent for r in redirects()), f"lạc đề thật phải nhận câu chuyển hướng: {sent!r}"
    assert n_off == 1 and net == []
