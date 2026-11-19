"""RUIFIX15 item 4 - the web "after the viewing" screen (webapp/static/v2/pages-debrief.js, mock
UI/mock-renter-2026-11-08/d/s11-debrief.html).
(a) The first question (T0) is short, like the mock ("Did you like this home?" / "Bạn thấy căn này thế nào?"). Today
    (main 32860d4) the page shows the bot's long sentence debrief_ask (renter_text.py:999/1026, pages-debrief.js:86,
    class debrief-q--long) that repeats the time and the agent already printed in the head line.
    Default (Opus, _spec_ruifix15.md section 5): NEW key debrief_ask_short in 5 languages, appended only (0 '-' lines
    in renter_text.py); the bot keeps debrief_ask (feat_renter.py:224).
(b) The home card shows a status pill "Còn trống" / "Đã thuê" like the mock. Today the page API
    (renter_debrief.page, renter_debrief.py:180) gives no listing status. Default: each home gets "status" =
    renter_debrief.home_status(parsed, listing_status) -> "available" | "rented" | None (one shared function; the bot
    may call it later), labels from renter_text keys debrief_status_available / debrief_status_rented, colours from the
    status set in tokens.css (--st-open-*, --st-rented-*), never a hex.
Meaning only (G10): API fields, renter_text values, the visible page at 390px (Playwright) and computed colours compared
with the token value resolved in the same page."""
import pathlib
import subprocess
import sys
from types import SimpleNamespace

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "s9one")
if _P not in sys.path:
    sys.path.insert(0, _P)

from s9one_harness import (L, PHONES, RENTER_TG, app, get_page, page_ok, phone, rw)  # noqa: E402,F401
from s9one_harness import at_ask, confirm, post_times  # noqa: E402
from cb3_harness import SLOTS, home_keys, page_of, post_shortlist  # noqa: E402

ROOT = _HERE.parents[2]
BASE = "32860d4"
RF15_HEAD = "621e077"  # RUIFIX15 on main; the append-only rule covers that round only (RUIFIX16 edits B8 ru/zh/ko lines on purpose)
LANGS = ("vi", "en", "ru", "zh", "ko")


def _booked(app, rw, lang="vi", uid=L):
    """One booked viewing with one home (same steps as s9one_harness.booked_one, any request language)."""
    for broker, number in PHONES.items():
        rw.named_broker(broker, phone=number)
    rid, mr, ids = rw.scene(lang=lang, tg=RENTER_TG)
    keys = home_keys(page_of(app, rid), uid)
    assert keys, "harness: this broker has no home in the sample"
    assert post_shortlist(app, rid, keys[:1])[0] == 200
    assert post_times(app, rid)[0] == 200
    s = SimpleNamespace(rid=rid, mr=mr, ids=ids, rw=rw, slot=SLOTS[0])
    assert confirm(app, rid, uid, s.slot)[0] == 200
    s.listing_id = rw.q("SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?", rid, uid)[0]["listing_id"]
    at_ask(s, uid)                                     # 1 hour after the viewing (s9_harness.ask_time): the page lists it
    return s


def _home(app, s):
    body = page_ok(app, s.rid)
    found = [h for v in body["viewings"] for h in v["homes"]]
    assert len(found) == 1, found
    return body, found[0]


def _set_status(lid, status):
    import db
    db.set_listing_status(lid, status)                 # db/listings.py:358 (the broker's own status change)


def _text(kind, lang):
    from renter import renter_text
    return renter_text._TEXT[lang][kind]               # the same map renter_debrief.page ships (renter_debrief.py:221)


# ---- (a) the short first question ----------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_4a_short_question_exists_in_every_language(lang):
    from renter import renter_text
    short = renter_text._TEXT[lang].get("debrief_ask_short") or ""
    assert short.strip(), (lang, "no debrief_ask_short text")
    assert len(short) <= 40 and len(short) < len(_text("debrief_ask", lang)) // 2, (lang, short)
    assert "{at}" not in short and "{broker}" not in short, (lang, "the head line already shows time and agent")


def test_4a_page_api_ships_the_short_question(app, rw):
    s = _booked(app, rw, "en")
    body, _home_ = _home(app, s)
    assert body["texts"].get("debrief_ask_short") == _text("debrief_ask_short", "en"), body["texts"].get("debrief_ask_short")


def _open(p, rid):
    p.go("/v2/debrief/" + rid, "[data-debrief-page]")
    p.wait('[data-debrief-state="ready"]')
    p.wait("[data-verdict]")


def _question(p):
    return p.page.evaluate("""() => {
      const h = document.querySelector('[data-debrief-page] h1');
      if (!h) return null;
      const cs = getComputedStyle(h), lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.3;
      return {text: h.innerText.trim(), lines: Math.round(h.getBoundingClientRect().height / lh)};
    }""")


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_4a_page_shows_the_short_question_on_at_most_two_lines(app, rw, phone, lang):
    s = _booked(app, rw, lang)
    p = phone(lang=lang)          # RENTERUI6: the mini app sends the Telegram language (X-App-Lang) and it wins over the request's own
    _open(p, s.rid)
    q = _question(p)
    assert q and q["text"] == _text("debrief_ask_short", lang), (lang, q)
    assert q["lines"] <= 2, (lang, "the first question is too long at 390px", q)


