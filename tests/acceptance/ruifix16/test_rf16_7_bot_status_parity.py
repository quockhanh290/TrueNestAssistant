"""RUIFIX16 item 7 (bot = web) - the bot's "after the viewing" question shows the same home status label as the web page.
Today (main 597c8a8) the web page (renter_debrief.page -> home["status"], renter_debrief.py:69, drawn by
pages-debrief.js:60 with renter_text debrief_status_available / debrief_status_rented, renter_text.py:2175-2188) shows
"Còn trống" / "Đã thuê"; the bot ask (feat_renter.debrief_ask_content, feat_renter.py:224-225) prints only
"🏠 title · price" - no status at all.
Spec (_spec_ruifix16.md section 7): the bot takes the status from the SAME function (renter_debrief.home_status, reached
through renter_debrief - simplest: the home["status"] that page() already ships) and prints the label of the SAME key in
the request language; no status (None) -> no label on either side.
Meaning only (G10): the label is looked up in renter_text, the message comes from the real renter tick (outbox ->
debrief_ask_content), time moves with rw.clock.t (harness fixed clock)."""
import pathlib
import sys
from types import SimpleNamespace

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "s9one")
if _P not in sys.path:
    sys.path.insert(0, _P)

from s9one_harness import (L, PHONES, RENTER_TG, Session, app, callbacks, page_ok, phone, rw)  # noqa: E402,F401
from s9one_harness import at_ask, confirm, post_times  # noqa: E402
from cb3_harness import SLOTS, home_keys, page_of, post_shortlist  # noqa: E402

KEYS = {"available": "debrief_status_available", "rented": "debrief_status_rented"}  # renter_text.py:2175


def _label(kind, lang):
    from renter import renter_text
    return renter_text._TEXT[lang][kind]


def _booked(app, rw, lang):
    """One booked viewing with one home of broker L (same steps as tests/acceptance/ruifix15 _booked)."""
    for broker, number in PHONES.items():
        rw.named_broker(broker, phone=number)
    rid, mr, ids = rw.scene(lang=lang, tg=RENTER_TG)
    keys = home_keys(page_of(app, rid), L)
    assert keys, "harness: this broker has no home in the sample"
    assert post_shortlist(app, rid, keys[:1])[0] == 200
    assert post_times(app, rid)[0] == 200
    s = SimpleNamespace(rid=rid, mr=mr, ids=ids, rw=rw, slot=SLOTS[0])
    assert confirm(app, rid, L, s.slot)[0] == 200
    s.listing_id = rw.q("SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?", rid, L)[0]["listing_id"]
    return s


def _web_status(app, s):
    body = page_ok(app, s.rid)
    homes = [h for v in body["viewings"] for h in v["homes"]]
    assert len(homes) == 1, homes
    return homes[0].get("status")


def _bot_ask(app, rw, s):
    """The ask message the renter bot sends one hour after the viewing (real tick, outbox kind notice:debrief_ask)."""
    at_ask(s, L)
    calls = [c for c in Session(app, rw, s).tick() if callbacks(c)]
    asks = [c for c in calls if any(":dv:" in (d or "") for d in callbacks(c))]   # verdict buttons rb:dv:, feat_renter.py:227
    assert len(asks) == 1, f"harness: expected one ask message, got {[c['text'][:60] for c in calls]}"
    return asks[0]["text"]


def _set_status(lid, status):
    import db
    db.set_listing_status(lid, status)                 # db/listings.py:358


@pytest.mark.parametrize("lang", ["vi", "en"])
@pytest.mark.parametrize("status,want", [("active", "available"), ("rented", "rented"), ("deposited", "rented")])
def test_7_bot_shows_the_same_status_label_as_the_web(app, rw, lang, status, want):
    s = _booked(app, rw, lang)
    at_ask(s, L)   # RENTNOTIFY4 29/11: 'rented' auto-cancels only viewings not yet held -> set the status after the slot
    if status != "active":
        _set_status(s.listing_id, status)
    at_ask(s, L)
    web = _web_status(app, s)
    assert web == want, ("harness/web side", status, web)          # RUIFIX15 4b, green on main
    body = _bot_ask(app, rw, s)
    shown = _label(KEYS[want], lang)
    other = _label(KEYS["rented" if want == "available" else "available"], lang)
    assert shown in body, (lang, status, "the bot ask lacks the web's label", shown, body)
    assert other not in body, (lang, status, "the bot shows the opposite label", other, body)


def test_7_no_status_no_label_on_either_side(app, rw):
    """home_status None (listing expired): the web draws no pill (pages-debrief.js:60 only for a status) - the bot no label."""
    s = _booked(app, rw, "vi")
    _set_status(s.listing_id, "expired")
    at_ask(s, L)
    assert _web_status(app, s) is None
    body = _bot_ask(app, rw, s)
    for kind in KEYS.values():
        assert _label(kind, "vi") not in body, (kind, body)


def test_7_bot_follows_the_shared_function(app, rw, monkeypatch):
    """Same function, not a copy: when renter_debrief.home_status answers 'rented' for an open home, the web AND the bot
    both say rented. A bot rule written beside the web one would still say available."""
    from renter import renter_debrief
    s = _booked(app, rw, "vi")
    monkeypatch.setattr(renter_debrief, "home_status", lambda parsed, status: "rented")
    at_ask(s, L)
    assert _web_status(app, s) == "rented", "harness: page() no longer calls renter_debrief.home_status"
    body = _bot_ask(app, rw, s)
    assert _label("debrief_status_rented", "vi") in body, body
    assert _label("debrief_status_available", "vi") not in body, body


def test_7_guard_home_line_still_has_title_and_price(app, rw):
    """The label is added; the 🏠 title · price line of RUIFIX/S9 stays (feat_renter.py:225)."""
    s = _booked(app, rw, "vi")
    at_ask(s, L)
    body = page_ok(app, s.rid)
    home = body["viewings"][0]["homes"][0]
    ask = _bot_ask(app, rw, s)
    assert "🏠" in ask and home["price_text"] in ask, ask
