"""2C Offers (owner popup 06/11): flat list, best fit first, broker name on line 3; area and price filters; Skip hides a
home for the renter only, has Undo, tells no broker and gives no slot back in the 5-slot round; stored on the server.
Spec: .coord/clientbot/2c/spec.md section 5."""
import pytest

from c2_harness import *  # noqa: F401,F403
from c2_harness import (H, L, M, T, OTHER_TG, app, end_closed, home_by_key, me_ok, offers, page_of, prod, row, rw,  # noqa: F401
                        sent_texts, skip, slot_state)

SKIPS = "SELECT * FROM renter_offer_skips WHERE request_id=?"


def _last_key(page):
    return page["homes"][-1]["key"]


def test_every_home_names_its_broker(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    owner = {key: b["name"] for b in page["brokers"] for key in b["home_keys"]}
    for home in page["homes"]:
        assert home.get("broker_name") == owner[home["key"]], home["key"]


def test_flat_list_keeps_best_fit_first(app, rw):
    """Guard (already true on main 9b63a87): the flat list is the existing global order."""
    rid, _, _ = rw.scene()
    fits = [h["fit"] for h in page_of(app, rid)["homes"] if not h["gone"]]
    assert fits == sorted(fits, reverse=True), fits


def test_price_filter_keeps_only_homes_under_the_cap(app, rw):
    rid, _, _ = rw.scene()
    status, body = offers(app, rid, query="?price_max=11000000")
    assert status == 200, body
    prices = sorted(h["price_vnd"] for h in body["homes"])
    assert prices == [10_500_000, 11_000_000], prices
    assert body["summary"]["shown"] == 2
    assert body["summary"]["homes"] == 5, "the filter changes what is shown, not what was received"


def test_area_filter_picks_each_area_and_combines_with_price(app, rw):
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["e"], district="Ngũ Hành Sơn")        # Hung's 12.0M home moves to a second area
    body = page_of(app, rid)
    assert "filters" in body, "GET offers carries the filter choices"
    counts = {a["label"]: (a["key"], a["count"]) for a in body["filters"]["areas"]}
    assert {label: n for label, (_, n) in counts.items()} == {"Sơn Trà": 4, "Ngũ Hành Sơn": 1}, counts
    for label, (key, n) in counts.items():
        status, picked = offers(app, rid, query="?area=" + key)
        assert status == 200 and len(picked["homes"]) == n, (label, len(picked["homes"]))
    son_tra, nhs = counts["Sơn Trà"][0], counts["Ngũ Hành Sơn"][0]
    status, both = offers(app, rid, query=f"?area={son_tra}&price_max=11000000")
    assert status == 200 and sorted(h["price_vnd"] for h in both["homes"]) == [10_500_000, 11_000_000]
    status, none = offers(app, rid, query=f"?area={nhs}&price_max=11000000")
    assert status == 200 and none["homes"] == [] and none["summary"]["shown"] == 0


def test_price_cap_is_inclusive(app, rw):
    rid, _, _ = rw.scene()
    status, body = offers(app, rid, query="?price_max=10500000")
    assert status == 200 and [h["price_vnd"] for h in body["homes"]] == [10_500_000], body.get("homes")


def test_skip_lowers_the_shown_count(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert page["summary"].get("shown") == 5, "summary.shown counts the homes on screen"
    assert skip(app, rid, _last_key(page))[0] == 200
    assert page_of(app, rid)["summary"]["shown"] == 4


@pytest.mark.parametrize("query", ["?area=khong-co-khu-nay", "?price_max=abc", "?price_max=-5", "?price_max=0"])
def test_bad_filter_is_a_400_not_a_500(app, rw, query):
    rid, _, _ = rw.scene()
    assert offers(app, rid)[0] == 200, "control"
    assert offers(app, rid, query=query)[0] == 400


def test_skip_then_undo(app, rw):
    rid, _, _ = rw.scene()
    key = _last_key(page_of(app, rid))
    status, body = skip(app, rid, key)
    assert status == 200 and body.get("skipped") is True, body
    page = page_of(app, rid)
    assert home_by_key(page, key)["skipped"] is True
    assert page["summary"]["skipped"] == 1
    assert len(rw.q(SKIPS, rid)) == 1, "stored on the server, not in the browser"
    status, body = skip(app, rid, key, undo=True)
    assert status == 200 and body.get("skipped") is False, body
    page = page_of(app, rid)
    assert home_by_key(page, key)["skipped"] is False and page["summary"]["skipped"] == 0
    assert rw.q(SKIPS, rid) == []


def test_skip_twice_is_one_row(app, rw):
    rid, _, _ = rw.scene()
    key = _last_key(page_of(app, rid))
    assert skip(app, rid, key)[0] == 200 and skip(app, rid, key)[0] == 200
    assert len(rw.q(SKIPS, rid)) == 1


def test_skip_tells_no_broker_and_frees_no_slot(app, rw):
    rid, mr, _ = rw.scene()
    rw.deliver()                                            # flush whatever the scene queued
    page = page_of(app, rid)
    key = _last_key(page)
    before, intents = slot_state(rw, mr), rw.intents(rid)
    more = prod("db.lead_priority").can_request_more(rw.rr(rid)["renter_telegram_id"], rid, rw.clock.t)
    assert skip(app, rid, key)[0] == 200
    bot = rw.deliver()
    assert slot_state(rw, mr) == before, "no slot back in the five, nothing queued for a broker"
    assert rw.intents(rid) == intents
    assert prod("db.lead_priority").can_request_more(rw.rr(rid)["renter_telegram_id"], rid, rw.clock.t) == more
    for uid in (L, T, M, H):
        assert sent_texts(bot, uid) == []


def test_skip_is_the_owners_only(app, rw):
    rid, _, _ = rw.scene()
    key = _last_key(page_of(app, rid))
    assert skip(app, rid, key, uid=OTHER_TG)[0] == 404
    assert skip(app, rid, "khongphaikey")[0] == 404
    assert skip(app, rid, key, uid=OTHER_TG, undo=True)[0] == 404
    assert skip(app, rid, "khongphaikey", undo=True)[0] == 404
    assert app.call("POST", "/api/renter/offers/" + rid + "/skip", uid=rw.rr(rid)["renter_telegram_id"],
                    body={"key": 5})[0] == 400
    assert rw.q(SKIPS, rid) == []


def test_skip_is_refused_once_the_request_is_closed(app, rw):
    rid, _, _ = rw.scene()
    key = _last_key(page_of(app, rid))
    end_closed(rw, rid)
    status, body = skip(app, rid, key)
    assert status == 409 and body.get("error") == "read_only", (status, body)


def test_a_skipped_home_leaves_the_hub_count(app, rw):
    rid, _, _ = rw.scene()
    assert row(me_ok(app), "offers")["count"] == 5, "control"
    assert skip(app, rid, _last_key(page_of(app, rid)))[0] == 200
    assert row(me_ok(app), "offers")["count"] == 4
