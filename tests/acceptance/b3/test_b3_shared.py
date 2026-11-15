"""B3 spec section 2: renter_debrief.clear_note is the one rule (bot = web). Red today: the function does not exist."""
import b3_harness  # noqa: F401
from b3_harness import NOTE, OTHER_TG, RENTER_TG, answered, homes, notes, page_ok, with_note
from b3_harness import app, rw  # noqa: F401


def _now():
    from db import vntime
    return vntime.now().timestamp()


def _home_note(body, key):
    return [h for v in body["viewings"] for h in v["homes"] if h["key"] == key][0]["note"]


def test_clear_note_removes_only_the_note(app, rw):
    from renter import renter_debrief
    s, _sess, _r, _tail, home = with_note(app, rw)
    before = answered(rw, s.rid)
    body, status = renter_debrief.clear_note(RENTER_TG, s.rid, home, now=_now())
    assert status == 200, (status, body)
    assert body.get("cleared") is True, body
    assert NOTE not in notes(rw, s.rid).values() and all(v is None for v in notes(rw, s.rid).values()), notes(rw, s.rid)
    assert answered(rw, s.rid) == before, "verdict / tags / reason must stay as they were"
    assert _home_note(body, home) is None, "the returned page must show the home without a note"
    assert _home_note(page_ok(app, s.rid), home) is None


def test_clear_twice_is_not_an_error(app, rw):
    from renter import renter_debrief
    s, _sess, _r, _tail, home = with_note(app, rw)
    renter_debrief.clear_note(RENTER_TG, s.rid, home, now=_now())
    body, status = renter_debrief.clear_note(RENTER_TG, s.rid, home, now=_now())
    assert status == 200, (status, body)
    assert body.get("cleared") is False, body
    assert all(v is None for v in notes(rw, s.rid).values())


def test_another_renter_cannot_clear(app, rw):
    from renter import renter_debrief
    s, _sess, _r, _tail, home = with_note(app, rw)
    _body, status = renter_debrief.clear_note(OTHER_TG, s.rid, home, now=_now())
    assert status == 404, status
    assert NOTE in notes(rw, s.rid).values(), "another renter wiped the note"


def test_unknown_home_is_not_found(app, rw):
    from renter import renter_debrief
    s, _sess, _r, _tail, _home = with_note(app, rw)
    _body, status = renter_debrief.clear_note(RENTER_TG, s.rid, "zz9999", now=_now())
    assert status == 404, status
    assert NOTE in notes(rw, s.rid).values()


def test_only_the_chosen_home_loses_its_note(app, rw):
    from renter import renter_debrief
    s, _sess, _r, _tail, home = with_note(app, rw)
    other = [h["key"] for h in homes(page_ok(app, s.rid)) if h["key"] != home][0]
    _b, status = renter_debrief.record(RENTER_TG, s.rid, other, "disliked", note="Bếp nhỏ", now=_now())
    assert status == 200
    renter_debrief.clear_note(RENTER_TG, s.rid, home, now=_now())
    assert sorted(v for v in notes(rw, s.rid).values() if v) == ["Bếp nhỏ"], notes(rw, s.rid)


def test_home_without_an_answer_is_a_quiet_success(app, rw):
    from renter import renter_debrief
    s, _sess, _r, _tail, home = with_note(app, rw)
    other = [h["key"] for h in homes(page_ok(app, s.rid)) if h["key"] != home][0]
    body, status = renter_debrief.clear_note(RENTER_TG, s.rid, other, now=_now())
    assert status == 200 and body.get("cleared") is False, (status, body)
    assert NOTE in notes(rw, s.rid).values()


def test_blank_still_keeps_and_a_cleared_note_does_not_come_back(app, rw):
    """Khanh 12/11: an empty box keeps the old note (unchanged); after a delete, a blank save keeps it deleted."""
    from renter import renter_debrief
    s, _sess, _r, _tail, home = with_note(app, rw)
    for blank in (None, "", "   "):
        _b, status = renter_debrief.record(RENTER_TG, s.rid, home, "may_close", note=blank, now=_now())
        assert status == 200 and NOTE in notes(rw, s.rid).values(), (repr(blank), notes(rw, s.rid))
    renter_debrief.clear_note(RENTER_TG, s.rid, home, now=_now())
    for blank in (None, "", "   "):
        renter_debrief.record(RENTER_TG, s.rid, home, "liked", note=blank, now=_now())
        assert all(v is None for v in notes(rw, s.rid).values()), (repr(blank), notes(rw, s.rid))
