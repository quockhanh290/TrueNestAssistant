"""A4 — /pick and /contacts name a home exactly as /offers does; the stand-in "Căn đã chọn" never shows."""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import (  # noqa: F401
    L, STAND_IN, app, booked, drop_building, offers_title, page_get, phone, rw, titles, view, words)

PRICE = 11_000_000          # home "a" of broker Linh in sample D


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_contacts_names_the_home_like_offers(app, rw, lang):
    s = booked(app, rw, lang=lang)
    drop_building(rw, PRICE)
    want = offers_title(app, s.rid, PRICE)
    assert want and want != STAND_IN
    got = titles(page_get(app, "contacts", s.rid))
    assert STAND_IN not in got, f"/contacts still shows the stand-in: {got}"
    assert want in got, f"/contacts titles {got} do not include the /offers title {want!r}"


def test_pick_names_the_home_like_offers(app, rw):
    s = booked(app, rw)
    drop_building(rw, PRICE)
    want = offers_title(app, s.rid, PRICE)
    status, body = view(app, s.rid, L)
    assert status == 200, (status, body)
    got = titles(body)
    assert STAND_IN not in got, f"/pick still shows the stand-in: {got}"
    assert want in got, f"/pick titles {got} do not include the /offers title {want!r}"


def test_contacts_screen_shows_the_title(app, rw, phone):
    s = booked(app, rw)
    drop_building(rw, PRICE)
    want = offers_title(app, s.rid, PRICE)
    p = phone()
    p.go("/v2/contacts/" + s.rid, "[data-contacts-page]")
    text = words(p, "[data-contacts-page]")
    assert STAND_IN not in text
    assert want in text, f"{want!r} is not on the contacts screen"
