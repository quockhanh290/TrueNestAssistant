"""SALEFIX group A acceptance harness (04/11/2026). Spec: .coord/clientbot/salefix-spec.md (A1, A2, A4; A3 waits for
the storage plan). Written by the coordinator before any code exists.

ACCEPTANCE FILES: Codex must not edit, rename, skip or xfail anything in this folder; make the tests pass by changing
product code only.

DATA CONTRACT the tests read (fixed here so the pages and the tests agree):
- A1: when a static file of /v2/ answers 502, the loader asks for it again, at most twice (3 requests in all). If the
  third answer is still an error, the page shows an element [data-load-error] (visible, with words in it) holding a
  button [data-load-retry]; tapping it loads the page again. The page is never left blank.
- A2: GET /api/renter/offers|schedule|contacts|debrief|request/<rid> answer with a top-level "lang" equal to
  renter_requests.language of that request; the words on these screens are in that language whatever language
  Telegram reports for the phone, as long as the renter has not picked a language in the app (Khanh 29/11, LANGFIX:
  a picked language wins; not picked = request/bot language, never the Telegram language). The broker screen /v2/pick is Vietnamese whatever the request or phone language.
  Bot replies with no draft (/cancel, a photo) use the language of the renter's latest request when one exists.
- A4: every screen names a home with the same title as /offers (never the stand-in "Căn đã chọn").
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("cb3", "contactlog", "clientbot", "compare", "reqedit"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import (  # noqa: E402,F401
    BROKER_TOKEN, L, NAMES, PHONES, RENTER_TG, SLOTS, T, app, booked, confirm, phone, pick_homes, post_times, prod, rw,
    stage, view, walk_dicts)
from cb_harness import PLACES, env, has_vi, lang_ok  # noqa: E402,F401

STAND_IN = "Căn đã chọn"
BUILDINGS = ("Monarchy", "Sơn Thủy", "Pearl")


def plain(text):
    """Page words without the data that is Vietnamese by nature (people, buildings, places)."""
    for word in (*NAMES.values(), *BUILDINGS, *PLACES):
        text = text.replace(word, " ")
    return text


def drop_building(rw, price):
    """Remove building_name (and title) from the home of this price, so a screen must build the title itself."""
    with closing(sqlite3.connect(rw.path)) as conn:
        rows = conn.execute("SELECT id, parsed FROM tg_listings").fetchall()
        hits = [(lid, json.loads(parsed or "{}")) for lid, parsed in rows
                if json.loads(parsed or "{}").get("price_vnd") == price]
        assert len(hits) == 1, f"expected one home at {price}, found {len(hits)}"
        lid, parsed = hits[0]
        parsed.pop("building_name", None)
        parsed.pop("title", None)
        conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps(parsed, ensure_ascii=False), lid))
        conn.commit()
    return lid


def offers_title(app, rid, price):
    status, body = app.call("GET", "/api/renter/offers/" + rid, uid=RENTER_TG)
    assert status == 200, (status, body)
    titles = [h["title"] for h in walk_dicts(body) if h.get("price_vnd") == price and "title" in h]
    assert titles, f"/offers has no home at {price}"
    return titles[0]


def titles(body):
    return [d["title"] for d in walk_dicts(body) if isinstance(d.get("title"), str)]


def page_get(app, kind, rid, uid=RENTER_TG):
    status, body = app.call("GET", f"/api/renter/{kind}/" + rid, uid=uid)
    assert status == 200, (kind, status, str(body)[:300])
    return body


_FILLED = """s => { const e = document.querySelector(s); if (!e) return null;
  const m = e.closest('[data-renter]') || e;
  for (const a of m.attributes) if (/^data-[a-z0-9]+-state$/.test(a.name) && a.value === 'loading') return null;
  return e.innerText.trim().length > 40 ? String(performance.timeOrigin) : null; }"""


def words(p, selector, settle_ms=700, timeout_s=15):
    """Visible words of the page once the screen has filled in and stays filled.

    The frame shows before the data arrives, and since LANGFIX 29/11 a renter who never picked a language gets one
    reload when the request answers in another language (api2.js adopts `lang` into renter_lang_auto). So: wait until
    the screen's data-*-state is no longer "loading" and it has words, then check the same document (same
    performance.timeOrigin) still holds them after a short pause; a reload in between starts the wait again."""
    import time
    deadline = time.monotonic() + timeout_s
    last = ""
    while time.monotonic() < deadline:
        try:
            left = max(500, int((deadline - time.monotonic()) * 1000))
            origin = p.page.wait_for_function(_FILLED, arg=selector, timeout=left).json_value()
            p.page.wait_for_timeout(settle_ms)
            if p.page.evaluate(_FILLED, selector) == origin:
                return p.page.inner_text("body")
        except Exception as exc:  # noqa: BLE001  (a reload destroys the context mid-wait: try again)
            last = str(exc)[:160]
    raise AssertionError(f"{selector} never settled with words in it: {last}")
