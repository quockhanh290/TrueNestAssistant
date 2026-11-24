"""UX-BROKER-REST harness (24/11/2026). Spec: .coord/ux-broker-rest/spec.md

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this folder.

Reuses the BTNLOCK harness (temporary SQLite per test, fake bot, real bot.on_callback, one fake Vietnam clock that
starts Tuesday 10/11/2026 08:00) and adds small readers.
"""
from contextlib import closing
import html
import pathlib
import re
import sqlite3
import sys

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "btnlock"))

from btnlock_harness import (ADMIN, GROUP_ID, OTHER, OWNER, Question, at, h, sends, tap_on, texts,  # noqa: E402,F401
                             to_user)

THIRD = 8811


def rows(h, sql, args=()):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def plain(text):
    """Message text without HTML tags/entities, as the broker reads it."""
    return html.unescape(re.sub(r"<[^>]+>", "", text or ""))


def buttons(entry):
    rows_ = getattr((entry or {}).get("markup"), "inline_keyboard", None) or []
    return [b for row in rows_ for b in row]


def kb_rows(entry):
    return [list(r) for r in (getattr((entry or {}).get("markup"), "inline_keyboard", None) or [])]


def cbs(entry):
    return [getattr(b, "callback_data", "") or "" for b in buttons(entry)]


def label_of(entry, callback):
    for b in buttons(entry):
        if (getattr(b, "callback_data", "") or "") == callback:
            return b.text
    return None


def edits(entries):
    return [e for e in entries if e.get("kind") == "edit"]


def new_msgs(entries, chat_id=None):
    """Messages sent or replied (not edits of the tapped message)."""
    return [e for e in entries if e.get("kind") in ("send", "reply")
            and (chat_id is None or e.get("chat_id") == chat_id)]
