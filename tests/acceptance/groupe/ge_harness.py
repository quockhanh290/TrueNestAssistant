"""Shared harness for the GROUPE acceptance tests (gate round 0, 25/10/2026).

Spec: _spec_groupe.md at the repo root (items S6, S7, S9 and C1, C2, C4 of
docs/reviews/e2e-gaps-ranked-2026-10-25.md, rows 10 and 15).

Built on the GROUPC harness (tests/acceptance/groupc/gc_harness.py, read-only, imported,
not copied; it in turn imports the GROUPB harness): fake Telegram bot, real webapp/server.py
on 127.0.0.1, the node runner gc_page.js for mini app screens, every test on a fresh
temporary SQLite file (never broker_bot.db).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail
anything in this folder; make the tests pass in product code.
"""
import sys
import time
from pathlib import Path

_GC = Path(__file__).resolve().parents[1] / "groupc"
if str(_GC) not in sys.path:
    sys.path.insert(0, str(_GC))

import db  # noqa: E402
from gc_harness import (OWNER, OTHER, FakeChat, FakeMessage, FakeUpdate,  # noqa: E402,F401
                        FakeUser, GCHarness, button_with, buttons, find_button,
                        labels, new_messages, texts, to_user)

XF = "GROUPE round 0: red on main 57668a7 until the lane lands"


def all_labels(entries, uid=OWNER):
    """Every button label of the last message sent or edited to uid."""
    out = to_user(entries, uid)
    return labels(out[-1]) if out else []


def mark_sent(h, client_id, listing_id, days_ago=1):
    """Write the earlier send into the client's sent_listings the way
    db.clients.record_sent_listings stores it ({"id", "sent_at"}), days_ago days back, on the
    harness temporary database. Returns the sent_at epoch."""
    import json
    import sqlite3
    from contextlib import closing
    sent_at = time.time() - days_ago * 86400
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE clients SET sent_listings = ? WHERE id = ?",
                     (json.dumps([{"id": listing_id, "sent_at": sent_at}]), client_id))
        conn.commit()
    return sent_at


def sent_date_for(sent_at):
    """The dd/mm the screens must carry, on the Vietnam calendar (same formatter as the code)."""
    from db import vntime
    return vntime.fmt(sent_at, "%d/%m")


def has_sent_label(text, sent_at):
    """Meaning of the label: the keyword 'đã gửi' and the Vietnam-calendar dd/mm both present."""
    return "đã gửi" in (text or "").lower() and sent_date_for(sent_at) in (text or "")


def sent_label_for(sent_at):
    """Spec wording (contract of sent_label_vi); tests use has_sent_label, not equality."""
    return "đã gửi ngày " + sent_date_for(sent_at)
