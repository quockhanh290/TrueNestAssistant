"""MONEY round 0 acceptance: the mini app money box understands tr / triệu / k.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here. If a test looks wrong, stop and report.

Bug (measured 2/11 in .coord/brokerfin/unchecked-2026-11-02.md, section 1):
webapp/static/v2/forms.js moneyFormat() (line 54-60) drops every non-digit on
each keystroke, so "10tr" shows 10, "500k" shows 500, "9,5tr" shows 95,
"12tr5" shows 125. A bare 10 then makes the server ask "10 triệu?"
(db/validate.py:257-258); 95 / 125 make it ask 95 / 125 million.

Owner decision 2/11: while typing the letters stay; when the box loses focus
the text becomes the full number, grouped: 9,5tr -> 9.500.000, 12tr5 ->
12.500.000, 500k -> 500.000. Bot and web must give the same amount; the unit
words are read by the ONE reader db/money.py (parse_money).

Contract the code must offer (names are the contract, spec section 3):
  TrueNestForms.moneyFormatInput(input)   every input event: keep the letters.
  TrueNestForms.moneyCommit(input)        change/blur: unit text -> grouped number.
  TrueNestForms.moneyParse(raw).value     what is sent: digits string of the full
                                          amount when raw is readable, else raw.
The real form (forms.js create()) must call moneyCommit on the 'change' event
of a money box. This file drives the REAL forms.js in Chromium (Playwright),
so only behaviour is checked.

Tree under test: env TN_TREE, else the repo this file is in.
Run: python -m pytest .coord/money/test_money.py -q   (needs Node-free Playwright
Chromium; coordinator runs it, the Codex sandbox cannot).
"""
import json
import os
import re
import sys
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")


def _tree():
    # The repo this file lives in comes before any fixed path: a fixed tree made every
    # other checkout test TrueNestMNY's forms.js instead of its own (found 2/11).
    for cand in (os.environ.get("TN_TREE"), str(Path(__file__).resolve().parents[3])):
        if cand and (Path(cand) / "webapp" / "static" / "v2" / "forms.js").exists():
            return Path(cand)
    raise RuntimeError("no tree with webapp/static/v2/forms.js")


TREE = _tree()
V2 = TREE / "webapp" / "static" / "v2"
FORMS_JS = V2 / "forms.js"
sys.path.insert(0, str(TREE))

# typed text -> amount in VND (owner rule + the shared reader db/money.py)
READABLE = [
    ("10tr", 10_000_000),
    ("10 triệu", 10_000_000),
    ("9,5tr", 9_500_000),
    ("9.5tr", 9_500_000),
    ("12tr5", 12_500_000),
    ("12.5tr", 12_500_000),
    ("500k", 500_000),
    ("500 nghìn", 500_000),
    ("2tr500", 2_500_000),
    ("15 triệu 500 nghìn", 15_500_000),
    ("15 củ", 15_000_000),
    ("7.500.000đ", 7_500_000),
    ("10TR", 10_000_000),
    ("0,5tr", 500_000),
]
# the reader refuses these as a whole (parse_money -> None): the box must not
# eat or invent anything
UNREADABLE = ["1.500tr", "15 triệu 1500 nghìn", "12tr abc", "abc"]
# already fine on main: must stay exactly so
PARTNERS = [
    ("14500000", "14.500.000", "14500000"),
    ("36.000.000", "36.000.000", "36000000"),
    ("14,5", "14,5", "14.5"),
    ("145", "145", "145"),
]


def _group(n):
    return f"{n:,}".replace(",", ".")


