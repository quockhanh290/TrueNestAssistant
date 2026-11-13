"""ME-MULTI acceptance harness (7/11/2026): the request picker at the top of the renter hub /v2/me.
Spec: .coord/memulti/spec.md (this tree). Owner popup 07/11.

ACCEPTANCE FILES (rule R21): written before any code. Codex/Sonnet must not edit, rename, skip or xfail anything in
this folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Worlds come from the 2C harness (tests/acceptance/c2/c2_harness.py): temporary SQLite file, fake bot, fixed clock
Tuesday 3/11/2026 08:00 Vietnam time, brokers Linh L, Tuan T, Mai M, Hung H, renter RENTER_TG, stranger OTHER_TG,
real threaded HTTP server signed with the renter bot token, Phone = real mini app in headless Chromium at 390 px.

Only an unlimited account (db.gate.is_unlimited) may hold two live requests today, so every test here puts RENTER_TG
and OTHER_TG on config.UNLIMITED_TELEGRAM_IDS (autouse fixture below). A live request = status open, proposed, chosen.

DATA CONTRACT (spec section 2):
- GET /api/renter/me?request=<rid>  (the parameter is optional; empty = absent)
    -> 200, the 2C body plus "requests": [{"id", "summary", "status", "created_at"}], every LIVE request of the
       verified Telegram id, newest first. "request" (and so today, rows, privacy) is the chosen request:
       * no parameter -> the 2C rule (newest live, else newest ended within 30 days);
       * parameter = one of "requests" -> that request;
       * parameter = the renter's own request that is no longer live -> the no-parameter answer (200);
       * any other value (someone else's id, unknown id, junk) -> 404 {"error": "not_found"}, the same body every time.
    The picker shows only when len(requests) >= 2.
DOM CONTRACT (spec section 4):
- [data-me-page][data-me-state='ready'] carries data-request-id="<rid shown>".
- picker: [data-request-picker] (absent from the DOM when fewer than two live requests); options
  [data-request-option="<rid>"], newest first, the shown one with aria-current="true"; choosing an option repaints the
  whole hub for that request and remembers the choice on this device (UI preference only).
"""
import pathlib
import sys
from urllib.parse import quote

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_C2 = str(_HERE.parent / "c2")
if _C2 not in sys.path:
    sys.path.insert(0, _C2)

from c2_harness import *  # noqa: E402,F401,F403
from c2_harness import ME, OTHER_TG, RENTER_TG, end_closed, jsdump, prod  # noqa: E402,F401

NHS = [{"name": "Ngũ Hành Sơn", "district": "Ngũ Hành Sơn", "ward": None}]


@pytest.fixture(autouse=True)
def unlimited(monkeypatch):
    """The two test accounts may hold several live requests (owner 04/11); everyone else still holds one."""
    from core import config
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS",
                        frozenset(set(config.UNLIMITED_TELEGRAM_IDS) | {RENTER_TG, OTHER_TG}), raising=False)


def me_for(app, rid, uid=RENTER_TG):
    return app.call("GET", ME + "?request=" + quote(rid, safe=""), uid=uid)


def me_pick(app, rid, uid=RENTER_TG):
    status, body = me_for(app, rid, uid)
    assert status == 200, (status, str(body)[:300])
    return body


def live_ids(body):
    assert "requests" in body, f"'requests' missing from GET {ME}: {sorted(body)}"
    return [r["id"] for r in body["requests"]]


def two(rw):
    """A: older, sample D in Son Tra with five offered homes. B: newer, Hai Chau, nothing offered yet."""
    a, _, _ = rw.scene()
    rw.clock.advance(60)
    b = rw.request()
    return a, b


def three(rw):
    a, b = two(rw)
    rw.clock.advance(60)
    c = rw.request({"areas": NHS, "district": "Ngũ Hành Sơn"})
    return a, b, c


def paths(body):
    """Every page path the hub hands out except /me/privacy."""
    out = [t["path"] for t in body["today"]] + [r["path"] for r in body["rows"] if r["kind"] != "privacy"]
    p = body.get("privacy") or {}
    out += [p[k]["path"] for k in ("contacts", "kept", "history") if p.get(k) and p[k].get("path")]
    return out


def close(rw, rid, uid=RENTER_TG):
    assert rw.rules.close_request_for(uid, rid, rw.clock.t) == "closed"


# ---- the phone ---------------------------------------------------------------------------------------------------

def ready(rid=None):
    return "[data-me-page][data-me-state='ready']" + (f"[data-request-id='{rid}']" if rid else "")


def open_me(p, query=""):
    p.page.goto(p.base + "/v2/me" + query, wait_until="domcontentloaded")


def choose(p, rid):
    option = f"[data-request-option='{rid}']"
    if not p.visible(option):
        p.tap("[data-request-picker]")
    p.wait(option)
    p.tap(option)


def shown(p):
    return p.page.get_attribute("[data-me-page]", "data-request-id")


def no_sideways(p):
    width = p.page.evaluate("() => document.documentElement.scrollWidth")
    assert width <= 390, f"page scrolls sideways at 390 px: {width}"
