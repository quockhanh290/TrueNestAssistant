"""RUIFIX12 item 5 (backlog M1) - the web History screen shows a multi-line note on its lines.
Today (main eb8c9ee) pages-me.js /history/:id puts the note in a <small> of .history-row and me.css:22 gives
'.history-row strong,.history-row small' text-wrap:nowrap + ellipsis: one line, line breaks lost.
Default (Opus, spec _spec_ruifix12.md section 5): the note element carries data-history-note; its winning CSS keeps
line breaks (white-space pre-line or pre-wrap), wraps long words (overflow-wrap anywhere/break-word or word-break),
and is clipped after 2 lines (line-clamp 2, like the 2-line message preview of a Telegram chat list row). The title
and the date keep their one-line ellipsis.
Meaning only (G10): the test resolves which me.css rules hit the note element (tag, classes, attribute) and applies
the cascade (specificity, then order) to white-space / text-wrap; it does not care about class names or rule order.
Guard: the history API still returns the stored note with its line breaks (RUIFIX10 2)."""
import re

import rf12_harness  # noqa: F401
from rf12_harness import Waiting, source
from rui6_harness import RENTER_TG, app, rw  # noqa: F401

JS = "webapp/static/v2/pages-me.js"
CSS = "webapp/static/v2/me.css"


def _history_js():
    js = source(JS)
    start = js.index("App.route('/history/:id'")
    return js[start:]


def _note_element():
    """(tag, classes, attrs) of the element that carries the note in the history row."""
    m = re.search(r"<(\w+)((?:[^<>]*?)\bdata-history-note\b[^<>]*)>", _history_js())
    assert m, "the history row marks its note element with data-history-note"
    attrs = m.group(2)
    classes = set((re.search(r'class="([^"]*)"', attrs) or [None, ""])[1].split())
    return m.group(1).lower(), classes, {"data-history-note"}


def _rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"@media[^{]*\{", "", css)                      # media blocks: rules inside still count
    out = []
    for order, (sel, body) in enumerate(re.findall(r"([^{}]+)\{([^{}]*)\}", css)):
        decls = {}
        for part in body.split(";"):
            if ":" in part:
                k, v = part.split(":", 1)
                decls[k.strip().lower()] = v.strip().lower()
        for one in sel.split(","):
            out.append((one.strip(), decls, order))
    return out


def _last_compound(selector):
    return re.split(r"\s*[>+~]\s*|\s+", selector.strip())[-1]


def _matches(compound, tag, classes, attrs):
    compound = re.sub(r"::?[\w-]+(\([^)]*\))?", "", compound)    # pseudo parts never block a match here
    t = re.match(r"^[a-z][\w-]*", compound)
    if t and t.group(0) != tag:
        return False
    if any(c not in classes for c in re.findall(r"\.([\w-]+)", compound)):
        return False
    if any(a not in attrs for a in re.findall(r"\[([\w-]+)", compound)):
        return False
    return bool(t or re.search(r"[.\[]", compound))


def _specificity(selector):
    s = re.sub(r"::?[\w-]+(\([^)]*\))?", " :p ", selector)
    ids = len(re.findall(r"#[\w-]+", s))
    cls = len(re.findall(r"\.[\w-]+|\[[^\]]+\]", s)) + s.count(":p")
    tags = len(re.findall(r"(?:^|[\s>+~])([a-z][\w-]*)", s))
    return ids, cls, tags


# What can sit above the note on the History page (pages-me.js /history/:id and the renter shell).
ANCESTOR_TAGS = {"html", "body", "main", "div", "article", "span", "section"}
ANCESTOR_MARKS = {"me-page", "history-list", "history-row", "data-history-page", "data-history-home", "data-renter",
                  "data-history-state"}


