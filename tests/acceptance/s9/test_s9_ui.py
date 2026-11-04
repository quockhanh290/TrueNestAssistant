"""S9 spec section 6: the mini app page /v2/debrief/<rid>. Hooks the page must carry (spec 6):
data-debrief-page, data-debrief-state = loading|ready|empty|error|session, data-verdict="<verdict>" (the four one-tap
buttons), data-tag="<code>", data-note (textarea), data-reason="<code>", data-summary-line, data-retry.
"""
import pathlib
import re

import pytest

from s9_harness import (DEBRIEF, L, NAMES, ROOT, RENTER_TG, answer_all, app, at_ask, booked_at, homes, page_ok, phone,
                        rows, rw)

STATIC = pathlib.Path(ROOT, "webapp", "static", "v2")


def read(name):
    path = STATIC / name
    assert path.exists(), f"{name} does not exist yet"
    return path.read_text("utf-8")


def page_files():
    found = [p for p in STATIC.glob("*.js") if "debrief" in p.name] + [p for p in STATIC.glob("*.css") if "debrief" in p.name]
    assert found, "no debrief page file in webapp/static/v2"
    return found


# ---- static rules ---------------------------------------------------------------------------------------------------

def test_no_colour_code_outside_tokens():
    for path in page_files():
        assert re.findall(r"#[0-9a-fA-F]{3,8}\b", path.read_text("utf-8")) == [], path.name


def test_the_page_never_calls_fetch_or_reads_telegram_directly():
    for path in page_files():
        source = path.read_text("utf-8")
        for word in ("fetch(", "window.Telegram", "location.search", "location.href", "XMLHttpRequest", "/api/"):
            assert word not in source, (path.name, word)


def test_the_api_url_lives_only_in_api2():
    assert DEBRIEF in read("api2.js")
    for path in STATIC.glob("*.js"):
        if path.name != "api2.js":
            assert DEBRIEF not in path.read_text("utf-8"), path.name


def test_the_route_and_its_start_code_exist():
    assert any("/debrief/:id" in p.read_text("utf-8") for p in page_files())
    assert re.search(r"db_\(\[0-9a-f\]\{12\}\)", read("router.js"))


def test_the_new_api_routes_are_in_the_hardening_allowlist():
    source = pathlib.Path(ROOT, "tests", "test_backend_hardening.py").read_text("utf-8")
    assert "/api/renter/debrief/{request}" in source


# ---- the four states ------------------------------------------------------------------------------------------------

def _open(p, rid, state="ready"):
    p.go("/v2/debrief/" + rid, "[data-debrief-page]")
    p.wait(f'[data-debrief-state="{state}"]')


def test_loading_then_ready(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    held = []

    def hook(route):
        if DEBRIEF in route.request.url and route.request.method == "GET":
            held.append(route)
            return True
        return False
    p = phone(hook=hook)
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait('[data-debrief-state="loading"]')
    assert held, "the page asked for its data"
    held[0].continue_()
    p.wait('[data-debrief-state="ready"]')


def test_empty_before_the_asking_hour(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s, extra=-60)
    p = phone()
    _open(p, s.rid, "empty")
    assert "Chưa có căn cần phản hồi" in p.text()
    assert p.count("[data-verdict]") == 0


def test_network_error_offers_retry_and_retry_works(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    broken = {"on": True}

    def hook(route):
        if DEBRIEF in route.request.url and broken["on"]:
            route.fulfill(status=500, content_type="application/json", body='{"error":"boom"}')
            return True
        return False
    p = phone(hook=hook)
    _open(p, s.rid, "error")
    broken["on"] = False
    p.tap("[data-retry]")
    p.wait('[data-debrief-state="ready"]')


def test_a_401_shows_the_session_state(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)

    def hook(route):
        if DEBRIEF in route.request.url:
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return True
        return False
    p = phone(hook=hook)
    _open(p, s.rid, "session")
    assert p.count("[data-verdict]") == 0 and p.count("[data-retry]") == 0


def test_a_stranger_sees_nothing_of_the_viewing(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    p = phone(tg=999000111)
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait("[data-debrief-state]")
    assert p.count("[data-verdict]") == 0 and NAMES[L] not in p.text()


# ---- the flow -------------------------------------------------------------------------------------------------------

def test_one_tap_stores_and_the_optional_step_follows(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    first = homes(page_ok(app, s.rid))[0]
    p = phone()
    _open(p, s.rid)
    assert p.count("[data-verdict]") == 4
    assert first["title"] in p.text(), "the first unanswered home is on screen"
    p.tap('[data-verdict="liked"]')
    p.wait("[data-tag]")
    assert [r["verdict"] for r in rows(rw, s.rid)] == ["liked"]
    assert p.count('[data-tag="as_photos"], [data-tag="noisy"]') == 2
    assert p.count("[data-note]") == 1
    assert p.main_button() is not None, "the next-home step is the single bottom action"


def test_tags_and_note_are_saved_from_the_page(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    p = phone()
    _open(p, s.rid)
    p.tap('[data-verdict="disliked"]')
    p.wait("[data-tag]")
    p.tap('[data-tag="noisy"]')
    p.page.fill("[data-note]", "tường mỏng")
    p.tap(".actionbar[data-chrome] .actionbar__btn--main")
    p.page.wait_for_timeout(500)
    stored = rows(rw, s.rid)[0]
    assert stored["verdict"] == "disliked" and "noisy" in stored["tags"] and stored["note"] == "tường mỏng"


def test_could_not_view_shows_the_four_reasons(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    p = phone()
    _open(p, s.rid)
    p.tap('[data-verdict="not_viewed"]')
    p.wait("[data-reason]")
    assert p.count("[data-reason]") == 4
    p.tap('[data-reason="already_rented"]')
    p.page.wait_for_timeout(500)
    assert [(r["verdict"], r["reason"]) for r in rows(rw, s.rid)] == [("not_viewed", "already_rented")]


def test_when_done_the_summary_has_two_bottom_buttons(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    answer_all(app, s, "liked")
    p = phone()
    _open(p, s.rid)
    p.wait("[data-summary-line]")
    assert p.count("[data-summary-line]") == len(homes(page_ok(app, s.rid)))
    labels = p.page.locator(".actionbar[data-chrome] button").all_inner_texts()
    assert [x.strip() for x in labels] == ["Xem thêm căn khác", "Dừng ở đây"]


def test_the_page_fits_390_px(app, rw, phone):
    s = booked_at(app, rw)
    at_ask(s)
    p = phone()
    _open(p, s.rid)
    assert p.page.evaluate("document.documentElement.scrollWidth") <= 390
