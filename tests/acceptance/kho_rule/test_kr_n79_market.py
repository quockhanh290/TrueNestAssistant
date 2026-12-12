"""Decision 79 (Khanh 23/11, "Đổi tin gửi MG, bỏ 65"): the "Xin xem" message a broker gets also tells the lowest
market price of the home, without naming who posts it. Example of the popup: X posts 11tr, Y posts 13tr; the message
to Y adds "Giá thấp nhất trên thị trường cho căn này hiện là 11tr". Spec .coord/kho-r2/spec.md.

The line is there only when someone else is cheaper than the broker's own price now (market < own now): the cheapest
broker is not told his own price twice, and the price the renter asked is never revealed by it (decision 65).
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import re

from khorule_min_harness import (  # noqa: F401
    ABOVE, ALPHA, BETA, L, M, NAMES, OWN, QUOTE, RAISED, SHARED, T, THIRD, app, area, asked, no_ops_send, nudged, put, reprice,
    rw, said, shows, taken_at, texts, under, words,
)
from khorule_ask_harness import PHONES

X_PRICE, Y_PRICE = 11 * M, 13 * M
MARKET = "Giá thấp nhất trên thị trường cho căn này hiện là {market}."


def market_line(amount):
    return re.compile(r"(?m)^\s*%s\s*$" % re.escape(MARKET.format(market=said(amount))))


def x_and_y(rw):
    """L (X) posts the home at 11tr, T (Y) at 13tr, two shared photos; both are normal prices for the area."""
    area(rw)
    x = put(rw, L, X_PRICE, ["m-1", "m-2"])
    return x, put(rw, T, Y_PRICE, ["m-1", "m-2"])


def y_in_two_homes(rw):
    """T is dearer than L in Alpha, alone in Beta."""
    area(rw)
    alpha = put(rw, T, Y_PRICE, ["a7-1", "a7-2"], building_name=ALPHA)
    put(rw, L, X_PRICE, ["a7-1", "a7-2"], building_name=ALPHA)
    beta = put(rw, T, 12 * M, ["b7-1", "b7-2"], building_name=BETA)
    return beta, alpha


def test_n79_the_dearer_broker_is_told_the_market_lowest(app, rw):
    asked(app, rw, x_and_y)
    bot = rw.deliver()
    [text] = texts(bot.calls, T)
    assert re.search(words(RAISED, quoted=said(X_PRICE), own=said(Y_PRICE)), text), text
    assert market_line(X_PRICE).search(text) or MARKET.format(market=said(X_PRICE)) in text, text


def test_n79_the_market_line_never_names_the_other_broker(app, rw):
    asked(app, rw, x_and_y)
    [text] = texts(rw.deliver().calls, T)
    assert NAMES[L] not in text, text
    assert PHONES[L] not in text and PHONES[L][-6:] not in text, "no part of X's number"


def test_n79_the_cheapest_broker_gets_no_market_line(app, rw):
    asked(app, rw, x_and_y)
    [text] = texts(rw.deliver().calls, L)
    assert "thị trường" not in text, text


def test_n79_the_market_price_is_read_when_the_message_goes_out(app, rw):
    s = asked(app, rw, x_and_y)
    reprice(rw, s.dear, 10_500_000)     # X lowers after the renter asked (still a normal price), before Y's message goes out
    [text] = texts(rw.deliver().calls, T)
    assert MARKET.format(market=said(10_500_000)) in text, text
    assert MARKET.format(market=said(X_PRICE)) not in text, text


def test_n79_several_homes_one_market_line_under_the_dearer_home(app, rw):
    asked(app, rw, y_in_two_homes)
    [text] = texts(rw.deliver().calls, T)
    lines = text.splitlines()
    hits = [i for i, line in enumerate(lines) if "thị trường" in line]
    assert len(hits) == 1, text
    assert MARKET.format(market=said(X_PRICE)) in lines[hits[0]], text
    assert hits[0] > 0 and ALPHA in lines[hits[0] - 1], "the line sits right under the Alpha line: " + text


SAME_AS_ASKED = "Các môi giới khác đang đăng căn này ở mức giá khách xin."


def test_n79_when_the_market_is_the_price_asked_he_is_told_so_without_the_number(app, rw):
    """Khanh 23/11 (turns the n64 case): T takes the renter under the price asked, then raises above it; the market lowest
    is the price asked, so he is told others post it at the price the renter asked, never the number (decision 64)."""
    s = asked(app, rw, under)
    reprice(rw, s.cheap, ABOVE)
    taken_at(app, s.rid, OWN)
    [text] = texts(rw.deliver().calls, T)
    # 1c (Khanh 12/12, bản A): another broker posts this home, so he gets the shared words and no market line.
    assert re.search(words(SHARED, price=said(OWN), n=1), text), text
    assert SAME_AS_ASKED not in text, text
    assert "trên thị trường cho căn này hiện là" not in text, text
    assert not shows(text, QUOTE), "the price asked is never said"


def test_n79_the_market_line_is_the_number_when_it_is_not_the_price_asked(app, rw):
    asked(app, rw, x_and_y)
    [text] = texts(rw.deliver().calls, T)
    assert SAME_AS_ASKED not in text, text


def test_n79_the_reminder_is_unchanged(app, rw):
    asked(app, rw, x_and_y)
    bot = rw.deliver()
    for text in texts(nudged(rw, bot), T):
        assert "thị trường" not in text, text
