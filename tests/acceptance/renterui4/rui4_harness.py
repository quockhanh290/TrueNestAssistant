"""RENTERUI4 acceptance harness (Opus round 0, 08/11/2026). Spec: _spec_renterui4.md (worktree root).

ACCEPTANCE FILES (rule R21): written before any code. Codex must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Worlds, server and phone come from the CB3 harness (tests/acceptance/cb3/cb3_harness.py -> compare): temporary SQLite
file, fake bot, real threaded HTTP server signed with the renter bot token, one fixed clock (Tuesday 03/11/2026 08:00
Vietnam time), Phone = the real mini app (index.html + every v2 script) in headless Chromium at 390x844 with a fake
Telegram.WebApp. Sample D brokers: Linh (L), Tuan (T), Mai (M), Hung (H); PHONES gives their numbers.
"""
import pathlib
import sys
from types import SimpleNamespace

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("cb3", "compare"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import *  # noqa: E402,F401,F403
from cb3_harness import (BROKER_TOKEN, CONTACT, H, L, M, MAIN, NAMES, OTHER_TG, PHONES, RENTER_TG, ROOT,  # noqa: E402,F401
                         SCHED, SLOTS, T, app, booked, broker_key, confirm, decline, get_times, home_keys, page_of,
                         phone, pick_homes, post_shortlist, post_times, prod, rw, slot_states, stage, view, vn_ts)

V2 = ROOT / "webapp" / "static" / "v2"
BOOKED_API = "/api/renter/booked/"
BOOKED_PAGE = "[data-booked-page]"
BOOKED_STATE = "[data-booked-state='{}']"
SCHED_READY = '[data-schedule-state="ready"]'
BAR_BTN = ".actionbar[data-chrome] .actionbar__btn"
FIRST_FRAME = 844
TOMORROW = '[data-day="2026-11-04"]'
DAY_AFTER = '[data-day="2026-11-05"]'

CONFIRM_SPY = """
(() => { window.__confirms = []; window.__answer = %s;
  window.Telegram.WebApp.showConfirm = function (m, cb) { window.__confirms.push(m); cb(window.__answer); }; })();
"""
DARK = "(() => { window.Telegram.WebApp.colorScheme = 'dark'; })();"
# Placed after the app loaded: the Call button must go through the platform layer (CLAUDE.md B8), so a stub on
# TrueNestPlatform.openTel sees the number. ui2.js callPhone reads PF() at call time.
TEL_SPY = """() => { window.__tel = []; const pf = window.TrueNestPlatform;
  pf.openTel = function (n) { window.__tel.push(String(n)); return true; }; }"""

SHADOWS_JS = """(root) => {
  const out = [];
  const scope = document.querySelector(root) || document.body;
  for (const el of [scope, ...scope.querySelectorAll('*')]) {
    for (const pseudo of [null, '::before', '::after']) {
      const v = getComputedStyle(el, pseudo).boxShadow;
      if (v && v !== 'none') out.push(el.tagName.toLowerCase() + '.' + String(el.className || '') + (pseudo || '') + ' -> ' + v.slice(0, 60));
    }
  }
  return out;
}"""

# A "card" (RENTERUI2 P7 meaning): a shown element with a non-transparent background, rounded corners (>= 8 px) and
# at least 60 % of the 390 px width. Exempt (owner list): img, picture, button, a, input, label, svg, avatars/chips
# (narrow by the width rule), and the accent time strip [data-booking-time] the approved mock keeps inside the card.
CARDS_JS = """(root) => {
  const scope = document.querySelector(root);
  if (!scope) return {error: root + ' missing'};
  const clear = c => !c || c === 'transparent' || /^rgba\\(.*,\\s*0\\)$/.test(c);
  const shown = el => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width >= 1 && r.height >= 1; };
  const free = 'img, picture, button, a, input, select, textarea, label, svg, [data-booking-time]';
  const card = el => { if (el.matches(free) || !shown(el)) return false; const cs = getComputedStyle(el);
    const rad = Math.max(parseFloat(cs.borderTopLeftRadius) || 0, parseFloat(cs.borderBottomRightRadius) || 0);
    return !clear(cs.backgroundColor) && rad >= 8 && el.getBoundingClientRect().width >= 234; };
  const cards = [...scope.querySelectorAll('*')].filter(card);
  const name = el => el.tagName.toLowerCase() + '.' + String(el.className || '').trim().split(/\\s+/).join('.');
  const nested = cards.filter(c => cards.some(o => o !== c && o.contains(c))).map(name);
  return {count: cards.length, nested: nested};
}"""


def rt():
    return prod("renter.renter_text")


def get_booked(app, rid, uid=RENTER_TG, token=None):
    if token is None:
        return app.call("GET", BOOKED_API + rid, uid=uid)
    return app.call("GET", BOOKED_API + rid, uid=uid, token=token)


def booked_ok(app, rid):
    status, body = get_booked(app, rid)
    assert status == 200, (status, str(body)[:300])
    return body


def two_bookings(app, rw, lang="vi"):
    """Linh confirms tomorrow 14:00, Tuan confirms tomorrow 09:00 (Tuan is the nearer one); Mai still waits."""
    s = stage(app, rw, uids=(L, T, M), lang=lang)
    assert confirm(app, s.rid, L, vn_ts(1, 14))[0] == 200
    assert confirm(app, s.rid, T, vn_ts(1, 9))[0] == 200
    page = page_of(app, s.rid)
    s.key = {uid: broker_key(page, NAMES[uid]) for uid in (L, T, M)}
    s.page = page
    return s


def one_booking_two_waiting(app, rw, lang="vi"):
    """Linh confirms tomorrow 09:00; Tuan and Mai were asked and have not answered."""
    s = stage(app, rw, uids=(L, T, M), lang=lang)
    assert confirm(app, s.rid, L, vn_ts(1, 9))[0] == 200
    page = page_of(app, s.rid)
    s.key = {uid: broker_key(page, NAMES[uid]) for uid in (L, T, M)}
    s.page = page
    return s


def free_for(app, rid, uid):
    """How many of her hours this broker can still pick, by the broker screen's own rule (GET renter-viewing)."""
    status, body = view(app, rid, uid)
    assert status == 200, (status, body)
    return sum(1 for state in slot_states(body).values() if state == "free")


def open_booked(p, rid, state="ready"):
    p.go("/v2/booked/" + rid, BOOKED_STATE.format(state))


def rect(p, selector, index=0):
    loc = p.page.locator(selector)
    assert loc.count() > index, f"{selector} missing"
    return loc.nth(index).evaluate(
        "el => { const r = el.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right}; }")


def back_visible(p):
    return p.page.evaluate("() => window.Telegram.WebApp.BackButton.visible")


def digits(text):
    return [int(x) for x in __import__("re").findall(r"\d+", text or "")]


def shown_texts(p, selector):
    loc = p.page.locator(selector)
    return [loc.nth(i).inner_text().strip() for i in range(loc.count()) if loc.nth(i).is_visible()]


def ns(**kw):
    return SimpleNamespace(**kw)
