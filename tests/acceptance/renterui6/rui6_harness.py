"""RENTERUI6 acceptance harness (Opus-style round 0, 10/11/2026). Spec: _spec_renterui6.md (worktree root).

R21: do not edit, rename, skip or xfail anything here except removing the RUI6-WAIT-S9B marks once branch s9b is on main.
Worlds come from the S9ONE / RENTERUI5 harnesses: temporary SQLite, fake bots, fixed clock, real threaded server signed
with the renter bot token, Phone = the real mini app at 390x844.
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12", "cb3", "contactlog", "clientbot", "compare"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from rui5_harness import (BAR, GUTTER, HEX, LANGS, MAIN, ROOT, V2, back_visible, bar_count, css, framed,  # noqa: E402,F401
                          go, rect, text_of, token, watch_posts, q)
from rui5_harness import app, phone, rw  # noqa: E402,F401  (fixtures)
from s9one_harness import (L, RENTER_TG, Session, at_ask, booked_one, booked_two, homes, page_ok, post,  # noqa: E402,F401
                           rows)

DEBRIEF_API = "/api/renter/debrief/"
DEAL_API = "/api/renter/deal-check/"
FOLLOWUP_API = "/api/renter/followup/"
NEW_KEYS = ("debrief_count", "debrief_viewed_at", "debrief_hint_one_tap", "debrief_group_good", "debrief_group_bad",
            "debrief_hint_autoclose")
GOOD = ("as_photos", "bright", "quiet", "broker_helpful")
BAD = ("noisy", "damp", "overpriced")
FILES = ("pages-debrief.js", "debrief.css", "pages-dealcheck.js")


def texts(app, lang="vi"):
    status, body = app.call("GET", "/api/renter/texts/debrief-" + lang)
    assert status == 200, (status, body)
    return body["texts"]


def open_debrief(app, rw, phone, maker=booked_two):
    """Booked viewing, clock at the ask time, phone on the debrief page in the ready state."""
    s = maker(app, rw)
    at_ask(s, L)
    p = phone()
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait('[data-debrief-state="ready"]')
    return s, p


def first_home_key(app, rid):
    return homes(page_ok(app, rid))[0]["key"]


def source(name):
    return (V2 / name).read_text(encoding="utf-8")
