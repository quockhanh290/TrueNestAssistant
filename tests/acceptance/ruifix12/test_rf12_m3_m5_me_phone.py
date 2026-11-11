"""RUIFIX12 items 7 (M3) and 9 (M5), Khanh popup 11/11 - /v2/me on the phone (headless Chromium 390 px, real server;
world and phone from the ME-MULTI / 2C harnesses).

M3 /me with no request: the empty block sits at the top right under the header and is as tall as its content (today
renter.css:220 '[data-renter] .renter-state{min-height:55vh; justify-content:center}' centres it in 55% of the
screen); the "My request" row (renter_text hub_row_request, renter_text.py:1345) that repeats the main open-bot
action is not drawn (the key stays in renter_text); the open-bot button is in the first frame.
M5 Back from a sub page repaints the hub from the server: a broker sends a new home while the renter is on Privacy;
after Back the Offers row count and its "new" dot (pages-me.js:24 count(..., fresh)) match the API. If this is green
on main it is a guard pinning the behaviour (the old test test_memulti_ui.py:101 only checked the request id).
Meaning only (G10): rendered boxes and the API body, never class names."""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "memulti")
if _P not in sys.path:
    sys.path.insert(0, _P)

from memulti_harness import *  # noqa: E402,F401,F403
from memulti_harness import H, L, app, get_me, open_me, phone, ready, row, rw  # noqa: E402,F401

EMPTY = "[data-me-page][data-me-state='empty']"


def _box(p, selector):
    return p.page.evaluate("(s) => { const e = document.querySelector(s); if (!e) return null;"
                           " const r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, h: r.height,"
                           " vh: window.innerHeight}; }", selector)


# ---- M3 ---------------------------------------------------------------------------------------------------------------

def test_m3_empty_block_at_the_top_and_as_tall_as_its_content(app, rw, phone):
    p = phone()
    open_me(p)
    p.wait(EMPTY)
    block = _box(p, EMPTY + " [data-state-block]")
    assert block, "the empty state block is drawn"
    assert block["top"] <= 120, ("the empty block starts right under the header", block)
    assert block["h"] <= 0.40 * block["vh"], ("the empty block is not stretched to most of the screen", block)


def test_m3_no_my_request_row_in_the_empty_state(app, rw, phone):
    p = phone()
    open_me(p)
    p.wait(EMPTY)
    assert p.count(EMPTY + " [data-me-row='request']") == 0, "the 'My request' row repeats the open-bot button"


def test_m3_guard_open_bot_button_in_the_first_frame_and_privacy_kept(app, rw, phone):
    p = phone()
    open_me(p)
    p.wait(EMPTY)
    button = _box(p, EMPTY + " [data-state-block] [data-open-bot]")
    assert button and button["bottom"] <= button["vh"], ("create-request button visible without scrolling", button)
    assert p.count(EMPTY + " [data-me-row='privacy']") == 1, "Privacy & profile stays reachable"


# ---- M5 ---------------------------------------------------------------------------------------------------------------

def _offers_row(p, rid):
    sel = ready(rid) + " [data-me-row='offers']"
    return p.text(sel + " .me-count") if p.count(sel + " .me-count") else "", p.count(sel + " .me-count i") > 0


def test_m5_back_shows_the_new_offer_count_and_dot(app, rw, phone):
    rid, mr, ids = rw.scene()
    p = phone()
    open_me(p)
    p.wait(ready(rid))
    before = row(get_me(app)[1], "offers")
    p.tap("[data-me-row='privacy']")
    p.wait("[data-privacy-page]")
    new = rw.home(H, 11_500_000, building_name="Pearl", area_m2=66, bathrooms=1)
    rw.offer(H, mr, [ids["e"], new])          # Hung sends again: his first home plus a new one
    after = row(get_me(app)[1], "offers")
    assert after["count"] == before["count"] + 1, ("harness: the broker's new home counts", before, after)
    p.page.evaluate("() => window.Telegram.WebApp.BackButton._h.slice().forEach(f => f())")
    p.wait(ready(rid))
    want = str(after["count"])
    try:                                       # allow a repaint after a cached first paint (3 s, no sleep)
        p.page.wait_for_function("([s, n]) => { const e = document.querySelector(s); return !!e && e.textContent.includes(n); }",
                                 arg=[ready(rid) + " [data-me-row='offers'] .me-count", want], timeout=3000)
    except Exception:
        pass
    count_text, dot = _offers_row(p, rid)
    assert str(after["count"]) in count_text, ("Offers count after Back", count_text, after)
    assert dot == bool(after["new"]), ("the 'new' dot follows the server after Back", dot, after)
