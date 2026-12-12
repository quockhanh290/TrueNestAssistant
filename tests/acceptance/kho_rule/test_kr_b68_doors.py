"""Decision 68 on every road of test_kr_b54_table, for one real RID home whose listings name two types of home."""
import re

import pytest

from khorule_ask_harness import STOCK, app, homes, named, no_ops_send, post_times, rw, sql  # noqa: F401
from khorule_harness import others
from khorule_renter_harness import H, L, M, RENTER_TG, T, offered, put, responses, stock_ok
from khorule_rid_harness import real_area, real_home

TYPES = ("apartment", "house")
BROKERS = (L, T)
#        prices      median of each  main  prices with the label
TABLE = [((19, 25),  (20, 30),       19,   ()),
         ((19, 25),  (24, 20),       25,   ()),
         ((25, 19),  (20, 24),       25,   ()),
         ((5, 12),   (5, 25),        5,    ()),
         ((1.2, 8),  (12, None),     8,    (1.2,)),
         ((12, 28),  (40, 9),        12,   (12, 28))]
table = pytest.mark.parametrize("prices,medians,main,flags", TABLE,
                                ids=["19@20_25@30", "19@24_25@20", "25@20_19@24", "5@5_12@25", "1.2@12_8@none",
                                     "12@40_28@9"])


def vnd(million):
    return int(round(million * M))


def shown(prices, flags):
    """OFFERBAL 07/12 (unit_pick.offer_order): the offers screen shows the lowest price that is not suspect, or the lowest
    when every price is; the dearer main price of decision 54/68 stays the kho card's and the price the renter asks."""
    sound = [p for p in prices if p not in flags]
    return min(sound or prices)


def build(rw, prices, medians):
    named(rw)
    real_area(rw, H, [medians[0]] * 5)                       # RID posts in the first cell
    second, n = (50, 4) if medians[1] is None else (medians[1], 5)
    for _ in range(n):
        rw.set_status(put(rw, H, vnd(second), property_type=TYPES[1]), "uncertain")
    ids = real_home(rw, BROKERS, prices)
    sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.property_type', ?) WHERE id=?", (TYPES[1], ids[1]))
    rid = rw.request({"max_price": 30 * M})
    rw.bind()
    import kho_public
    kho_public.reset()
    return ids, rid


def check_card(card, prices, main, flags, road):
    assert card["price_vnd"] == vnd(main), road
    assert sorted([card["price_vnd"], *others(card)]) == sorted(map(vnd, prices)), road
    assert card.get("suspect_prices", []) == sorted(map(vnd, flags)), road + ": the label"


def pressed(app, rid, main):
    [item] = stock_ok(app, rid)["items"]
    assert item["price_vnd"] == vnd(main), "the stock the renter presses in"
    status, _ = app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG,
                         body={"keys": [item["key"]], "seen_prices": {item["key"]: vnd(main)}})
    assert status == 200, status


@table
def test_b68_the_kho_list_detail_and_start_code(app, rw, prices, medians, main, flags):
    ids, _rid = build(rw, prices, medians)
    status, body = app.call("GET", "/api/kho")
    assert status == 200, status
    [card] = body["items"]
    check_card(card, prices, main, flags, "list")
    own = ids[prices.index(main)]
    assert card["id"] == own
    status, detail = app.call("GET", "/api/kho/" + own)
    assert status == 200, status
    check_card(detail, prices, main, flags, "detail")
    from db import public_stock
    for lid in ids:
        entry = public_stock.entry_from_start_code(public_stock.start_code(lid), rw.path) or {}
        assert (entry.get("id"), entry.get("price_vnd")) == (own, vnd(main)), "start code"


@table
def test_b68_the_client_bot_stock(app, rw, prices, medians, main, flags):
    _ids, rid = build(rw, prices, medians)
    [item] = stock_ok(app, rid)["items"]
    check_card(item, prices, main, flags, "client bot stock")


@table
def test_b68_the_price_asked_and_who_is_invited_at_which_price(app, rw, prices, medians, main, flags):
    ids, rid = build(rw, prices, medians)
    pressed(app, rid, main)
    rw.table("renter_ask_prices")
    written = rw.q("SELECT listing_id, quoted_price_vnd FROM renter_ask_prices WHERE request_id=?", rid)
    assert sorted((r["listing_id"], r["quoted_price_vnd"]) for r in written) == sorted((x, vnd(main)) for x in ids)
    assert [h["price_vnd"] for h in offered(app, rid)] == [vnd(shown(prices, flags))], "the offers screen"
    assert responses(rw, rw.mr_of(rid)) == {uid: [lid] for uid, lid in zip(BROKERS, ids)}
    assert post_times(app, rid)[0] == 200
    sent = rw.deliver().calls
    for uid, lid, own in zip(BROKERS, ids, prices):
        [home] = homes(app, rid, uid)
        due = None if own == main else min(own, main)
        assert home.get("agree_price_vnd") == (vnd(due) if due else None), own
        text = [c["text"] for c in sent if c["method"] == "send_message" and c["chat_id"] == uid][-1]
        if due:
            said = r"(?<![\d.,])%s(?:[.,]0)?\s*(?:tr|triệu|trieu|mil|M\b)" % str(due).replace(".", "[.,]")
            assert re.search(said, text), "the bot says the price of the mini app"
