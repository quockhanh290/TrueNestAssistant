"""Decision 54, the main price, through the four real roads: /kho, the client bot stock, "Xin xem", the brokers' invite.

Expected values are written by hand from the decision. REAL RID posts and photos (khorule_rid_harness).
Every comparable home has one price, so nothing here depends on how a home with several prices counts in the area.
Decisions 55, 64: the main price is the renter's ceiling. Who asks less takes the renter at his own price.
"""
import re

import pytest

from khorule_ask_harness import (  # noqa: F401
    L, M, SLOTS, STOCK, T, THIRD, agreements, app, confirm_at, homes, named, no_ops_send, post_times, rw,
)
from khorule_harness import others
from khorule_renter_harness import H, RENTER_TG, offered, responses, stock_ok
from khorule_rid_harness import real_area, real_home

BROKERS = (L, T, THIRD)
#        prices          median  homes to compare  main  prices with the label
TABLE = [((11, 12),      12,     5,                11,   ()),
         ((5, 12),       12,     5,                12,   ()),
         ((5, 12),       10,     5,                12,   ()),
         ((19, 25),      24,     5,                25,   ()),
         ((19, 25),      20,     5,                19,   ()),
         ((11, 12, 120), 12,     5,                11,   (120,)),
         ((1.2, 12),     10,     5,                12,   (1.2,)),
         ((8, 10),       10,     5,                8,    ()),          # exactly 20% under: still chosen
         ((4, 9),        6,      5,                4,    ()),          # a tie of ratios: the lower one
         ((9, 16),       12,     5,                9,    ()),          # a tie that float logarithms break
         ((1.2, 2),      12,     5,                1.2,  (1.2, 2)),    # every price flagged: the lowest, with label
         ((5, 12),       12,     4,                5,    ())]          # fewer than five to compare: lowest, no label
NAMED = ["%s_area%s_of%d" % ("-".join(map(str, p)), m, n) for p, m, n, _, _ in TABLE]
table = pytest.mark.parametrize("prices,median,n,main,flags", TABLE, ids=NAMED)


def vnd(million):
    return int(round(million * M))


def vnds(millions):
    return sorted(vnd(x) for x in millions)


def shown(prices, flags):
    """OFFERBAL 07/12 (unit_pick.offer_order): the offers screen shows the lowest price that is not suspect, or the lowest
    when every price is; the dearer main price of decision 54/68 stays the kho card's and the price the renter asks."""
    sound = [p for p in prices if p not in flags]
    return min(sound or prices)


def build(rw, prices, median, n=5):
    named(rw)
    real_area(rw, H, [median] * n)
    ids = real_home(rw, BROKERS, prices)
    rid = rw.request({"max_price": 30 * M})                  # wide enough for every main price of the table
    rw.bind()
    import kho_public
    kho_public.reset()
    return ids, rid


def check_card(card, prices, main, flags, road):
    assert card["price_vnd"] == vnd(main), road
    assert sorted([card["price_vnd"], *others(card)]) == vnds(prices), road + ": every price is shown"
    assert card.get("suspect_prices", []) == vnds(flags), road + ": the label"


def pressed(app, rid, main):
    items = stock_ok(app, rid)["items"]
    assert [i["price_vnd"] for i in items] == [vnd(main)], "the stock the renter presses in"
    key = items[0]["key"]
    status, _ = app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG,
                         body={"keys": [key], "seen_prices": {key: vnd(main)}})
    assert status == 200, status


@table
def test_b_decision_54_the_kho_card(app, rw, prices, median, n, main, flags):
    ids, _ = build(rw, prices, median, n)
    status, body = app.call("GET", "/api/kho")
    assert status == 200 and len(body["items"]) == 1, status
    check_card(body["items"][0], prices, main, flags, "list")
    own = ids[prices.index(main)]
    assert body["items"][0]["id"] == own, "the card is the copy with the main price"
    status, detail = app.call("GET", "/api/kho/" + own)
    assert status == 200, status
    check_card(detail, prices, main, flags, "detail")
    from db import public_stock
    for lid in ids:
        entry = public_stock.entry_from_start_code(public_stock.start_code(lid), rw.path) or {}
        assert (entry.get("id"), entry.get("price_vnd")) == (own, vnd(main)), "start code"


