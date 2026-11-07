"""2C acceptance harness (6/11/2026): renter hub /v2/me, Privacy & profile, viewing history, and the Offers screen
(flat list, filters, Skip with Undo). Spec: .coord/clientbot/2c/spec.md (main tree, untracked).

ACCEPTANCE FILES (rule R21): written by the coordinator before any code. Codex must not edit, rename, skip or xfail
anything in this folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Worlds come from the S5/S12 harness (CB3 + S9 + CONTACTLOG worlds: temporary SQLite file, fake bot, fixed clock
Tuesday 3/11/2026 08:00 Vietnam time, brokers Linh L, Tuan T, Mai M, Hung H, renter RENTER_TG, a stranger OTHER_TG,
real threaded HTTP server signed with the renter bot token, Phone = real mini app in headless Chromium at 390 px).

DATA CONTRACT (fixed by the spec, section 2; the UI and these tests agree on these names):
- GET /api/renter/me (role renter, no id; the server finds the request from the verified Telegram id)
    -> 200 {"lang", "texts": {kind: str}, "request": null | {"id", "status", "ended": bool, "summary": str},
            "today": [item], "rows": [row], "privacy": null | {...}}
  item = {"kind": "viewing"|"debrief"|"keep"|"new_offers"|"kho", "path": "/<page>/<rid>", "title": str, "sub": str}
         at most 3, in that priority order.
  row  = {"kind": "offers"|"schedule"|"request"|"kho"|"privacy", "path": str, "count": int|None, "new": int|None,
          "sub": str}; order offers, schedule, request, kho, privacy; "kho" only when the stock has a matching home.
  privacy = {"contacts": {"open": bool, "path": str|None, "count": int}, "kept": {"path": "/kept/<rid>", "count": int},
             "history": {"path": "/history/<rid>", "count": int}, "note": str}
  No request at all -> "request": null, "today": [], "rows": [], "privacy": null. 401 without a valid session.
- GET /api/renter/history/<rid> -> 200 {"lang", "texts", "homes": [{"key", "title", "viewed_at", "verdict", "note"}]};
  404 unknown or not yours; 401 no session.
- GET /api/renter/offers/<rid>?area=<key>&price_max=<vnd>: every home gets "broker_name" (public name) and
  "skipped": bool; the body gains "filters": {"areas": [{"key", "label", "count"}], "price_max": int|None} and
  "summary" gains "skipped": int and "shown": int. Bad area key or price -> 400.
- POST /api/renter/offers/<rid>/skip {"key"} and POST /api/renter/offers/<rid>/unskip {"key"} -> 200 {"ok": true,
  "skipped": bool}; 404 unknown key / not yours; 400 bad body; 409 {"error": "read_only"} when closed/expired.
  Stored in table renter_offer_skips(request_id, listing_id, broker_id, created_at).
DOM CONTRACT: top of test_c2_ui.py.
"""
import json
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s5s12", "s9", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b", "kho"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import (  # noqa: E402,F401
    CONTACT, H, L, M, NAMES, OTHER_TG, PHONES, RENTER_TG, SLOTS, T, app, booked, confirm, need, page_of, phone,
    pick_homes, post_times, prod, rw, stage, vn_ts)
from s9_harness import Tapper, at_ask, booked_at, homes, post, sent_texts  # noqa: E402,F401
from contactlog_harness import contacts_ok  # noqa: E402,F401
from s5s12_harness import end_closed  # noqa: E402,F401
from cb_harness import lang_ok  # noqa: E402,F401
from compare_harness import MAIN, ROUTE  # noqa: E402,F401

ROOT = _HERE.parents[2]
ME = "/api/renter/me"
HISTORY = "/api/renter/history/"
LANGS = ("en", "vi", "ru", "zh", "ko")
TODAY_ORDER = ("viewing", "debrief", "keep", "new_offers", "kho")
ROW_ORDER = ("offers", "schedule", "request", "kho", "privacy")


def get_me(app, uid=RENTER_TG, **kw):
    return app.call("GET", ME, uid=uid, **kw)


def me_ok(app, uid=RENTER_TG):
    status, body = get_me(app, uid)
    assert status == 200, (status, str(body)[:300])
    for key in ("request", "today", "rows", "privacy", "texts"):
        assert key in body, f"{key} missing from GET {ME}: {str(body)[:300]}"
    return body


def kinds(items):
    return [item["kind"] for item in items]


def row(body, kind):
    found = [r for r in body["rows"] if r["kind"] == kind]
    assert len(found) == 1, (kind, kinds(body["rows"]))
    return found[0]


def today(body, kind):
    found = [t for t in body["today"] if t["kind"] == kind]
    return found[0] if found else None


def offers(app, rid, uid=RENTER_TG, query=""):
    return app.call("GET", ROUTE + rid + query, uid=uid)


def skip(app, rid, key, uid=RENTER_TG, undo=False):
    return app.call("POST", ROUTE + rid + ("/unskip" if undo else "/skip"), uid=uid, body={"key": key})


def home_by_key(body, key):
    found = [h for h in body["homes"] if h["key"] == key]
    assert len(found) == 1, key
    return found[0]


def history(app, rid, uid=RENTER_TG):
    return app.call("GET", HISTORY + rid, uid=uid)


def bot_paths(rw, uid=RENTER_TG):
    """Mini app paths behind the web_app buttons of the bot's /my answer (the bot side of bot = web)."""
    out = Tapper(rw).my(uid=uid)
    paths = []
    assert out, "control: /my answered"
    for entry in out:
        if not isinstance(entry, dict):
            continue
        for line in (getattr(entry.get("markup"), "inline_keyboard", None) or []):
            for b in line:
                if getattr(b, "web_app", None):
                    paths.append(re.sub(r"^.*?/v2", "", b.web_app.url).split("?")[0])
    return paths


def slot_state(rw, mr):
    """Everything the 5-slot round reads: responses, held count, can-request-more, outgoing broker queue."""
    from db import lead_slots  # noqa: F401
    lp = prod("db.lead_priority")
    return {
        "responses": rw.q("SELECT COUNT(*) AS n FROM match_responses WHERE request_id=?", mr)[0]["n"],
        "held": lp.held_count(mr),
        "queue": rw.q("SELECT COUNT(*) AS n FROM send_queue")[0]["n"],
    }


def ui_files():
    """The new mini app files the spec names (section 9)."""
    return [ROOT / "webapp" / "static" / "v2" / "pages-me.js", ROOT / "webapp" / "static" / "v2" / "me.css"]


def jsdump(value):
    return json.dumps(value, ensure_ascii=False, default=str)
