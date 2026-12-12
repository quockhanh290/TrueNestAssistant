"""1c (Khanh duyệt nguyên văn 12/12, bản A): lời mời một căn mà còn môi giới khác cùng đăng.

Căn chỉ một môi giới, giá đã tăng («raised»), lời nhắc và tin nhiều căn giữ câu cũ.
"""
import pytest

from renter import renter_text

APPROVED = ("Có khách đặt lịch xem căn Hồ Nghinh 2PN của anh. Mức giá nhận khách: 9 triệu. "
            "Căn này còn 2 môi giới khác cùng đăng. Anh xác nhận nếu nhận khách ở mức giá này; "
            "nếu không theo được giá, anh bỏ qua tin này.")
M = 1_000_000


@pytest.fixture(autouse=True)
def pronoun(monkeypatch):
    from db import brokers
    monkeypatch.setattr(brokers, "broker_pronoun", lambda broker_id=None, broker=None: "anh")


def line(kind, others, quoted=9 * M, own_now=9 * M, taken=9 * M, market=None):
    return {"kind": kind, "others": others, "title": "Hồ Nghinh 2PN", "quoted": quoted, "own_now": own_now,
            "taken": taken, "price_vnd": own_now, "market_vnd": market}


@pytest.mark.parametrize("kind", ["lowest", "plain"])
def test_shared_home_reads_the_approved_text_verbatim(kind):
    text, several = renter_text.broker_ask_message(1, [line(kind, 2, quoted=10 * M, market=8 * M)], 1)
    assert text == APPROVED
    assert several is False


def test_pronoun_follows_the_broker(monkeypatch):
    from db import brokers
    monkeypatch.setattr(brokers, "broker_pronoun", lambda broker_id=None, broker=None: "chị")
    text, _ = renter_text.broker_ask_message(1, [line("plain", 1)], 1)
    assert text.startswith("Có khách đặt lịch xem căn Hồ Nghinh 2PN của chị.")
    assert "Chị xác nhận" in text and "chị bỏ qua tin này." in text
    assert "1 môi giới khác" in text


def test_single_broker_keeps_the_running_text():
    text, _ = renter_text.broker_ask_message(1, [line("lowest", 0, quoted=10 * M)], 1)
    assert text.startswith("Khách muốn xem căn Hồ Nghinh 2PN của anh. Giá thấp nhất anh đã đăng")
    assert "môi giới khác cùng đăng" not in text


def test_raised_price_keeps_the_running_text():
    text, _ = renter_text.broker_ask_message(1, [line("raised", 3, own_now=10 * M)], 1)
    assert "tin vẫn ghi 10 triệu" in text
    assert "môi giới khác cùng đăng" not in text


def test_nudge_keeps_the_running_text():
    nudge, _ = renter_text.broker_ask_message(1, [line("plain", 2)], 1, nudge=True)
    assert "môi giới khác cùng đăng" not in nudge


def test_many_homes_p1_lines_verbatim():
    """1c P1 (Khanh duyệt 12/12): shared homes get the new line and no market line; the rest keep theirs."""
    homes = [line("lowest", 2, quoted=10 * M, market=8 * M),
             dict(line("lowest", 0, quoted=10 * M), title="Sơn Trà 1PN"),
             dict(line("raised", 3, own_now=10 * M), title="Mỹ Khê 3PN")]
    text, several = renter_text.broker_ask_message(1, homes, 3)
    assert several is True
    assert text.splitlines() == [
        "Khách chọn 3 căn của anh. Có thể nhận căn này và bỏ căn kia.",
        "1. Hồ Nghinh 2PN: mức giá nhận khách 9 triệu, còn 2 môi giới khác cùng đăng.",
        "2. Sơn Trà 1PN: 9 triệu, giá thấp nhất anh đã đăng.",
        "3. Mỹ Khê 3PN: nhận ở 9 triệu, tin ghi 10 triệu.",
    ]
