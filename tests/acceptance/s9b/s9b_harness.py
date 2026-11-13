"""S9B acceptance harness (08/11/2026). Spec: .coord/s9b/spec.md

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the S9ONE / S9 / CB3 harnesses: one temporary SQLite file per test (rw fixture, tmp_path), the fixed clock
rw.clock.t (Tuesday 3/11/2026 08:00 Vietnam time at the start), the fake Telegram, the real feat_renter.on_callback and
the real feat_renter_outbox.renter_tick. Nothing sleeps. New product functions are reached only through need()/prod():
a missing one is an AssertionError, not an ImportError.

DATA CONTRACT (spec.md section 3 and 8):
- table renter_home_states, append-only: id, request_id, listing_id, viewing_id, kind, value, move_in_date, source,
  created_at. kind/value: progress (deposited|negotiating|thinking|dropped), move_in (this_week|next_week|this_month|
  unsure), close (yes|no), moved (moved_in|not_yet|fell_through). source: t1|t2|t3|t4|t5|deal_check.
- callback data: rb:fp / rb:fm / rb:fc / rb:fv : {request tail} : {home code} : {answer code} : {n} [: {source}]
- renter notices: notice:followup_remind (T4, payload listing_id + step "24h"|"3d"), notice:followup_movein (T5).
- renter_followup.move_in_date(choice, answered_at) -> datetime.date | None.

Buttons are found by the owner-approved Vietnamese words (texts-draft.md 08/11), not by whole labels (G10).
"""
import datetime as dt
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s9one", "s9", "cb3"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from s9one_harness import (  # noqa: E402,F401
    DONE, END, NEXT, L, RENTER_TG, T, Session, app, booked_one, booked_two, callbacks, homes, labels, page_ok, prod,
    rw, vn_ts)
from cb3_harness import VN, need  # noqa: E402,F401

DAY = 86400
HOUR = 3600
FOLLOWUP_PREFIXES = ("rb:fp:", "rb:fm:", "rb:fc:", "rb:fv:")

# owner-approved vi words (texts-draft.md); each picks exactly one button on its message
W_DEPOSIT = ("cọc",)
W_NEGOTIATE = ("thương lượng",)
W_THINK = ("còn nghĩ",)
W_DROP = ("bỏ",)
W_THIS_WEEK = ("tuần này",)
W_NEXT_WEEK = ("tuần sau",)
W_THIS_MONTH = ("trong tháng",)
W_UNSURE = ("chưa rõ",)
W_CLOSE_YES = ("xong rồi",)
W_CLOSE_NO = ("tìm tiếp",)
W_MOVED = ("đã vào ở",)
W_NOT_YET = ("chưa",)
W_FELL = ("không thành",)
TAG_LABELS = ("Đúng như ảnh", "Sáng", "Yên tĩnh", "Môi giới nhiệt tình", "Ồn", "Mùi/ẩm", "Giá chưa xứng")


def find(btns, *words):
    """The one label of this message whose lower-case text holds every word; None when no button matches."""
    hits = [label for label in btns if all(w in label.lower() for w in words)]
    assert len(hits) <= 1, f"words {words} match several buttons {hits}"
    return hits[0] if hits else None


def press_words(sess, *words, uid=RENTER_TG):
    btns = sess.buttons()
    label = find(btns, *words)
    assert label, f"no button with {words} on screen; buttons are {sorted(btns)}"
    return sess.press(label, uid=uid)


def data_of(sess, *words):
    """The callback data of a button on the current screen (to tap it again later from an 'old message')."""
    btns = sess.buttons()
    label = find(btns, *words)
    assert label, f"no button with {words} on screen; buttons are {sorted(btns)}"
    return btns[label].callback_data


def followup_data(entry):
    out = []
    for b in labels(entry).values():
        data = getattr(b, "callback_data", None) or ""
        if data.startswith(FOLLOWUP_PREFIXES):
            out.append(data)
    return out


def screen_text(sess):
    assert sess.screen is not None, "no message on screen"
    return sess.screen.get("text") or ""


def states(rw, rid, listing_id=None):
    """Every S9B row of this request, oldest first."""
    rw.table("renter_home_states")
    out = rw.q("SELECT * FROM renter_home_states WHERE request_id=? ORDER BY id", rid)
    return [dict(r) for r in out if listing_id is None or str(r["listing_id"]) == str(listing_id)]


def listings(rw, rid, broker=L):
    return [r["listing_id"] for r in rw.q(
        "SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=? ORDER BY listing_id", rid, broker)]


def title_of(app, rid, index=0):
    return homes(page_ok(app, rid))[index]["title"]


def start_one(app, rw):
    """A one-home viewing, the debrief ask on screen."""
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.title = title_of(app, s.rid)
    sess.lid = listings(rw, s.rid)[0]
    return sess


def start_two(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    return sess


def t1(sess):
    """Press 'Có thể chốt' on the home on screen: T1 must be on screen afterwards."""
    sess.press("Có thể chốt")
    return sess.buttons()


def chain(sess, progress, move_in=None, close=None, done=True):
    """Có thể chốt -> T1 answer -> T2 answer (if asked) -> T3 answer (if asked) -> Xong."""
    t1(sess)
    press_words(sess, *progress)
    if move_in:
        press_words(sess, *move_in)
    if close:
        press_words(sess, *close)
    if done:
        sess.press(DONE)
    return sess


def closed_at(rw, viewing_id):
    rows = rw.q("SELECT closed_at FROM renter_debrief_closed WHERE viewing_id=?", viewing_id)
    assert rows, "the viewing is not closed"
    return float(rows[0]["closed_at"])


def tick_at(sess, t):
    """One renter tick and one broker round at time t; returns the renter messages sent in this tick."""
    sess.at(t)
    calls = sess.tick()
    sess.deliver()
    return calls


def t4_calls(calls, title=None):
    return [c for c in calls if any(d.startswith("rb:fp:") for d in followup_data(c))
            and (title is None or title in (c.get("text") or ""))]


def t5_calls(calls, title=None):
    return [c for c in calls if any(d.startswith("rb:fv:") for d in followup_data(c))
            and (title is None or title in (c.get("text") or ""))]


def deal_check_calls(calls):
    return [c for c in calls if any((getattr(b, "callback_data", "") or "").startswith("rb:dc:")
                                    for b in labels(c).values())]


def on_screen(sess, call):
    sess.screen = call
    return sess


def stale_text():
    return prod("renter.renter_text").get("stale", "vi")


def set_quiet(start, end):
    settings, admin = prod("db.settings"), prod("core.config").ADMIN_TELEGRAM_ID
    assert admin, "control: settings.set needs ADMIN_TELEGRAM_ID (db/settings.py _check_admin)"
    settings.set("RENTER_QUIET_START", start, admin)
    settings.set("RENTER_QUIET_END", end, admin)


def broker_reports(rw, s, listing_id, outcome="closed", broker=L):
    """DEAL30: the broker reports this home closed; queues the neutral renter deal_check (db/deal_outcome.py:123)."""
    rw.bind()
    need("db.deal_outcome", "record_happened")(broker, s.viewing_id, True, "bot")
    need("db.deal_outcome", "record_listing_outcome")(broker, s.viewing_id, listing_id, outcome, "bot")


def vn_date(ts):
    return dt.datetime.fromtimestamp(float(ts), VN).date()
