"""Shared harness for the DESCFROMPOST acceptance tests (gate round 0, G1).

ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit, rename,
skip or xfail anything in this folder.

Reuses the REGEN harness (tests/acceptance/regen/regen_harness.py): the same
temporary DB, live webapp server on 127.0.0.1:0, fake Telegram objects through
bot.on_callback, fake translator and the node runner for the v2 scripts.

Spec: _spec_descfrompost.md and docs/design/regen-descfrompost-2026-10-23.md
(owner decisions 20/10, memory project-desc-from-post-20-10).
"""
import sys
from pathlib import Path

REGEN_DIR = Path(__file__).resolve().parents[1] / "regen"
if str(REGEN_DIR) not in sys.path:
    sys.path.insert(0, str(REGEN_DIR))

from regen_harness import (FULL, MINIMAL, PHONE, PHONE_SHOWN, INBOX_VI,  # noqa: E402,F401
                           OUTDATED_TEXT, REGEN_LABEL, Harness,
                           fake_translation, fold, lines_of)

# Owner texts (memory project-desc-from-post-20-10).
USE_LABEL = "Dùng làm mô tả căn"
CONFIRM_LABEL = "Thay mô tả"
DESC = FULL["description"]


def web_use(h, uid, lid, lang="vi"):
    return h.web("POST", f"/api/post/{lid}/use-as-description", {"lang": lang}, uid)


def web_use_ok(h, uid, lid, lang="vi"):
    status, body = web_use(h, uid, lid, lang)
    assert status == 200, (status, body)
    return body


def use_callback(h, uid, lid, lang="vi"):
    """The bot button "Dùng làm mô tả căn": on the post view (writeview) or
    one tap away on the edit-post screen (writeedit)."""
    view = h.bot_view(uid, lid, lang)
    if h.has_button(view, USE_LABEL):
        return h.callback_for(view, USE_LABEL)
    if h.has_button(view, "Sửa"):
        nxt = h.tap(uid, h.callback_for(view, "Sửa"))
        if nxt and h.has_button(nxt[-1], USE_LABEL):
            return h.callback_for(nxt[-1], USE_LABEL)
    raise AssertionError(f"no {USE_LABEL!r} button on the bot post view or its edit screen; "
                         f"view buttons: {[t for t, _d, _w in h.buttons(view)]}")


def bot_ask(h, uid, lid, lang="vi"):
    """Tap the use button; return (confirm_callback, cancel_callback, entry)."""
    data = use_callback(h, uid, lid, lang)
    entries = h.tap(uid, data)
    assert entries, "the use button answered nothing"
    ask = h.last_with_markup(entries)
    confirm = h.callback_for(ask, CONFIRM_LABEL)
    cancels = [d for t, d, _w in h.buttons(ask)
               if d and any(w in fold(t) for w in ("hủy", "hủy", "không"))]
    assert cancels, f"the question has no cancel button: {[t for t, _d, _w in h.buttons(ask)]}"
    return confirm, cancels[0], ask