@table
def test_b_decision_54_the_client_bot_stock(app, rw, prices, median, n, main, flags):
    _, rid = build(rw, prices, median, n)
    items = stock_ok(app, rid)["items"]
    assert len(items) == 1
    check_card(items[0], prices, main, flags, "client bot stock")


@table
def test_b_decision_54_the_price_asked_is_the_main_one(app, rw, prices, median, n, main, flags):
    """Decisions 22/26 under 54: 'the price the renter saw' is the main price."""
    ids, rid = build(rw, prices, median, n)
    pressed(app, rid, main)
    rw.table("renter_ask_prices")
    rows = rw.q("SELECT listing_id, quoted_price_vnd FROM renter_ask_prices WHERE request_id=?", rid)
    assert sorted((r["listing_id"], r["quoted_price_vnd"]) for r in rows) == sorted((lid, vnd(main)) for lid in ids)
    assert [h["price_vnd"] for h in offered(app, rid)] == [vnd(shown(prices, flags))], "the offers screen after the press"


@table
def test_b_decision_54_every_broker_is_invited_and_who_asks_the_main_price_or_more_at_it(app, rw, prices, median, n, main, flags):
    ids, rid = build(rw, prices, median, n)
    pressed(app, rid, main)
    invited = responses(rw, rw.mr_of(rid))
    assert invited == {uid: [lid] for uid, lid in zip(BROKERS, ids)}
    assert post_times(app, rid)[0] == 200
    for uid, lid, own in zip(BROKERS, ids, prices):
        [home] = homes(app, rid, uid)
        assert (home.get("listing_id"), home["price_vnd"]) == (lid, vnd(own)), own
        if own < main:
            assert home.get("agree_price_vnd") == vnd(own), own
        elif own > main:
            assert home.get("agree_price_vnd") == vnd(main), own
        else:
            assert home.get("agree_price_vnd") is None, own


def amount(million):
    return re.compile(r"(?<![\d.,])%s(?:[.,]0)?\s*(?:tr|triệu|trieu|mil|M\b)" % str(million).replace(".", "[.,]"))


@pytest.mark.parametrize("prices,median,main,reader,never", [((5, 11, 12), 12, 11, 2, 5), ((19, 25), 20, 19, 1, 20),
                                                             ((4, 9), 6, 4, 1, 6), ((9, 16), 12, 9, 1, 12)])
def test_b_decision_54_bot_and_mini_app_tell_the_same_price(app, rw, prices, median, main, reader, never):
    """The dearer broker hears the main price in both: never the lowest one, never the median."""
    ids, rid = build(rw, prices, median)
    pressed(app, rid, main)
    assert post_times(app, rid)[0] == 200
    uid = BROKERS[reader]
    sent = [c["text"] for c in rw.deliver().calls if c["method"] == "send_message" and c["chat_id"] == uid]
    assert sent and amount(main).search(sent[-1]), "the bot's price"
    assert not amount(never).search(sent[-1]), "another price in the bot"
    assert homes(app, rid, uid)[0].get("agree_price_vnd") == vnd(main), "the mini app's price"


def test_b_decision_54_the_dearer_broker_agrees_to_the_main_price(app, rw):
    ids, rid = build(rw, (5, 11, 12), 12)
    pressed(app, rid, 11)
    assert post_times(app, rid)[0] == 200
    assert confirm_at(app, rid, THIRD, SLOTS[0], {ids[2]: 5 * M})[0] in (400, 409), "the lowest is not the price"
    assert agreements(rw, rid, THIRD) == {}
    assert confirm_at(app, rid, THIRD, SLOTS[0], {ids[2]: 11 * M})[0] == 200
    assert agreements(rw, rid, THIRD) == {ids[2]: 11 * M}