# ---------------------------------------------------------------- browser
STUBS = r"""
(function () {
  var fn = function () { return ''; };
  var deep = function () { return new Proxy(fn, { get: function (t, k) { return k === 'esc' ? String : deep(); }, apply: function () { return ''; } }); };
  window.TrueNestUI = new Proxy({}, { get: function (t, k) {
    if (k === 'esc') return function (s) { return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;'); };
    if (k === 'ICON') return new Proxy({}, { get: function () { return fn; } });
    return fn; } });
  window.TrueNestAPI = new Proxy({}, { get: function (t, k) { return k === 'newKey' ? function () { return 'k'; } : function () { return Promise.resolve({}); }; } });
  window.TrueNestApp = new Proxy({}, { get: function (t, k) { return k === 'current' ? function () { return '/x'; } : fn; } });
  var haptic = new Proxy({}, { get: function () { return fn; } });
  window.TrueNestPlatform = new Proxy({}, { get: function (t, k) { return k === 'haptic' ? haptic : fn; } });
})();
"""
MOUNT = r"""
(function () {
  var host = document.getElementById('host');
  window.__api = window.TrueNestForms.create({ el: host, path: '/x', query: {} }, {
    title: 't', mainText: 'Lưu',
    sections: [{ title: 'Tiền', fields: [
      { name: 'price_vnd', label: 'Giá', type: 'money' },
      { name: 'budget_max', label: 'Ngân sách', type: 'money', optional: true }] }],
    values: {}
  });
})();
"""


@pytest.fixture(scope="module")
def page():
    with pw.sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": 390, "height": 800})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.set_content('<!doctype html><meta charset="utf-8"><div id="host"></div>')
        pg.add_script_tag(content=STUBS)
        pg.add_script_tag(content=FORMS_JS.read_text(encoding="utf-8"))
        pg.evaluate(MOUNT)
        pg.page_errors = errors
        yield pg
        browser.close()


def _type_and_blur(pg, field, typed):
    """Type like a person (one key at a time), read the box, leave the box,
    read again. Returns dict(typing, after, sent, form_value)."""
    loc = pg.locator(f'input[name="{field}"]')
    loc.fill("")
    loc.press_sequentially(typed)
    typing = loc.input_value()
    loc.blur()
    after = loc.input_value()
    sent = pg.evaluate("v => window.TrueNestForms.moneyParse(v).value", after)
    form_value = pg.evaluate("n => String(window.__api.values()[n])", field)
    return {"typing": typing, "after": after, "sent": str(sent), "form_value": form_value}


# ------------------------------------------------------------------ tests
@pytest.mark.parametrize("typed,vnd", READABLE)
def test_letters_stay_while_typing(page, typed, vnd):
    got = _type_and_blur(page, "price_vnd", typed)
    letters = re.findall(r"[^\W\d_]+", typed, flags=re.UNICODE)
    for word in letters:
        assert word.lower() in got["typing"].lower(), (typed, got)


@pytest.mark.parametrize("typed,vnd", READABLE)
def test_leaving_the_box_turns_text_into_the_full_grouped_number(page, typed, vnd):
    got = _type_and_blur(page, "price_vnd", typed)
    assert got["after"] == _group(vnd), (typed, got)
    assert got["sent"] == str(vnd), (typed, got)
    assert got["form_value"] == _group(vnd) or got["form_value"] == str(vnd), (typed, got)


@pytest.mark.parametrize("typed,vnd", READABLE[:6])
def test_every_money_box_behaves_the_same(page, typed, vnd):
    a = _type_and_blur(page, "price_vnd", typed)
    b = _type_and_blur(page, "budget_max", typed)
    assert a["after"] == b["after"] == _group(vnd), (typed, a, b)


@pytest.mark.parametrize("typed", UNREADABLE)
def test_text_the_reader_refuses_is_left_alone_not_eaten(page, typed):
    got = _type_and_blur(page, "price_vnd", typed)
    # nothing is dropped and no number is invented from part of it
    assert got["after"] == typed, (typed, got)
    assert got["sent"] == typed, (typed, got)


@pytest.mark.parametrize("typed,shown,sent", PARTNERS)
def test_numbers_that_already_worked_stay_the_same(page, typed, shown, sent):
    got = _type_and_blur(page, "price_vnd", typed)
    assert got["after"] == shown, (typed, got)
    assert got["sent"] == sent, (typed, got)


