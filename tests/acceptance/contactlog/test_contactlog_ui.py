"""CONTACTLOG C3-C8: the real pages in Chromium at 390 px (not real Telegram), plus static architecture rules.

DOM CONTRACT (fixed by the gate, like the selector list of CB3):
Contacts page: [data-contacts-page] with [data-contacts-state=loading|ready|empty|error|session];
  ready: [data-contacts-count] (the number of brokers), [data-contacts-phone] (her own contact in full),
  one [data-contact-row=<key>] per broker with data-contact-state=active|pending|cancelled and inside it
  [data-contact-name], [data-contact-homes], [data-contact-slot], [data-contact-received], and
  [data-contact-reopen] only when reopen_count > 0 (its text holds the number).
  error: a retry button [data-retry]. session (401): no retry, no rows.
Schedule page: [data-share-note] (the sentence), [data-contacts-link] (small link, only after hours were sent).
Files: webapp/static/v2/pages-contacts.js (the page, route /contacts/:id), api2.js holds the URL.
"""
import datetime as dt
import json
import pathlib
import re

import pytest

from contactlog_harness import (CONTACT, L, NAMES, ROOT, SCHED, T, VN, app, booked, cancel_visit, confirm, pick_homes,
                                post_times, prod, rebook, rw, stage, vn_ts, vn_clock, phone, RENTER_TG)

STATIC = pathlib.Path(ROOT, "webapp", "static", "v2")
CONTACTS_API = "/api/renter/contacts/"


def read(name):
    path = STATIC / name
    assert path.exists(), f"{name} does not exist yet"
    return path.read_text("utf-8")


# ---- C7 static rules ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["pages-contacts.js", "schedule.css", "pages-schedule.js"])
def test_no_colour_code_outside_tokens(name):
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", read(name)) == []


def test_the_page_never_calls_fetch_or_reads_telegram_directly():
    source = read("pages-contacts.js")
    for word in ("fetch(", "window.Telegram", "location.search", "location.href", "XMLHttpRequest", "/api/"):
        assert word not in source, word


def test_the_api_url_lives_only_in_api2():
    assert CONTACTS_API in read("api2.js")
    for path in STATIC.glob("*.js"):
        if path.name != "api2.js":
            assert CONTACTS_API not in path.read_text("utf-8"), path.name


def test_the_new_page_is_loaded_and_routed():
    assert "pages-contacts.js" in read("index.html")
    assert "/contacts/:id" in read("pages-contacts.js")
    assert re.search(r"ct_\(\[0-9a-f\]\{12\}\)", read("router.js"))


# ---- C6 the four states --------------------------------------------------------------------------------------------------

def _open(p, rid, state="ready"):
    p.go("/v2/contacts/" + rid, "[data-contacts-page]")
    p.wait(f'[data-contacts-state="{state}"]')


def test_loading_shows_a_skeleton_until_the_answer_comes(app, rw, phone):
    s = booked(app, rw)
    held = []

    def hook(route):
        if CONTACTS_API in route.request.url:
            held.append(route)
            return True
        return False
    p = phone(hook=hook)
    p.go("/v2/contacts/" + s.rid, "[data-contacts-page]")
    p.wait('[data-contacts-state="loading"]')
    assert p.count("[data-contact-row]") == 0
    assert held, "the page asked for the list"
    held[0].continue_()
    p.wait('[data-contacts-state="ready"]')


def test_empty_when_nobody_has_the_number_yet(app, rw, phone):
    s = stage(app, rw)
    p = phone()
    _open(p, s.rid, "empty")
    assert p.count("[data-contact-row]") == 0 and p.main_button() is None


def test_network_error_offers_retry_and_retry_works(app, rw, phone):
    s = booked(app, rw)
    broken = {"on": True}

    def hook(route):
        if CONTACTS_API in route.request.url and broken["on"]:
            route.fulfill(status=500, content_type="application/json", body='{"error":"boom"}')
            return True
        return False
    p = phone(hook=hook)
    _open(p, s.rid, "error")
    broken["on"] = False
    p.tap("[data-retry]")
    p.wait('[data-contacts-state="ready"]')
    assert p.count("[data-contact-row]") == 1


def test_a_401_shows_the_session_state_without_retry_or_rows(app, rw, phone):
    s = booked(app, rw)

    def hook(route):
        if CONTACTS_API in route.request.url:
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return True
        return False
    p = phone(hook=hook)
    _open(p, s.rid, "session")
    assert p.count("[data-contact-row]") == 0 and p.count("[data-retry]") == 0


def test_a_request_that_is_not_hers_does_not_leak_into_the_page(app, rw, phone):
    s = booked(app, rw)
    p = phone(tg=999000111)
    p.go("/v2/contacts/" + s.rid, "[data-contacts-page]")
    p.wait("[data-contacts-state]")
    assert p.count("[data-contact-row]") == 0 and NAMES[L] not in p.text()


