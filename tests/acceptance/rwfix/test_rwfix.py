"""RWFIX acceptance tests (18/11/2026): renter mini app fixes from the renter-walk-B pass.

Source: D:/TrueNest/handoff-2026-11-17/open-bugs-17-11.md, section "Man khach - renter-walk-B", and
renter-walk-B-miniapp.md, section "Loi theo muc". One test (or one 5-language group) per bug; each docstring names
the bug number and the behaviour that is RIGHT. Written red on main 796d7311 before any product change.

ACCEPTANCE FILE: the fixer must not edit, rename, skip or xfail anything here; make it pass by changing product code.

World: the RENTERUI6 / CB3 harness (temporary SQLite, fixed clock 3/11/2026 08:00 VN, real threaded HTTP server,
initData signed with the renter bot token, Phone = real mini app in headless Chromium at 390x844).
"""
import pathlib
import re
import sqlite3
import sys
import urllib.error
import urllib.request

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "renterui6"))

import rui6_harness  # noqa: E402,F401  (puts every older harness folder on sys.path)
from rui6_harness import L, at_ask, booked_two, open_debrief  # noqa: E402
from rui6_harness import app, phone, rw  # noqa: E402,F401  (fixtures)
from cb3_harness import MAIN, PHONES, SECONDARY, T, booked, stage  # noqa: E402

LANGS = ("en", "vi", "ru", "zh", "ko")
DAY = 86400
VI_MARKS = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹĂÂĐÊÔƠƯ]")
SCRIPT = {"ru": re.compile(r"[Ѐ-ӿ]"), "zh": re.compile(r"[一-鿿]"), "ko": re.compile(r"[가-힯]")}
BROKER_BOT = "@truenest_bot"


def in_lang(text, lang):
    """True when the text is written in this language (script check; en = no Vietnamese/Cyrillic/CJK/Hangul)."""
    text = text or ""
    if lang == "vi":
        return bool(VI_MARKS.search(text))
    if lang == "en":
        return bool(re.search(r"[A-Za-z]{3}", text)) and not VI_MARKS.search(text) and not any(
            s.search(text) for s in SCRIPT.values())
    return bool(SCRIPT[lang].search(text)) and not VI_MARKS.search(text)


def renter_text(lang, key):
    """The product's own text for a key (offer / schedule / debrief texts merged)."""
    import renter.renter_text as rt
    merged = {}
    for fn in ("public_miniapp_texts", "public_schedule_texts", "public_debrief_texts"):
        got = getattr(rt, fn)(lang)
        if isinstance(got, dict):
            merged.update(got.get("texts", got) if isinstance(got.get("texts"), dict) else got)
    assert key in merged, f"harness: text key {key} not found for {lang}"
    return merged[key]


def expire_session(rw):
    """The signed initData of every Phone made so far is now older than INIT_DATA_MAX_AGE (the real 401 path)."""
    rw.clock.t += 2 * DAY


def body_text(p):
    return p.page.locator("body").inner_text()


def wait_state(p, selector, ms=1500):
    p.wait(selector)
    p.page.wait_for_timeout(ms)


RECT_JS = ("el => { const r = el.getBoundingClientRect(); "
           "return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, w: r.width, h: r.height}; }")


def overlap(a, b):
    w = min(a["right"], b["right"]) - max(a["left"], b["left"])
    h = min(a["bottom"], b["bottom"]) - max(a["top"], b["top"])
    return w > 1 and h > 1


def visible_rects(p, selector):
    loc = p.page.locator(selector)
    return [loc.nth(i).evaluate(RECT_JS) for i in range(loc.count()) if loc.nth(i).is_visible()]


def api_401_hook(fragment):
    """Walk-B way: only this screen's data call answers 401 (texts and other calls still work)."""
    def hook(route):
        if fragment in route.request.url:
            route.fulfill(status=401, content_type="application/json", body='{"error": "unauthorized"}')
            return True
        return False
    return hook


def open_expired(app, rw, phone, lang, mode, path, fragment):
    """mode 'expired': the signed initData is too old (every call 401). mode 'api401': only the data call 401."""
    p = phone(lang=lang, hook=api_401_hook(fragment)) if mode == "api401" else phone(lang=lang)
    if mode == "expired":
        expire_session(rw)
    p.page.goto(p.base + path, wait_until="domcontentloaded")
    wait_state(p, "main")
    return p


