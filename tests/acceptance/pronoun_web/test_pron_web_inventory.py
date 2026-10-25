"""PRONOUN-2 acceptance, the long tail in the mini app (spec section B4): no
string in webapp/static/v2/*.js addresses the broker with a fixed anh, chị,
bạn or anh/chị; sentences take the word from TrueNestUI.address().

Same scanner as lane 1 (tests/acceptance/pronoun/pron_scan.py); JS escapes
are decoded before the words are looked for. BASE_COUNTS is measured at
2d7f582 (the same on main 6e4173b).

Refreshed on 3d84d4a (24/10/2026): counts are the scanner's on 3d84d4a.
pages-forms.js 7 -> 6 and pages-tools.js 9 -> 8 (ERR1-CLEAN took the 429 line
and the template network line off the page). The profile form no longer has
|| 'anh' (pages-forms.js:723 reads s(p.pronoun)), so the mini app has no
second rule on main: test_no_second_pronoun_rule_in_the_mini_app is a GUARD
(no xfail) that PRONOUN-2 must keep green (its one "bạn" default in ui2.js is
allowed by pron_scan.MINIAPP_DEFAULT).
"""
import functools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pronoun"))
import pron_scan  # noqa: E402

BASE_COUNTS = {
    "webapp/static/v2/forms.js": 2, "webapp/static/v2/pages-forms.js": 6,
    "webapp/static/v2/pages-hub.js": 1, "webapp/static/v2/pages-lists.js": 5,
    "webapp/static/v2/pages-more.js": 4, "webapp/static/v2/pages-tools.js": 8,
    "webapp/static/v2/ui2.js": 105,
}
XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN-2 not built yet (gate round 0)")


@functools.lru_cache(maxsize=1)
def _by_file():
    out = {}
    for r in pron_scan.address_literals():
        if r[0].endswith(".js"):
            out.setdefault(r[0], []).append(r)
    return out


def test_js_files_clean_at_base_stay_clean():
    for rel in BASE_COUNTS:
        assert (pron_scan.ROOT / rel).exists(), rel
    extra = {f: rows for f, rows in _by_file().items() if f not in BASE_COUNTS}
    assert not extra, {f: [(r[1], r[3][:80]) for r in rows] for f, rows in extra.items()}


@pytest.mark.parametrize("rel", sorted(BASE_COUNTS))
@XFAIL
def test_no_fixed_address_left_in_js_file(rel):
    rows = _by_file().get(rel, [])
    assert rows == [], (rel, len(rows), [(r[1], r[3][:80]) for r in rows[:15]])


def test_no_second_pronoun_rule_in_the_mini_app():
    """GUARD since 3d84d4a (green on main, see the module note).
    The mini app keeps exactly one bare word: the "bạn" default in ui2.js.
    Any other bare word (the profile form's || 'anh', a list of allowed words
    in setAddress) is a second rule."""
    rows = [r for r in pron_scan.second_rule_literals() if r[0].endswith(".js")]
    assert rows == [], [(r[0], r[1], r[2][:60], r[3]) for r in rows]
