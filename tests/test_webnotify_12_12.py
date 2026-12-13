"""WEBNOTIFY 12/12 (Khanh duyệt A+B): a renter who booked on the web, without Telegram, hears the broker's answer.

A. «Nhận báo qua Telegram»: the booking answer carries a one-time /start b_<code>; the renter bot ties the Telegram id
   to every booking of that request, records the /start, and the existing sender (FLOWFIX-C) does the rest.
B. /lich/<booking code>: a private, read-only status page (+ the cancel /s/ already allows by code).
Real paths: the server routes on a local port, db.share_notify, renter_gate, feat_renter.on_start, write_core and the
renter bot job feat_share_guest.share_guest_tick with a fake bot.
"""
import asyncio
import pathlib
import re
import sys
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import (BROKER, BAND, DAY, PHONE, FakeBot, Web, ctx_with, _in_thread, listing, post_book,  # noqa: E402
                          share_page, vn_ts)
import db  # noqa: E402

TG = 7700123456          # test Telegram ids
STRANGER = 7700999999
BOT = "truenest_test_renter_bot"


@pytest.fixture
def h(monkeypatch, tmp_path):
    from fix2_harness import world
    monkeypatch.setenv("RENTER_BOT_USERNAME", BOT)
    return world(monkeypatch, tmp_path, hour=8)


def _web_book(lang="vi"):
    lid = listing("WEBNOTIFY Toa A")
    token = share_page([lid])
    status, out = post_book(token, lid, lang=lang)
    assert status == 200 and out.get("ok"), (status, out)
    return {"token": token, "lid": lid, "code": out["booking_code"], "booking_id": out["booking_id"],
            "viewing_id": out["viewing_id"], "raw": out}


def _web_book_many(n=2):
    from webapp import share
    lids = [listing(f"WEBNOTIFY Toa M{i}") for i in range(n)]
    token = share_page(lids)
    body = {"listing_ids": lids, "name": "Khach Web", "phone": PHONE, "note": "", "contact_channel": "zalo",
            "preferred_date": DAY, "band": BAND, "lang": "vi", "consent": True}
    out, status = _in_thread(lambda: share.handle_booking(token, body, "10.77.0.1"))
    assert status == 200 and out.get("ok"), (status, out)
    return token, out


def _owner(booking_id):
    with closing(db.connect()) as conn:
        return conn.execute("SELECT renter_telegram_id FROM share_bookings WHERE id=?", (booking_id,)).fetchone()[0]


def _update(uid):
    user = SimpleNamespace(id=uid, language_code="vi", is_bot=False)
    chat = SimpleNamespace(id=uid, type="private")
    msg = SimpleNamespace(text="/start", chat=chat, reply_text=AsyncMock(return_value=SimpleNamespace(message_id=1)))
    return SimpleNamespace(effective_user=user, effective_chat=chat, message=msg, effective_message=msg,
                           edited_message=None, callback_query=None)


def _start(uid, arg):
    from renter import feat_renter
    upd = _update(uid)
    ctx = SimpleNamespace(args=[arg], user_data={}, chat_data={}, bot=SimpleNamespace())
    _in_thread(lambda: asyncio.run(feat_renter.on_start(upd, ctx)))
    return [c.args[0] for c in upd.message.reply_text.await_args_list]


def _tick(h):
    from renter import feat_share_guest
    bot = FakeBot(h)
    _in_thread(lambda: asyncio.run(feat_share_guest.share_guest_tick(ctx_with(bot))))
    return [m for m in h.outbox if m["chat_id"] == TG]


# ---- A: the one-time code --------------------------------------------------------------------------------------------

def test_web_booking_answer_carries_a_short_start_code(h):
    b = _web_book()
    start = b["raw"]["web_notify"]["start"]
    assert re.fullmatch(r"b_[a-z0-9]{20}", start) and len(start) <= 64, start
    assert b["code"] not in start


def test_code_is_used_once_and_never_by_someone_else(h):
    from db import share_notify
    b = _web_book()
    start = b["raw"]["web_notify"]["start"]
    assert share_notify.live(start)
    assert share_notify.consume(start, TG)["ok"]
    assert _owner(b["booking_id"]) == TG
    assert not share_notify.live(start)
    assert share_notify.consume(start, STRANGER) == {"error": "used"}          # sai chủ
    assert _owner(b["booking_id"]) == TG
    again = share_notify.consume(start, TG)
    assert again["ok"] and again["again"]


