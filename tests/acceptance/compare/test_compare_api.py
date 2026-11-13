"""COMPARE spec section 2 and 4: what the screen is given. Real server, real path, temporary database."""
import json
import re
import sqlite3
from contextlib import closing

from compare_harness import (ACCENTS, H, L, M, NAMES, RENTER_TG, ROUTE, SON_TRA, T, app, broker_key, expire,
                             home_of, key_for, keys_of, need, order, page_of, post_shortlist, home_keys_of, prod, rw)


# ---- order ---------------------------------------------------------------------------------------------------

def test_blocks_go_by_best_fit_then_lowest_price_not_by_the_sample_and_not_by_arrival(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert [b["name"] for b in page["brokers"]] == [NAMES[L], NAMES[T], NAMES[M], NAMES[H]]


def test_columns_go_by_fit_then_price_and_ties_by_who_proposed_first(app, rw):
    rid, _, ids = rw.scene()
    page = page_of(app, rid)
    assert [(h["fit"], h["price_vnd"]) for h in page["homes"]] == [
        (5, 11_000_000), (5, 12_500_000), (4, 10_500_000), (4, 12_000_000), (4, 12_000_000)]
    last_two = [next(b["name"] for b in page["brokers"] if b["key"] == h["broker_key"]) for h in page["homes"][3:]]
    assert last_two == [NAMES[H], NAMES[L]], "same fit, same price: Hung proposed first"


def test_two_equal_homes_keep_their_order_on_every_read(app, rw):
    a = rw.home(L, 12_000_000, area_m2=60)
    b = rw.home(L, 12_000_000, area_m2=61)
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    rw.offer(L, rw.mr_of(rid), [b, a])
    first = order(page_of(app, rid))
    assert len(first) == 2
    for _ in range(3):
        assert order(page_of(app, rid)) == first
    assert [h["area_text"].split()[0] for h in page_of(app, rid)["homes"]] == ["61", "60"], \
        "same fit and price: the broker's own order"


def test_homes_inside_a_block_follow_the_same_rule(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    linh = next(b for b in page["brokers"] if b["name"] == NAMES[L])
    prices = [home_of(page, k)["price_vnd"] for k in linh["home_keys"]]
    assert prices == [11_000_000, 12_000_000], "Linh proposed 12tr first; the 5/5 home still leads"


# ---- blocks and counts -----------------------------------------------------------------------------------------

def test_a_block_says_how_many_from_what_price_and_best_fit(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    linh = next(b for b in page["brokers"] if b["name"] == NAMES[L])
    assert linh["initial"] == "L" and linh["count"] == 2 and linh["best_fit"] == 5
    assert linh["from_price_vnd"] == 11_000_000
    assert linh["selectable"] is True and linh["contacted"] is False
    assert page["summary"] == {"brokers": 4, "homes": 5, "contacted": 0, "skipped": 0, "shown": 5}  # 2C spec 5: summary gains skipped + shown


def test_keys_are_opaque_different_per_request_and_stable(app, rw):
    rid, mr, ids = rw.scene()
    page = page_of(app, rid)
    raw = json.dumps({"b": page["brokers"], "h": page["homes"]}, ensure_ascii=False)
    for lid in ids.values():
        assert lid not in raw
    for uid in (L, T, M, H):
        assert not re.search(rf"\b{uid}\b", raw)
    assert page_of(app, rid)["brokers"][0]["key"] == page["brokers"][0]["key"], "a key must not change between reads"
    rw.renter.close_request(rid, now=rw.clock.t)
    other = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    rw.offer(L, rw.mr_of(other), [ids["a"]])
    second = page_of(app, other)
    assert second["brokers"][0]["key"] != broker_key(page, NAMES[L]), "the same broker has a new key on a new request"
    assert second["homes"][0]["key"] != key_for(page, 11_000_000)


def test_the_initial_colour_comes_from_the_six_accents_and_does_not_move(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert {b["color"] for b in page["brokers"]} <= ACCENTS
    again = {b["key"]: b["color"] for b in page_of(app, rid)["brokers"]}
    assert again == {b["key"]: b["color"] for b in page["brokers"]}


def test_the_colour_is_a_hash_not_the_position_in_the_list():
    fn = need("renter.renter_offers", "broker_color")
    keys = [f"key{i}" for i in range(60)]
    colours = [fn(k) for k in keys]
    assert set(colours) == ACCENTS, "all six are reachable"
    assert all(fn(k) == c for k, c in zip(keys, colours))
    assert colours != (list(sorted(ACCENTS)) * 10)[:60]


def test_one_broker_still_gives_both_views(app, rw):
    rid, _, _ = rw.one_home_request()
    page = page_of(app, rid)
    assert len(page["brokers"]) == 1 and len(page["homes"]) == 1
    assert page["best"] == {"price": [], "fit": [], "area": []}, "one home has nothing to beat"


def test_no_offer_yet_is_a_plain_empty_answer(app, rw):
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    page = page_of(app, rid)
    assert page["brokers"] == [] and page["homes"] == []
    assert page["summary"] == {"brokers": 0, "homes": 0, "contacted": 0, "skipped": 0, "shown": 0}  # 2C spec 5
    assert page["request"]["read_only"] is False


def test_a_broker_who_only_holds_a_slot_is_not_an_offer(app, rw):
    rid, mr, _ = rw.one_home_request()
    rw.named_broker(T)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, listing_ids, created_at,"
                     " updated_at) VALUES ('held', ?, ?, '[]', ?, ?)", (mr, T, rw.clock.t, rw.clock.t))
        conn.commit()
    assert [b["name"] for b in page_of(app, rid)["brokers"]] == [NAMES[L]]


# ---- best cells ------------------------------------------------------------------------------------------------

def test_best_cells_are_decided_by_the_server_and_ties_share_it(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert page["best"]["price"] == [key_for(page, 10_500_000)]
    assert sorted(page["best"]["fit"]) == sorted([key_for(page, 11_000_000), key_for(page, 12_500_000)])
    assert page["best"]["area"] == [key_for(page, 12_500_000)]


def test_when_every_home_ties_nothing_is_marked(app, rw):
    a = rw.home(L, 12_000_000, area_m2=60)
    b = rw.home(T, 12_000_000, area_m2=60)
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    rw.offer(T, mr, [b])
    assert page_of(app, rid)["best"] == {"price": [], "fit": [], "area": []}


# ---- missing data ----------------------------------------------------------------------------------------------

def test_no_size_shows_a_dash_and_cannot_win_the_size_row(app, rw):
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["c"], area_m2=None)
    page = page_of(app, rid)
    tuan = key_for(page, 12_500_000)
    assert home_of(page, tuan)["area_text"] == "—"
    assert tuan not in page["best"]["area"] and page["best"]["area"], "the next biggest wins, the row is not empty"


def test_a_home_that_lost_its_price_is_not_shown(app, rw):
    """Owner 31/10: a listing with no price does not reach a client (matching.is_sendable). See spec 4.6."""
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["c"], price_vnd=None)
    page = page_of(app, rid)
    assert 12_500_000 not in [h["price_vnd"] for h in page["homes"]] and len(page["homes"]) == 4
    assert NAMES[T] not in [b["name"] for b in page["brokers"]], "Tuan had only that home"


def test_fit_handles_the_same_home_without_error_when_called_directly():
    fn = need("renter.renter_offers", "fit_score")
    assert fn({"parsed": {}, "status": "submitted"}, {"max_price": 1}, "2026-11-01") == 3


# ---- rented, removed, struck, late -------------------------------------------------------------------------------

def test_a_rented_home_stays_dim_at_the_end_with_the_rented_label(app, rw):
    rid, _, ids = rw.scene()
    before = page_of(app, rid)
    gone_key = key_for(before, 11_000_000)
    rw.set_status(ids["a"], "rented")
    page = page_of(app, rid)
    home = home_of(page, gone_key)
    assert home["gone"] is True and home["fit"] is None
    assert home["status_text"] == page["texts"]["offer_gone_label"] and home["status_text"].strip()
    assert order(page)[-1] == gone_key, "last on the screen"
    linh = next(b for b in page["brokers"] if b["name"] == NAMES[L])
    assert linh["home_keys"][-1] == gone_key, "last in its block"
    assert linh["from_price_vnd"] == 12_000_000 and linh["best_fit"] == 4, "a gone home no longer counts"
    assert page["summary"]["homes"] == 4
    assert gone_key not in page["best"]["price"] + page["best"]["fit"] + page["best"]["area"]


def test_a_removed_home_is_treated_the_same(app, rw):
    rid, _, ids = rw.scene()
    gone_key = key_for(page_of(app, rid), 12_500_000)
    rw.set_status(ids["c"], "deleted")
    home = home_of(page_of(app, rid), gone_key)
    assert home["gone"] is True


def test_a_broker_with_nothing_left_is_last_and_cannot_be_picked(app, rw):
    rid, _, ids = rw.scene()
    before = page_of(app, rid)
    tuan = broker_key(before, NAMES[T])
    rw.set_status(ids["c"], "rented")
    page = page_of(app, rid)
    assert page["brokers"][-1]["key"] == tuan
    assert page["brokers"][-1]["selectable"] is False and page["brokers"][-1]["from_price_vnd"] is None
    assert page["brokers"][-1]["best_fit"] is None
    assert page["summary"]["brokers"] == 4, "the block stays on the screen"
    gone_home = next(h["key"] for h in page["homes"] if h["gone"])
    status, body = post_shortlist(app, rid, [gone_home])
    assert status == 409 and body["error"] == "home_unavailable", (status, body)
    assert rw.shortlist(rid) == []


def test_a_home_struck_after_an_edit_disappears(app, rw):
    rid, mr, ids = rw.scene()
    before = page_of(app, rid)
    struck_key = key_for(before, 12_500_000)
    result = rw.edit(RENTER_TG, rid, {"max_price": 12_100_000})
    assert result.get("ok"), result
    rw.window(mr)
    assert rw.q("SELECT struck_listing_ids FROM match_responses WHERE request_id=? AND struck_listing_ids != '[]'", mr)
    page = page_of(app, rid)
    assert struck_key not in order(page)
    assert NAMES[T] not in [b["name"] for b in page["brokers"]], "Tuan's only home was struck: no empty block"
    status, body = app.call("GET", ROUTE + rid + "/home/" + struck_key, uid=RENTER_TG)
    assert status == 404 and body == {"error": "not_found"}


def test_fit_follows_the_edit_at_once_not_the_stored_score(app, rw):
    rid, mr, ids = rw.scene()
    page = page_of(app, rid)
    home = key_for(page, 12_500_000)
    assert home_of(page, home)["fit"] == 5
    assert rw.edit(RENTER_TG, rid, {"max_price": 12_000_000}).get("ok")
    # no sync window has passed: the home is still listed, its number already tells the truth
    assert home_of(page_of(app, rid), home)["fit"] == 4


def test_stored_broker_scores_are_not_read(app, rw):
    rid, mr, _ = rw.scene()
    want = [h["fit"] for h in page_of(app, rid)["homes"]]
    with closing(sqlite3.connect(rw.path)) as conn:
        for row in conn.execute("SELECT id, listing_ids FROM match_responses WHERE request_id=?", (mr,)).fetchall():
            conn.execute("UPDATE match_responses SET match_scores=? WHERE id=?",
                         (json.dumps({lid: 1 for lid in json.loads(row[1])}), row[0]))
        conn.commit()
    assert [h["fit"] for h in page_of(app, rid)["homes"]] == want


def test_an_offer_arriving_after_a_choice_still_shows_and_can_be_picked(app, rw):
    rid, mr, _ = rw.scene()
    page = page_of(app, rid)
    assert post_shortlist(app, rid, home_keys_of(page, NAMES[L]))[0] == 200
    late = rw.home(5099, 9_000_000, area_m2=50, pet_policy="allowed")
    rw.offer(5099, mr, [late])
    after = page_of(app, rid)
    assert any(h["price_vnd"] == 9_000_000 for h in after["homes"])
    old = {k for b in page["brokers"] for k in b["home_keys"]}
    late_keys = [k for b in after["brokers"] for k in b["home_keys"] if k not in old]
    assert len(late_keys) == 1
    assert post_shortlist(app, rid, home_keys_of(page, NAMES[L]) + late_keys)[0] == 200
    assert len(rw.shortlist(rid)) == 3


# ---- closed and expired ----------------------------------------------------------------------------------------

def _read_only_answer(app, rw, rid, why):
    page = page_of(app, rid)
    assert page["request"]["read_only"] is True and page["request"]["reason"] == why
    assert page["request"]["reason_text"].strip()
    assert page["homes"] and page["brokers"], "a closed request still shows what was proposed"
    assert all(b["selectable"] is False for b in page["brokers"])
    status, body = post_shortlist(app, rid, page["brokers"][0]["home_keys"])
    assert status == 409 and body["error"] == "read_only" and body["why"] == why and body["text"].strip()
    assert rw.shortlist(rid) == []


def test_closed_request_is_view_only(app, rw):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["request"]["read_only"] is False
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    _read_only_answer(app, rw, rid, "closed")


def test_request_past_its_seven_days_is_view_only_even_before_any_job_flips_the_status(app, rw):
    rid, _, _ = rw.scene()
    expire(rw, rid)
    assert rw.rr(rid)["status"] != "expired", "control: the lazy case"
    _read_only_answer(app, rw, rid, "expired")


# ---- detail ----------------------------------------------------------------------------------------------------

def test_detail_gives_the_filtered_facts_in_the_request_language(app, rw):
    rid, _, ids = rw.scene(lang="en")
    rw.set_parsed(ids["a"], amenities=["pool", "gym"], management_fee=500_000, electricity_price=3500,
                  floor_number=15, balcony_direction="east", min_lease_months=6)
    page = page_of(app, rid)
    key = key_for(page, 11_000_000)
    status, body = app.call("GET", ROUTE + rid + "/home/" + key, uid=RENTER_TG)
    assert status == 200, body
    home = body["home"]
    assert home["key"] == key and home["price_vnd"] == 11_000_000 and home["fit"] == 5
    labels = prod("listings.listing_codes").label
    assert labels("amenities", "pool", "en") in home["amenities"] and labels("amenities", "gym", "en") in home["amenities"]
    assert home["furnishing_text"] == labels("furnishing", "full", "en")
    assert home["pet_text"] == labels("pet_policy", "allowed", "en")
    assert home["direction_text"] == labels("balcony_direction", "east", "en")
    assert home["contact_note"].strip() and "texts" in body


def test_detail_of_a_gone_home_opens_and_says_so(app, rw):
    rid, _, ids = rw.scene()
    key = key_for(page_of(app, rid), 11_000_000)
    rw.set_status(ids["a"], "rented")
    status, body = app.call("GET", ROUTE + rid + "/home/" + key, uid=RENTER_TG)
    assert status == 200 and body["home"]["gone"] is True and body["home"]["status_text"].strip()
