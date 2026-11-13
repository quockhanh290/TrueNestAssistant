"""SEC2 acceptance harness (round 0, Opus, 10/11/2026). Spec: tests/acceptance/sec2/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

Two worlds, both reused from earlier lanes (no new fakes):
* ``lai`` - the listing AI reader (section A).  The RAWDESC world: own temporary SQLite file (checked
  != broker_bot.db), urllib.urlopen = FakeAnthropic that records every request body, real HTTPS refused.
  LISTING_AI is switched ON here and listing_ai's answer cache is emptied for each test.
* ``env`` - the renter bot (sections B, C).  The CB1 world: feat_renter handlers with fake Telegram objects
  against a temporary SQLite file, one fake clock, urlopen replaced (``env.ai(reply)`` = fake Anthropic).
"""
import importlib
import json
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "rawdesc"), str(HERE.parent / "clientbot"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from rawdesc_harness import world  # noqa: E402,F401
from cb_harness import (U1, U2, U3, FULL_VI, Env, buttons, data_with, datas, env, lang_ok,  # noqa: E402,F401
                        has_vi)

LANGS = ("vi", "en", "ru", "zh", "ko")
TG_CODE = {"vi": "vi", "en": "en", "ru": "ru", "zh": "zh-hans", "ko": "ko"}
# A word about renting in each language: the redirect sentence must steer the renter back to renting.
RENT_WORD = {"vi": r"thuê|nhà|căn", "en": r"rent|home|apartment|flat|house", "ru": r"аренд|сн[яи]|жиль|квартир",
             "zh": r"租|房", "ko": r"임대|월세|전세|집|방|숙소"}


def need(module, attr=None):
    """New SEC2 product code: missing = a clear failure in that test (not a collection error)."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (SEC2 spec): {exc}")
    if attr is not None and not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (SEC2 spec)")
    return getattr(mod, attr) if attr else mod


# ---- section A world ---------------------------------------------------------------------------------------
@pytest.fixture
def lai(world, monkeypatch):
    from ai import listing_ai
    from db import settings
    monkeypatch.setenv("LISTING_AI", "1")
    settings._invalidate(world.path)
    listing_ai._CACHE.clear()
    listing_ai._INFLIGHT.clear()
    world.la = listing_ai

    def answer(fields):
        world.ai.reply = json.dumps(fields, ensure_ascii=False)
    world.answer = answer

    def no_parser():
        """The rule parser reads nothing, so a field in the result can only come from the AI."""
        from intake import parser as rule_parser
        monkeypatch.setattr(rule_parser, "parse_listing",
                            lambda text, photo_count=0, **k: {"fields": {}, "confidence": {}, "missing": []})
    world.no_parser = no_parser
    yield world
    listing_ai._CACHE.clear()


def system_text(body):
    system = body.get("system")
    if isinstance(system, list):
        return "\n".join(str(part.get("text", "")) for part in system if isinstance(part, dict))
    return system if isinstance(system, str) else ""


def user_text(body):
    out = []
    for message in body.get("messages", []):
        if message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            out.append(content)
        elif isinstance(content, list):
            out += [str(p.get("text", "")) for p in content if isinstance(p, dict)]
    return "\n".join(out)


OPEN_TAG = re.compile(r"<\s*listing_post\b[^>]*>", re.I)
CLOSE_TAG = re.compile(r"<\s*/\s*listing_post\s*>", re.I)


# ---- sections B / C helpers ----------------------------------------------------------------------------------
def row_dump(e, table):
    try:
        return json.dumps(e.q(f"SELECT * FROM {table}"), ensure_ascii=False, default=str)
    except sqlite3.OperationalError:
        return ""


def broker_facing(e):
    """Everything a broker can be shown about renters: virtual clients, queued messages, deals, intents."""
    return "\n".join(row_dump(e, t) for t in ("clients", "renter_message_queue", "deals",
                                               "renter_contact_intents", "renter_offers"))


def ai_quota_rows(e):
    try:
        return e.count("renter_ai_calls")
    except Exception:
        return 0


def snapshot(e, uid):
    """The renter's state that an off-topic message must not touch."""
    d = e.draft(uid)
    draft = None if d is None else {k: d[k] for k in ("token", "step", "parsed_fields", "language")}
    reqs = [{k: r[k] for k in ("id", "status", "parsed_fields", "language")} for r in e.reqs(uid)]
    return {"draft": draft, "requests": reqs, "queue": len(e.queue()), "clients": row_dump(e, "clients")}


def texts(entries):
    return "\n".join(str(x.get("text") or "") for x in entries)
