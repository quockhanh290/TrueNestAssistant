"""NOTICELANG 13/12: the copy-ready «chốt giờ» notice (and the other texts written to a /s/ renter) speak the language of
the link when it has one; a link made from @bot has lang "" and then the renter's own consent_lang (the language the page
was shown in when they booked) decides; no booking = vi. One function: db.share.booking_language."""
import pathlib
import sys
from contextlib import closing

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import listing, post_book, share_page  # noqa: E402
import db  # noqa: E402
from db import share as share_db, viewings  # noqa: E402

SCHEDULED_AT = 1796000000.0       # fixed instant, formatted in the VN zone by the code under test


@pytest.fixture
def h(monkeypatch, tmp_path):
    from fix2_harness import world
    return world(monkeypatch, tmp_path, hour=8)


def _booked(page_lang, consent_lang):
    lid = listing("NOTICELANG Toa A")
    token = share_page([lid])
    status, out = post_book(token, lid, lang=consent_lang)
    assert status == 200 and out.get("ok"), (status, out)
    with closing(db.connect()) as conn:
        conn.execute("UPDATE share_pages SET lang=? WHERE token=?", (page_lang, token))
        conn.execute("UPDATE share_bookings SET consent_lang=? WHERE id=?", (consent_lang, out["booking_id"]))
        conn.commit()
    viewing = {"id": out["viewing_id"], "status": "scheduled", "scheduled_at": SCHEDULED_AT,
               "broker_id": share_db.get_share_page_any(token)["broker_id"], "client_name": ""}
    return viewing


HOME = [{"title": "Toa A", "price": "10 trieu", "address_short": "Le Duan"}]


def test_link_without_lang_and_english_renter_gets_english_notice(h):
    text = viewings.time_notice_text(_booked("", "en"), HOME)
    assert text.startswith("Hi ") and "your viewing is confirmed" in text, text
    assert "Chào" not in text and "Questions? Call me" in text


def test_link_without_lang_and_russian_renter_follows_current_non_vi_handling(h):
    # time_notice_text only has vi and en wordings: every language that is not vi takes the English one (unchanged rule)
    text = viewings.time_notice_text(_booked("", "ru"), HOME)
    assert "your viewing is confirmed" in text, text
    assert share_db.booking_language({"consent_lang": "ru"}, {"lang": ""}) == "ru"


def test_link_lang_wins_over_consent_lang(h):
    text = viewings.time_notice_text(_booked("vi", "en"), HOME)
    assert "em chốt lịch xem nhà" in text and "your viewing" not in text, text


def test_no_booking_is_vietnamese(h):
    viewing = {"id": "no-such-viewing", "status": "scheduled", "scheduled_at": SCHEDULED_AT, "broker_id": 1,
               "client_name": "Anh Nam"}
    text = viewings.time_notice_text(viewing, HOME)
    assert "em chốt lịch xem nhà" in text, text


def test_booking_language_order_and_junk():
    f = share_db.booking_language
    assert f({"consent_lang": "en"}, {"lang": ""}) == "en"
    assert f({"consent_lang": "en"}, {"lang": None}) == "en"
    assert f({"consent_lang": "en"}, {"lang": "ko"}) == "ko"
    assert f({"consent_lang": "xx"}, {"lang": ""}) == "vi"
    assert f({"consent_lang": None}, {"lang": ""}) == "vi"
    assert f(None, None) == "vi"


def test_guest_notice_language_falls_back_to_consent_lang(h):
    # db.share_guest._language: renter_requests language first (none here), then the link, then the booking's consent_lang
    from db import share_guest
    with closing(db.connect()) as conn:
        assert share_guest._language(conn, {"renter_telegram_id": 1, "consent_lang": "en"}, "") == "en"
        assert share_guest._language(conn, {"renter_telegram_id": 1, "consent_lang": "en"}, "vi") == "vi"
        assert share_guest._language(conn, {"renter_telegram_id": 1, "consent_lang": None}, "") == "vi"
