"""UX bot khách đợt 2 (24-25/11/2026) harness. Spec: docs/specs/ux-renter-bot-2026-11-24.md "# Đợt 2: mục 4–6"
and "## Quyết định (Khanh 25/11 ...)", "## 5.4".

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Two worlds, both borrowed (never copied):
- the UX round-1 world (uxr_harness: Renter / Bubble / tap on a bubble), for the draft steps, deal-check, rb:ds;
- the S9ONE debrief world (s9one_harness.Session over the CB3 world: booked viewing, fixed clock, renter outbox tick,
  broker send round), for everything after a viewing. A debrief message that must be tapped twice on THE SAME
  message is re-shown as a uxr Bubble (show_on_bubble) so the renter lock sees one stable message_id.

Debrief walks never assume where the bot goes after a verdict (spec 6.1 changes it): `walk` presses the verdict on
every home that shows the verdict buttons and presses "Next home" only when the screen offers it.
"""
import json
import pathlib
import sys
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("s9one", "s9", "cb3"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from s9one_harness import Session, app, booked_one, booked_two, L, T, RENTER_TG, prod, rw  # noqa: E402,F401
from s9_harness import callbacks, summaries  # noqa: E402,F401
from cb3_harness import M, NAMES, PHONES, confirm, stage, vn_ts  # noqa: E402,F401
from uxr_harness import Renter, datas, labels, rows  # noqa: E402,F401


def text_mod():
    return prod("renter.renter_text")


def tx(kind, lang="vi", **slots):
    return text_mod().get(kind, lang, **slots)


# ---- reading one message entry (a tick send call or a tap edit) -----------------------------------------------------
def markup_of(entry):
    if entry is None:
        return None
    if "kw" in entry:
        return entry["kw"].get("reply_markup")
    return entry.get("markup")


def buttons_of(entry):
    markup = markup_of(entry)
    return [b for row in (getattr(markup, "inline_keyboard", None) or []) for b in row]


def button_rows(entry):
    markup = markup_of(entry)
    return [[b for b in row] for row in (getattr(markup, "inline_keyboard", None) or [])]


def datas_of(entry):
    return [b.callback_data for b in buttons_of(entry) if getattr(b, "callback_data", None)]


def web_urls_of(entry):
    return [b.web_app.url for b in buttons_of(entry) if getattr(b, "web_app", None)]


def text_of(entry):
    return (entry or {}).get("text") or ""


# ---- a booked viewing in a chosen language --------------------------------------------------------------------------
def booked_lang(app, rw, lang="en", uid=L):
    """Every home of broker `uid` (Linh: two homes), booked at SLOTS[0], request language `lang`."""
    s = stage(app, rw, uids=(uid,), lang=lang)
    status, body = confirm(app, s.rid, uid, s.slots[0])
    assert status == 200, (status, body)
    s.slot, s.rw = s.slots[0], rw
    s.viewing_id = rw.intent(s.rid, uid)["viewing_id"]
    return s


def open_ask_any(sess):
    """At ask time: the one renter message carrying verdict buttons (any language)."""
    prod("s9_harness").at_ask(sess.s, sess.broker)
    calls = [c for c in sess.tick() if any(d.startswith("rb:dv:") for d in callbacks(c))]
    assert len(calls) == 1, f"harness: expected the one ask message, got {len(calls)}"
    sess.screen = calls[0]
    return sess.screen


def press_data(sess, prefix, uid=RENTER_TG):
    """Tap the first button of the screen whose callback_data starts with prefix."""
    hits = [d for d in datas_of(sess.screen) if d.startswith(prefix)]
    assert hits, f"no button {prefix!r} on screen; buttons are {datas_of(sess.screen)}"
    out = sess.tapper.tap(hits[0], uid=uid)
    for entry in out:
        if entry.get("text"):
            sess.renter_texts.append(entry["text"])
    edits = [e for e in out if e["kind"] == "edit"]
    if edits:
        sess.screen = edits[-1]
    return out


VERDICT_CODE = {"liked": "l", "disliked": "d", "may_close": "m", "not_viewed": "n"}


def walk(sess, verdicts, max_steps=20):
    """Answer homes in screen order with `verdicts` (a list, one per home, or one value for all). Presses Next only
    when offered. Returns the list of home lines ("🏠 ...") answered and the tap count."""
    seen, taps, index = [], 0, 0
    for _ in range(max_steps):
        dv = [d for d in datas_of(sess.screen) if d.startswith("rb:dv:")]
        if dv:
            verdict = verdicts[index] if isinstance(verdicts, (list, tuple)) else verdicts
            home_line = next((line for line in text_of(sess.screen).splitlines() if line.startswith("🏠")), "")
            seen.append(home_line)
            press_data(sess, "rb:dv:" + ":".join(dv[0].split(":")[2:4]) + ":" + VERDICT_CODE[verdict])
            taps += 1
            index += 1
            if verdict == "not_viewed":
                press_data(sess, "rb:dr:")
                taps += 1
            continue
        if any(d.startswith("rb:dn:") for d in datas_of(sess.screen)):
            press_data(sess, "rb:dn:")
            taps += 1
            continue
        break
    return seen, taps


def renter_bubble(rw, entry, lang="vi"):
    """Re-show a debrief message as a uxr Bubble (stable message_id) for the renter RENTER_TG."""
    renter = Renter(rw, RENTER_TG, lang)
    return renter, renter.show(text_of(entry), markup_of(entry))


def queued(rw, rid, kind):
    return rw.q("SELECT * FROM renter_message_queue WHERE request_id=? AND kind=? ORDER BY created_at", rid, kind)


def add_notice(rid, kind, ref, payload, now, next_try_at=None):
    """Queue one renter notice through the product's own _add (used by mutations only)."""
    notify = prod("renter.renter_notify")
    with closing(notify.connect()) as conn:
        request = dict(conn.execute("SELECT * FROM renter_requests WHERE id=?", (rid,)).fetchone())
        notify._add(conn, request, kind, ref, payload, now, next_try_at=next_try_at)
        conn.commit()


def payload_of(row):
    return json.loads(row["payload"] or "{}")
