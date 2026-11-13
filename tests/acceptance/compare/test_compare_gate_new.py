"""COMPARE, NEW at the final gate (rule G1): each test here reproduces a product bug seen by reading the page code.
The fixed scene has exactly five homes and no web photo, which is why the earlier tests could not see these.
Except the first test, which closes a hole in the mutation list (row 13), every test here is red on the first
tree this gate read. Assertions follow rule G10: data, elements and required words, not whole sentences."""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from compare_harness import (L, MAIN, NAMES, RENTER_TG, SON_TRA, T, app, home_keys_of, expire, page_of, phone,
                             post_shortlist, prod, rw)

pytest.importorskip("playwright.sync_api")

PHOTO = "https://photos.invalid/listing/0123456789abcdef.jpg"


def _say(kind, lang="vi"):
    return prod("renter.renter_text").get(kind, lang)


def _web_photo(rw, listing_id):
    entries = prod("media.listing_photos").add_entry([], web_url=PHOTO)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE tg_listings SET photos=? WHERE id=?", (json.dumps(entries), listing_id))
        conn.commit()


# ---- mutation row 13 ------------------------------------------------------------------------------------------

def test_the_reader_itself_leaves_out_a_broker_who_only_holds_a_slot(rw):
    """Spec 2.6. The page hides such a row anyway, so only the function's own contract can catch the filter's loss."""
    _, mr, _ = rw.one_home_request(L)
    rw.named_broker(T)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, listing_ids, created_at,"
                     " updated_at) VALUES ('held', ?, ?, '[]', ?, ?)", (mr, T, rw.clock.t, rw.clock.t))
        conn.commit()
    rows = prod("db.match").offers_for_requests([mr])
    assert [row["responder_broker_id"] for row in rows] == [L]


# ---- spec 1.1: a home has a picture ------------------------------------------------------------------------------

def test_a_home_card_shows_its_photo(app, rw, phone):
    rid, _, lid = rw.one_home_request(L, building_name="Monarchy")
    _web_photo(rw, lid)
    assert page_of(app, rid)["homes"][0]["thumb"], "control: the server sends the picture"
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    assert p.count("[data-broker] img") >= 1, "spec 1.1: a small photo in every home card"


def test_the_detail_page_shows_the_photos_and_the_facts_the_server_sends(app, rw, phone):
    code = sorted(prod("listings.listing_codes").codes("amenities"))[0]
    rid, _, lid = rw.one_home_request(L, building_name="Monarchy", amenities=[code], management_fee=500_000)
    _web_photo(rw, lid)
    key = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    assert p.count("[data-home-page] img") >= 1, "the renter must see the home before choosing a broker"
    assert prod("listings.listing_codes").label("amenities", code, "vi") in p.text("[data-home-page]")


# ---- spec 1.1: the table has one column per home ------------------------------------------------------------------

def _homes(rw, count):
    ids = [rw.home(L if i < 3 else T, 11_000_000 + i * 100_000, building_name="Monarchy") for i in range(count)]
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"}, tg=RENTER_TG, lang="vi")
    mr = rw.mr_of(rid)
    rw.offer(L, mr, ids[:3])
    if count > 3:
        rw.offer(T, mr, ids[3:])
    return rid


@pytest.mark.parametrize("count", [2, 6])
def test_every_column_stays_on_one_line_and_none_is_empty(app, rw, phone, count):
    """Rewritten by meaning in RENTERUI3 round 0 (09/11): read the columns through [data-compare-col] inside
    [data-compare-table] instead of main's '.offer-compare__row--head' class (B has one card per home, no head row).
    Meaning kept: every home is a column on one line, no column is empty, no empty column after the last home."""
    rid = _homes(rw, count)
    p = phone()
    p.open(rid)
    p.to_view("compare")
    boxes = p.page.evaluate("""() => {
      const table = document.querySelector('[data-compare-table]');
      const row = table.getBoundingClientRect();
      const els = [...table.querySelectorAll('[data-compare-col]')];
      const cols = els.map(el => el.getBoundingClientRect());
      return {tops: cols.map(c => Math.round(c.top)), lastRight: Math.round(cols[cols.length - 1].right),
              rowRight: Math.round(row.right), empty: els.filter(el => !el.innerText.trim()).length};
    }""")
    assert len(boxes["tops"]) == count
    assert len(set(boxes["tops"])) == 1, f"{count} homes wrapped onto a second line: {boxes['tops']}"
    assert boxes["empty"] == 0, boxes
    assert boxes["rowRight"] - boxes["lastRight"] <= 24, f"empty columns after the last home: {boxes}"


