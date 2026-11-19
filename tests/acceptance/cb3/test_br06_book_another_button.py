"""BR-06 (harness bot gia 17/11, Khanh quyet 19/11): the broker cancels a confirmed viewing; the renter gets the cancelled notice,
and the notice must carry one button, "Book another time" (English first, then 5 languages), that opens the schedule screen
of that request (/schedule/<request>) so the renter can pick a new hour.  Meaning only: the button label is read from
renter_text (schedule_book_other), the target from the real web_app url the bot sent."""
import pytest
import test_cb3_gate_r4 as g
from cb3_harness import L, RENTER_TG, app, booked, prod, rw  # noqa: F401

FAR = g.FAR


def _cancel_notice(app, rw, lang):
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()
    assert g.wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    bot = g.ticks(rw, rw.bot())
    calls = [c for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == RENTER_TG
             and g.says(c["text"], "notice_viewing_cancelled", lang)]
    assert len(calls) == 1, ("harness: exactly one cancelled notice", [c["text"] for c in bot.calls])
    return s, calls[0]


@pytest.mark.parametrize("lang", ["en", "vi", "ru", "zh", "ko"])
def test_the_cancelled_notice_offers_book_another_time(app, rw, lang):
    from renter import renter_text
    s, call = _cancel_notice(app, rw, lang)
    want = renter_text.get("schedule_book_other", lang)
    assert want != "schedule_book_other", "the label key exists"
    assert want in g.labels(call), ("no 'book another time' button", g.labels(call), want)
    assert any("/schedule/" + s.rid in u for u in g.urls(call)), ("button does not open the schedule screen", g.urls(call))


def test_english_label_is_book_another_time_and_vi_is_dat_lich_khac():
    from renter import renter_text
    assert renter_text.get("schedule_book_other", "en") == "Book another time"
    assert renter_text.get("schedule_book_other", "vi") == "Đặt lịch khác"


def test_the_moved_notice_is_unchanged(app, rw):
    """Guard: a MOVED viewing keeps its own button (the schedule title) and gets no 'book another'."""
    from renter import renter_text
    s = booked(app, rw, uids=(L,), slots=FAR, lang="vi")
    rw.tick()
    assert g.wc().reschedule_viewing(L, s.viewing_id, g.vn_ts(3, 15), source="bot")["ok"]
    bot = g.ticks(rw, rw.bot())
    calls = [c for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == RENTER_TG
             and g.says(c["text"], "notice_viewing_changed", "vi")]
    assert len(calls) == 1, [c["text"] for c in bot.calls]
    assert renter_text.get("schedule_book_other", "vi") not in g.labels(calls[0]), g.labels(calls[0])
