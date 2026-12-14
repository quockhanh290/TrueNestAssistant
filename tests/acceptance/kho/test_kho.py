"""KHO (owner decisions 05/11): the stock page lists only homes that match the request, through the SAME matching the
lead flow uses; one real home is one row at its lowest price; no broker is named;
KHO-RULE 23/11 (.coord/kho-rule/spec.md 2.K line 201-205): the stock is the kho itself (cards with 12 fields, > 65
points, 5 web photos), sorted by price, no incomplete group: poor homes alone are not in it;
"Xin xem" feeds the existing CB3 proposal/shortlist/viewing flow. Spec: .coord/clientbot/kho-spec.md. Written by the
coordinator before any code exists.

DOM CONTRACT (390px phone, route /v2/kho/<rid>):
- [data-kho-page] on the root, always present once the page mounted, in every state; attribute data-view="list"|"grid".
- [data-kho-state="loading"|"empty"|"error"|"expired"] one element per non-data state (expired = 401). empty has
  [data-kho-edit]; error has [data-kho-retry]; expired has [data-kho-reopen].
- [data-kho-request]: the request summary line. [data-kho-view-toggle]: the list/grid switch.
- [data-kho-item] one per home, attributes data-kho-key, data-kho-price (VND integer); [data-kho-pick="<key>"] inside
  it is the tick. [data-kho-incomplete-heading] only when at least one incomplete home exists, placed before the first
  incomplete [data-kho-item].
- bottom button = the one main action bar button (MAIN): a label without digits while nothing is ticked, then a label
  with the number ticked; it POSTs {"keys": [...]} to /api/renter/stock/<rid>/ask.
"""
import re
from urllib.parse import quote

from kho_harness import (L, M, MAIN, NAMES, OTHER_TG, PHONES, RENTER_TG, OFFERS, STOCK, app, ask,  # noqa: F401
                         broker_secrets, expire, get_stock, good, key_of, lang_ok, leaks, market, phone, post_times,
                         prices, responses, rw, stock_ok, stock_world, walk_dicts, web_urls, H, T, PHOTO, flip, photos, poor)


# ---- the list: same matching as the lead flow ------------------------------------------------------------------------

def expected_prices(mr):
    """What the lead flow itself says: every broker's ranked result at the gate score (40), the way
    request_has_matching_listing reads it."""
    from db import match
    request = match.get_match_request(mr)
    found = set()
    for uid in (L, T, M, H):
        result = match.request_matching_listings(request, responder_broker_id=uid, limit=None)
        for item in result.get("items", []):
            if float(item.get("score", 0)) >= 40:
                found.add(item["listing"]["parsed"]["price_vnd"])
    return request, found


def test_stock_equals_the_lead_flow_matching(app, rw):
    """KHO-RULE (spec 2.K line 203, 207): the stock = homes on the kho, THEN the same matching as the lead flow (>= 40).
    The lead flow itself does not follow the kho door, so it still finds the two poor homes (9.9M, 12.2M); the stock
    is the lead-flow set minus them (it used to be equal)."""
    rid, mr, ids = stock_world(rw)
    request, expected = expected_prices(mr)
    assert expected and len(expected) < 8, "the world must have both matching and non-matching homes"
    assert not ({25_000_000, 11_100_000, 12_900_000} & expected)
    poor_homes = {9_900_000, 12_200_000}
    assert poor_homes <= expected, "control: the lead flow still matches the poor homes"
    body = stock_ok(app, rid)
    assert set(prices(body)) == expected - poor_homes, (sorted(prices(body)), sorted(expected))
    from db import match
    for uid, own in ((L, {11_000_000, 13_200_000, 9_900_000}), (M, {10_400_000, 12_200_000}),
                     (T, {25_000_000}), (H, {11_100_000})):
        has = match.request_has_matching_listing(request, responder_broker_id=uid)
        assert has == bool(own & set(prices(body))), (uid, has, prices(body))


