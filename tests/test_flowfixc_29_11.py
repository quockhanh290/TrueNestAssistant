"""FLOWFIX-C (Khanh 29/11): a /s/ renter who booked inside the renter bot hears the broker's answer in the bot.

Events: broker confirms, moves the time, declines; the request expires. Only a renter the bot can reach
(signed Telegram id on the booking AND a chat with the renter bot) gets a message; everyone else keeps the
/s/ page, which shows the newest state when opened again (booking-status by code).
Real paths: handle_booking (the /s/ route's function) with a signed id, the broker's own bot taps, write_core,
db.share.expire_share_bookings, and the renter bot job feat_share_guest.share_guest_tick with a fake bot.
"""
import asyncio
import pathlib
import sys

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import (BAND, BROKER, DAY, PHONE, FakeBot, booked, ctx_with, _in_thread, expire,  # noqa: E402
                          leaks, listing, post_book, q, set_vn_clock, share_page, state_of, vn_ts, world)
import db  # noqa: E402

TG = 7700123456       # a renter-bot user id (test value)
STRANGER = 7700999999
_IP = [0]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


def _start_chat(tg=TG, language="en"):
    """The renter made a request in the bot: a chat with the bot exists, Telegram lets the bot write."""
    db.renter.create_request(tg, "Test Renter", {"area": ["Hai Chau"]}, "need a flat", language=language)


def _book_in_bot(h, tg=TG, lid=None, token=None):
    """POST /s/<token>/book exactly as the route does after it verified the renter bot's initData."""
    from webapp import share
    lid = lid or listing("FLOWFIXC Toa A")
    token = token or share_page([lid])
    body = {"listing_id": lid, "name": "Khach Thu", "phone": PHONE, "note": "", "contact_channel": "zalo",
            "preferred_date": DAY, "band": BAND, "lang": "en", "consent": True}
    _IP[0] += 1          # the page's rate limiter is per process and per address
    ip = f"10.9.{_IP[0] // 250}.{_IP[0] % 250 + 1}"
    payload, status = _in_thread(lambda: share.handle_booking(token, body, ip, telegram_user_id=tg))
    assert status == 200 and payload.get("ok"), (status, payload)
    return {"token": token, "lid": lid, "code": payload["booking_code"], "booking_id": payload["booking_id"],
            "viewing_id": payload["viewing_id"]}


def _tick(h):
    from renter import feat_share_guest
    bot = FakeBot(h)
    _in_thread(lambda: asyncio.run(feat_share_guest.share_guest_tick(ctx_with(bot))))
    return [m for m in h.outbox if m["chat_id"] == TG]


def _rows(h):
    return q(h, "SELECT * FROM renter_message_queue WHERE kind='sharenotice:booking' ORDER BY created_at,id")


def _url(msg):
    return msg["markup"].inline_keyboard[0][0].web_app.url


def test_booking_made_in_the_bot_keeps_the_signed_renter_id(h):
    b = _book_in_bot(h)
    assert q(h, "SELECT renter_telegram_id FROM share_bookings WHERE id=?", b["booking_id"])[0]["renter_telegram_id"] == TG


def test_confirm_sends_time_and_area_to_the_renter_and_no_phone(h):
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    sent = _tick(h)
    assert len(sent) == 1, sent
    text = sent[0]["text"]
    assert text.startswith("Viewing confirmed for "), text            # share_text r_bk_confirmed (en)
    assert "14:00" in text and "Area: " in text, text
    assert not leaks(text) and not leaks(sent[0]["markup"].inline_keyboard[0][0].web_app.url)
    assert f"/s/{b['token']}?lang=en&b={b['code']}" in _url(sent[0]), _url(sent[0])   # SCARD 12/12: + booking code
    assert sent[0]["markup"].inline_keyboard[0][0].text == "Open my booking"
    assert [r["sent_at"] is not None for r in _rows(h)] == [True]


def test_second_tick_and_second_confirm_do_not_send_again(h):
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert len(_tick(h)) == 1
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    h.move_clock(60)
    assert len(_tick(h)) == 1, "a repeat tap or tick made a second message"


def test_reschedule_sends_the_new_time(h):
    from listings import write_core
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert len(_tick(h)) == 1
    h.move_clock(60)
    res = write_core.reschedule_viewing(BROKER, b["viewing_id"], vn_ts(2026, 11, 11, 15), source="test")
    assert res.get("ok") and res["kind"] == "rescheduled", res
    sent = _tick(h)
    assert len(sent) == 2 and sent[1]["text"].startswith("The agent moved your viewing to "), sent
    assert "15:00" in sent[1]["text"]
    assert state_of(dict(b, raw=None))["state"] == "confirmed"


