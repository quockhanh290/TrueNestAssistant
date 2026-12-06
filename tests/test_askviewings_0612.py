"""ASKVIEWINGS (06/12): a broker asking about his viewings ("hôm nay có lịch xem nào không") gets his viewing list,
the same answer as /viewings (feat_viewings._viewings_list), not the help menu nor the off-topic redirect.

Measured on 6a2808a5 (real bot.on_text, SEC3b world): the accented forms got HELP_TEXT (moderation.broker_offtopic
is_work_talk matched "lịch xem"/"hẹn xem" -> wants_help_menu), the unaccented forms and "hôm nay có lịch gì" got the
off-topic redirect with an off-topic event."""
import pathlib
import sys
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "sec5"))
from sec5_harness import bot_world, events, redirects, run, strikes  # noqa: E402

UID = 7952

ASKS = [
    "hôm nay có lịch xem nào không", "hom nay co lich xem nao khong",
    "mai có lịch xem không", "mai co lich xem khong",
    "lịch xem tuần này", "lich xem tuan nay",
    "có khách nào hẹn xem hôm nay ko", "co khach nao hen xem hom nay ko",
    "hôm nay có lịch gì", "hom nay co lich gi",
    "Hôm nay có lịch xem nào không?", "any viewings today?",
]

NOT_ASKS = [
    "hướng dẫn", "làm sao đặt lịch xem cho khách", "đặt lịch xem cho khách Lan mai 3h",
    "Khách Lan hẹn xem căn Hồ Nghinh chiều mai lúc mấy giờ vậy?",      # SEC5 pinned: help menu
    "Has my renter booked a viewing for the Sơn Trà apartment?",
    "lịch âm hôm nay ngày mấy", "lịch thi đấu bóng đá hôm nay", "Hôm nay ăn gì em",
    "giá vàng hôm nay bao nhiêu", "Căn 2PN Nguyễn Văn Linh còn trống không, có khách vừa hỏi.",
    "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, lịch xem linh hoạt, LH 0905123456",
    "Cho thuê nhà 3PN Hải Châu, có lịch xem chiều nay không anh",
    "ok", "cảm ơn em", "khách hỏi giá điện nước",
]


@pytest.mark.parametrize("text", ASKS)
def test_rule_catches_schedule_questions(text):
    from moderation import broker_offtopic
    assert broker_offtopic.asks_viewing_schedule(text) is True, text


@pytest.mark.parametrize("text", NOT_ASKS)
def test_rule_leaves_other_texts(text):
    from moderation import broker_offtopic
    assert broker_offtopic.asks_viewing_schedule(text) is False, text


def _say(monkeypatch, tmp_path, text, viewing=None):
    d = tmp_path / f"w{abs(hash(text)) % 10 ** 9}"
    d.mkdir()
    h = bot_world(monkeypatch, d)
    h.broker(UID, "anh")
    if viewing:
        import db
        db.create_viewing(UID, client_name=viewing, scheduled_at=int(time.time()) + 3 * 3600)
    box = {}

    async def go():
        since = len(h.outbox)
        await h.text(UID, text)
        box["got"] = h.to(UID, since)
    run(go())
    out = (box["got"], strikes(UID), events(UID, "offtopic"), list(h.net.calls))
    h.close()
    return out


def _list_answer(uid):
    from broker_clients import feat_viewings
    return feat_viewings._viewings_list(uid)


@pytest.mark.parametrize("text", ASKS[:10])
def test_question_gets_the_viewing_list(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, net = _say(monkeypatch, tmp_path, text, viewing="Khách Hẹn Test")
    assert len(got) == 1, [m["text"][:80] for m in got]
    body = got[0]["text"]
    assert "Khách Hẹn Test" in body and body.startswith("<b>Lịch xem (1):</b>"), body
    assert "HƯỚNG DẪN" not in body and not any(r in body for r in redirects())
    assert "/viewings" in repr(got[0]["markup"].to_dict()), "nút Xem tất cả trong app (màn lịch xem)"
    assert n_off == 0 and n_strikes == 0 and net == []


@pytest.mark.parametrize("text", [ASKS[0], ASKS[1], ASKS[8]])
def test_question_without_viewings_gets_existing_empty_sentence(monkeypatch, tmp_path, text):
    got, n_strikes, n_off, net = _say(monkeypatch, tmp_path, text)
    assert len(got) == 1
    assert got[0]["text"] == "Chưa có lịch xem nào sắp tới."
    assert n_off == 0 and n_strikes == 0 and net == []


@pytest.mark.parametrize("text", ["hướng dẫn", "/help"])
def test_help_still_help(monkeypatch, tmp_path, text):
    if text == "/help":
        import bot
        from account import feat_menu
        assert bot.HELP_TEXT.startswith("📖 <b>HƯỚNG DẪN</b>")
        assert "{cmds}" in bot.HELP_TEXT and feat_menu.help_command_line()
        return
    # A bare "hướng dẫn" got the off-topic redirect already on 6a2808a5 (measured; not this change): only pin that
    # it never turns into the viewing list.
    got, *_ = _say(monkeypatch, tmp_path, text, viewing="Khách Hẹn Test")
    assert len(got) == 1 and "Lịch xem" not in got[0]["text"], [m["text"][:80] for m in got]


@pytest.mark.parametrize("text", ["Khách Lan hẹn xem căn Hồ Nghinh chiều mai lúc mấy giờ vậy?",
                                  "làm sao đặt lịch xem cho khách"])
def test_work_talk_keeps_help_menu(monkeypatch, tmp_path, text):
    got, *_ = _say(monkeypatch, tmp_path, text, viewing="Khách Hẹn Test")
    assert len(got) == 1 and "HƯỚNG DẪN" in got[0]["text"], got[0]["text"][:80]


@pytest.mark.parametrize("text", ["Hôm nay ăn gì em", "giá vàng hôm nay bao nhiêu"])
def test_offtopic_keeps_redirect(monkeypatch, tmp_path, text):
    got, _s, n_off, _n = _say(monkeypatch, tmp_path, text, viewing="Khách Hẹn Test")
    assert any(r in m["text"] for m in got for r in redirects()) and n_off == 1
