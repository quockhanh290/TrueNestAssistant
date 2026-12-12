"""Decisions 55, 57, 58, 64, 65, 66 end to end: REAL RID posts and photos (khorule_rid_harness).

Rows 5 and 12 of the table of decision 54, and one broker who has both 5 and 12. Never print a post text.
"""
import re

import pytest

from khorule_min_harness import (  # noqa: F401
    BOOKED_LOWER, L, LOWEST, M, NAMES, REMINDER, SHARED, SLOTS, T, agreements, app, booked_text, confirm_at, named,
    no_ops_send, nudged, post_times, reprice, row, rw, said, shows, taken_at, texts, to, view, whole, words,
)
from khorule_renter_harness import H, RENTER_TG, STOCK, stock_ok
from khorule_rid_harness import LAYOUT, listed, posts, real_area, real_home

ROWS = {"5-12_area12_of5": (12, 5, 12), "5-12_area10_of5": (10, 5, 12), "5-12_area12_of4": (12, 4, 5)}
rows = pytest.mark.parametrize("median,n,main", list(ROWS.values()), ids=list(ROWS))
under = pytest.mark.parametrize("median,n,main", [ROWS[k] for k in list(ROWS)[:2]], ids=list(ROWS)[:2])


def two_brokers(rw):
    return real_home(rw, (T, L), (5, 12))


def both_his(rw):
    post = posts()[0]
    return [listed(rw, T, million, post, which, resent=i > 0)
            for i, (million, which) in enumerate(zip((5, 12), LAYOUT[2]))]


def both_his_bridged(rw):
    return real_home(rw, (T, L, T), (5, 12, 12))


HOMES = pytest.mark.parametrize("build", [two_brokers, both_his, both_his_bridged],
                                ids=["two_brokers", "one_broker_has_both", "both_through_another"])


def start(app, rw, build, median, n, main):
    named(rw)
    real_area(rw, H, [median] * n)
    ids = build(rw)
    rid = rw.request({"max_price": 30 * M})
    rw.bind()
    import kho_public
    kho_public.reset()
    items = stock_ok(app, rid)["items"]
    assert [i["price_vnd"] for i in items] == [main * M], "one card at the main price"
    key = items[0]["key"]
    status, _ = app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG,
                         body={"keys": [key], "seen_prices": {key: main * M}})
    assert status == 200, status
    assert post_times(app, rid)[0] == 200
    return ids, rid


@HOMES
@rows
def test_n67_rid_he_is_asked_once_and_takes_it_at_five(app, rw, build, median, n, main):
    ids, rid = start(app, rw, build, median, n, main)
    home = row(app, rid)
    due = 5 * M if main == 12 else None
    assert home.get("agree_price_vnd") == due
    assert len(rw.asks(T)) == 1 and len(to(rw.deliver().calls)) == 1, "one invitation, one message"
    assert confirm_at(app, rid, T, SLOTS[0], {home["listing_id"]: due} if due else None)[0] == 200
    if due:
        assert list(agreements(rw, rid, T).values()) == [due]


@HOMES
@under
def test_n65_rid_the_words_the_reminder_and_the_silence(app, rw, build, median, n, main):
    ids, rid = start(app, rw, build, median, n, main)
    bot = rw.deliver()
    [call] = to(bot.calls)
    if build is both_his:                                    # nobody else posts it: the words of 65
        assert re.search(words(LOWEST, own=said(5 * M)), call["text"]), "the words of 65"
    else:                                                    # 1c (Khanh 12/12): L posts it too
        assert re.search(words(SHARED, price=said(5 * M), n=1), call["text"]), "the words of 1c"
    assert not shows(whole(call), 12 * M), "the price asked in the invitation"
    [later] = to(nudged(rw, bot))
    assert re.fullmatch(words(REMINDER, n=1), later["text"].strip()), "the words of 62"
    assert not shows(whole(later), 12 * M), "the price asked in the reminder"
    if build is two_brokers:                                 # with both his own, 12 is a price of his own
        assert not shows(view(app, rid, T)[1], 12 * M), "the price asked on /pick"


@HOMES
@under
def test_n57_rid_raised_after_asking_he_still_takes_five_and_the_renter_hears_it(app, rw, build, median, n, main):
    ids, rid = start(app, rw, build, median, n, main)
    reprice(rw, ids[0], 15 * M)
    assert confirm_at(app, rid, T, SLOTS[0], taken_at(app, rid, 5 * M))[0] == 200
    text = booked_text(rw)
    parts = BOOKED_LOWER.format(broker=NAMES[T], home="\x00", price=said(5 * M), quoted=said(12 * M)).split("\x00")
    assert re.search("[^\\n]*?".join(re.escape(p) for p in parts), text), "the words of 57"
