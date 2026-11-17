"""Vung an toan phia tren (Khanh 16/11, trang /request bi cat o y=12): moi man khach, o MOI trang thai (tai, san sang, het phien,
khong co, loi mang), noi dung dau tien phai nam duoi header cua Telegram. Mo phong iPhone that: safe-area 47 + content-safe-area 46.
Chay JS that trong Chromium voi may chu that; trang thai loi/het phien lay bang cach chan /api va tra ma loi."""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from rui6_harness import L, at_ask, booked_one, first_home_key  # noqa: E402
from rui6_harness import app, phone, rw  # noqa: E402,F401  (fixtures)
import compare_harness as ch  # noqa: E402

SAFE_TOP = 47 + 46
SCREENS = ["/me", "/me/privacy", "/me/profile", "/me/language", "/offers/{rid}", "/offers/{rid}/home/{key}", "/schedule/{rid}",
           "/booked/{rid}", "/contacts/{rid}", "/kept/{rid}", "/history/{rid}", "/request/{rid}", "/kho/{rid}",
           "/deal/{rid}/{key}", "/debrief/{rid}"]
STATES = ["ready", "loading", "expired", "empty", "error"]
FIRST = """() => {
  const app = document.getElementById('app'); let best = null;
  const walker = document.createTreeWalker(app, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode; if (!node.textContent.trim()) continue;
    const el = node.parentElement, style = getComputedStyle(el);
    if (style.visibility === 'hidden' || style.display === 'none' || +style.opacity === 0) continue;
    if (el.closest('.tn-page-header')) continue;            // the title band IS the Telegram header area, by design
    let fixed = false;
    for (let e = el; e && e !== document.body; e = e.parentElement) { if (getComputedStyle(e).position === 'fixed') { fixed = true; break; } }
    if (fixed) continue;
    const r = el.getBoundingClientRect(); if (r.width <= 0 || r.height <= 0) continue;
    if (!best || r.top < best.y) best = {y: Math.round(r.top), text: node.textContent.trim().slice(0, 30), tag: el.tagName + '.' + String(el.className).slice(0, 30) + ' < ' + (el.parentElement ? el.parentElement.tagName + '.' + String(el.parentElement.className).slice(0, 30) : '')};
  }
  const root = app.querySelector('main, .tn-form');
  const edge = root ? Math.round(root.getBoundingClientRect().top + parseFloat(getComputedStyle(root).paddingTop) + parseFloat(getComputedStyle(root).borderTopWidth)) : null;
  return {first: best, edge, root: root && (root.tagName + '.' + String(root.className).slice(0, 40)),
          safe: (() => { const d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;padding-top:var(--safe-top)'; document.body.appendChild(d); const v = parseFloat(getComputedStyle(d).paddingTop); d.remove(); return v; })()};
}"""


# TESTSPEED 17/11: this file used fixed sleeps (900 ms x 4 states + 1500 ms) per screen = 5 s of pure waiting x 15 screens.
# Wait for the page instead: the app has painted something and its text + element count were unchanged for 400 ms; a
# state that is not "loading" must also have left every skeleton / loading marker first.
SETTLED = """() => new Promise(resolve => { let last = null, same = 0;
  const tick = () => { const app = document.getElementById('app');
    const sig = app ? app.innerText.length + ':' + app.getElementsByTagName('*').length : '';
    if (app && app.children.length && sig === last) same += 1; else same = 0;
    last = sig; if (same >= 4) resolve(true); else setTimeout(tick, 100); };
  tick(); })"""
NOT_BUSY = "() => !document.querySelector('[data-skeleton],[data-loading]')"


def _settle(p, loading):
    if not loading:
        p.page.wait_for_function(NOT_BUSY, timeout=8000)
    p.page.evaluate(SETTLED)


def _answer(state):
    codes = {"expired": 401, "empty": 404, "error": 500}

    def handler(route):
        if state == "loading":
            return None                                  # never answered: the page stays in its loading state
        return route.fulfill(status=codes[state], content_type="application/json", body='{"ok": false}')
    return handler


@pytest.mark.parametrize("template", SCREENS)
def test_first_content_is_below_the_telegram_header_in_every_state(app, rw, phone, monkeypatch, template):
    monkeypatch.setattr(ch, "TG_STUB", ch.TG_STUB.replace("safeAreaInset: { top: 0", "safeAreaInset: { top: 47")
                        .replace("contentSafeAreaInset: { top: 0", "contentSafeAreaInset: { top: 46"))
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    p = phone()
    path = "/v2" + template.format(rid=s.rid, key=key)
    bad, seen = [], {}
    for state in STATES:
        p.page.unroute("**/api/**")
        if state != "ready":
            p.page.route("**/api/**", _answer(state))
        p.page.goto(p.base + path, wait_until="domcontentloaded")
        _settle(p, loading=state == "loading")
        info = p.page.evaluate(FIRST)
        seen[state] = info
        assert info["safe"] == SAFE_TOP, "control: the fake phone has the safe area on (%s)" % info["safe"]
        if info["edge"] is not None and info["edge"] < SAFE_TOP:
            bad.append("%s: the page's own content box starts at y=%s (< %s) [%s]" % (state, info["edge"], SAFE_TOP, info["root"]))
        if info["first"] and info["first"]["y"] < SAFE_TOP:
            bad.append("%s: first text '%s' (%s) at y=%s (< %s)" % (state, info["first"]["text"], info["first"]["tag"], info["first"]["y"], SAFE_TOP))
    assert seen["ready"]["first"], "control: the screen shows text when it has data: " + str(seen["ready"])
    assert not bad, template + "\n" + "\n".join(bad)


def test_the_editable_request_form_is_below_the_header_too(app, rw, phone, monkeypatch):
    """The request page also has a real form (when nothing is booked yet); it is a different root from the lock/error cards."""
    monkeypatch.setattr(ch, "TG_STUB", ch.TG_STUB.replace("safeAreaInset: { top: 0", "safeAreaInset: { top: 47")
                        .replace("contentSafeAreaInset: { top: 0", "contentSafeAreaInset: { top: 46"))
    rid, mr, lid = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2)
    p = phone()
    p.page.goto(p.base + "/v2/request/" + rid, wait_until="domcontentloaded")
    p.page.wait_for_selector(".tn-form [data-body] *", timeout=8000)
    p.page.wait_for_timeout(500)
    info = p.page.evaluate(FIRST)
    assert info["root"].startswith("DIV.tn-page tn-form"), "control: the form (not a lock card) is on screen: " + str(info["root"])
    assert info["edge"] >= SAFE_TOP and info["first"]["y"] >= SAFE_TOP, info