# ---- 1. Schedule 401 ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ("expired", "api401"))
@pytest.mark.parametrize("lang", LANGS)
def test_01_schedule_session_expired_speaks_renter_language_and_opens_renter_bot(app, rw, phone, lang, mode):
    """Bug 1. Schedule with an expired session (initData older than its max age, every API call answers 401):
    (also the walk-B way: only the data call answers 401) the state text is in the renter's language (not hard-coded Vietnamese), never names the broker bot
    @truenest_bot, and carries an "Open renter bot" button ([data-open-bot]) like hub and offers."""
    s = stage(app, rw, uids=(L,), lang=lang)
    p = open_expired(app, rw, phone, lang, mode, "/v2/schedule/" + s.rid, "/api/renter/schedule/" + s.rid)
    text = body_text(p)
    assert BROKER_BOT not in text, f"{lang}: 401 on Schedule points at the broker bot: {text[:160]!r}"
    assert in_lang(text, lang), f"{lang}: 401 on Schedule is not in the renter's language: {text[:160]!r}"
    assert p.visible("[data-open-bot]"), f"{lang}: 401 on Schedule has no 'Open renter bot' button: {text[:160]!r}"


# ---- 2. Booked 401 --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ("expired", "api401"))
@pytest.mark.parametrize("lang", LANGS)
def test_02_booked_session_expired_has_open_bot_button_in_language(app, rw, phone, lang, mode):
    """Bug 2. Booked with an expired session: one sentence in the renter's language plus an "Open renter bot"
    button ([data-open-bot]), the same as hub and offers."""
    s = booked(app, rw, uids=(L,), uid=L, lang=lang)
    p = open_expired(app, rw, phone, lang, mode, "/v2/booked/" + s.rid, "/api/renter/booked/" + s.rid)
    text = body_text(p)
    assert BROKER_BOT not in text, f"{lang}: 401 on Booked names the broker bot: {text[:160]!r}"
    assert in_lang(text, lang), f"{lang}: 401 on Booked is not in the renter's language: {text[:160]!r}"
    assert p.visible("[data-open-bot]"), f"{lang}: 401 on Booked has no 'Open renter bot' button: {text[:160]!r}"


# ---- 3. /s/ expired and unknown token --------------------------------------------------------------------------------

def _share_get(app, path, accept=None):
    req = urllib.request.Request(f"http://127.0.0.1:{app.port}{path}")
    if accept:
        req.add_header("Accept-Language", accept)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status, html = r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        status, html = e.code, e.read().decode("utf-8")
    state = re.search(r'data-page-state="([a-z_]+)"', html)
    h1 = re.search(r"<h1>(.*?)</h1>", html, re.S)
    return status, (state.group(1) if state else None), (h1.group(1).strip() if h1 else "")


def _expired_token(rw, ids, lang):
    import db
    tok = db.create_share_page(L, [ids["a"]], lang=lang)
    with sqlite3.connect(rw.path) as c:
        c.execute("UPDATE share_pages SET expires_at=? WHERE token=?", (rw.clock.t - DAY, tok))
    return tok


BROWSER = {"en": "en-US,en;q=0.9", "vi": "vi-VN,vi;q=0.9", "ru": "ru-RU,ru;q=0.9", "zh": "zh-CN,zh;q=0.9",
           "ko": "ko-KR,ko;q=0.9"}


@pytest.mark.parametrize("lang", LANGS)
def test_03_share_expired_and_unknown_token_follow_requested_language(app, rw, lang):
    """Bug 3. /s/<token>: an expired link and an unknown token both answer in the language the visitor asked for
    (?lang=, else the browser's Accept-Language), never English for one and Vietnamese for the other; the two
    screens say different things (expired vs not found).
    RWFIX 3 order (same as the valid share page; chosen by the fixer, to be confirmed by the coordinator): ?lang=, then
    the language stored on the link, then the browser's Accept-Language, then vi. An unknown token has no stored
    language, so it goes ?lang= -> browser -> vi."""
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    _rid, _mr, ids = rw.scene(lang="vi")
    exp = _expired_token(rw, ids, "en")
    exp_own = _expired_token(rw, ids, lang)  # RWFIX 3 rule: ?lang=, then the link's stored language, then the browser's
    got = {
        "expired ?lang": _share_get(app, f"/s/{exp}?lang={lang}"),
        "wrong ?lang": _share_get(app, f"/s/zzzzzzzzzzzz?lang={lang}"),
        "expired stored": _share_get(app, f"/s/{exp_own}", accept=BROWSER["en"]),
        "expired browser": _share_get(app, f"/s/{exp_own}", accept=BROWSER[lang]),
        "wrong browser": _share_get(app, "/s/zzzzzzzzzzzz", accept=BROWSER[lang]),
    }
    assert got["expired ?lang"][1] == "expired" and got["wrong ?lang"][1] == "not_found", got
    assert got["expired ?lang"][2] != got["wrong ?lang"][2], f"{lang}: expired and not-found say the same thing: {got}"
    bad = {k: v[2] for k, v in got.items() if not in_lang(v[2], lang)}
    assert not bad, f"{lang}: /s/ state screens not in the requested language: {bad}"


