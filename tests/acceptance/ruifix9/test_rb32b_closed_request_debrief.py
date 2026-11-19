"""RB-32b (harness bot gia, 18/11): the old rb:dv button (debrief verdict after a viewing) still wrote one renter_debrief row
onto a request the renter had already closed.  Rule: a closed (or expired) request takes no debrief write, from the bot
and from the web alike (the shared renter_debrief.record), and the bot tells the renter the request is closed.
Meaning only: rows are read from renter_debrief, the answer is compared with the request-closed text of the tapper's language."""
import rf9_harness  # noqa: F401
from rf9_harness import Renter
from rui6_harness import RENTER_TG, L, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401
from s9one_harness import Session, post


def _rows(rw, rid):
    return [(r["verdict"], r["reason"]) for r in rw.q("SELECT verdict, reason FROM renter_debrief WHERE request_id=?", rid)]


def _asked_then_closed(app, rw):
    """A due viewing is asked, then the renter closes the request through the bot's own close buttons."""
    from renter import renter_text
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    data = sess.buttons()[renter_text.get("debrief_verdict_liked", "vi")].callback_data      # rb:dv:<tail>:<home>:l
    tail = data.split(":")[2]
    r = Renter(sess, RENTER_TG)
    r.tap("rb:closeyes:rr:" + tail)
    assert rw.q("SELECT status FROM renter_requests WHERE id=?", s.rid)[0]["status"] == "closed", "harness: request closed"
    assert _rows(rw, s.rid) == [], "harness: nothing was answered before the close"
    return s, r, data.split(":")


def test_a_old_verdict_button_writes_nothing_on_a_closed_request(app, rw):
    s, r, parts = _asked_then_closed(app, rw)
    for code in ("l", "d", "m"):
        r.tap(f"rb:dv:{parts[2]}:{parts[3]}:{code}")
    assert _rows(rw, s.rid) == [], ("a closed request got a debrief row from the old button", _rows(rw, s.rid))


def test_b_old_not_viewed_reason_button_writes_nothing_on_a_closed_request(app, rw):
    s, r, parts = _asked_then_closed(app, rw)
    r.tap(f"rb:dr:{parts[2]}:{parts[3]}:m")
    assert _rows(rw, s.rid) == [], ("a closed request got a not_viewed row", _rows(rw, s.rid))


def test_c_the_renter_is_told_the_request_is_closed(app, rw):
    from renter import renter_text
    _s, r, parts = _asked_then_closed(app, rw)
    out = r.tap(f"rb:dv:{parts[2]}:{parts[3]}:m")
    shown = [e.get("text") or "" for e in out]
    closed = renter_text.get("already_closed", "vi")
    assert any(closed in t for t in shown), ("no 'request closed' answer", shown, closed)


def test_d_web_post_on_a_closed_request_is_refused_and_writes_nothing(app, rw):
    s, _r, parts = _asked_then_closed(app, rw)
    status, body = post(app, s.rid, parts[3], "liked")
    assert status == 409, (status, body)
    assert _rows(rw, s.rid) == [], ("the web wrote on a closed request", _rows(rw, s.rid))


# ---- guard: an open request still records (green today, must stay green) ------------------------------------------------

def test_guard_open_request_still_records(app, rw):
    from renter import renter_text
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press(renter_text.get("debrief_verdict_liked", "vi"))
    assert [v for v, _ in _rows(rw, s.rid)] == ["liked"], _rows(rw, s.rid)