# ---- rule B13 and spec 2.5: a failure is said out loud ---------------------------------------------------------------

def test_a_failed_save_tells_the_renter_and_keeps_the_choice(app, rw, phone):
    rid, _, _ = rw.scene()
    key = home_keys_of(page_of(app, rid), NAMES[L])[0]

    def cut(route):
        if route.request.method == "POST" and "/shortlist" in route.request.url:
            route.abort()
            return True
        return False
    p = phone(hook=cut)
    p.open(rid)
    p.tick(key)
    p.tap(MAIN)
    p.page.wait_for_timeout(300)
    assert _say("offer_error_network") in p.text(), "the save failed and nothing is said"
    assert "1" in p.main_button()


def test_a_request_that_ran_out_while_the_page_was_open_says_so_on_tap(app, rw, phone):
    rid, _, _ = rw.scene()
    key = home_keys_of(page_of(app, rid), NAMES[L])[0]
    p = phone()
    p.open(rid)
    p.tick(key)
    expire(rw, rid)
    p.tap(MAIN)
    p.page.wait_for_timeout(300)
    assert _say("offer_locked_expired") in p.text(), "the server answered 409 read_only and the page hid it"
    assert rw.shortlist(rid) == []


@pytest.mark.parametrize("status,state,kind,retry", [(0, "network", "offer_error_network", 1),
                                                     (401, "session", "offer_session_expired", 0)])
def test_the_detail_page_has_its_failure_states(app, rw, phone, status, state, kind, retry):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]

    def cut(route):
        if "/home/" in route.request.url and "/api/" in route.request.url:
            if status:
                route.fulfill(status=status, content_type="application/json", body='{"error":"x"}')
            else:
                route.abort()
            return True
        return False
    p = phone(hook=cut)
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait(f'[data-offers-state="{state}"]', state="attached")
    assert _say(kind) in p.text(), "a blank page"
    assert p.count("[data-retry]") == retry


def test_the_detail_page_says_it_is_loading(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]

    def hold(route):
        if "/home/" in route.request.url and "/api/" in route.request.url:
            return True          # never answered: the page stays in its loading state
        return False
    p = phone(hook=hold)
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait('[data-offers-state="loading"]', state="attached")
    p.page.wait_for_timeout(200)
    assert _say("offer_loading") in p.text()


# ---- spec 2.3: the title ---------------------------------------------------------------------------------------------

def test_a_title_without_a_building_names_the_rooms_not_a_bare_number(app, rw):
    rid, _, _ = rw.one_home_request(L, building_name="A1502")
    title = page_of(app, rid)["homes"][0]["title"]
    assert re.search(r"2\s*PN", title), f"spec 2.3 example is 2PN; a bare 2 reads like a flat number: {title!r}"


def test_a_studio_title_does_not_say_studio_twice(app, rw):
    rid, _, lid = rw.one_home_request(L, building_name="A1502")
    rw.set_parsed(lid, bedrooms=0, property_type="studio")
    title = page_of(app, rid)["homes"][0]["title"]
    assert title.lower().count("studio") == 1, title


# ---- spec 1.5 ----------------------------------------------------------------------------------------------------------

def test_a_request_the_renter_closed_stays_closed_after_its_date_passes(app, rw):
    rid, _, _ = rw.scene()
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    expire(rw, rid)
    assert page_of(app, rid)["request"]["reason"] == "closed"
    status, body = post_shortlist(app, rid, page_of(app, rid)["brokers"][0]["home_keys"])
    assert status == 409 and body["why"] == "closed"


# ---- spec section 5: free text must not reach the renter -----------------------------------------------------------

@pytest.mark.parametrize("name,secret", [("Linh fb.com/linh.tran", "linh.tran"), ("Linh t.me/linhbroker", "linhbroker"),
                                         ("Linh zalo.me/g/abc123", "abc123")])
def test_a_broker_name_cannot_carry_a_contact_link(app, rw, name, secret):
    rw.named_broker(L, name=name)
    rid, _, _ = rw.one_home_request(L)
    page = page_of(app, rid)
    assert page["brokers"][0]["name"].startswith("Linh"), "control: the name itself stays"
    assert secret not in json.dumps(page, ensure_ascii=False)