# ---- 4. "N agents received your contact" ----------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_04_contacts_count_agrees_with_number(app, rw, phone, lang):
    """Bug 4. Contacts ("Who has your number") summary with ONE agent holding the number: correct singular/plural
    in every language - en "1 agent ..." (never "1 agents"), ru the form for 1 (never genitive plural "риелторов"),
    vi/zh/ko unchanged nouns with no stray English plural 's'. Read on the real page /v2/contacts/<id>."""
    s = booked(app, rw, uids=(L,), uid=L, lang=lang)
    p = phone(lang=lang)
    p.go("/v2/contacts/" + s.rid, "[data-contacts-count]")
    n = p.page.locator("[data-contacts-count]").first.inner_text().strip()
    line = p.page.locator("[data-contacts-count]").first.evaluate("el => el.parentElement.innerText").strip()
    assert n == "1", f"harness: expected one agent holding the number, page says {n!r} ({line!r})"
    if lang == "en":
        assert not re.search(r"\b1\s+agents\b", line), f"en, one agent, plural noun: {line!r}"
    if lang == "ru":
        assert "риелторов" not in line, f"ru, one agent, genitive plural: {line!r}"
    if lang in ("zh", "ko", "vi"):
        assert not re.search(r"\b1\s+[A-Za-z]+s\b", line), f"{lang}: stray English plural: {line!r}"
    if lang in ("zh", "ko"):
        assert re.match(r"1\S", line), f"{lang}: no space between the number and the counter word: {line!r}"


# ---- 5. Debrief choices ---------------------------------------------------------------------------------------------

CHOICE_JS = r"""el => {
  const clear = c => !c || c === 'transparent' || /rgba\(.*,\s*0\)$/.test(c);
  const bgOf = n => { while (n) { const c = getComputedStyle(n).backgroundColor; if (!clear(c)) return c; n = n.parentElement; }
                      return 'rgb(255, 255, 255)'; };
  const cs = getComputedStyle(el);
  const pageBg = bgOf(el.parentElement), ownBg = clear(cs.backgroundColor) ? null : cs.backgroundColor;
  const bw = ['Top', 'Right', 'Bottom', 'Left'].map(s => parseFloat(cs['border' + s + 'Width']) || 0);
  const icon = el.firstElementChild, label = el.querySelector('.debrief-choice__t') || el.lastElementChild;
  const a = icon.getBoundingClientRect(), b = label.getBoundingClientRect();
  const gap = Math.max(0, b.top - a.bottom, a.top - b.bottom, b.left - a.right, a.left - b.right);
  return {ownBg, pageBg, border: Math.max(...bw), borderColor: cs.borderTopColor, gap: Math.round(gap)};
}"""


def test_05_debrief_choices_are_visible_tiles_with_icon_next_to_label(app, rw, phone):
    """Bug 5. Debrief ask step at 390px: each of the 4 choices (Liked / Didn't like / Might take it / Could not view)
    has a visible frame - a border wider than 0 or a background different from the page behind it - and its icon
    sits at most 16px from its label (was border:0, background = page, icon ~60px from the label)."""
    _s, p = open_debrief(app, rw, phone)
    loc = p.page.locator("[data-verdict]")
    assert loc.count() == 4, "harness: the debrief ask step has 4 choices"
    bad = {}
    for i in range(4):
        code = loc.nth(i).get_attribute("data-verdict")
        m = loc.nth(i).evaluate(CHOICE_JS)
        framed = (m["border"] > 0 and m["borderColor"] != m["pageBg"]) or (m["ownBg"] and m["ownBg"] != m["pageBg"])
        if not framed or m["gap"] > 16:
            bad[code] = m
    assert not bad, f"debrief choices without a visible frame or with icon far from label: {bad}"


