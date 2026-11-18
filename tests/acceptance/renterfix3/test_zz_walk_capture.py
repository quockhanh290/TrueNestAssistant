"""RENTERFIX3 walk + capture (not a pass/fail gate): measures text, language, bottom button, sideways overflow (B8) and takes
390px light+dark screenshots of the renter mini app. Runs only with RENTERFIX3_CAPTURE=<output dir>; skipped otherwise.

Why the old walk showed 'session expired' for steps 14-19: a Phone signs its initData with time.time(), which the harness
replaces by the fake clock. The walk moved the clock days ahead AFTER the Phone was made, so auth_date was older than the
server's 24 h limit. Here every screen gets a NEW Phone created after the clock is set, so initData is signed at 'now'.
"""
import json
import os
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "renterui5")
if _P not in sys.path:
    sys.path.insert(0, _P)

import pytest  # noqa: E402

from rui5_harness import HOUR, L, RENTER_TG, T, answer, app, booked, end_closed, phone, pick_homes, rw  # noqa: E402,F401
from rui5_harness import MAIN  # noqa: E402

_FACTORY = {}
OUT = os.environ.get("RENTERFIX3_CAPTURE")
pytestmark = pytest.mark.skipif(not OUT, reason="walk/capture tool, set RENTERFIX3_CAPTURE=<dir>")
VI_MARK = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)
DARK = "(() => { window.Telegram.WebApp.colorScheme = 'dark'; })();"

OVERFLOW_JS = """() => {
  const vw = document.documentElement.clientWidth, out = [];
  const scrolls = el => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const o = getComputedStyle(p).overflowX; if ((o === 'auto' || o === 'scroll') && p.scrollWidth > p.clientWidth) return true; } return false; };
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    if ((r.right > vw + 0.5 || r.left < -0.5) && !scrolls(el)) out.push({tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 40),
      left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width), text: (el.innerText || '').trim().slice(0, 30)});
  }
  return {vw, docScroll: document.documentElement.scrollWidth, bodyScroll: document.body.scrollWidth, over: out.slice(0, 8), n: out.length};
}"""
UNCLIP_JS = """() => { const s = document.createElement('style'); s.textContent =
  'html,body,[data-renter],.me-page,main{overflow-x:visible !important}'; document.head.appendChild(s); }"""


def _shoot(app, rw, name, path, ready, results, outdir, lang="en", ready_wait=None):
    """New Phone per screen and scheme (initData signed at the current fake time)."""
    for scheme in ("light", "dark"):
        p = _FACTORY["make"](lang=lang)
        if scheme == "dark":
            p.page.add_init_script(DARK)
        row = {"step": name, "scheme": scheme, "path": path}
        try:
            p.page.goto(p.base + path, wait_until="domcontentloaded")
            p.wait(ready, timeout=9000)
            p.page.wait_for_timeout(700)
            text = p.page.locator("body").inner_text()
            row["text"] = re.sub(r"\s+", " ", text)[:380]
            row["session_expired"] = bool(re.search(r"expired|hết hạn", text, re.I))
            row["vietnamese_in_" + lang] = bool(VI_MARK.search(text)) if lang != "vi" else None
            shown = p.visible(MAIN)
            row["bottom_button"] = p.page.locator(MAIN).nth(shown[0]).inner_text().strip() if shown else None
            row["overflow"] = p.page.evaluate(OVERFLOW_JS)
            p.page.evaluate(UNCLIP_JS)
            row["overflow_unclipped"] = p.page.evaluate(OVERFLOW_JS)
            p.page.screenshot(path=os.path.join(outdir, f"{name}_{lang}_{scheme}.png"))
        except Exception as exc:  # noqa: BLE001 - a missing screen is a finding, not a crash
            row["error"] = str(exc)[:200]
        results.append(row)


