"""RENTERUI6 fix round 1 (gate B1, Opus 10/11/2026). Meaning only (G10).

B1: the debrief screen showed T1/T2/T3 only right after a web tap on "Có thể chốt". Opened again (from the bot T1
message, after [Xong], after a reload or a 409) it went to the summary or asked the verdict again, so the owner's
decision 10/11 "web still shows T1 even after [Xong] on the bot" held only in the API. The screen must open on the
step that ``home.followup.step`` names, whatever path led there.

ACCEPTANCE FILE (R21): do not edit, rename, skip or xfail; make it pass by changing product code only.
"""
from rui6_harness import MAIN, FOLLOWUP_API, RENTER_TG, at_ask, booked_one, booked_two, L
from rui6_harness import app, phone, rw  # noqa: F401
from s9one_harness import DONE, Session

READY = '[data-debrief-state="ready"]'


def _bot_may_close(app, rw, press_done):
    """The renter answers "Có thể chốt" in the BOT (shared function), optionally presses [Xong] there (rb:dx)."""
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press("Có thể chốt")
    if press_done:
        assert DONE in sess.buttons(), "harness: Xong is on the bot T1 message of the only home"
        sess.press(DONE)
    return s


def _open(phone, rid, **kw):
    p = phone(**kw)
    p.errors = []
    p.page.on("pageerror", lambda exc: p.errors.append(str(exc)))
    p.go("/v2/debrief/" + rid, "[data-debrief-page]")
    p.wait(READY)
    return p


def _verdicts(rw, rid):
    return [(r["listing_id"], r["verdict"]) for r in rw.q(
        "SELECT listing_id, verdict FROM renter_debrief WHERE request_id=? ORDER BY listing_id", rid)]


def _states(rw, rid):
    return [(r["kind"], r["value"], r["source"]) for r in rw.q(
        "SELECT kind, value, source FROM renter_home_states WHERE request_id=? ORDER BY id", rid)]


def _web_to_t2(app, rw, phone, maker=booked_one):
    s = maker(app, rw)
    at_ask(s, L)
    p = _open(phone, s.rid)
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    p.tap('[data-followup="t1"] [data-answer="deposited"]')
    p.wait('[data-followup="t2"]')
    return s, p


# ---- 1. bot answered, web opens on T1 --------------------------------------------------------------------------------

def test_bot_may_close_then_web_opens_on_t1_not_the_summary(app, rw, phone):
    s = _bot_may_close(app, rw, press_done=False)
    p = _open(phone, s.rid)
    p.wait('[data-followup="t1"]')
    assert p.count('[data-followup="t1"] [data-answer]') == 3
    assert p.count("[data-summary-line]") == 0, "B1: the summary instead of T1"
    assert p.count("[data-verdict]") == 0, "the verdict is already given in the bot"


def test_bot_may_close_and_done_then_web_still_opens_on_t1(app, rw, phone):
    """Owner 10/11: the web shows T1 even when the bot's [Xong] skipped it; seen keeps a double tap out."""
    s = _bot_may_close(app, rw, press_done=True)
    assert rw.q("SELECT * FROM renter_debrief_closed WHERE request_id=?", s.rid), "harness: Xong closed the viewing"
    p = _open(phone, s.rid)
    p.wait('[data-followup="t1"]')
    assert p.count("[data-summary-line]") == 0, "B1: the summary instead of T1"
    p.tap('[data-followup="t1"] [data-answer="negotiating"]')
    p.wait('[data-followup="t2"]')
    assert _states(rw, s.rid) == [("progress", "negotiating", "t1")], "one tap, one row"


# ---- 2. reload keeps the step -----------------------------------------------------------------------------------------

def test_reload_on_t2_stays_on_t2(app, rw, phone):
    s, p = _web_to_t2(app, rw, phone)
    p.page.reload(wait_until="domcontentloaded")
    p.wait(READY)
    p.wait('[data-followup="t2"]')
    assert p.count('[data-followup="t2"] [data-answer]') == 4
    assert p.count("[data-summary-line]") == 0 and p.count("[data-verdict]") == 0
    assert _states(rw, s.rid) == [("progress", "deposited", "t1")], "reload writes nothing"


