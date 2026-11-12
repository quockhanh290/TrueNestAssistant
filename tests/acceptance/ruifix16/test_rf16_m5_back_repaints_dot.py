"""RUIFIX16 item 6 (backlog M5) - Back to /v2/me repaints the Offers row from the server, both ways.
The RUIFIX12 test (tests/acceptance/ruifix12/test_rf12_m3_m5_me_phone.py:67) starts with unseen offers, so the "new" dot
is ON before and after Back: a hub that repaints the count but keeps the old dot passes it. The ME-MULTI Back test
(test_memulti_ui.py:101) only checks the request id. These two tests make the dot move:
(a) dot ON -> the renter opens Offers (GET offers marks them seen, webapp/api_renter.py:67) -> Back -> dot OFF, API new 0.
(b) dot OFF (offers already seen) -> on Privacy the server forgets the look -> Back -> dot ON, count as the API.
Dot = the <i> inside .me-count of the Offers row (pages-me.js:22-24 count(value, fresh)). Real server, headless
Chromium 390 px, world/phone from the ME-MULTI harness; waits are bounded (3 s), no sleep."""
import pathlib
import sqlite3
import sys
from contextlib import closing

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "memulti")
if _P not in sys.path:
    sys.path.insert(0, _P)

from memulti_harness import *  # noqa: E402,F401,F403
from memulti_harness import H, app, get_me, open_me, phone, ready, row, rw  # noqa: E402,F401

BACK = "() => window.Telegram.WebApp.BackButton._h.slice().forEach(f => f())"


def _offers(p, rid):
    sel = ready(rid) + " [data-me-row='offers']"
    return (p.text(sel + " .me-count") if p.count(sel + " .me-count") else ""), p.count(sel + " .me-count i") > 0


def _wait_dot(p, rid, on):
    sel = ready(rid) + " [data-me-row='offers'] .me-count i"
    try:
        p.page.wait_for_function("([s, on]) => !!document.querySelector(s) === on", arg=[sel, on], timeout=3000)
    except Exception:
        pass


def _visit_offers_and_back(p, rid):
    p.tap(ready(rid) + " [data-me-row='offers']")
    p.wait("[data-offers-page]")
    p.page.evaluate(BACK)
    p.wait(ready(rid))


def test_m5a_back_from_offers_clears_the_new_dot(app, rw, phone):
    rid, mr, ids = rw.scene()
    p = phone()
    open_me(p)
    p.wait(ready(rid))
    first = row(get_me(app)[1], "offers")
    assert first["new"], ("harness: the scene starts with unseen offers", first)
    assert _offers(p, rid)[1], "harness: the dot is on before Offers is opened"
    _visit_offers_and_back(p, rid)
    after = row(get_me(app)[1], "offers")
    assert not after["new"], ("harness: opening Offers marks them seen (api_renter.py:67)", after)
    _wait_dot(p, rid, False)
    count_text, dot = _offers(p, rid)
    assert dot is False, ("the 'new' dot stays after Back although the server says seen", count_text, after)
    assert str(after["count"]) in count_text, (count_text, after)


def test_m5b_back_from_privacy_turns_the_dot_on(app, rw, phone):
    """Server side change while the renter is on Privacy: the Offers look is forgotten (same step as
    tests/acceptance/c2/test_c2_hub_api.py:79), so the API says every offer is new again; Back must show the dot.
    Measured 12/11: a broker re-sending to the same request (rw.offer twice) does NOT make a new 'new' count, because
    offer_stats compares the PROPOSAL created_at (renter_offers.py:417, :499) - so the server change used here is the
    seen row, not a second offer."""
    rid, mr, ids = rw.scene()
    p = phone()
    open_me(p)
    p.wait(ready(rid))
    _visit_offers_and_back(p, rid)                     # offers seen: the dot is off now
    seen = row(get_me(app)[1], "offers")
    assert not seen["new"], ("harness", seen)
    _wait_dot(p, rid, False)
    assert _offers(p, rid)[1] is False, "harness: dot off before Privacy (test m5a)"
    p.tap(ready(rid) + " [data-me-row='privacy']")
    p.wait("[data-privacy-page]")
    with closing(sqlite3.connect(rw.path)) as conn:  # forget the look (table renter_page_seen, renter_hub.py:99)
        conn.execute("DELETE FROM renter_page_seen WHERE request_id=?", (rid,))
        conn.commit()
    after = row(get_me(app)[1], "offers")
    assert after["new"] and after["count"] == seen["count"], ("harness: every offer is new again", seen, after)
    p.page.evaluate(BACK)
    p.wait(ready(rid))
    _wait_dot(p, rid, True)
    count_text, dot = _offers(p, rid)
    assert dot is True, ("no 'new' dot after Back although the server says new", count_text, after)
    assert str(after["count"]) in count_text, ("Offers count after Back", count_text, after)