# ---- 6. Schedule: phone note never covers a home card or the bottom button --------------------------------------------

@pytest.mark.parametrize("lang", ("ko", "en", "vi"))
@pytest.mark.parametrize("height", (844, 520))
def test_06_schedule_phone_note_does_not_cover_cards_or_bottom_button(app, rw, phone, lang, height):
    """Bug 6. Schedule (ko, en, vi) with the phone-number notice ([data-share-note]), 390px wide. By design (CONTACTLOG)
    the notice is fixed right above the bottom button, so it can only be judged at the END of the page (mid-page it
    legitimately floats over content, like the bar itself). Scrolled to the end, also with a short viewport (keyboard
    open: 520px): the last home card ends above the notice, the notice sits within 16px of the button and does not
    intersect it."""
    s = stage(app, rw, uids=(L, T), lang=lang)
    p = phone(lang=lang)
    p.page.set_viewport_size({"width": 390, "height": height})
    p.page.add_init_script("window.Telegram && (window.Telegram.WebApp.viewportStableHeight = %d,"
                           " window.Telegram.WebApp.viewportHeight = %d);" % (height, height))
    p.schedule(s.rid)
    p.page.wait_for_timeout(600)
    assert p.visible("[data-share-note]"), "harness: the phone notice is not shown on this schedule"
    p.scroll_end()
    p.page.wait_for_timeout(300)
    note = visible_rects(p, "[data-share-note]")
    assert note, "the phone notice is not visible at the end of the page"
    note = note[0]
    hits = []
    cards = [c for c in visible_rects(p, "[data-schedule-home]") if c["bottom"] > 0 and c["top"] < height]
    if cards:
        last = max(cards, key=lambda c: c["bottom"])
        if last["bottom"] > note["top"] + 1:
            hits.append(("last card below note top", note, last))
    btns = visible_rects(p, MAIN) + visible_rects(p, SECONDARY)
    assert btns, "no bottom button at the end of the page"
    for btn in btns:
        if overlap(note, btn):
            hits.append(("button", note, btn))
    gap = min(btn["top"] for btn in btns) - note["bottom"]
    if not (-1 <= gap <= 16):
        hits.append(("gap to button", gap))
    assert not hits, f"{lang} {height}px: {hits[:3]}"


# ---- 7. ru main button fits two lines -------------------------------------------------------------------------------

LINES_JS = r"""el => {
  const r = document.createRange(); r.selectNodeContents(el);
  const tops = new Set([...r.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top)));
  return {lines: tops.size, h: Math.round(el.getBoundingClientRect().height), text: el.innerText};
}"""


def test_07_ru_offers_main_button_is_at_most_two_lines(app, rw, phone):
    """Bug 7. Offers in Russian with two bottom buttons (Compare + Book viewings): at 390px the main button label
    wraps to at most 2 lines (was "Записаться на просмотр объектов: 1" on 3 lines, taller than the other button)."""
    s = booked(app, rw, uids=(L,), uid=L, lang="ru")
    p = phone(lang="ru")
    p.open(s.rid)
    keys = p.page.evaluate(
        "() => [...document.querySelectorAll('[data-select-home]')].map(e => e.getAttribute('data-select-home'))")
    for key in keys:
        btn = p.page.locator(f'[data-select-home="{key}"]').first
        if btn.is_visible() and btn.is_enabled() and btn.get_attribute("aria-pressed") != "true":
            p.tick(key)
            break
    p.page.wait_for_timeout(300)
    assert p.visible(MAIN), "harness: no main bottom button on ru Offers after choosing a home"
    m = p.page.locator(MAIN).first.evaluate(LINES_JS)
    side = p.page.locator(SECONDARY).first.evaluate(LINES_JS) if p.visible(SECONDARY) else None
    assert m["lines"] <= 2, f"ru main button wraps to {m['lines']} lines ({m['h']}px): {m['text']!r}; other: {side}"


# ---- 8. History heading and the bare dash ---------------------------------------------------------------------------

