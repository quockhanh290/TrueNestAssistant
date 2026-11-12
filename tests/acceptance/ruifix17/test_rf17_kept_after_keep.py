"""RUIFIX17 item 3 acceptance (Opus round 0, 12/11/2026). Rule R21: Sonnet/Codex must not edit this file.

Root cause of the red renterui5 test test_d2_privacy_after_close_shows_kept_homes_and_asks_in_the_content
(spec _spec_ruifix17.md section 3): since 24b3fef (RENTERUI5 gate-2 fix G2 "privacy reloads after drop") a tap on
Keep calls loadData(), and loadData() first paints privacyState('loading') (webapp/static/v2/pages-me.js:161 and
:150), which wipes the kept list. The list comes back only when GET /api/renter/me answers. The old test looks 400 ms
after the tap; /api/renter/me is now slower than that, so it sees the skeleton (0 rows, expected 2).

Owner rule kept here (RENTERUI5 D2, spec _spec_renterui5.md): after Keep the kept homes stay on the page and the two
content buttons go away. This file asserts that the kept rows NEVER leave the screen between the tap and the
settled page, whatever the server speed (no fixed wait).
"""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_RUI5 = str(_HERE.parent / "renterui5")
if _RUI5 not in sys.path:
    sys.path.insert(0, _RUI5)

from rui5_harness import booked, end_closed, go, me_ok, put_web_photo  # noqa: E402
from rui5_harness import app, phone, rw  # noqa: E402,F401  (fixtures)

PRIVACY_READY = "[data-privacy-page][data-privacy-state='ready']"
KEPT_ROW = "[data-privacy-kept] [data-kept-home]"

# Installed before the tap: tracks the smallest number of kept rows on screen from the tap until the page settles.
_WATCH = """sel => {
  window.__rf17 = { min: document.querySelectorAll(sel).length, states: [] };
  const look = () => {
    const n = document.querySelectorAll(sel).length;
    if (n < window.__rf17.min) window.__rf17.min = n;
    const m = document.querySelector('[data-privacy-page]');
    const st = m ? m.getAttribute('data-privacy-state') : null;
    const s = window.__rf17.states; if (s[s.length - 1] !== st) s.push(st);
  };
  new MutationObserver(look).observe(document.body, { childList: true, subtree: true, attributes: true });
}"""
_SETTLED = """() => document.querySelectorAll('[data-keep-choice]').length === 0
  && !!document.querySelector("[data-privacy-page][data-privacy-state='ready']")"""


def _keep_and_settle(app, rw, phone):
    s = booked(app, rw)
    put_web_photo(rw, s.ids["a"])
    end_closed(rw, s.rid)
    p = phone()
    go(p, "/v2/me/privacy", PRIVACY_READY)
    p.wait("[data-privacy-kept]")
    homes = me_ok(app)["privacy"]["kept"]["homes"]
    assert len(homes) >= 1, "fixture: an ended request with liked homes"           # renter_hub.py:233-236
    assert p.count(KEPT_ROW) == len(homes)
    p.page.evaluate(_WATCH, KEPT_ROW)
    p.tap("[data-keep-choice='keep']")
    p.page.wait_for_function(_SETTLED, timeout=15000)
    p.page.wait_for_timeout(300)   # let a late repaint land; the assertion below does not depend on this value
    watch = p.page.evaluate("() => window.__rf17")
    return p, homes, watch


def test_guard_after_keep_the_settled_page_shows_every_kept_home_and_no_buttons(app, rw, phone):
    """GREEN on main: the final state is right (renter_kept.page keeps homes when choice='keep', renter_kept.py:85)."""
    p, homes, _ = _keep_and_settle(app, rw, phone)
    assert p.count(KEPT_ROW) == len(homes)
    assert p.count("[data-keep-choice]") == 0


@pytest.mark.xfail(strict=True, reason="RUIFIX17 item 3: Keep repaints the loading skeleton and wipes the kept list")
def test_keep_tap_never_takes_the_kept_homes_off_the_screen(app, rw, phone):
    p, homes, watch = _keep_and_settle(app, rw, phone)
    # pages-me.js:180 loadData() -> :161 privacyState('loading') -> :150 skeleton only: min drops to 0 today.
    assert watch["min"] == len(homes), ("kept rows vanished after Keep", watch)
    assert "loading" not in watch["states"], ("Keep must not repaint the loading state", watch)
