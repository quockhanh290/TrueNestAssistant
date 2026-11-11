"""RUIFIX12 item 6 (backlog M2) - the web "after the viewing" screen shows the note already saved for the home.
Today (main eb8c9ee) renter_debrief.page() gives each home verdict/tags/reason but no note, and pages-debrief.js
choose() starts every draft with note: '' (pages-debrief.js:78), so the note box is empty even when the renter
already wrote a note (bot or web). Saving with '' keeps the stored note (record: COALESCE), so nothing is erased.
Default (Opus, spec _spec_ruifix12.md section 6): page() returns each home's own saved note (owner only, as the
page already is); choose() starts the draft from that note; the note box shows it; saving again never clears it.
Meaning only (G10): notes read from renter_debrief and from the page API; the JS check only asks that the draft's
note comes from the home's note."""
import re

import rf12_harness  # noqa: F401
from rf12_harness import NOTE, Waiting, source
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import get_page, post

JS = "webapp/static/v2/pages-debrief.js"


def _page_home(app, w):
    status, body = get_page(app, w.s.rid)
    assert status == 200, (status, body)
    found = [h for v in body["viewings"] for h in v["homes"] if h["key"] == w.home]
    assert found, ("harness: the note button's home is on the page", w.home)
    return found[0], [h for v in body["viewings"] for h in v["homes"] if h["key"] != w.home]


def test_m2_page_returns_the_saved_note(app, rw):
    w = Waiting(app, rw)
    w.r.say(NOTE)                                              # note written in the bot
    assert w.notes(rw) == [NOTE], w.notes(rw)
    home, _others = _page_home(app, w)
    assert home.get("note") == NOTE, ("the page gives the home's saved note", home.get("note"))


def test_m2_page_note_keeps_line_breaks(app, rw):
    w = Waiting(app, rw)
    status, _body = post(app, w.s.rid, w.home, "liked", note="Bếp nhỏ\nTầng cao")
    assert status == 200, status
    home, _others = _page_home(app, w)
    assert home.get("note") == "Bếp nhỏ\nTầng cao", home.get("note")


def _choose_body():
    js = source(JS)
    start = js.index("function choose(")
    end = js.index("\n    function ", start + 10)
    return js[start:end]


def test_m2_choose_starts_the_draft_from_the_saved_note():
    body = _choose_body()
    assert re.search(r"home\.note\b", body), ("the new draft takes the home's saved note", body)
    assert not re.search(r"note\s*:\s*''\s*[,}]", body) or re.search(r"draft\.note\s*=\s*[^;]*home\.note", body), \
        ("the draft is still started with an empty note", body)


# ---- guards ---------------------------------------------------------------------------------------------------------

def test_m2_guard_home_without_note_has_no_note(app, rw):
    w = Waiting(app, rw)
    w.r.say(NOTE)
    _home, others = _page_home(app, w)
    assert others, "harness: booked_two shows a second home"
    assert all(not h.get("note") for h in others), ("a note never shows on another home", others)


def test_m2_guard_saving_again_with_empty_note_keeps_it(app, rw):
    w = Waiting(app, rw)
    w.r.say(NOTE)
    status, _body = post(app, w.s.rid, w.home, "liked", note="")
    assert status == 200, status
    assert w.notes(rw) == [NOTE], w.notes(rw)


def test_m2_guard_note_box_draws_the_draft_note():
    js = source(JS)
    assert re.search(r"data-note[^;]*draft\.note", js), "the note box is filled from the draft"
