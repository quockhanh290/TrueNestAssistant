"""RUIFIX7 D - UI.note shows text as text (spec section D).

webapp/static/v2/ui2.js note(icon, text, retry) pastes ``text`` into HTML.  After the fix the text is escaped inside
note(); a trusted link (the upgrade link of blockError) still works through an explicit HTML path, and callers no
longer escape before calling (otherwise "&" would show as "&amp;").
Checked in the real mini app (Phone 390x844) by evaluating the loaded window.TrueNestUI.
"""
import re

import rf7_harness  # noqa: F401
from rf7_harness import V2
from rui6_harness import booked_one, open_debrief
from rui6_harness import app, phone, rw  # noqa: F401

EVIL = '<img src="x" onerror="window.__rf7=1">'


def _render(p, js):
    return p.page.evaluate("""(js) => { const box = document.createElement('div'); box.id = 'rf7box';
        document.body.appendChild(box); box.innerHTML = (new Function('UI', 'return ' + js))(window.TrueNestUI);
        return { imgs: box.querySelectorAll('img').length, bold: box.querySelectorAll('b').length,
                 links: Array.from(box.querySelectorAll('a')).map(a => a.getAttribute('href')),
                 text: box.textContent, retry: box.querySelectorAll('[data-retry]').length }; }""", js)


def test_d_note_shows_markup_as_text_and_runs_nothing(app, rw, phone):
    _s, p = open_debrief(app, rw, phone, booked_one)
    got = _render(p, "UI.note('alert', %r)" % EVIL)
    p.page.wait_for_timeout(200)
    assert got["imgs"] == 0, got
    assert EVIL in got["text"], got
    assert p.page.evaluate("() => window.__rf7 === undefined")


def test_d_note_keeps_ampersand_and_quotes_readable(app, rw, phone):
    _s, p = open_debrief(app, rw, phone, booked_one)
    got = _render(p, "UI.note('alert', 'Tom & Jerry \"5\" <b>x</b>', true)")
    assert "Tom & Jerry \"5\" <b>x</b>" in got["text"] and got["bold"] == 0 and got["retry"] == 1, got


def test_d_block_error_server_text_is_shown_once_escaped(app, rw, phone):
    _s, p = open_debrief(app, rw, phone, booked_one)
    got = _render(p, "UI.blockError({status: 500, data: {error_vi: 'A & B <b>C</b>'}})")
    assert "A & B <b>C</b>" in got["text"] and "&amp;" not in got["text"] and got["bold"] == 0, got


def test_d_block_error_tier_keeps_its_upgrade_link(app, rw, phone):
    _s, p = open_debrief(app, rw, phone, booked_one)
    got = _render(p, "UI.blockError({status: 403, code: 'tier_required', data: {error_vi: 'Cần gói <i>Premium</i>'}})")
    assert "/v2/profile/upgrade" in got["links"], got
    assert "<i>Premium</i>" in got["text"], ("server words stay text", got)


def test_d_no_caller_escapes_before_note():
    """After the fix an esc() inside the note text argument means double escaping ("&amp;" on screen)."""
    hits = []
    for f in sorted(V2.glob("*.js")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"\bnote\(\s*'[^']*'\s*,\s*(?:UI\.)?esc\(", line):
                hits.append("%s:%d" % (f.name, i))
    assert hits == [], hits