def test_sorted_cheapest_first_and_poor_homes_are_not_in_the_stock(app, rw):
    """Rewritten for KHO-RULE (spec .coord/kho-rule/spec.md 2.K lines 203-204, decision C1; 2.0 line 99): the client
    bot stock is the kho (one door with /kho), sorted by price, with NO incomplete group. The poor homes of the world
    (9.9M, 12.2M, under 50 points, alone) are not on the kho, so they are not in the stock, even though they are cheaper.
    Replaces test_sorted_cheapest_first_poor_listings_last (old kho spec 5/11 item 2)."""
    rid, mr, ids = stock_world(rw)
    body = stock_ok(app, rid)
    assert prices(body) == [10_400_000, 11_000_000, 13_200_000], prices(body)
    assert not [i for i in body["items"] if i.get("incomplete")], "no incomplete group any more (2.K line 204)"


def test_same_real_home_is_one_row_at_its_lowest_price(app, rw):
    """Rule F (db/same_unit.py): two brokers' listings sharing 2 photos are one home, shown at the lower price.
    Controls: a pair sharing 1 photo with areas 20% apart stays two rows; an unrelated listing stays alone."""
    photos(rw, good(rw, L, 11_000_000, area_m2=60), PHOTO[0], flip(PHOTO[1], 5))
    photos(rw, good(rw, T, 10_500_000, area_m2=60), PHOTO[0], PHOTO[1])
    photos(rw, good(rw, M, 12_000_000, area_m2=60), PHOTO[2])
    photos(rw, good(rw, L, 12_500_000, area_m2=60), PHOTO[3])
    photos(rw, good(rw, T, 12_600_000, area_m2=72), PHOTO[3], PHOTO[4])
    rid = rw.request()
    body = stock_ok(app, rid)
    assert sorted(prices(body)) == [10_500_000, 12_000_000, 12_500_000, 12_600_000], prices(body)


def test_nothing_identifies_a_broker(app, rw):
    rid, mr, ids = stock_world(rw)
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    body = stock_ok(app, rid)
    assert leaks(body, broker_secrets()) == []
    keys = {k for item in body["items"] for k in item}
    assert not (keys & {"broker", "broker_id", "broker_key", "broker_name", "phone", "username", "name"}), keys


def test_no_matching_home_is_an_empty_list_not_an_error(app, rw):
    rid = rw.request()
    body = stock_ok(app, rid)
    assert body["items"] == [] and body["read_only"] is None


def test_page_follows_the_language_of_the_request(app, rw):
    good(rw, L, 11_000_000)
    en = stock_ok(app, rw.request(lang="en"))
    assert en["lang"] == "en" and lang_ok(en["texts"]["title"], "en"), en.get("texts")
    assert en["items"], "the English request matches the same home"
    from renter.renter_text import money
    first = en["items"][0]
    assert money(first["price_vnd"] / 1_000_000, "en", short=True) in first["price_text"]
    vi = stock_ok(app, rw.request(lang="vi", tg=OTHER_TG), uid=OTHER_TG)
    assert vi["lang"] == "vi" and lang_ok(vi["texts"]["title"], "vi")


def test_only_the_owner_sees_the_stock(app, rw):
    rid, mr, ids = stock_world(rw)
    assert get_stock(app, rid, uid=OTHER_TG)[0] == 404
    assert get_stock(app, rid, uid=None)[0] == 401
    assert get_stock(app, rid, uid=None, init="auth_date=1&hash=bad")[0] == 401
    assert get_stock(app, "rr:nosuch")[0] == 404
    assert ask(app, rid, ["x"], uid=OTHER_TG)[0] == 404
    assert app.call("POST", STOCK + rid + "/ask", uid=None, body={"keys": []})[0] == 401


def test_closed_and_expired_requests_are_read_only(app, rw):
    rid, mr, ids = stock_world(rw)
    key = key_of(stock_ok(app, rid), 11_000_000)
    expire(rw, rid)
    status, body = get_stock(app, rid)
    assert status == 200 and body["read_only"] in ("expired", "closed") and body["items"], (status, body)
    status, body = ask(app, rid, [key])
    assert status == 409 and body.get("error") == "read_only", (status, body)
    assert responses(rw, mr) == {}


# ---- "Xin xem": into the CB3 flow ------------------------------------------------------------------------------------

