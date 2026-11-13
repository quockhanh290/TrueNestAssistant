"""SEC1b acceptance harness (round 0, Opus, 10/11/2026). Spec: tests/acceptance/sec1b/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

Reuses the SEC1 world (tests/acceptance/sec1/sec1_harness.py -> RAWDESC world): own temporary SQLite file per
test, FakeAnthropic records every request body, real HTTPS refused.
"""
import pathlib
import re
import sqlite3
import sys
import unicodedata
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SEC1 = HERE.parent / "sec1"
if str(SEC1) not in sys.path:
    sys.path.insert(0, str(SEC1))

from sec1_harness import BROKER, PARSED_FULL, app, need, sec, world  # noqa: E402,F401


def clean(text):
    return need("db.descsrc", "clean_public_text")(text)


def digits(text):
    """All ASCII digits of text after NFKC (fullwidth digits count), joined."""
    return re.sub(r"\D", "", unicodedata.normalize("NFKC", str(text or "")))


def hidden(text):
    """Characters that must never reach a customer: every Cf except a ZWJ inside an emoji sequence is checked
    by the caller; this returns all Cf / Cc (except \n \t) / variation-selector-supplement characters."""
    out = []
    for ch in str(text or ""):
        cat = unicodedata.category(ch)
        if cat == "Cf" or (cat == "Cc" and ch not in "\n\t") or 0xE0100 <= ord(ch) <= 0xE01EF:
            out.append(f"U+{ord(ch):04X}")
    return out


def norm(text):
    return "\n".join(line.strip() for line in str(text or "").splitlines() if line.strip())


def confirmed(w, text, parsed=None):
    lid = w.listing(description=text, parsed=parsed)
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE tg_listings SET description_source='broker' WHERE id=?", (lid,))
        conn.commit()
    return lid


@pytest.fixture
def tr(sec, monkeypatch):
    from ai import translate
    translate.clear_cache()
    monkeypatch.setattr(translate, "_translation_enabled", lambda path=None: True)
    monkeypatch.setattr(translate, "_sleep", lambda *_: None)
    sec.tr = translate
    yield sec
    translate.clear_cache()
