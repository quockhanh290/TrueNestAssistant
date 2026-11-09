"""ME-MULTI on the phone (headless Chromium at 390 px, real webapp server, initData signed by the renter bot).
Owner popup 07/11: a picker line at the top of /v2/me when the renter has two or more live requests, newest by default;
choosing another request turns the whole hub; one live request (or only an ended one) shows no picker.
DOM contract: top of memulti_harness.py. Spec: .coord/memulti/spec.md section 4."""
from memulti_harness import *  # noqa: F401,F403
from memulti_harness import (NHS, OTHER_TG, app, booked, choose, close, end_closed, no_sideways, open_me,  # noqa: F401
                             phone, ready, rw, shown, three, two)

PICKER = "[data-request-picker]"


def _go(p, kind):
    return p.page.get_attribute(f"[data-me-row='{kind}']", "data-go")


# ---- no picker -----------------------------------------------------------------------------------------------------

def test_one_live_request_has_no_picker(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    open_me(p)
    p.wait(ready())
    assert p.count(PICKER) == 0, "nothing to choose"
    assert _go(p, "offers") == "/offers/" + rid, "control: the hub shows the one request"


def test_an_ended_request_beside_a_live_one_has_no_picker(app, rw, phone):
    old, _, _ = rw.scene()
    end_closed(rw, old)
    rw.tick()
    rw.clock.advance(60)
    new = rw.request()
    p = phone()
    open_me(p)
    p.wait(ready())
    assert p.count(PICKER) == 0
    assert _go(p, "request") == "/request/" + new


# ---- two or three live requests ------------------------------------------------------------------------------------

def test_two_requests_show_the_picker_on_the_newest(app, rw, phone):
    a, b = two(rw)
    p = phone()
    open_me(p)
    p.wait(ready(b))
    assert p.visible(PICKER), "the picker line is on the first screen"
    top = p.page.evaluate("(s) => document.querySelector(s).getBoundingClientRect().top", PICKER)
    first_row = p.page.evaluate("() => document.querySelector('[data-me-row]').getBoundingClientRect().top")
    assert top < first_row, "the picker sits above the five rows"
    assert _go(p, "offers") == "/offers/" + b
    no_sideways(p)


def test_choosing_the_older_request_turns_the_whole_hub(app, rw, phone):
    a, b = two(rw)
    p = phone()
    open_me(p)
    p.wait(ready(b))
    choose(p, a)
    p.wait(ready(a))
    for kind in ("offers", "schedule", "request"):
        assert _go(p, kind) == f"/{kind}/" + a, kind
    assert "5" in p.text("[data-me-row='offers']"), "A's offer count is shown"
    for item in p.page.query_selector_all("[data-today-row]"):
        assert item.get_attribute("data-go").endswith(a), item.get_attribute("data-go")
    no_sideways(p)


def test_three_requests_listed_newest_first_with_the_shown_one_marked(app, rw, phone):
    a, b, c = three(rw)
    p = phone()
    open_me(p)
    p.wait(ready(c))
    if not p.visible("[data-request-option]"):
        p.tap(PICKER)
    p.wait("[data-request-option]")
    order = p.page.eval_on_selector_all("[data-request-option]", "els => els.map(e => e.getAttribute('data-request-option'))")
    assert order == [c, b, a], order
    marked = p.page.eval_on_selector_all("[data-request-option][aria-current='true']",
                                         "els => els.map(e => e.getAttribute('data-request-option'))")
    assert marked == [c], marked
    assert "Ngũ Hành Sơn" in p.text(f"[data-request-option='{c}']"), "each option reads as its request"
    assert "Hải Châu" in p.text(f"[data-request-option='{b}']")
    assert "Sơn Trà" in p.text(f"[data-request-option='{a}']")
    no_sideways(p)


def test_the_choice_is_remembered_on_reload(app, rw, phone):
    a, b = two(rw)
    p = phone()
    open_me(p)
    p.wait(ready(b))
    choose(p, a)
    p.wait(ready(a))
    open_me(p)
    p.wait(ready(a))
    assert _go(p, "offers") == "/offers/" + a


def test_back_from_a_sub_page_keeps_the_choice(app, rw, phone):
    a, b = two(rw)
    p = phone()
    open_me(p)
    p.wait(ready(b))
    choose(p, a)
    p.wait(ready(a))
    p.tap("[data-me-row='offers']")
    p.wait("[data-offers-page]")
    assert "/offers/" + a in p.page.url.replace("%3A", ":")
    p.page.evaluate("() => window.Telegram.WebApp.BackButton._h.slice().forEach(f => f())")
    p.wait(ready(a))


def test_privacy_follows_the_choice(app, rw, phone):
    s = booked(app, rw)                                   # A: a confirmed viewing, contacts open
    rw.clock.advance(60)
    rw.request()                                          # B newest, nothing released
    p = phone()
    open_me(p)
    p.wait(ready())
    choose(p, s.rid)
    p.wait(ready(s.rid))
    p.tap("[data-me-row='privacy']")
    p.wait("[data-privacy-page]")
    contacts = "[data-privacy-row='contacts']"
    p.wait(contacts)
    assert p.page.get_attribute(contacts, "data-disabled") is None, "A's contacts are open"
    # RENTERUI5 round 0 (09/11): the 'kept' row became a group shown only after the request ends (D2/C5); the chosen
    # request still drives the privacy rows: History opens A's history.
    p.tap("[data-privacy-row='history']")
    p.wait("[data-history-page]")
    assert "/history/" + s.rid in p.page.url.replace("%3A", ":")


# ---- the remembered request is gone or not yours -------------------------------------------------------------------

def test_a_remembered_request_that_closed_falls_back_to_the_newest(app, rw, phone):
    a, b, c = three(rw)
    p = phone()
    open_me(p)
    p.wait(ready(c))
    choose(p, b)
    p.wait(ready(b))
    close(rw, b)
    open_me(p)
    p.wait(ready(c))
    assert p.count(f"[data-request-option='{b}']") == 0, "a closed request is no longer a choice"


def test_closing_down_to_one_request_removes_the_picker(app, rw, phone):
    a, b = two(rw)
    p = phone()
    open_me(p)
    p.wait(ready(b))
    choose(p, a)
    p.wait(ready(a))
    close(rw, a)
    open_me(p)
    p.wait(ready(b))
    assert p.count(PICKER) == 0


def test_someone_elses_id_in_the_url_shows_the_renters_own_hub(app, rw, phone):
    a, b = two(rw)
    theirs = rw.request({"areas": [{"name": "Liên Chiểu", "district": "Liên Chiểu", "ward": None}],
                         "district": "Liên Chiểu"}, tg=OTHER_TG)
    p = phone()
    open_me(p, "?request=" + theirs)
    p.wait(ready(b))
    assert "Liên Chiểu" not in p.text(), "nothing of the other renter's request is painted"
    assert p.count(f"[data-request-option='{theirs}']") == 0


# ---- states while switching ----------------------------------------------------------------------------------------

def test_a_failed_switch_shows_the_error_state_with_retry(app, rw, phone):
    a, b = two(rw)
    fail = {"on": False}

    def hook(route):
        if fail["on"] and "/api/renter/me" in route.request.url:
            route.abort()
            return True
        return False
    p = phone(hook=hook)
    open_me(p)
    p.wait(ready(b))
    fail["on"] = True
    choose(p, a)
    p.wait("[data-me-page][data-me-state='error']")
    assert p.visible("[data-retry]")
    fail["on"] = False
    p.tap("[data-retry]")
    p.wait(ready(a))                                      # retry asks again for the request the renter chose
