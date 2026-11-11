"""MENUFIX acceptance harness (round 0, 10/11/2026). Spec: .coord/menufix/spec.md.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in
this folder; make the tests pass in product code. If a test looks wrong, stop and report file:line + reason.

Reuses the GROUPD harness (tests/acceptance/groupd/gd_harness.py, read-only): real bot handlers with fake
Telegram objects (bot.on_callback), the real webapp/server.py on 127.0.0.1:0 in demo mode, and the real v2
scripts in node. mf_page.js = gd_page.js + a loading-state snapshot (snapshots[0]) + form fields readable by
el.querySelector('[name=X]'). Every test gets a fresh temporary SQLite file (never broker_bot.db).
"""
import html as _html
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPD = HERE.parent / "groupd"
if str(GROUPD) not in sys.path:
    sys.path.insert(0, str(GROUPD))

import gd_harness  # noqa: E402
from gd_harness import (FULL_PARSED, OTHER, OWNER, composed_text, make_client,  # noqa: E402,F401
                        send_taps)

NODE_PAGE = HERE / "mf_page.js"
SPARKLE = "✨"


class Harness(gd_harness.Harness):
    def __init__(self, monkeypatch, tmp_path):
        monkeypatch.setattr(gd_harness, "NODE_PAGE", NODE_PAGE)
        super().__init__(monkeypatch, tmp_path)


def sparkle_lines(text):
    """The highlight line(s) of a client message (db/send_message.py:_listing_brief, '   ✨ ...')."""
    text = _html.unescape(text or "")
    return [line.strip() for line in text.splitlines() if SPARKLE in line]


def sparkle_items(text):
    """Items of the first highlight line, in order."""
    lines = sparkle_lines(text)
    assert lines, f"no highlight line in message:\n{text}"
    return [item.strip() for item in lines[0].replace(SPARKLE, "", 1).split(",")]