def _ancestors_possible(selector):
    parts = [p for p in re.split(r"\s*[>+~]\s*|\s+", selector.strip()) if p][:-1]
    for part in parts:
        part = re.sub(r"::?[\w-]+(\([^)]*\))?", "", part)
        t = re.match(r"^[a-z][\w-]*", part)
        if t and t.group(0) not in ANCESTOR_TAGS:
            return False
        marks = re.findall(r"\.([\w-]+)", part) + re.findall(r"\[([\w-]+)", part)
        if any(m not in ANCESTOR_MARKS for m in marks):
            return False
    return True


def _hits():
    tag, classes, attrs = _note_element()
    hits = [(_specificity(sel), order, decls) for sel, decls, order in _rules(source(CSS))
            if _matches(_last_compound(sel), tag, classes, attrs) and _ancestors_possible(sel)]
    hits.sort(key=lambda h: (h[0], h[1]))
    return hits


def _wrap_state():
    collapse, wrap = "collapse", "wrap"
    ws = {"normal": ("collapse", "wrap"), "nowrap": ("collapse", "nowrap"), "pre": ("preserve", "nowrap"),
          "pre-wrap": ("preserve", "wrap"), "pre-line": ("preserve-breaks", "wrap"), "break-spaces": ("preserve", "wrap")}
    for _spec, _order, decls in _hits():
        for k, v in decls.items():
            v = v.replace("!important", "").strip()
            if k == "white-space" and v in ws:
                collapse, wrap = ws[v]
            elif k in ("text-wrap", "text-wrap-mode"):
                wrap = "nowrap" if v.startswith("nowrap") else "wrap"
            elif k == "white-space-collapse":
                collapse = v
    return collapse, wrap


def test_m1_note_keeps_its_line_breaks():
    collapse, wrap = _wrap_state()
    assert collapse in ("preserve", "preserve-breaks"), ("line breaks of the note are collapsed", collapse)


def test_m1_note_wraps_and_never_runs_off_the_side():
    _collapse, wrap = _wrap_state()
    assert wrap == "wrap", ("the note is forced on one line", wrap)
    decls = [d for _s, _o, d in _hits()]
    assert any(d.get("overflow-wrap", "").startswith(("anywhere", "break-word")) or
               d.get("word-wrap", "").startswith("break-word") or
               d.get("word-break", "").startswith(("break-word", "break-all")) for d in decls), \
        "a long word in the note can push the row sideways"


def test_m1_note_is_clipped_after_two_lines():
    decls = [d for _s, _o, d in _hits()]
    clamps = [d.get("-webkit-line-clamp") or d.get("line-clamp") for d in decls]
    assert "2" in clamps, ("the list row clips the note after 2 lines", clamps)


def test_m1_note_text_is_the_stored_note_unchanged():
    js = _history_js()
    m = re.search(r"data-history-note[^<>]*>'\s*\+\s*([^;]*?)\+\s*'</", js)
    assert m and "home.note" in m.group(1), ("the note element shows home.note", m and m.group(1))
    assert not re.search(r"home\.note\)?\.replace\(", js), "the note is not rewritten before drawing"


# ---- guards ---------------------------------------------------------------------------------------------------------

def test_m1_guard_title_and_date_keep_one_line():
    rules = _rules(source(CSS))
    assert any(".history-row" in sel and re.search(r"\bstrong\b", sel) and
               ("nowrap" in d.get("text-wrap", "") or "nowrap" in d.get("white-space", "")) for sel, d, _o in rules), \
        "the home title stays on one line with ellipsis"


def test_m1_guard_history_api_keeps_line_breaks(app, rw):
    from db import vntime
    from renter import renter_hub
    from s9one_harness import post
    w = Waiting(app, rw)
    status, body = post(app, w.s.rid, w.home, "liked", note="Bếp nhỏ\nTầng cao gió mạnh")
    assert status == 200, (status, body)
    got = renter_hub.history(RENTER_TG, w.s.rid, now=vntime.now().timestamp())
    notes = [h.get("note") for h in got["homes"] if h.get("note")]
    assert notes == ["Bếp nhỏ\nTầng cao gió mạnh"], notes