# ---- the data state ------------------------------------------------------------------------------------------------------

def test_the_page_shows_count_her_full_number_and_one_row_per_broker(app, rw, phone):
    s = stage(app, rw)
    rw.at(0, 9, 5)
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    rw.at(0, 11)
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    p = phone()
    _open(p, s.rid)
    assert p.text("[data-contacts-count]").strip() == "2"
    assert CONTACT in p.text("[data-contacts-phone]")
    assert p.count("[data-contact-row]") == 2
    names = [p.page.locator("[data-contact-name]").nth(i).inner_text() for i in range(2)]
    assert [n.strip() for n in names] == [NAMES[T], NAMES[L]], "newest first"
    first = p.page.locator("[data-contact-row]").nth(1)
    assert re.search(r"\b0?9:05\b", first.locator("[data-contact-received]").inner_text())
    assert first.get_attribute("data-contact-state") == "active"


def test_a_row_shows_its_homes_and_the_agreed_hour(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    _open(p, s.rid)
    row = p.page.locator("[data-contact-row]").first
    assert len(re.findall(r"\S", row.locator("[data-contact-homes]").inner_text())) > 0
    hour = vn_clock(s.slot)
    assert re.search(r"\b0?" + hour.lstrip("0") + r"\b", row.locator("[data-contact-slot]").inner_text())


def test_a_cancelled_visit_is_marked_and_still_listed(app, rw, phone):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    p = phone()
    _open(p, s.rid)
    assert p.page.locator("[data-contact-row]").first.get_attribute("data-contact-state") == "cancelled"


def test_a_reopened_visit_shows_its_count_on_one_row(app, rw, phone):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    rw.at(0, 13)
    rebook(app, s)
    rw.at(0, 15)
    assert confirm(app, s.rid, L, s.slots[1])[0] == 200
    p = phone()
    _open(p, s.rid)
    assert p.count("[data-contact-row]") == 1
    assert "1" in p.text("[data-contact-reopen]")


def test_a_row_with_no_stored_release_time_shows_a_dash(app, rw, phone):
    import sqlite3
    from contextlib import closing
    s = booked(app, rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_contact_intents SET contact_released_at=NULL WHERE request_id=?", (s.rid,))
        conn.commit()
    p = phone()
    _open(p, s.rid)
    assert "—" in p.page.locator("[data-contact-received]").first.inner_text()


# ---- C8 / C7 what is not on the page ---------------------------------------------------------------------------------------

def test_there_is_no_report_button_and_no_bottom_button_and_no_drawn_back(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    _open(p, s.rid)
    assert p.main_button() is None, "a list page has no bottom action"
    assert p.count("[data-contacts-page] button") == 0, "the data state has nothing to press"
    body = p.text("[data-contacts-page]").lower()
    for word in ("báo cáo", "lạm dụng", "report", "abuse", "quay lại", "back"):
        assert word not in body, word
    assert p.count("[data-report], [data-abuse]") == 0


def test_the_page_fits_390_px(app, rw, phone):
    s = booked(app, rw)
    p = phone()
    _open(p, s.rid)
    assert p.page.evaluate("document.documentElement.scrollWidth") <= 390


def test_the_page_reads_only_the_one_endpoint(app, rw, phone):
    s = booked(app, rw)
    asked = []
    p = phone(hook=lambda route: asked.append(route.request.url) and False)
    _open(p, s.rid)
    api = [u for u in asked if "/api/" in u and "texts" not in u]
    assert api and all(CONTACTS_API in u for u in api), api


# ---- C4 the sentence on the send screen --------------------------------------------------------------------------------------

def test_the_sentence_sits_right_above_the_send_button_and_names_the_brokers(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    p.schedule(rid)
    p.wait('[data-schedule-state="ready"]')
    p.wait("[data-share-note]")
    note = p.text("[data-share-note]")
    assert NAMES[L] in note and NAMES[T] in note
    p.scroll_end()          # RETESTFIX 22/11: the note flows with the page, it sits above the button at the end of it
    p.page.wait_for_timeout(300)
    box = p.page.locator("[data-share-note]").bounding_box()
    send = p.page.locator(".actionbar[data-chrome] .actionbar__btn--main").first.bounding_box()
    assert box["y"] + box["height"] <= send["y"] + 1, "the note is above the button"
    assert send["y"] - (box["y"] + box["height"]) <= 96, "and close to it, not somewhere up the page"


def test_the_sentence_shows_the_number_being_typed(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    p.schedule(rid)
    p.wait("[data-share-note]")
    p.page.fill("[data-contact-input]", "0905123456")
    assert "0905123456" in p.text("[data-share-note]")


def test_the_sentence_lists_only_the_picked_brokers(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    p = phone()
    p.schedule(rid)
    p.wait("[data-share-note]")
    assert NAMES[L] in p.text("[data-share-note]") and NAMES[T] not in p.text("[data-share-note]")