# ---- 3. a 409 reloads onto the current step, never the verdict question ---------------------------------------------

def test_stale_answer_reloads_onto_the_current_step_and_keeps_the_verdict(app, rw, phone):
    s = booked_two(app, rw)                      # two homes: the page is not done, the old path re-asked the verdict
    at_ask(s, L)
    hit = {"n": 0}

    def stale_once(route):
        if FOLLOWUP_API in route.request.url and route.request.method == "POST" and not hit["n"]:
            hit["n"] += 1
            route.fulfill(status=409, content_type="application/json", body='{"error": "stale"}')
            return True
        return False
    p = _open(phone, s.rid, hook=stale_once)
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    before = _verdicts(rw, s.rid)
    assert [v for _, v in before] == ["may_close"], "harness: one verdict saved"
    p.tap('[data-followup="t1"] [data-answer="deposited"]')
    assert hit["n"] == 1, "harness: the 409 was served"
    p.page.wait_for_timeout(600)
    p.wait(READY)
    p.wait('[data-followup="t1"]')
    assert p.count("[data-verdict]") == 0, "B1: after a 409 the verdict of an answered home is asked again"
    assert _verdicts(rw, s.rid) == before and _states(rw, s.rid) == [], "nothing overwritten, nothing written"


# ---- 4. bottom button after a reload into a step ----------------------------------------------------------------------

def test_bottom_button_after_reload_into_a_step_has_no_script_error(app, rw, phone):
    s, p = _web_to_t2(app, rw, phone)
    p.page.reload(wait_until="domcontentloaded")
    p.wait(READY)
    p.wait('[data-followup="t2"]')
    assert p.main_button() and p.main_button().strip() == DONE, "the S9ONE bottom button stays on the step"
    p.tap(MAIN)
    p.page.wait_for_timeout(800)
    assert p.errors == [], ("B1: draft is null after a reload", p.errors)
    assert p.count('[data-debrief-state="error"]') == 0, "Xong does not end in the save-error state"


# ---- 5. the screen follows the server's step, not a rule of its own (M19) --------------------------------------------

def test_closed_request_ends_after_t2_because_the_server_says_so(app, rw, phone):
    """deposit -> T2 normally leads to T3; with the request already closed the shared next_step says end. A screen that
    draws its own "deposit -> T2 -> T3" rule shows T3 here."""
    from renter import renter_rules
    s, p = _web_to_t2(app, rw, phone)
    renter_rules.close_request_for(RENTER_TG, s.rid, rw.clock.t)
    assert rw.q("SELECT status FROM renter_requests WHERE id=?", s.rid)[0]["status"] in ("closed", "expired"), \
        "harness: the request did not close"
    p.tap('[data-followup="t2"] [data-answer="this_week"]')
    p.wait('[data-followup="end"]')
    assert p.count('[data-followup="t3"]') == 0
    assert _states(rw, s.rid)[-1] == ("move_in", "this_week", "t2")


# ---- 6. haptics (CLAUDE.md B10: a button tap is impactOccurred) ------------------------------------------------------

HAPTIC_SPY = """() => { const h = window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.HapticFeedback;
  window.__hap = []; if (!h) return false;
  ['impactOccurred', 'selectionChanged', 'notificationOccurred'].forEach(name => {
    h[name] = function () { window.__hap.push(name); }; });
  return true; }"""


def test_answer_tap_is_an_impact_not_a_selection_change(app, rw, phone):
    s = booked_one(app, rw)
    at_ask(s, L)
    p = _open(phone, s.rid)
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    assert p.page.evaluate(HAPTIC_SPY), "harness: no HapticFeedback stub to spy on"
    p.tap('[data-followup="t1"] [data-answer="thinking"]')
    p.wait('[data-followup="end"]')
    got = p.page.evaluate("window.__hap")
    assert "impactOccurred" in got, ("B10: an answer tap is a button tap", got)
    assert "selectionChanged" not in got, ("B10: selectionChanged is for switching tabs/choices", got)