def test_08_history_has_a_heading_and_explains_the_dash(app, rw, phone):
    """Bug 8. History (/v2/history/<id>) after a viewing with no debrief answer: the page shows its own heading
    (visible h1/h2 with text) and no bare "—" without a label - the right column says what it is (text, or an
    aria-label / title on that element)."""
    s = booked_two(app, rw)
    at_ask(s, L)
    p = phone()
    p.go("/v2/history/" + s.rid, '[data-history-state="ready"]')
    heads = [t for t in p.page.locator("[data-history-page] h1, [data-history-page] h2").all_inner_texts() if t.strip()]
    bare = p.page.evaluate(r"""() => [...document.querySelectorAll('[data-history-page] *')]
      .filter(e => e.children.length === 0 && e.textContent.trim() === '—'
               && !(e.getAttribute('aria-label') || e.getAttribute('title') || '').trim())
      .map(e => e.outerHTML.slice(0, 80))""")
    assert p.count("[data-history-home]") >= 1, "harness: no viewed home in History"
    assert heads and not bare, f"History heading on page: {heads}; bare dashes with no label: {bare}"


# ---- 9. Privacy row "Who has your number" ---------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_09_privacy_contacts_row_has_its_own_description(app, rw, phone, lang):
    """Bug 9. Privacy: the "Who has your number" row's description is about the people holding the number - it is
    not the hub row "Privacy & profile" description copied over, and not empty."""
    s = booked(app, rw, uids=(L,), uid=L, lang=lang)
    p = phone(lang=lang)
    p.go("/v2/me?request=" + s.rid, '[data-me-row="privacy"]')
    hub_sub = p.page.locator('[data-me-row="privacy"] small').first.inner_text().strip()
    p.go("/v2/me/privacy?request=" + s.rid, '[data-privacy-row="contacts"]')
    row_sub = p.page.locator('[data-privacy-row="contacts"] small').first.inner_text().strip()
    assert row_sub, f"{lang}: 'Who has your number' row has no description"
    assert row_sub != hub_sub, f"{lang}: 'Who has your number' repeats the hub 'Privacy & profile' text: {row_sub!r}"


# ---- 10. Hour labels without a doubled word --------------------------------------------------------------------------

HROWS_JS = r"""() => [...document.querySelectorAll('.schedule-hrow')].map(r => ({
  label: (r.querySelector('.schedule-hrow__l') || {innerText: ''}).innerText.trim(),
  slots: [...r.querySelectorAll('[data-slot]')].map(b => b.innerText.trim())}))"""


@pytest.mark.parametrize("lang", LANGS)
def test_10_schedule_hour_rows_never_repeat_a_word(app, rw, phone, lang):
    """Bug 10. Schedule hour rows: the band label next to each hour chip never repeats the same word twice in a row
    (ko showed "오전 오전 09:00": band "오전" + Intl hour "오전 09:00"). Checked on the open day, 5 languages."""
    s = stage(app, rw, uids=(L,), lang=lang)
    p = phone(lang=lang)
    p.schedule(s.rid)
    rows = p.page.evaluate(HROWS_JS)
    if not rows:
        p.tap("[data-day-open]")
        rows = p.page.evaluate(HROWS_JS)
    assert rows and any(r["slots"] for r in rows), "harness: no hour rows on the open day"
    doubled = []
    for row in rows:
        for slot in row["slots"]:
            words = (row["label"] + " " + slot).split()
            if any(a == b for a, b in zip(words, words[1:])):
                doubled.append(row["label"] + " | " + slot)
    assert not doubled, f"{lang}: hour rows repeat a word: {doubled[:4]}"


# ---- 11. Offers "booked" label after the viewing time ---------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_11_offers_booked_label_gone_after_viewing_time(app, rw, phone, lang):
    """Bug 11. Offers after the booked viewing time has passed (clock 3 hours after the slot): no home still shows
    the future "Booked for {at}" label (ko "... 예약"); the status shows the real state or is hidden."""
    s = booked(app, rw, uids=(L,), uid=L, lang=lang)
    rw.clock.t = s.slot + 3 * 3600
    p = phone(lang=lang)
    p.open(s.rid)
    p.page.wait_for_timeout(400)
    template = renter_text(lang, "offer_viewing_booked")
    fixed = [part.strip() for part in template.split("{at}") if part.strip()]
    assert fixed, f"harness: booked template has no fixed words: {template!r}"
    statuses = [t.strip() for t in p.page.locator("[data-viewing-status]").all_inner_texts()]
    stale = [t for t in statuses if all(part in t for part in fixed)]
    assert not stale, f"{lang}: Offers still says booked after the viewing time passed: {stale} (template {template!r})"
