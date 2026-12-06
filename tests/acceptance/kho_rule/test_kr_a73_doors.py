"""Decision 73 through the doors, with one real RID post and its photos re-encoded: /kho and the client bot stock.

The broker's own app is a CONTROL: it keeps every post.
"""
import json

import pytest

from khorule_ask_harness import BROKER_TOKEN, T, app, named, no_ops_send, rw  # noqa: F401
from khorule_harness import others
from khorule_renter_harness import M, stock_ok
from khorule_rid_harness import listed, posts

KS = pytest.mark.parametrize("k", [2, 3, 4, 5, 6])


def build(rw, k):
    named(rw)
    post = posts()[0]
    ids = [listed(rw, T, 10 + i, post, range(6), resent=i > 0) for i in range(k)]
    rid = rw.request({"max_price": 30 * M})
    rw.bind()
    import kho_public
    kho_public.reset()
    return ids, rid


@KS
def test_a73_rid_one_card_on_the_kho(app, rw, k):
    ids, _rid = build(rw, k)
    status, body = app.call("GET", "/api/kho")
    assert status == 200, status
    assert len(body["items"]) == 1, ("one card", len(body["items"]))
    [card] = body["items"]
    assert (card["id"], card["price_vnd"]) == (ids[0], 10 * M)
    assert others(card) == [(10 + i) * M for i in range(1, k)]


@KS
def test_a73_rid_one_card_in_the_client_bot_stock(app, rw, k):
    _ids, rid = build(rw, k)
    items = stock_ok(app, rid)["items"]
    assert [i["price_vnd"] for i in items] == [10 * M]


@KS
def test_a73_control_the_brokers_app_keeps_every_post(app, rw, k):
    """CONTROL, green before and after."""
    ids, _rid = build(rw, k)
    status, body = app.call("GET", "/api/listings", uid=T, token=BROKER_TOKEN)
    assert status == 200, status
    shown = json.dumps(body)
    assert all(json.dumps(lid) in shown for lid in ids)