def test_code_expires(h):
    import time
    from db import share_notify
    b = _web_book()
    start = b["raw"]["web_notify"]["start"]
    later = time.time() + share_notify.LINK_TTL + 5
    assert not share_notify.live(start, now=later)
    assert share_notify.consume(start, TG, now=later) == {"error": "gone"}
    assert _owner(b["booking_id"]) is None
    assert share_notify.consume("b_" + "x" * 20, TG) == {"error": "gone"}
    assert share_notify.consume("b_ABC", TG) == {"error": "gone"}


def test_booking_of_another_telegram_user_is_never_taken_over(h):
    from db import share_notify
    b = _web_book()
    with closing(db.connect()) as conn:
        conn.execute("UPDATE share_bookings SET renter_telegram_id=? WHERE id=?", (STRANGER, b["booking_id"]))
        conn.commit()
    assert share_notify.create_link(b["token"], [b["booking_id"]]) is None
    start = b["raw"]["web_notify"]["start"]
    assert share_notify.consume(start, TG)["ok"]
    assert _owner(b["booking_id"]) == STRANGER


def test_booking_inside_telegram_gets_no_code(h):
    from webapp import share
    lid = listing("WEBNOTIFY Toa T")
    token = share_page([lid])
    body = {"listing_id": lid, "name": "Khach Tg", "phone": PHONE, "note": "", "contact_channel": "zalo",
            "preferred_date": DAY, "band": BAND, "lang": "vi", "consent": True}
    out, status = _in_thread(lambda: share.handle_booking(token, body, "10.77.0.9", telegram_user_id=TG))
    assert status == 200 and "web_notify" not in out


def test_many_homes_request_ties_every_booking(h):
    from db import share_notify
    token, out = _web_book_many(3)
    ids = [b["booking_id"] for b in out["bookings"]]
    assert len(ids) == 3
    assert share_notify.consume(out["web_notify"]["start"], TG)["ok"]
    assert [_owner(i) for i in ids] == [TG, TG, TG]


def test_renter_gate_lets_a_live_code_in_and_not_a_used_one(h):
    from core import renter_gate
    from db import share_notify
    b = _web_book()
    start = b["raw"]["web_notify"]["start"]
    assert renter_gate.broker_link_source(start) == "b"
    share_notify.consume(start, TG)
    assert renter_gate.broker_link_source(start) is None
    assert renter_gate.broker_link_source("b_nothing") is None


# ---- A: the bot ------------------------------------------------------------------------------------------------------

def test_bot_start_ties_the_id_records_start_and_answers(h):
    from db import share_guest
    b = _web_book()
    assert not share_guest.chat_started(TG)
    replies = _start(TG, b["raw"]["web_notify"]["start"])
    assert _owner(b["booking_id"]) == TG
    assert share_guest.chat_started(TG), "pressing Start must count as a chat (chat_started)"
    from renter import feat_share_notify
    assert replies == [feat_share_notify.CONFIRM["vi"]], replies


def test_bot_confirmation_falls_back_to_the_status_line_when_the_flag_is_off(h, monkeypatch):
    from renter import feat_share_notify
    from webapp import share_text
    monkeypatch.setattr(feat_share_notify, "CONFIRM_APPROVED", False)
    b = _web_book()
    assert _start(TG, b["raw"]["web_notify"]["start"]) == [share_text.text("vi", "r_bk_pending")]


def test_bot_start_with_a_bad_or_used_code_answers_the_gone_line(h):
    from renter import renter_text
    b = _web_book()
    start = b["raw"]["web_notify"]["start"]
    _start(TG, start)
    replies = _start(STRANGER, start)
    assert replies and replies[0] == renter_text.get("mhand_gone", "vi"), replies
    assert _owner(b["booking_id"]) == TG
    replies = _start(STRANGER, "b_" + "0" * 20)
    assert replies and replies[0] == renter_text.get("mhand_gone", "vi"), replies


def test_confirm_move_and_cancel_reach_the_web_renter_after_the_button(h):
    from listings import write_core
    from webapp import share_text
    b = _web_book()
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert _tick(h) == [], "nothing may go before the renter tapped «Nhận báo qua Telegram»"
    _start(TG, b["raw"]["web_notify"]["start"])
    h.tap(BROKER, f"vw:cfh:15:{b['viewing_id']}")        # the time changes after the tap: the renter hears it
    res = write_core.reschedule_viewing(BROKER, b["viewing_id"], vn_ts(2026, 11, 11, 16), source="test")
    assert res.get("ok"), res
    sent = _tick(h)
    assert any(m["text"].startswith("Môi giới đã đổi lịch xem sang") for m in sent), [m["text"] for m in sent]
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")
    sent = _tick(h)
    assert any(m["text"].startswith(share_text.text("vi", "r_bk_cancelled")) for m in sent), [m["text"] for m in sent]
    assert not any(PHONE in m["text"] for m in sent)


