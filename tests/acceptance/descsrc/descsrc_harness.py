"""DESCSRC acceptance harness (owner Khanh 08/11/2026). Spec: .coord/descsrc/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (codex_rules R21).

Reuses the RAWDESC world (tests/acceptance/rawdesc/rawdesc_harness.py): every test has its OWN temporary
SQLite file (config.DB_PATH checked != broker_bot.db), urllib.urlopen is FakeAnthropic, every real HTTPS
connection is refused, LISTING_AI=0 and TRANSLATION_ENABLED=0.  Nothing here calls the network or an AI.

Words used in the tests:
* "legacy"  = a listing whose description was put into parsed by someone other than the broker
              (db.create_listing with parsed.description; description_source stays NULL).  This is exactly
              the shape of the 11 rows measured on the real DB (seed scripts).
* "confirmed" = description_source == 'broker' (spec L1).
"""
import asyncio
import hashlib
import hmac
import http.client
import json
import pathlib
import sqlite3
import sys
import threading
import time
from contextlib import closing
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest

HERE = pathlib.Path(__file__).resolve().parent
RAWDESC = HERE.parent / "rawdesc"
for p in (str(RAWDESC), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from rawdesc_harness import (BROKER, GOOD, OTHER, PARSED_FULL, RAW_EN, RAW_SHORT, Query,  # noqa: E402,F401
                             buttons, need, world)

# Distinctive texts: if any of these reach a customer surface, the test sees it.
LEGACY = "Nhà gieo thử DESCSRC chưa ai xác nhận, ban công hướng biển"
TYPED = "Môi giới tự gõ DESCSRC: bếp mới, cửa sổ lớn, yên tĩnh"
BOT_TOKEN = "222222:DESCSRC_TEST_TOKEN"


def descsrc():
    """The shared module the spec names (section 3)."""
    return need("db.descsrc")


def source_of(w, lid):
    with closing(sqlite3.connect(w.path)) as conn:
        row = conn.execute("SELECT description_source FROM tg_listings WHERE id=?", (lid,)).fetchone()
    return row[0] if row else None


def set_source(w, lid, value):
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE tg_listings SET description_source=? WHERE id=?", (value, lid))
        conn.commit()


def ai_call_rows(w):
    with closing(sqlite3.connect(w.path)) as conn:
        try:
            return conn.execute("SELECT COUNT(*) FROM desc_ai_calls").fetchone()[0]
        except sqlite3.OperationalError:
            return 0


def legacy(w, text=LEGACY, raw=RAW_EN):
    """A submitted listing with a description nobody confirmed (description_source NULL)."""
    lid = w.listing(raw=raw, description=text)
    assert source_of(w, lid) in (None, ""), "harness: a db.create_listing row must start unconfirmed"
    return lid


def confirmed(w, text=TYPED, raw=RAW_EN):
    """A listing whose description the broker typed through the shared edit function (bot and web use it)."""
    from db import listing_rules
    lid = w.listing(raw=raw, description="")
    res = listing_rules.edit_listing_field(BROKER, lid, "description", text, source="bot")
    assert res.get("ok"), res
    return lid


def get(w, lid):
    return w.db.get_listing(lid)


def set_desc_raw(w, lid, text):
    """Change parsed.description behind everyone's back (another device saved meanwhile); flag untouched."""
    with closing(sqlite3.connect(w.path)) as conn:
        row = conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (lid,)).fetchone()
        parsed = json.loads(row[0] or "{}")
        parsed["description"] = text
        conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps(parsed, ensure_ascii=False), lid))
        conn.commit()


# --- bot ------------------------------------------------------------------------------------------------
def bot_prompt(lid, uid=BROKER):
    from listings import feat_listings
    q = Query(uid, f"editfield:{lid}:description:0:s:a")
    asyncio.run(feat_listings._prompt_edit_field(q, lid, "description", "0", "s:a", SimpleNamespace(user_data={})))
    return q


def bot_press(data, uid=BROKER, ctx=None):
    """postdesc:<id> = the 'Lấy từ tin gốc' button; postdescok:<id> = 'Dùng'.  Same handlers bot.py routes to."""
    from listings import feat_write
    q = Query(uid, data)
    ctx = ctx if ctx is not None else SimpleNamespace(user_data={})
    handler = (feat_write.on_post_use_as_description_confirm if data.startswith("postdescok:")
               else feat_write.on_post_use_as_description)
    asyncio.run(handler(SimpleNamespace(callback_query=q, effective_user=q.from_user), ctx))
    return q


def bot_confirm(data, uid=BROKER):
    """descok:<id>:<hash> = the bot 'Cho khách thấy' button (spec L9).  Same handler bot.py routes to."""
    from listings import feat_listings
    q = Query(uid, data)
    asyncio.run(feat_listings.on_description_confirm(
        SimpleNamespace(callback_query=q, effective_user=q.from_user), SimpleNamespace(user_data={})))
    return q


# --- web (real webapp.server routes, signed initData) ------------------------------------------------------
def _init(uid):
    data = {"auth_date": str(int(time.time())), "query_id": "AAH_descsrc",
            "user": json.dumps({"id": uid, "first_name": "T"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


@pytest.fixture
def app(world, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]

    def call(method, path, uid=BROKER, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            headers = {"Content-Type": "application/json", "X-Telegram-Init-Data": _init(uid)}
            if method in ("POST", "PUT"):
                headers["Idempotency-Key"] = f"descsrc-{time.monotonic_ns()}"
            conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            return res.status, (json.loads(raw) if raw else {})
        finally:
            conn.close()
    world.call = call
    yield world
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def site(world, monkeypatch):
    """Mini app in dev mode (?demo=1&broker_id=) for Playwright at 390 px."""
    import webapp.server as server
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    world.base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield world
    srv.shutdown()
    srv.server_close()
