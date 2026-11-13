"""GEOLITE acceptance harness (round 0, 10/11/2026). Spec: .coord/geolite/spec.md.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in
this folder; make the tests pass in product code. If a test looks wrong, stop and report file:line + reason.

Reuses the GROUPD harness (tests/acceptance/groupd/gd_harness.py, read-only): real bot handlers with fake
Telegram objects (bot.on_callback / feat_intake._ask_missing), the real webapp/server.py on 127.0.0.1:0 in
demo mode, and the real v2 scripts in node (gl_page.js = gd_page.js + App.go/replace/back recorded in
out.nav). Every test gets a fresh temporary SQLite file (never broker_bot.db).
"""
import asyncio
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPD = HERE.parent / "groupd"
if str(GROUPD) not in sys.path:
    sys.path.insert(0, str(GROUPD))

import gd_harness  # noqa: E402
from gd_harness import FULL_PARSED, OTHER, OWNER  # noqa: E402,F401

import db  # noqa: E402

NODE_PAGE = HERE / "gl_page.js"


class Harness(gd_harness.Harness):
    def __init__(self, monkeypatch, tmp_path):
        monkeypatch.setattr(gd_harness, "NODE_PAGE", NODE_PAGE)
        super().__init__(monkeypatch, tmp_path)
        self.broker(OTHER, pronoun="chị")

    def draft(self, uid=OWNER, status="pending_info", drop=("district",), **over):
        """A listing in the intake flow with the given fields missing (district by default)."""
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        for key in drop:
            parsed.pop(key, None)
        return db.create_listing(uid, status=status, parsed=parsed,
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=["p1", "p2", "p3"],
                                 missing_fields=list(drop))

    def ask(self, lid, fields, uid=OWNER):
        """feat_intake._ask_missing: the one entry every intake path uses to ask missing fields."""
        from intake import feat_intake
        ctx = self.ctx(uid)
        ctx.user_data.pop("awaiting", None)
        cursor = len(self.outbox)

        async def go():
            await feat_intake._ask_missing(uid, uid, lid, fields[0], ctx, list(fields[1:]))
        asyncio.run(go())
        return self.outbox[cursor:]


def keyboard(entry):
    """[(label, callback_data)] of one sent message, row by row."""
    markup = entry.get("markup")
    rows = getattr(markup, "inline_keyboard", None) or []
    return [(b.text, getattr(b, "callback_data", None) or "") for row in rows for b in row]


def district_buttons(entries, lid):
    """Bot district quick picks for listing lid: [(label, value-in-callback)] in shown order.
    Callback grammar from feat_intake._missing_keyboard_for_fields: editval:<lid>:<field>:<value>:0:s:a:i."""
    # lid itself contains ':' ("tg:<hex>"), so match the prefix instead of splitting the whole string.
    prefix = f"editval:{lid}:district:"
    out = []
    for e in entries:
        for label, data in keyboard(e):
            if data.startswith(prefix):
                out.append((label, data[len(prefix):].split(":")[0], data))
    return out


def parsed_of(lid):
    return (db.get_listing(lid) or {}).get("parsed") or {}