def _dump(results, outdir, tag):
    with open(os.path.join(outdir, f"log_{tag}.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)


def test_walk_after_viewing(app, rw, phone):
    _FACTORY["make"] = phone
    outdir = os.path.join(OUT, "steps14-19")
    os.makedirs(outdir, exist_ok=True)
    results = []
    s = booked(app, rw, lang="en")
    rid = s.rid
    rw.at(0, 8)
    _shoot(app, rw, "16_request", "/v2/request/" + rid, "[data-renter]", results, outdir)
    _shoot(app, rw, "17_privacy", "/v2/me/privacy", "[data-privacy-page][data-privacy-state='ready']", results, outdir)
    _shoot(app, rw, "hub_booked", "/v2/me", "[data-me-page][data-me-state='ready']", results, outdir)
    _shoot(app, rw, "schedule", "/v2/schedule/" + rid, "[data-schedule-state='ready']", results, outdir)
    _shoot(app, rw, "booked", "/v2/booked/" + rid, "[data-renter]", results, outdir)
    _shoot(app, rw, "offers", "/v2/offers/" + rid, "[data-offers-page]", results, outdir)
    _shoot(app, rw, "contacts", "/v2/contacts/" + rid, "[data-renter]", results, outdir)
    _shoot(app, rw, "language", "/v2/me/language", "[data-language-page]", results, outdir)
    _shoot(app, rw, "profile", "/v2/me/profile", "[data-renter]", results, outdir)
    s.rw.clock.t = s.slot + 2 * HOUR
    _shoot(app, rw, "14_debrief", "/v2/debrief/" + rid, "[data-debrief-page]", results, outdir)
    _dump(results, outdir, "a")
    try:
        answer(app, s, ["liked", "disliked"])
    except Exception as exc:  # noqa: BLE001
        results.append({"step": "answer", "error": str(exc)[:200]})
    _shoot(app, rw, "18_history", "/v2/history/" + rid, "[data-history-page]", results, outdir)
    try:
        end_closed(rw, rid)
    except Exception as exc:  # noqa: BLE001
        results.append({"step": "end_closed", "error": str(exc)[:200]})
    _shoot(app, rw, "19_kept", "/v2/kept/" + rid, "[data-kept-page]", results, outdir)
    _shoot(app, rw, "15_hub_after", "/v2/me", "[data-me-page]", results, outdir)
    _dump(results, outdir, "a")


def test_walk_hub_after_cancel(app, rw, phone):
    _FACTORY["make"] = phone
    outdir = os.path.join(OUT, "steps14-19")
    os.makedirs(outdir, exist_ok=True)
    results = []
    s = booked(app, rw, lang="en")
    rw.at(0, 8)
    status, me = app.call("GET", "/api/renter/booked/" + s.rid, uid=RENTER_TG)
    keys = [b.get("key") for b in (me.get("bookings") or me.get("items") or []) if isinstance(b, dict)]
    results.append({"step": "booked_api", "status": status, "keys": keys, "body_keys": sorted(me)[:12]})
    if keys:
        status, body = app.call("POST", f"/api/renter/schedule/{s.rid}/cancel", uid=RENTER_TG, body={"key": keys[0]})
        results.append({"step": "cancel", "status": status, "body": str(body)[:200]})
    _shoot(app, rw, "13_hub_after_cancel", "/v2/me", "[data-me-page][data-me-state='ready']", results, outdir)
    _shoot(app, rw, "13_booked_after_cancel", "/v2/booked/" + s.rid, "[data-renter]", results, outdir)
    _dump(results, outdir, "b")


def _shot_401(p, name, url_re, path, ready, outdir, scheme, results):
    p.page.route(re.compile(url_re), lambda route: route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}'))
    p.page.goto(p.base + path, wait_until="domcontentloaded")
    p.wait(ready, timeout=9000)
    p.page.wait_for_timeout(400)
    results.append({"step": name, "scheme": scheme, "text": re.sub(r"\s+", " ", p.page.locator("body").inner_text())[:200]})
    p.page.screenshot(path=os.path.join(outdir, f"{name}_{scheme}.png"))


def test_after_fix_screens(app, rw, phone):
    """Screens changed by RENTERFIX3, 390px light + dark: 401 states (en, ru, ko), hub, locked-hours note, /s/ wrong token."""
    from cb3_harness import PHONES
    _FACTORY["make"] = phone
    outdir = OUT
    results = []
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    rid, _, _ = rw.scene(lang="en")
    pick_homes(app, rid, L, T)
    for scheme in ("light", "dark"):
        for lang in ("en", "ru", "ko"):
            for name, rx, path, ready in (
                    ("a_401_schedule_" + lang, r"/api/renter/schedule/[^/?]+(\?.*)?$", "/v2/schedule/" + rid, "[data-schedule-state='session']"),
                    ("a_401_hub_" + lang, r"/api/renter/me(\?.*)?$", "/v2/me", "[data-me-state='expired']"),
                    ("a_401_offers_" + lang, r"/api/renter/offers/[^/?]+(\?.*)?$", "/v2/offers/" + rid, "[data-offers-state='session']")):
                p = phone(lang=lang)
                if scheme == "dark":
                    p.page.add_init_script(DARK)
                try:
                    _shot_401(p, name, rx, path, ready, outdir, scheme, results)
                except Exception as exc:  # noqa: BLE001
                    results.append({"step": name, "scheme": scheme, "error": str(exc)[:200]})
    _shoot(app, rw, "a_hub_en", "/v2/me", "[data-me-page][data-me-state='ready']", results, outdir)
    _shoot(app, rw, "a_schedule_locked_en", "/v2/schedule/" + rid, "[data-schedule-state='ready']", results, outdir)
    _shoot(app, rw, "a_schedule_locked_ru", "/v2/schedule/" + rid, "[data-schedule-state='ready']", results, outdir, lang="ru")
    for lang, accept in (("ru", "ru-RU,ru;q=0.9"), ("ko", "ko-KR,ko;q=0.9"), ("en", "en-US")):
        for scheme in ("light", "dark"):
            p = phone(lang=lang)
            p.page.set_extra_http_headers({"Accept-Language": accept})
            if scheme == "dark":
                p.page.emulate_media(color_scheme="dark")
            p.page.goto(p.base + "/s/no-such-token", wait_until="domcontentloaded")
            p.page.screenshot(path=os.path.join(outdir, f"a_share_wrong_{lang}_{scheme}.png"))
            results.append({"step": "share_wrong_" + lang, "scheme": scheme, "text": p.page.locator("body").inner_text()[:120]})
    _dump(results, outdir, "after")
