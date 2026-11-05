"""A2 (added 04/11 evening, owner: English is the reference language) — the debrief screen has no Vietnamese written
into the page code: an English request reads English on /v2/debrief, before and after the renter answers."""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import L, RENTER_TG, app, booked, lang_ok, phone, plain, rw, words  # noqa: F401


def due(app, rw, lang):
    s = booked(app, rw, uids=(L,), uid=L, lang=lang)
    rw.clock.t = rw.intent(s.rid, L)["slot_at"] + 3600 + 60      # one hour after the viewing: the ask is due
    return s


def test_debrief_screen_in_english_has_no_vietnamese(app, rw, phone):
    s = due(app, rw, "en")
    p = phone(lang="vi")
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    text = plain(words(p, "[data-debrief-page]"))
    assert lang_ok(text, "en"), f"Vietnamese words on the English debrief screen: {text[:300]!r}"


def test_debrief_screen_after_one_answer_stays_english(app, rw, phone):
    s = due(app, rw, "en")
    status, body = app.call("GET", "/api/renter/debrief/" + s.rid, uid=RENTER_TG)
    assert status == 200, (status, body)
    home = next(h for v in body["viewings"] for h in v["homes"])
    status, answer = app.call("POST", "/api/renter/debrief/" + s.rid, uid=RENTER_TG,
                              body={"home": home["key"], "verdict": "liked", "tags": []})
    assert status == 200, (status, answer)
    p = phone(lang="vi")
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    text = plain(words(p, "[data-debrief-page]"))
    assert lang_ok(text, "en"), f"Vietnamese words after an answer: {text[:300]!r}"



def failing_debrief(rid, status):
    """Hook that answers status[0] (when set) to the debrief data request only; texts still load."""
    def hook(route):
        if status[0] and route.request.method == "GET" and                 route.request.url.split("?")[0].endswith("/api/renter/debrief/" + rid):
            route.fulfill(status=status[0], body='{"error":"x"}', content_type="application/json")
            return True
        return False
    return hook


def screen(p, rid, state):
    p.page.goto(p.base + "/v2/debrief/" + rid, wait_until="domcontentloaded")
    p.wait('[data-debrief-state="' + state + '"]', timeout=8000)
    return plain(words(p, "[data-debrief-page]"))


def test_debrief_failure_states_have_their_own_english_text(app, rw, phone):
    s = booked(app, rw, uids=(L,), uid=L, lang="en")
    status = [None]
    p = phone(lang="vi", hook=failing_debrief(s.rid, status))
    empty = screen(p, s.rid, "empty")                           # the ask is not due yet
    rw.clock.t = rw.intent(s.rid, L)["slot_at"] + 3600 + 60
    status[0] = 401
    session = screen(p, s.rid, "session")
    status[0] = 503
    error = screen(p, s.rid, "error")
    for name, text in (("session", session), ("network error", error)):
        assert lang_ok(text, "en"), f"Vietnamese words on the {name} screen: {text[:300]!r}"
        assert text != empty, f"the {name} screen reads like the empty screen: {text!r}"
    assert session != error, "session expired and network error must say different things"
