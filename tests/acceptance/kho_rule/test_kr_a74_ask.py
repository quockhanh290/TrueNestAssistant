"""Decision 74 at "Xin xem": a copy with empty bedrooms is not asked and has no say in the price. Spec 2.0, 2.M.

Cases green before the change are GUARDS: today the kho has no incomplete copy at all.
A copy whose bedrooms were emptied after it was asked: test_kr_n64_gone.py.
"""
import pytest

from khorule_min_harness import (  # noqa: F401
    L, LOWER, OWN, QUOTE, T, app, area, asked, confirm_at, no_ops_send, put, row, rw, taken_at, under,
)
from khorule_ask_harness import ask_all, named
from khorule_renter_harness import responses, stock_ok


def build(rw, owner, link):
    named(rw)
    area(rw)
    names = ["u-1", "u-2"] if link == "photos" else []
    full = put(rw, L, QUOTE, names)
    blank = put(rw, owner, OWN, names, bedrooms=None)
    if link == "label":
        from khorule_renter_harness import label
        label(rw, full, blank, "same")
    return full, blank


@pytest.mark.parametrize("owner", [L, T], ids=["same_broker", "other_broker"])
@pytest.mark.parametrize("link", ["photos", "label"])
def test_n74_a_blank_copy_is_not_asked(app, rw, owner, link):
    full, blank = build(rw, owner, link)
    rid = rw.request()
    items = stock_ok(app, rid)["items"]
    assert [i["price_vnd"] for i in items] == [QUOTE]
    ask_all(app, rid)
    assert responses(rw, rw.mr_of(rid)) == {L: [full]}
    rw.table("renter_ask_prices")
    assert [r["listing_id"] for r in rw.q("SELECT listing_id FROM renter_ask_prices WHERE request_id=?", rid)] == [full]


def his_two(rw):
    area(rw)
    blank = put(rw, T, OWN, ["w-1", "w-2"], bedrooms=None)
    return put(rw, T, QUOTE, ["w-1", "w-2"]), blank


def test_n74_his_blank_copy_is_not_his_lowest_when_asked(app, rw):
    s = asked(app, rw, his_two)
    home = row(app, s.rid)
    assert (home["listing_id"], home.get("agree_price_vnd")) == (s.dear, None)
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200


def test_n74_a_blank_copy_posted_later_is_not_his_lowest_now(app, rw):
    s = asked(app, rw, under)
    put(rw, T, LOWER, ["u-1", "u-2"], bedrooms=None)
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, OWN))[0] == 200
