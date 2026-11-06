"""B2 — "Close request?" must say which confirmed viewings it will cancel (time + broker).

Spec: .coord/clientbot/salefix-spec.md B2. Proposed text key (Codex: use this name, add to renter_text.KINDS and all
five languages): close_confirm_viewing, slots {details}; `details` is one line per confirmed viewing that has not
happened yet, "<HH:MM dd/mm> · <broker name>". The body of the confirm question = close_confirm text + the new
sentence with the details. With no confirmed viewing the question stays as it is today.
The tests check meaning (broker name and the hour are in the question), not the sentence.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "s9"))

from s9_harness import Tapper  # noqa: E402
from salefix_harness import *  # noqa: E402,F401,F403
from salefix_harness import L, NAMES, T, app, booked, rw, stage  # noqa: F401


def question(rw, rid):
    out = Tapper(rw).tap("rb:close:" + rid)
    edits = [e for e in out if e.get("kind") == "edit"]
    assert edits, f"closing asked nothing: {out}"
    return edits[-1]["text"]


def test_confirm_names_the_booked_viewing_broker_and_hour(app, rw):
    s = booked(app, rw)                       # Linh confirmed 09:00, Tuan still pending
    text = question(rw, s.rid)
    assert NAMES[L] in text, f"the question does not name the broker whose viewing is cancelled: {text!r}"
    assert re.search(r"\b0?9[:h.]00?\b|\b0?9h\b|09:00", text), f"the question does not give the hour (09:00): {text!r}"
    assert NAMES[T] not in text, "a broker with no confirmed viewing must not be listed"


def test_confirm_has_no_viewing_line_when_nothing_is_booked(app, rw):
    s = stage(app, rw)                        # times sent, nothing confirmed
    text = question(rw, s.rid)
    assert NAMES[L] not in text and NAMES[T] not in text, text


def test_a_viewing_already_past_is_not_listed(app, rw):
    s = booked(app, rw)
    rw.clock.t = s.slot + 3 * 3600            # three hours after the viewing hour
    text = question(rw, s.rid)
    assert NAMES[L] not in text, f"a viewing that already happened is not cancelled by closing: {text!r}"