def test_decline_sends_declined_text(h):
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    sent = _tick(h)
    assert len(sent) == 1 and sent[0]["text"].startswith("The agent could not accept this viewing."), sent
    assert state_of(dict(b, raw=None))["state"] == "declined"


def test_expired_request_sends_expired_text(h):
    _start_chat()
    b = _book_in_bot(h)
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    expire()
    sent = _tick(h)
    assert len(sent) == 1 and sent[0]["text"].startswith("This viewing request has expired."), sent
    assert state_of(dict(b, raw=None))["state"] == "expired"


def test_renter_who_never_started_the_bot_gets_nothing(h):
    b = _book_in_bot(h, tg=STRANGER)                       # signed id, but no request/draft/message: not reachable
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert _rows(h) == []
    assert [m for m in h.outbox if m["chat_id"] == STRANGER] == []
    assert state_of(dict(b, raw=None))["state"] == "confirmed"      # the page still tells the truth


def test_renter_on_a_plain_browser_gets_nothing_but_the_page_shows_the_state(h):
    b = booked(h)                                          # POST /s/<token>/book without Telegram initData
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    assert _rows(h) == []
    assert state_of(b)["state"] == "declined"


def test_answer_that_changed_before_sending_is_dropped(h):
    from listings import write_core
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")
    sent = _tick(h)
    assert not any(m["text"].startswith("Viewing confirmed") for m in sent), "a confirmation went out for a viewing the broker had already cancelled"
    assert _rows(h)[0]["failed_at"] is not None
    assert len(sent) == 1 and sent[0]["text"].startswith("This viewing was cancelled."), sent   # L5-B: the cancel itself is told


def test_message_waits_for_quiet_hours_to_end(h):
    _start_chat()
    b = _book_in_bot(h)
    set_vn_clock(h, 2026, 11, 10, 23, 30)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert _tick(h) == []
    row = _rows(h)[0]
    assert row["sent_at"] is None and row["next_try_at"] > row["created_at"]


# ---- L5-B: the broker cancels a confirmed viewing -------------------------------------------------------------

def test_broker_cancel_of_a_confirmed_viewing_tells_the_renter_with_one_hint_and_the_button(h):
    from listings import write_core
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert len(_tick(h)) == 1
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")
    h.move_clock(60)
    sent = _tick(h)
    assert len(sent) == 2, sent
    lines = sent[1]["text"].split("\n")
    assert lines == ["This viewing was cancelled.", "You can send a new request on your booking page."], lines   # r_bk_cancelled (en) + flowfixc-6
    assert sent[1]["markup"].inline_keyboard[0][0].text == "Open my booking"
    assert f"/s/{b['token']}?lang=en&b=" in _url(sent[1]), _url(sent[1])   # SCARD 12/12: + booking code
    assert not leaks(sent[1]["text"])
    assert state_of(dict(b, raw=None))["state"] == "cancelled"
    h.move_clock(60)
    assert len(_tick(h)) == 2, "a second tick sent it again"


def test_cancel_notice_text_in_every_language_ends_with_the_approved_hint():
    from renter import feat_share_guest
    want = {"vi": "Bạn có thể gửi yêu cầu mới trên trang đặt lịch.",
            "en": "You can send a new request on your booking page.",
            "ru": "Вы можете отправить новый запрос на странице записи.",
            "zh": "您可以在预约页面重新发送请求。",
            "ko": "예약 페이지에서 새 요청을 보낼 수 있습니다."}
    for lang, hint in want.items():
        text, url, label = feat_share_guest.content({"token": "tok", "listing_id": None},
                                                    {"event": "cancelled", "lang": lang})
        assert text.split("\n")[-1] == hint and len(text.split("\n")) == 2, (lang, text)
        assert f"/s/tok?lang={lang}" in url and label


def test_renter_own_cancel_and_unconfirmed_viewing_send_nothing_new(h):
    from listings import write_core
    _start_chat()
    b = _book_in_bot(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert len(_tick(h)) == 1
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="renter").get("ok")
    h.move_clock(60)
    assert len(_tick(h)) == 1, "the renter's own cancel must not message the renter"
    b2 = _book_in_bot(h, lid=listing("FLOWFIXC Toa B"))          # never confirmed: closing it is not a cancel of a confirmed viewing
    assert write_core.close_viewing(BROKER, b2["viewing_id"], "cancelled", origin="broker").get("ok")
    assert [r for r in _rows(h) if json_event(r) == "cancelled"] == []


def json_event(row):
    import json
    return json.loads(row["payload"]).get("event")


def test_cancel_notice_not_sent_to_a_renter_the_bot_cannot_reach(h):
    from listings import write_core
    b = _book_in_bot(h, tg=STRANGER)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")
    assert _rows(h) == []