def test_ask_gives_every_broker_with_the_home_a_proposal_and_a_shortlist_row(app, rw):
    """The merged unit reaches BOTH brokers who list it, each with their own listing."""
    a = photos(rw, good(rw, L, 11_000_000), PHOTO[0], PHOTO[1])
    b = photos(rw, good(rw, T, 10_500_000), PHOTO[0], PHOTO[1])
    good(rw, M, 12_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    body = stock_ok(app, rid)
    assert len(body["items"]) == 2
    status, answer = ask(app, rid, [key_of(body, 10_500_000)])
    assert status == 200 and answer.get("ok") is True and answer.get("count") == 1, (status, answer)
    assert responses(rw, mr) == {L: [a], T: [b]}, responses(rw, mr)
    assert sorted((r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)) == sorted([(L, a), (T, b)])
    assert str(answer.get("next", "")).endswith("/offers/" + rid), answer
    offers = app.call("GET", OFFERS + rid, uid=RENTER_TG)[1]
    # OFFERBAL 07/12 (spec 2.2.2): each home now carries `copies` (other brokers' copies, same key/price_vnd shape);
    # those are not homes of their own, so drop them before counting
    copy_ids = {id(c) for d in walk_dicts(offers) for c in (d.get("copies") or []) if isinstance(c, dict)}
    homes = [d for d in walk_dicts(offers) if "key" in d and "price_vnd" in d and id(d) not in copy_ids]
    # OFFERDEDUP (Khanh 12/11): the offers page shows one real home once, the cheapest ticked copy (both stay shortlisted above)
    assert len(homes) == 1 and homes[0]["in_shortlist"] and homes[0]["price_vnd"] == 10_500_000, homes
    status, sent = post_times(app, rid)                       # the existing CB3 step works on top of it
    assert status == 200, (status, sent)
    assert {r["broker_id"] for r in rw.intents(rid)} == {L, T}


def test_ask_twice_changes_nothing_the_second_time(app, rw):
    rid, mr, ids = stock_world(rw)
    key = key_of(stock_ok(app, rid), 11_000_000)
    assert ask(app, rid, [key])[0] == 200

    def snap():
        return (responses(rw, mr), rw.shortlist(rid), rw.q("SELECT COUNT(*) c FROM match_responses")[0]["c"])
    before = snap()
    status, again = ask(app, rid, [key])
    assert status == 200 and again.get("ok") is True
    assert snap() == before


def test_ask_adds_to_a_broker_who_already_proposed(app, rw):
    """Broker L already sent home a. The renter now also asks for L's other home d: L keeps a and gains d."""
    a = good(rw, L, 11_000_000)
    d = good(rw, L, 13_200_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    assert responses(rw, mr) == {L: [a]}
    body = stock_ok(app, rid)
    assert sorted(prices(body)) == [11_000_000, 13_200_000], "the already proposed home is still in the stock"
    assert ask(app, rid, [key_of(body, 13_200_000)])[0] == 200
    assert sorted(responses(rw, mr)[L]) == sorted([a, d])
    assert [r["listing_id"] for r in rw.shortlist(rid)] == [d]


def test_ask_refuses_what_the_stock_does_not_show(app, rw):
    rid, mr, ids = stock_world(rw)
    good_key = key_of(stock_ok(app, rid), 11_000_000)
    before = (responses(rw, mr), rw.shortlist(rid))
    for keys in (["no-such-key"], [good_key, "no-such-key"]):
        assert ask(app, rid, keys)[0] == 404
    for body in ({}, {"keys": "x"}, {"keys": [1]}, {"keys": [str(n) for n in range(60)]}):
        assert app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG, body=body)[0] == 400
    assert (responses(rw, mr), rw.shortlist(rid)) == before


def test_ask_stops_when_a_home_left_the_stock(app, rw):
    rid, mr, ids = stock_world(rw)
    key = key_of(stock_ok(app, rid), 11_000_000)
    rw.set_status(ids["l11"], "rented")
    status, body = ask(app, rid, [key])
    assert status in (404, 409), (status, body)
    assert responses(rw, mr) == {}


def test_ask_reaches_a_poor_copy_of_a_home_on_the_kho_no_window_no_cap_of_five(app, rw):
    """Owner 05/11 kept: Xin xem skips the 30 minute window and the 5 broker cap. Rewritten for KHO-RULE: a poor home
    alone is no longer in the stock (spec 2.K line 203-204), so the window is now exercised by a poor COPY (< 50 points)
    of a home that is on the kho: it still receives the ask (spec 2.C line 137, decision 75; 2.M line 232).
    Replaces test_ask_poor_homes_go_straight_in_no_window_no_cap_of_five."""
    uids = [77000201 + n for n in range(6)]
    first = None
    for n, uid in enumerate(uids):
        lid = good(rw, uid, 10_000_000 + n * 100_000, area_m2=60)
        first = first or lid
    photos(rw, first, PHOTO[0], PHOTO[1])
    weak_uid = 77000299
    weak = photos(rw, poor(rw, weak_uid, 10_050_000, area_m2=60), PHOTO[0], flip(PHOTO[1], 3))
    from db import listing_rules, same_unit
    assert listing_rules.listing_quality(rw.db.get_listing(weak)) < 50, "fixture: the copy must be under 50"
    assert len(same_unit.same_unit_groups([first, weak], rw.path)) == 1, "fixture: the poor copy is the same home"
    rid = rw.request()
    mr = rw.mr_of(rid)
    body = stock_ok(app, rid)
    assert len(body["items"]) == 6, prices(body)
    status, answer = ask(app, rid, [i["key"] for i in body["items"]])
    assert status == 200 and answer.get("count") == 6, (status, answer)
    assert set(responses(rw, mr)) == set(uids) | {weak_uid}, sorted(responses(rw, mr))
    assert weak in responses(rw, mr)[weak_uid]
    assert len(rw.shortlist(rid)) == 7


# ---- the suggestion message (KHOINVITE: 30 minutes / 24 hours): one button to the stock ---------------------------------------------------------------------

def test_two_hour_message_has_the_stock_button_and_no_second_message(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, present=False)
    good(rw, L, 11_000_000)
    rid = rw.request()
    rw.tick()                                             # flush the "request saved" messages first
    rw.at(0, 10, 1)
    bot = rw.tick()
    assert rw.log(rid, "notice:no_offer"), "the 2 hour notice was not sent"
    calls = rw.told_calls(bot)
    assert len(calls) == 1, [c["text"][:40] for c in calls]
    assert any("/kho/" + rid in u for u in web_urls(calls[0])), web_urls(calls[0])
    assert rw.q("SELECT COUNT(*) c FROM renter_message_queue WHERE kind LIKE '%kho%'")[0]["c"] == 0


def test_no_matching_home_means_no_suggestion_message(app, rw, monkeypatch, tmp_path):
    """KHOINVITE (Khanh 09/12): the suggestion needs a home to open; the old «edit your request» variant is gone."""
    market(monkeypatch, tmp_path, present=False)
    good(rw, L, 25_000_000)                               # over budget: nothing matches
    rid = rw.request()
    rw.tick()
    rw.at(0, 10, 1)
    bot = rw.tick()
    assert rw.log(rid, "notice:no_offer") == [] and rw.told_calls(bot) == []


# ---- the phone ---------------------------------------------------------------------------------------------------------

def kho(p, rid, selector="[data-kho-page]"):
    p.go("/v2/kho/" + quote(rid, safe=":"), selector)


def test_phone_data_state_order_no_incomplete_heading_and_no_names(app, rw, phone):
    """Rewritten for KHO-RULE (spec 2.K line 204: no incomplete group, sorted by price): the phone shows the three
    homes on the kho by price and never the incomplete heading. Replaces
    test_phone_data_state_order_incomplete_heading_and_no_names."""
    rid, mr, ids = stock_world(rw)
    p = phone()
    kho(p, rid, "[data-kho-item]")
    got = p.page.eval_on_selector_all("[data-kho-item]", "els => els.map(e => Number(e.dataset.khoPrice))")
    assert got == [10_400_000, 11_000_000, 13_200_000], got
    assert p.count("[data-kho-incomplete-heading]") == 0
    assert p.visible("[data-kho-request]")
    body = p.text()
    assert not [n for n in NAMES.values() if n in body] and "0911" not in body


def test_phone_empty_state(app, rw, phone):
    rid = rw.request()
    p = phone()
    kho(p, rid, '[data-kho-state="empty"]')
    assert p.visible("[data-kho-edit]") and p.count("[data-kho-item]") == 0


def test_phone_error_state_and_retry(app, rw, phone):
    rid, mr, ids = stock_world(rw)
    hits = []

    def hook(route):
        # EDGERETRY 10/12: api2.js retries a GET once after a network error, so the error state needs the first
        # request AND its one retry to fail; the tap on Â«Thá»­ láº¡iÂ» then goes through.
        if "/api/renter/stock/" in route.request.url and len(hits) < 2:
            hits.append(1)
            route.abort()
            return True
        return False
    p = phone(hook=hook)
    kho(p, rid, '[data-kho-state="error"]')
    p.tap("[data-kho-retry]")
    p.wait("[data-kho-item]")


def test_phone_expired_session_state(app, rw, phone):
    rid, mr, ids = stock_world(rw)

    def hook(route):
        if "/api/renter/stock/" in route.request.url:
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return True
        return False
    p = phone(hook=hook)
    kho(p, rid, '[data-kho-state="expired"]')
    assert p.visible("[data-kho-reopen]")


def test_phone_loading_state(app, rw, phone):
    rid, mr, ids = stock_world(rw)
    held = []

    def hook(route):
        if "/api/renter/stock/" in route.request.url:
            held.append(route)                            # never answered: the page stays loading
            return True
        return False
    p = phone(hook=hook)
    kho(p, rid, '[data-kho-state="loading"]')
    assert p.count("[data-kho-item]") == 0


def test_phone_grid_toggle_is_remembered_in_the_browser_only(app, rw, phone):
    rid, mr, ids = stock_world(rw)
    p = phone()
    kho(p, rid, "[data-kho-item]")
    assert p.page.get_attribute("[data-kho-page]", "data-view") == "list"
    p.tap("[data-kho-view-toggle]")
    assert p.page.get_attribute("[data-kho-page]", "data-view") == "grid"
    p.page.reload(wait_until="domcontentloaded")
    p.wait("[data-kho-item]")
    assert p.page.get_attribute("[data-kho-page]", "data-view") == "grid", "remembered after reload"
    assert p.sent == [], "the choice never goes to the server"
    p.tap("[data-kho-view-toggle]")
    assert p.page.get_attribute("[data-kho-page]", "data-view") == "list"


def test_phone_tick_two_and_press_the_bottom_button(app, rw, phone):
    rid, mr, ids = stock_world(rw)
    p = phone()
    kho(p, rid, "[data-kho-item]")
    first = p.main_button()
    assert first is not None and not re.search(r"\d", first), f"nothing ticked yet: {first!r}"
    keys = p.page.eval_on_selector_all("[data-kho-item]", "els => els.map(e => e.dataset.khoKey)")
    p.tap(f'[data-kho-pick="{keys[0]}"]')
    p.tap(f'[data-kho-pick="{keys[1]}"]')
    assert "2" in p.main_button()
    p.tap(MAIN)
    # KHO-RULE: the ask now reads the whole kho (one door, spec 2.K line 205) and took ~0.9 s on this 8-listing world
    # (measured 23/11), so the test waits for the page the answer opens instead of a fixed 500 ms.
    p.wait("[data-offers-page]", timeout=8000)
    posts = [b for url, b in p.sent if "/api/renter/stock/" in url and url.endswith("/ask")]
    assert len(posts) == 1 and sorted(posts[0]["keys"]) == sorted(keys[:2]), p.sent
    assert len(responses(rw, mr)) == 2 and len(rw.shortlist(rid)) == 2
    assert "/v2/offers/" in p.page.url
    assert p.page.locator('[aria-pressed="true"][data-select-home]').count() >= 2, "the asked homes are already ticked"
