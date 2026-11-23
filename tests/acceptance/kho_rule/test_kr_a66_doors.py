"""Decisions 63, 66, 67 at the doors: /kho, the client bot stock, the broker's own app. Spec 2.A, 2.I."""
import pytest

from khorule_min_harness import (  # noqa: F401
    BROKER_TOKEN, OWN, QUOTE, T, app, bridged, named, no_ops_send, rw, twins,
)
from khorule_renter_harness import stock_ok
from khorule_harness import walk

card = pytest.mark.parametrize("build", [twins, bridged], ids=["two_photos", "through_another_broker"])


def built(rw, build):
    named(rw)
    ids = build(rw)
    rw.bind()
    import kho_public
    kho_public.reset()
    return ids


def one(items):
    assert len(items) == 1, [i["price_vnd"] for i in items]
    assert (items[0]["price_vnd"], items[0].get("other_prices")) == (QUOTE, [OWN]), "one card, every price"


@card
def test_a66_the_kho_shows_one_card(app, rw, build):
    built(rw, build)
    status, body = app.call("GET", "/api/kho")
    assert status == 200, status
    one(body["items"])


@card
def test_a66_the_client_bot_stock_shows_one_card(app, rw, build):
    built(rw, build)
    one(stock_ok(app, rw.request())["items"])


@card
def test_a67_control_in_his_own_app_they_are_two_listings(app, rw, build):
    """CONTROL."""
    ids = built(rw, build)
    status, body = app.call("GET", "/api/listings", uid=T, token=BROKER_TOKEN)
    assert status == 200, status
    assert set(ids) <= {value for key, value in walk(body) if key == "id"}