def test_submit_without_leaving_the_box_still_sends_the_right_amount(page):
    """A broker taps the bottom button while the cursor is still in the box:
    the page reads moneyParse of the text. It must already be the full amount."""
    for typed, vnd in READABLE:
        sent = page.evaluate("v => String(window.TrueNestForms.moneyParse(v).value)", typed)
        assert sent == str(vnd), (typed, sent)


def test_hint_does_not_ask_for_millions_once_a_unit_was_typed(page):
    # typing 10tr must not leave the "under 1.000 đ" hint on screen after blur
    _type_and_blur(page, "price_vnd", "10tr")
    hint = page.locator('[data-hint="price_vnd"]')
    assert hint.is_hidden() or hint.inner_text().strip() == "", hint.inner_text()


def test_no_page_error_while_driving_the_box(page):
    assert page.page_errors == [], page.page_errors


# ------------------------------------------- bot = web (one reader, no drift)
def _outcome(fn):
    from db.validate import FieldError
    try:
        return ("ok", fn())
    except FieldError as e:
        return ("err", e.reason, e.suggested_value)


def _listing_price(value):
    from db.validate import listing_value
    return listing_value("price_vnd", value, property_types=[], furnishing_values=[],
                         balcony_directions=[])


def _web_sent(page, typed):
    return _type_and_blur(page, "price_vnd", typed)["sent"]


ALL_TYPED = [t for t, _ in READABLE] + UNREADABLE + [p[0] for p in PARTNERS] + ["10", "9,5", "500"]


@pytest.mark.parametrize("typed", ALL_TYPED)
def test_bot_and_web_get_the_same_price_for_the_same_typing(page, typed):
    """bot = the text goes to the shared reader as typed (feat_listings /
    feat_intake -> db.money.parse_price_answer). web = what the box sends after
    leaving the box, through the same server check. Same outcome, including the
    cases where both must refuse or ask."""
    bot = _outcome(lambda: _listing_price(typed))
    web = _outcome(lambda: _listing_price(_web_sent(page, typed)))
    assert web == bot, (typed, web, bot)


@pytest.mark.parametrize("typed,vnd", READABLE)
def test_shared_reader_gives_the_owner_numbers(typed, vnd):
    """Server-side partner (green on main): the one reader already knows every
    sample, so the fix is only in the box."""
    import db.money as money
    assert money.parse_price_answer(typed) == vnd
    assert money.parse_money(typed) == vnd


def test_server_still_asks_about_a_bare_small_number():
    """Must stay (db/validate.py:257-258): 10 alone is not 10 million."""
    out = _outcome(lambda: _listing_price("10"))
    assert out[0] == "err" and out[1] == "price_maybe_millions" and out[2] == 10_000_000, out


# ---------------------------------------------- the other money fields
def test_management_fee_goes_through_the_money_reader_not_plain_number():
    """pages-forms.js listingValue() sends management_fee through num(): the
    box shows 500.000, Number("500.000") is 500, so a fee of 500.000 đ is sent
    as 500 (and 2.500 as 2.5). Money fields must use money(), like price_vnd.
    Structural check: the real wiring is inside a closure the browser harness
    cannot reach."""
    src = (V2 / "pages-forms.js").read_text(encoding="utf-8")
    m = re.search(r"var LISTING_NUMS = \{([^}]*)\}", src)
    assert m, "LISTING_NUMS not found"
    assert "management_fee" not in m.group(1), m.group(1)
    body = re.search(r"function listingValue\(n, v\) \{(.*?)\n  \}", src, re.S).group(1)
    assert re.search(r"management_fee", body), "listingValue must treat management_fee as money"


def test_request_form_money_reads_units_too(page):
    """pages-request.js normalize() uses Forms.moneyParse(value).n: after the
    fix 9,5tr must be 9500000 there as well (same function, same answer)."""
    n = page.evaluate("v => window.TrueNestForms.moneyParse(v).n", "9,5tr")
    assert n == 9_500_000, n