def test_4a_guard_every_answer_in_the_first_frame(app, rw, phone):
    s = _booked(app, rw, "vi")
    p = phone()
    _open(p, s.rid)
    bottoms = p.page.evaluate("() => [...document.querySelectorAll('[data-verdict]')].map(b => b.getBoundingClientRect().bottom)")
    height = p.page.evaluate("() => window.innerHeight")
    assert len(bottoms) == 4 and max(bottoms) <= height, (bottoms, height)


@pytest.mark.parametrize("lang", LANGS)
def test_4a_guard_bot_sentence_kept(lang):
    """The bot still asks with debrief_ask, time and agent in it (feat_renter.py:224)."""
    old = _text("debrief_ask", lang)
    assert "{at}" in old and "{broker}" in old, (lang, old)


def test_4a_guard_renter_text_only_appends_lines():
    """Brief: renter_text.py gets new keys only, no removed or changed line (0 '-' lines against the base)."""
    try:
        out = subprocess.run(["git", "diff", "--unified=0", BASE, RF15_HEAD, "--", "renter/renter_text.py"], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8", timeout=30)
    except (OSError, subprocess.SubprocessError):
        pytest.skip("git not available")
    if out.returncode != 0:
        pytest.skip("base commit not in this checkout")
    removed = [line for line in out.stdout.splitlines() if line.startswith("-") and not line.startswith("---")]
    assert removed == [], removed[:5]


# ---- (b) the status pill -------------------------------------------------------------------------------------------

def test_4b_api_gives_available_for_an_open_home(app, rw):
    s = _booked(app, rw)
    _body, home = _home(app, s)
    assert home.get("status") == "available", home


def test_4b_api_gives_rented_after_the_broker_marks_it_rented(app, rw):
    s = _booked(app, rw)
    _set_status(s.listing_id, "rented")
    _body, home = _home(app, s)
    assert home.get("status") == "rented", home


@pytest.mark.parametrize("lang", LANGS)
def test_4b_status_labels_in_every_language(lang):
    from renter import renter_text
    got = [renter_text._TEXT[lang].get(k) or "" for k in ("debrief_status_available", "debrief_status_rented")]
    assert all(x.strip() for x in got) and got[0] != got[1], (lang, got)
    if lang == "vi":
        assert got == ["Còn trống", "Đã thuê"], got      # the brief and the mock s11 (chip--open "Còn trống")


@pytest.mark.parametrize("status,want", [("available", "available"), ("active", "available"),
                                         ("rented", "rented"), ("deposited", "rented"),
                                         ("expired", None), ("deleted", None)])
def test_4b_shared_rule(status, want):
    from renter import renter_debrief
    assert renter_debrief.home_status({}, status) == want, (status, want)


def test_4b_shared_rule_future_date_still_available():
    from renter import renter_debrief
    assert renter_debrief.home_status({"available_from": "2099-01-01"}, "available") == "available"


def test_4b_api_equals_the_shared_rule(app, rw):
    import db
    from renter import renter_debrief
    s = _booked(app, rw)
    _set_status(s.listing_id, "deposited")
    row = db.get_listing(s.listing_id)
    _body, home = _home(app, s)
    assert home.get("status") == renter_debrief.home_status(row.get("parsed") or {}, row.get("status")) == "rented", home


def test_4b_guard_stranger_gets_no_page(app, rw):
    s = _booked(app, rw)
    status, body = get_page(app, s.rid, uid=RENTER_TG + 1)
    assert status in (403, 404), status
    assert not (isinstance(body, dict) and body.get("viewings")), body


def _pill(p, label):
    """The element in the home card whose own text is the label, with its colour and the token colours resolved here."""
    return p.page.evaluate("""(label) => {
      const card = document.querySelector('[data-debrief-hero]');
      if (!card) return {error: 'no home card'};
      const el = [...card.querySelectorAll('*')].find(e => e.children.length <= 2 && e.innerText && e.innerText.trim() === label);
      const probe = document.createElement('span'); document.body.appendChild(probe);
      const token = v => { probe.style.color = 'var(' + v + ')'; return getComputedStyle(probe).color; };
      const out = {open: token('--st-open-fg'), rented: token('--st-rented-fg')};
      probe.remove();
      if (!el) return Object.assign(out, {error: 'no pill', card: card.innerText});
      const r = el.getBoundingClientRect();
      return Object.assign(out, {color: getComputedStyle(el).color, top: r.top, bottom: r.bottom});
    }""", label)


@pytest.mark.parametrize("status,token", [("available", "open"), ("rented", "rented")])
def test_4b_page_draws_the_pill_in_the_status_colour(app, rw, phone, status, token):
    s = _booked(app, rw)
    if status == "rented":
        _set_status(s.listing_id, "rented")
    p = phone()
    _open(p, s.rid)
    label = _text("debrief_status_" + status, "vi")
    got = _pill(p, label)
    assert not got.get("error"), got
    assert got["color"] == got[token], (status, got)
    assert got["bottom"] <= p.page.evaluate("() => window.innerHeight"), got


def test_4b_guard_no_hex_in_the_debrief_screen_files():
    """CLAUDE.md gate: colours only through tokens.css."""
    import re
    for rel in ("webapp/static/v2/pages-debrief.js", "webapp/static/v2/debrief.css"):
        hits = re.findall(r"#[0-9a-fA-F]{3,6}\b", (ROOT / rel).read_text(encoding="utf-8"))
        assert hits == [], (rel, hits[:5])