def test_confirm_reaches_the_web_renter(h):
    b = _web_book()
    _start(TG, b["raw"]["web_notify"]["start"])
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    sent = _tick(h)
    assert len(sent) == 1 and sent[0]["text"].startswith("Lịch xem đã xác nhận"), [m["text"] for m in sent]


# ---- B: the tracking link --------------------------------------------------------------------------------------------

def test_tracking_page_frame_and_status(h):
    b = _web_book()
    with Web() as w:
        status, page = w.call("GET", f"/lich/{b['code']}")
        assert status == 200 and "Trang theo dõi lịch của bạn" in page and 'name="robots" content="noindex"' in page
        assert "Link này riêng cho bạn, đừng chia sẻ cho người khác." in page
        assert b["code"] in page and PHONE not in page and "Khach Thu" not in page
        status, out = w.call("POST", "/lich/status", {"code": b["code"]})
        assert status == 200 and out["state"] == "pending" and out["can_cancel"], out
        assert not ({"phone", "name", "token", "booking_id", "viewing_id"} & set(out)), out
        status, out = w.call("POST", "/lich/status", {"code": "A" * 43})
        assert status == 404
        status, out = w.call("POST", "/lich/status", {"code": "../../x"})
        assert status == 404


def test_tracking_page_shows_the_broker_answer_and_cancels_the_whole_visit(h):
    token, out = _web_book_many(2)
    code = out["bookings"][0]["booking_code"]
    with Web() as w:
        status, got = w.call("POST", "/lich/cancel", {"code": code})
        assert status == 200 and got["state"] == "cancelled", got
    with closing(db.connect()) as conn:
        states = {r[0] is not None for r in conn.execute("SELECT renter_cancelled_at FROM share_bookings WHERE token=?", (token,))}
    assert states == {True}, "the whole visit is cancelled, like the request card's one cancel"


def test_tracking_page_of_a_closed_link_says_expired(h):
    b = _web_book()
    with closing(db.connect()) as conn:
        conn.execute("UPDATE share_pages SET expires_at=1 WHERE token=?", (b["token"],))
        conn.commit()
    with Web() as w:
        status, _ = w.call("POST", "/lich/status", {"code": b["code"]})
    assert status == 410


# ---- language flag ---------------------------------------------------------------------------------------------------

def test_language_flag_and_every_page_language(h, monkeypatch):
    from webapp import share_track
    assert share_track.NOTIFY_I18N_APPROVED
    for lang in ("vi", "en", "ko", "zh", "ru"):
        assert share_track.enabled(lang) and set(share_track.COPY[lang]) == set(share_track.COPY["vi"])
    b = _web_book(lang="en")
    assert re.fullmatch(r"b_[a-z0-9]{20}", b["raw"]["web_notify"]["start"])
    with Web() as w:
        _, page_en = w.call("GET", f"/s/{b['token']}?lang=en")
        _, track = w.call("GET", f"/lich/{b['code']}")
    assert "Get updates on Telegram" in page_en and "Copy link" in page_en
    assert "Your viewing tracking page" in track            # the tracking page speaks the booking's language
    assert f"&quot;bot&quot;: &quot;https://t.me/{BOT}&quot;" in page_en
    # flag off: only Vietnamese draws the blocks, every other language keeps the old sent screen
    monkeypatch.setattr(share_track, "NOTIFY_I18N_APPROVED", False)
    assert share_track.enabled("vi") and not share_track.enabled("en")
    assert share_track.sent_attrs("en") == "" and share_track.web_notify("x", {"ok": True}, "en") is None
    with Web() as w:
        _, page_en = w.call("GET", f"/s/{b['token']}?lang=en")
        _, page_vi = w.call("GET", f"/s/{b['token']}?lang=vi")
    assert "data-nt=" not in page_en
    assert "data-nt=" in page_vi and "Nhận báo qua Telegram" in page_vi and "Sao chép link" in page_vi
    assert "Gửi link cho chính tôi" not in page_vi
