"""B3 spec section 4 (mini app): a secondary [data-note-clear] button on the summary row of a home with a note,
showConfirm first, never in the bottom bar. Red today: the summary has no such button."""
import b3_harness  # noqa: F401
from b3_harness import (BAR, L, NOTE, at_ask, booked_two, confirm_answer, homes, notes, page_ok,
                        post, text_of, watch_posts)
from b3_harness import app, phone, rw  # noqa: F401

READY = '[data-debrief-state="ready"]'
CLEAR = "[data-note-clear]"


def _done_with_one_note(app, rw):
    """Both homes answered on the web, only the first one with a note: the page opens on the summary."""
    s = booked_two(app, rw)
    at_ask(s, L)
    keys = [h["key"] for h in homes(page_ok(app, s.rid))]
    assert post(app, s.rid, keys[0], "liked", note=NOTE)[0] == 200
    assert post(app, s.rid, keys[1], "disliked")[0] == 200
    assert page_ok(app, s.rid)["done"], "harness: every home answered, the page is on the summary"
    return s, keys


def _open(phone, rid, answer):
    p = phone()
    confirm_answer(p, answer)
    p.go("/v2/debrief/" + rid, "[data-debrief-page]")
    p.wait(READY)
    p.wait("[data-summary-line]")
    return p


def test_summary_shows_the_note_and_one_secondary_delete_button(app, rw, phone):
    s, keys = _done_with_one_note(app, rw)
    p = _open(phone, s.rid, False)
    assert NOTE in text_of(p), "the renter sees the note they could delete"
    assert p.count(CLEAR) == 1, "one delete button, only on the home with a note"
    assert p.page.locator(CLEAR).first.get_attribute("data-note-clear") == keys[0]
    assert p.count(BAR + " " + CLEAR) == 0, "the delete button is never a bottom-bar button"


def test_cancel_in_the_confirm_deletes_nothing(app, rw, phone):
    s, _keys = _done_with_one_note(app, rw)
    p = _open(phone, s.rid, False)
    assert p.count(CLEAR) == 1, "no delete button on the summary"
    sent = watch_posts(p)
    p.tap(CLEAR)
    p.page.wait_for_timeout(400)
    assert p.page.evaluate("() => window.__confirms.length") == 1, "showConfirm before any call"
    assert not [u for u in sent if "clear-note" in u], sent
    assert NOTE in notes(rw, s.rid).values()


def test_confirm_deletes_and_the_button_goes(app, rw, phone):
    s, _keys = _done_with_one_note(app, rw)
    p = _open(phone, s.rid, True)
    assert p.count(CLEAR) == 1, "no delete button on the summary"
    p.tap(CLEAR)
    p.page.wait_for_selector(CLEAR, state="detached", timeout=5000)
    assert all(v is None for v in notes(rw, s.rid).values()), notes(rw, s.rid)
    assert NOTE not in text_of(p)
