"""Khanh 24/11: mot lich mo moi khach moi can (server chan dat lich thu hai tu /s/).

POST /s/<token>/book khi cung khach + cung can da co lich cho/da xac nhan -> 409 booking_exists
(cau 5 ngon ngu). Cung payload trong 60 giay van la duplicate:true (200). Lich da huy/het han/tu choi
khong chan. Dung ha tang cua tests/acceptance/ux_fix2_2026_11_24 (server that, DB tam, dong ho gia).
"""
import pathlib
import re
import sys

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import (BROKER, LANGS, SCRIPT, Web, booked, expire, listing, post_book, q,  # noqa: E402
                          set_vn_clock, share_page, world)
import db  # noqa: E402

DAY2 = "2026-11-12"          # the day after DAY (clock: Tue 10/11 08:00 VN)
VI = "Bạn đã có lịch xem căn này. Muốn đổi ngày thì hủy lịch cũ trước."


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


def _counts(h):
    return (len(q(h, "SELECT id FROM share_bookings")), len(q(h, "SELECT id FROM viewings")),
            len(q(h, "SELECT id FROM clients")))


def _open_and_second(h, **second):
    b = booked(h)
    before = _counts(h)
    kw = dict(date=DAY2, band="morning")
    kw.update(second)
    status, out = post_book(b["token"], b["lid"], **kw)
    return b, before, status, out


def test_second_booking_while_pending_is_409_and_stores_nothing(h):
    b, before, status, out = _open_and_second(h)
    assert status == 409, (status, out)
    assert out.get("error") == "booking_exists", out
    assert out.get("error_vi") == VI and out.get("message") == VI, out
    assert _counts(h) == before, "a refused second booking left rows behind"


def test_second_booking_while_confirmed_is_409(h):
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    before = _counts(h)
    status, out = post_book(b["token"], b["lid"], date=DAY2, band="morning")
    assert status == 409 and out.get("error") == "booking_exists", (status, out)
    assert _counts(h) == before


def test_same_payload_within_60_seconds_is_still_duplicate_200(h):
    b = booked(h)
    before = _counts(h)
    status, out = post_book(b["token"], b["lid"])
    assert status == 200 and out.get("duplicate") is True, (status, out)
    assert out.get("booking_id") == b["booking_id"]
    assert _counts(h) == before


def test_can_book_again_after_renter_cancels(h):
    b = booked(h)
    with Web() as w:
        st, out = w.call("POST", f"/s/{b['token']}/booking-cancel", {"code": b["code"], "lang": "vi"})
    assert st == 200, (st, out)
    status, out = post_book(b["token"], b["lid"], date=DAY2, band="morning")
    assert status == 200 and out.get("ok") and not out.get("duplicate"), (status, out)


def test_can_book_again_after_broker_cancels_a_confirmed_one(h):
    from listings import write_core
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")
    status, out = post_book(b["token"], b["lid"], date=DAY2, band="morning")
    assert status == 200 and out.get("ok"), (status, out)


def test_can_book_again_after_broker_declines(h):
    b = booked(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    status, out = post_book(b["token"], b["lid"], date=DAY2, band="morning")
    assert status == 200 and out.get("ok"), (status, out)


def test_can_book_again_after_it_expires(h):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 11, 16, 2)
    expire()
    status, out = post_book(b["token"], b["lid"], date="2026-11-13", band="morning")
    assert status == 200 and out.get("ok"), (status, out)


def test_can_book_again_after_the_viewing_is_done(h):
    from listings import write_core
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    set_vn_clock(h, 2026, 11, 11, 16, 0)
    assert write_core.close_viewing(BROKER, b["viewing_id"], "done", origin="broker").get("ok")
    status, out = post_book(b["token"], b["lid"], date="2026-11-13", band="morning")
    assert status == 200 and out.get("ok"), (status, out)


def test_other_listing_same_renter_is_allowed(h):
    b = booked(h)
    other = listing("UXFIX Toa B")
    token = share_page([b["lid"], other])
    status, out = post_book(token, other, date=DAY2, band="morning")
    assert status == 200 and out.get("ok"), (status, out)


def test_other_renter_same_listing_is_allowed(h):
    b = booked(h)
    status, out = post_book(b["token"], b["lid"], phone="0905123456", name="Nguoi Khac")
    assert status == 200 and out.get("ok"), (status, out)


def test_page_client_and_typed_number_of_the_same_broker_client_are_one_renter(h):
    from db import clients
    cid = clients.create_client(BROKER, name="Khach Quen", phone="0905777888")
    lid = listing("UXFIX Toa C")
    page_a = db.create_share_page(BROKER, [lid], client_id=cid)
    page_b = share_page([lid])
    s1, o1 = post_book(page_a, lid, phone="0938471256", name="Ten Khac")      # bound page: client = cid
    assert s1 == 200 and o1.get("ok"), (s1, o1)
    s2, o2 = post_book(page_b, lid, date=DAY2, band="morning", phone="0905777888", name="Khach Quen")  # Khanh 24/11: giu so cu - ho so giu 0905777888 (so go 0938... chi vao ghi chu)
    assert s2 == 409 and o2.get("error") == "booking_exists", (s2, o2)


@pytest.mark.parametrize("second", ["+84938471256", "0938 471 256", "0938.471.256", "+84 938 471 256"])
def test_phone_written_another_way_is_the_same_renter(h, second):
    b = booked(h)
    status, out = post_book(b["token"], b["lid"], date=DAY2, band="morning", phone=second)
    assert status == 409 and out.get("error") == "booking_exists", (status, out)


@pytest.mark.parametrize("lang", LANGS)
def test_message_in_every_language(h, lang):
    from webapp import share_text
    b, _, status, out = _open_and_second(h, lang=lang)
    assert status == 409, out
    text = out.get("message")
    assert text and text.strip() == share_text.text(lang, "r_err_exists").strip()
    vi = share_text.TEXT["vi"]["r_err_exists"]
    assert vi == VI and "hủy" in vi and not re.search("huỷ|xoá", vi)
    if lang != "vi":
        assert text.strip() != vi.strip()
    if lang in ("ko", "zh", "ru"):
        assert SCRIPT[lang].search(text), text
