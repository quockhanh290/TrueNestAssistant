"""B3 spec section 4 (API) + bot = web. Red today: POST /api/renter/debrief/{request}/clear-note does not exist."""
import b3_harness  # noqa: F401
from b3_harness import (CLEAR_API, NOTE, OTHER_TG, RENTER_TG, answered, cb, homes, notes, page_ok, post, with_note)
from b3_harness import app, rw  # noqa: F401


def _clear(app, rid, home, uid=RENTER_TG):
    return app.call("POST", CLEAR_API.format(rid), uid=uid, body={"home": home})


def test_owner_clears_through_the_api(app, rw):
    s, _sess, _r, _tail, home = with_note(app, rw)
    before = answered(rw, s.rid)
    status, body = _clear(app, s.rid, home)
    assert status == 200, (status, body)
    assert all(v is None for v in notes(rw, s.rid).values()), notes(rw, s.rid)
    assert answered(rw, s.rid) == before
    assert [h["note"] for h in homes(body) if h["key"] == home] == [None], "the reply is the fresh page"


def test_another_renter_gets_not_found_and_the_owner_still_can(app, rw):
    s, _sess, _r, _tail, home = with_note(app, rw)
    status, _body = _clear(app, s.rid, home, uid=OTHER_TG)
    assert status in (403, 404), status
    assert NOTE in notes(rw, s.rid).values(), "another renter wiped the note"
    status, body = _clear(app, s.rid, home)
    assert status == 200, (status, body)
    assert all(v is None for v in notes(rw, s.rid).values())


def test_clear_again_is_200(app, rw):
    s, _sess, _r, _tail, home = with_note(app, rw)
    assert _clear(app, s.rid, home)[0] == 200
    status, body = _clear(app, s.rid, home)
    assert status == 200, (status, body)


def test_bad_body_is_400_and_deletes_nothing(app, rw):
    s, _sess, _r, _tail, _home = with_note(app, rw)
    status, _body = app.call("POST", CLEAR_API.format(s.rid), uid=RENTER_TG, body=["not", "a", "dict"])
    assert status == 400, status
    assert NOTE in notes(rw, s.rid).values()


def test_empty_note_box_on_the_web_still_keeps_the_note(app, rw):
    """Guard (green today, must stay green): Khanh 12/11 keeps the COALESCE rule."""
    s, _sess, _r, _tail, home = with_note(app, rw)
    status, _body = post(app, s.rid, home, "disliked", note="")
    assert status == 200
    assert NOTE in notes(rw, s.rid).values()


def test_bot_and_web_go_through_the_one_shared_function(app, rw, monkeypatch):
    """Spec section 2: bot rb:dy and the web route both call renter_debrief.clear_note, with the same result."""
    from renter import renter_debrief
    calls = []
    real = renter_debrief.clear_note

    def spy(*a, **k):
        calls.append(k.get("home_key", a[2] if len(a) > 2 else None))
        return real(*a, **k)
    monkeypatch.setattr(renter_debrief, "clear_note", spy)
    s, _sess, r, tail, home = with_note(app, rw)
    other = [h["key"] for h in homes(page_ok(app, s.rid)) if h["key"] != home][0]
    status, _b = post(app, s.rid, other, "disliked", note="Bếp nhỏ")
    assert status == 200 and "Bếp nhỏ" in notes(rw, s.rid).values()
    r.tap(cb("dd", tail, home))
    r.tap(cb("dy", tail, home))                              # bot clears home 1
    assert _clear(app, s.rid, other)[0] == 200               # web clears home 2
    assert calls == [home, other], calls
    assert all(v is None for v in notes(rw, s.rid).values()), notes(rw, s.rid)
    assert [h["note"] for h in homes(page_ok(app, s.rid))] == [None, None]
