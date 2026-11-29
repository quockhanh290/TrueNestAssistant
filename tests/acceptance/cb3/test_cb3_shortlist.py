"""CB3 spec section 5: the renter picks homes, not brokers. Nobody hears about it at this step."""
import pytest

from cb3_harness import (BROKER_TOKEN, H, L, LANGS, M, NAMES, OTHER_TG, RENTER_TG, ROUTE, SALE_TOKEN, T, app, booked,
                         broker_key, decline, home_keys, need, page_of, pick_homes, post_shortlist, prod, rw, stage)


def routes():
    return {(r.method, r.pattern) for r in prod("webapp.server").ROUTES}


def test_one_home_of_a_broker_with_two_can_be_picked(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    keys = home_keys(page, L)
    assert len(keys) == 2
    status, _ = post_shortlist(app, rid, [keys[0]])
    assert status == 200
    rows = rw.shortlist(rid)
    assert len(rows) == 1 and rows[0]["broker_id"] == L


def test_homes_of_many_brokers_are_kept_per_home(app, rw):
    rid, _, ids = rw.scene()
    pick_homes(app, rid, L, T, M)
    rows = rw.shortlist(rid)
    assert sorted(r["listing_id"] for r in rows) == sorted([ids["a"], ids["d"], ids["c"], ids["b"]])
    assert {r["broker_id"] for r in rows} == {L, T, M}


def test_the_same_key_twice_counts_once(app, rw):
    rid, _, _ = rw.scene()
    key = home_keys(page_of(app, rid), T)[0]
    assert post_shortlist(app, rid, [key, key])[0] == 200
    assert len(rw.shortlist(rid)) == 1


def test_a_second_call_replaces_the_list(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert post_shortlist(app, rid, home_keys(page, L))[0] == 200
    assert post_shortlist(app, rid, home_keys(page, T))[0] == 200
    assert {r["broker_id"] for r in rw.shortlist(rid)} == {T}


def test_one_unknown_key_refuses_the_whole_list_and_keeps_the_old_one(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert post_shortlist(app, rid, home_keys(page, L))[0] == 200
    before = rw.shortlist(rid)
    status, _ = post_shortlist(app, rid, home_keys(page, T) + ["nosuchkey00"])
    assert status in (400, 404)
    assert rw.shortlist(rid) == before and before


def test_a_broker_key_is_not_a_home_key(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    status, _ = post_shortlist(app, rid, [broker_key(page, NAMES[L])])
    assert status in (400, 404) and rw.shortlist(rid) == []


def test_a_real_listing_id_is_not_a_key(app, rw):
    rid, _, ids = rw.scene()
    assert page_of(app, rid)["homes"]
    status, _ = post_shortlist(app, rid, [ids["a"]])
    assert status in (400, 404) and rw.shortlist(rid) == []


def test_a_key_of_another_request_is_unknown_here(app, rw):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["homes"]
    other, _, _ = rw.one_home_request(T, tg=OTHER_TG, price=9_000_000)
    theirs = page_of(app, other, uid=OTHER_TG)["homes"][0]["key"]
    status, _ = post_shortlist(app, rid, [theirs])
    assert status in (400, 404) and rw.shortlist(rid) == []


@pytest.mark.parametrize("body", [{}, {"keys": "abc"}, {"keys": [1, 2]}], ids=["no keys", "text", "numbers"])
def test_a_malformed_body_is_a_400(app, rw, body):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["homes"]
    status, _ = app.call("POST", ROUTE + rid + "/shortlist", uid=RENTER_TG, body=body)
    assert status == 400 and rw.shortlist(rid) == []


def test_another_renter_gets_the_same_404_as_nothing(app, rw):
    rid, _, _ = rw.scene()
    keys = home_keys(page_of(app, rid), L)
    s1, b1 = post_shortlist(app, rid, keys, uid=OTHER_TG)
    s2, b2 = post_shortlist(app, "rr:doesnotexist", keys, uid=OTHER_TG)
    assert s1 == s2 == 404 and b1 == b2 == {"error": "not_found"}
    assert rw.shortlist(rid) == []


def test_the_broker_token_is_refused(app, rw):
    rid, _, _ = rw.scene()
    keys = home_keys(page_of(app, rid), L)
    status, _ = app.call("POST", ROUTE + rid + "/shortlist", uid=RENTER_TG, token=BROKER_TOKEN, body={"keys": keys})
    assert status in (401, 403) and rw.shortlist(rid) == []


def test_a_closed_request_is_read_only(app, rw):
    rid, _, _ = rw.scene()
    keys = home_keys(page_of(app, rid), L)
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    status, body = post_shortlist(app, rid, keys)
    assert status == 409 and rw.shortlist(rid) == [], (status, body)


def test_the_step_tells_nobody_and_moves_nothing(app, rw):
    rid, mr, _ = rw.scene()
    before = rw.rr(rid)
    queued = rw.queue_rows(), rw.q("SELECT * FROM renter_message_queue")
    pick_homes(app, rid, L, T)
    assert rw.intents(rid) == [], "no broker exists for this until the times are sent"
    assert (rw.queue_rows(), rw.q("SELECT * FROM renter_message_queue")) == queued
    assert rw.rr(rid)["status"] == before["status"] and rw.rr(rid)["phone"] is None


def test_the_request_can_still_be_edited_after_a_shortlist(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    assert rw.status(rid)["editable"] is True
    assert rw.edit(RENTER_TG, rid, {"max_price": 14_000_000}).get("ok")


def test_the_contact_route_is_gone_and_the_shortlist_route_is_in():
    assert ("POST", "/api/renter/offers/{request}/shortlist") in routes()
    assert ("POST", "/api/renter/offers/{request}/contact") not in routes()


# ---- after the times are sent --------------------------------------------------------------------------------------

def test_a_booked_brokers_home_cannot_be_dropped(app, rw):
    s = booked(app, rw)
    page = page_of(app, s.rid)
    mine = {r["listing_id"] for r in rw.shortlist(s.rid) if r["broker_id"] == L}
    assert mine
    post_shortlist(app, s.rid, home_keys(page, M))
    assert mine <= {r["listing_id"] for r in rw.shortlist(s.rid)}


def test_homes_can_be_added_at_chosen(app, rw):
    s = stage(app, rw)
    page = page_of(app, s.rid)
    keys = home_keys(page, L) + home_keys(page, T) + home_keys(page, M)
    assert post_shortlist(app, s.rid, keys)[0] == 200
    assert {r["broker_id"] for r in rw.shortlist(s.rid)} == {L, T, M}
    assert rw.rr(s.rid)["status"] == "chosen"


def test_selectable_stays_on_at_chosen(app, rw):
    s = stage(app, rw)
    page = page_of(app, s.rid)
    assert page["request"]["read_only"] is False
    fresh = [h for h in page["homes"] if h["viewing_state"] is None]
    assert fresh and all(h["selectable"] is True for h in fresh)


def test_each_home_shows_where_it_stands(app, rw):
    s = booked(app, rw, uids=(L, T, M))
    assert decline(app, s.rid, T)[0] == 200
    page = page_of(app, s.rid)
    state = {b["name"]: {page_home["viewing_state"] for page_home in page["homes"]
                         if page_home["key"] in b["home_keys"]} for b in page["brokers"]}
    assert state[NAMES[L]] == {"booked"} and state[NAMES[T]] == {"declined"} and state[NAMES[M]] == {"pending"}
    assert state[NAMES[H]] == {None}
    lhomes = [h for h in page["homes"] if h["key"] in home_keys(page, L)]
    assert lhomes and all(h["viewing_at"] == s.slot for h in lhomes), "booked shows the hour too"


@pytest.mark.parametrize("lang", LANGS)
def test_the_bot_keeps_offers_and_hides_edit_at_chosen(rw, lang):
    feat = prod("renter.feat_renter")
    text = prod("renter.renter_text")
    rid = rw.request(lang=lang, bridge=False)
    _, markup = feat._open_view(dict(rw.rr(rid), status="chosen"), lang, mine=True)
    flat = [b for row in markup.inline_keyboard for b in row]
    web = [b for b in flat if getattr(b, "web_app", None) and not b.web_app.url.endswith("/v3/me")]  # 2C: Home button is the last row; 881ec715 (Khanh 28/11) pins it to v3
    assert len(web) == 1 and "/offers/" in web[0].web_app.url and web[0].text == text.get("btn_offers", lang)
    assert not [b for b in web if "/request/" in b.web_app.url]
    assert [b for b in flat if getattr(b, "callback_data", None) == "rb:close:" + rid], "closing stays possible"


@pytest.mark.parametrize("status", ["closed", "expired"])
def test_the_bot_shows_neither_button_on_a_finished_request(rw, status):
    feat = prod("renter.feat_renter")
    rid = rw.request(bridge=False)
    _, markup = feat._open_view(dict(rw.rr(rid), status=status), "vi", mine=True)
    assert not [b for row in markup.inline_keyboard for b in row
                if getattr(b, "web_app", None) and not b.web_app.url.endswith("/v3/me")]  # 2C: Home button is the last row; 881ec715 (Khanh 28/11) pins it to v3


# ---- the limits and the empty list (spec 13b) ----------------------------------------------------------------------

def _six_homes_of_one_broker(rw):
    """One answer holds at most 5 homes (api.submit_propose, PROPOSE_MAX_LISTINGS), but a renter request can carry two
    match requests (what db/renter_scan.py does for older posts) and the same broker may answer both: 5 + 1 homes."""
    extra = [rw.home(L, 9_000_000 + i * 100_000, building_name=f"Toà {i}") for i in range(6)]
    rid = rw.request({"areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}], "district": "Sơn Trà"})
    rw.offer(L, rw.mr_of(rid), extra[:5])
    mr2 = rw.match.create_match_request(rw.renter.PLATFORM_BROKER_ID,
                                        rw.renter.VIRTUAL_CLIENT_PREFIX + rid, "2PN Sơn Trà")
    rw.renter.add_match_request(rid, mr2)
    rw.offer(L, mr2, extra[5:])
    return rid


def test_more_than_five_homes_of_one_broker_refuse_the_whole_list(app, rw):
    rid = _six_homes_of_one_broker(rw)
    keys = home_keys(page_of(app, rid), L)
    assert len(keys) == 6
    assert post_shortlist(app, rid, keys[:2])[0] == 200
    before = rw.shortlist(rid)
    status, body = post_shortlist(app, rid, keys)
    assert 400 <= status < 500 and body.get("error") == "too_many_homes", (status, body)
    assert rw.shortlist(rid) == before and len(before) == 2


def test_five_homes_of_one_broker_are_accepted(app, rw):
    rid = _six_homes_of_one_broker(rw)
    keys = home_keys(page_of(app, rid), L)
    assert post_shortlist(app, rid, keys[:5])[0] == 200 and len(rw.shortlist(rid)) == 5


def test_an_empty_list_clears_the_shortlist(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    assert rw.shortlist(rid)
    assert post_shortlist(app, rid, [])[0] == 200
    assert rw.shortlist(rid) == []


def test_an_empty_list_clears_unbooked_homes_and_keeps_the_booked_brokers(app, rw):
    s = booked(app, rw, uids=(L, T))
    mine = {r["listing_id"] for r in rw.shortlist(s.rid) if r["broker_id"] == L}
    assert mine and {r["broker_id"] for r in rw.shortlist(s.rid)} == {L, T}
    assert post_shortlist(app, s.rid, [])[0] == 200
    left = rw.shortlist(s.rid)
    assert {r["listing_id"] for r in left} == mine and {r["broker_id"] for r in left} == {L}


def test_who_has_been_contacted_means_every_broker_who_has_not_declined(app, rw):
    s = booked(app, rw, uids=(L, T, M))
    assert decline(app, s.rid, T)[0] == 200
    page = page_of(app, s.rid)
    flag = {b["name"]: b["contacted"] for b in page["brokers"]}
    assert flag[NAMES[L]] is True and flag[NAMES[M]] is True, "booked and waiting both count"
    assert flag[NAMES[T]] is False and flag[NAMES[H]] is False
    assert page["summary"]["contacted"] == 2


def test_homes_of_a_contacted_broker_stay_selectable_at_chosen(app, rw):
    s = booked(app, rw)
    page = page_of(app, s.rid)
    held = [h for h in page["homes"] if h["viewing_state"] in ("booked", "pending") and not h.get("gone")]
    assert {h["viewing_state"] for h in held} == {"booked", "pending"}
    assert all(h["selectable"] is True for h in held)
