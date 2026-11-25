"""Harness for UX-FIX-CAL 24/11 acceptance. Spec: docs/specs/ux-fix-cal-2026-11-24.md.

ACCEPTANCE FILES (rule R21): Codex must not edit, rename, skip or xfail anything in this folder.
Nothing is duplicated: worlds/clock come from the UX-FIX2 harness, the Chromium 390x844 server + `site` fixture from
tests/test_share_status_card_ui.py, the v2 phone from the CB3/RENTERUI4 harness.
"""
import os
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
ACC = _HERE.parent
TESTS = ACC.parent
ROOT = TESTS.parent
for _p in (ACC / "ux_fix2_2026_11_24", ACC / "ux_fix_2026_11_23", TESTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from fix2_harness import BROKER, booked, listing, set_vn_clock, share_page, state_of, status_of  # noqa: E402,F401
from test_share_status_card_ui import h, open_with_code, card, site  # noqa: E402,F401  (fixtures + helpers)

SHARED_DIR = pathlib.Path(os.environ.get("CAL_PICKER_DIR") or ROOT / "webapp" / "static" / "shared")   # env: only to dry-run the tests against a reference
SHARED_JS = SHARED_DIR / "day-picker.js"
SHARED_CSS = SHARED_DIR / "day-picker.css"
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
SHEET = ".dpk[data-dpk]"


def appear(page, selector, why, ms=2500):
    """Wait for a visible element; a missing one is an AssertionError (red for the right reason), not a Timeout."""
    from playwright.sync_api import TimeoutError as PwTimeout
    try:
        page.wait_for_selector(selector, state="visible", timeout=ms)
    except PwTimeout:
        raise AssertionError(why) from None


def gone(page, selector, why, ms=1500):
    from playwright.sync_api import TimeoutError as PwTimeout
    try:
        page.wait_for_selector(selector, state="detached", timeout=ms)
    except PwTimeout:
        raise AssertionError(why) from None


def day_cells(page, state):
    """ISO days of sheet cells: state 'on' = enabled, 'off' = disabled."""
    sel = ".dpk [data-dpk-day]" + (":not([disabled])" if state == "on" else "[disabled]")
    return page.eval_on_selector_all(sel, "els => els.map(e => e.getAttribute('data-dpk-day'))")
