"""RENTERUI5 fix round 2 after gate 2 (Opus, 10/11/2026). Rule R21: Codex must not edit, skip or un-xfail anything here.

Spec: _spec_renterui5.md section 9b (G1-G5). Meaning only (G10): which block shows, where it sits, which token colour,
whether a control is usable; never whole sentences. Every test red on 960446f carries xfail(strict=True,
reason="RUI5FIX2"); the coordinator removes the marker when the code makes it green.
"""
import pytest

from rui5_harness import LANGS, booked, end_closed, go, schedule_texts, token
from rui5_harness import app, phone, rw  # noqa: F401  (fixtures)

FIX2 = pytest.mark.xfail(strict=True, reason="RUI5FIX2")
PRIVACY_READY = "[data-privacy-page][data-privacy-state='ready']"
CONTACTS_READY = "[data-contacts-page][data-contacts-state='ready']"
KEPT_READY = "[data-kept-page][data-kept-state='ready']"
KEPT_EMPTY = "[data-kept-page][data-kept-state='empty']"
HAPTIC_SPY = """(() => { window.__hap = []; const h = window.Telegram && window.Telegram.WebApp.HapticFeedback; if (!h) return;
  h.impactOccurred = () => window.__hap.push('impact'); h.selectionChanged = () => window.__hap.push('select');
  h.notificationOccurred = (t) => window.__hap.push('n:' + t); })();"""


def _phone(phone, **kw):
    p = phone(**kw)
    p.page.add_init_script(HAPTIC_SPY)
    return p


def _closed_privacy(app, rw, phone, **kw):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone, **kw)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    p.wait("[data-keep-choice='drop']")
    return s, p


# ---------------------------------------------------------------- G1 no empty pill on a closed request's contacts

@FIX2
def test_g1_closed_contacts_rows_have_no_empty_badge(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone)
    go(p, "/v2/contacts/" + s.rid, CONTACTS_READY)
    p.wait("[data-contact-row]")
    empty = p.page.evaluate("""() => [...document.querySelectorAll('[data-contact-row] *')]
        .filter(e => e.children.length === 0 && !['IMG', 'svg', 'path', 'rect', 'circle', 'line', 'polyline'].includes(e.tagName)
          && !e.closest('svg') && !(e.innerText || '').trim())
        .filter(e => { const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4; })
        .map(e => e.outerHTML.slice(0, 80))""")
    assert not empty, ("G1: empty badge/pill in a contact row (channel gone after close)", empty)


# ---------------------------------------------------------------- G2 privacy "don't keep" removes the kept block

@FIX2
def test_g2_privacy_drop_removes_the_kept_list_and_until_line(app, rw, phone):
    s, p = _closed_privacy(app, rw, phone)
    assert p.count("[data-privacy-kept] [data-kept-home]") >= 1, "harness: kept homes shown before the choice"
    p.tap("[data-keep-choice='drop']")
    p.page.wait_for_timeout(1200)
    assert p.count(PRIVACY_READY) == 1, "G2: page stays ready after drop"
    assert p.count("[data-privacy-kept]") == 0, "G2: kept list + 'until' line still shown after 'don't keep'"
    assert p.count("[data-keep-until]") == 0, "G2: 'until' line still shown after 'don't keep'"


# ---------------------------------------------------------------- G3 kept empty state has its own body

@FIX2
def test_g3_kept_empty_body_is_its_own_sentence(app, rw, phone):
    s = booked(app, rw)            # open request: nothing kept, the Kept tile reads 0 and opens this page
    for lang in LANGS:
        t = schedule_texts(app, lang)
        body = (t.get("keep_empty_body") or "").strip()
        assert body and body not in (t["keep_title"].strip(), t["keep_empty"].strip()), ("G3: keep_empty_body", lang)
    t = schedule_texts(app, "vi")
    p = _phone(phone)
    go(p, "/v2/kept/" + s.rid, KEPT_EMPTY)
    block = KEPT_EMPTY + " [data-state-block]"
    p.wait(block)
    h2 = p.page.locator(block + " h2").first.inner_text().strip()
    body = p.page.locator(block + " p").first.inner_text().strip()
    assert body != t["keep_title"].strip(), ("G3: body is the page title", body)
    assert body and body != h2, ("G3: body empty or same as title", h2, body)
    assert body == t["keep_empty_body"].strip(), ("G3: body is keep_empty_body", body)


# ---------------------------------------------------------------- G4 kept page header spacing + muted until line

@FIX2
def test_g4_kept_page_header_apart_from_list_and_until_line_muted(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone)
    go(p, "/v2/kept/" + s.rid, KEPT_READY)
    p.wait(KEPT_READY + " [data-kept-home]")
    gap = p.page.evaluate("""() => { const h = document.querySelector('[data-kept-page] > header');
        const home = document.querySelector('[data-kept-page] [data-kept-home]'); if (!h || !home) return null;
        let card = home; while (card && ['rgba(0, 0, 0, 0)', 'transparent', ''].includes(getComputedStyle(card).backgroundColor))
          card = card.parentElement;
        return (card || home).getBoundingClientRect().top - h.getBoundingClientRect().bottom; }""")
    assert gap is not None and gap >= 8, ("G4: header text glued to the kept card", gap)
    assert p.count(KEPT_READY + " [data-keep-until]") == 1, "G4: 'until' line marked like on Privacy"
    color = p.page.locator(KEPT_READY + " [data-keep-until]").first.evaluate("e => getComputedStyle(e).color")
    assert color == token(p, "--c-muted", "color"), ("G4: 'until' line muted", color)


# ---------------------------------------------------------------- G5 privacy keep choice: network error recovers

@FIX2
def test_g5_privacy_keep_choice_network_error_unlocks_and_tells(app, rw, phone):
    hook = (lambda r: r.request.method == "POST" and "/api/renter/kept/" in r.request.url and (r.abort() or True))
    s, p = _closed_privacy(app, rw, phone, hook=hook)
    p.tap("[data-keep-choice='keep']")
    p.page.wait_for_timeout(1200)
    assert "n:error" in p.page.evaluate("() => window.__hap"), "G5: error haptic"
    assert p.count("[data-keep-choice]") == 2, "G5: both choices still there after a failed save"
    locked = p.page.evaluate("() => [...document.querySelectorAll('[data-keep-choice]')].filter(b => b.disabled).length")
    assert locked == 0, ("G5: a choice stays locked after a network error", locked)
    told = p.page.evaluate("""() => [...document.querySelectorAll('#toast, [data-keep-error]')].some(e => {
        const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && (e.innerText || '').trim(); })""")
    assert told, "G5: no visible error message (toast or [data-keep-error])"
