"""RENTERUI5 fix round after gate 1 (Opus, 09/11/2026). Rule R21: Codex must not edit, skip or un-xfail anything here.

Spec: _spec_renterui5.md section 9 (F1-F11 + small). Meaning only (G10): numbers, which block, where it sits, which
token colour; never whole sentences. Layout is measured in the DOM (getBoundingClientRect / getComputedStyle).
Every test that is red on a3f3d2c carries xfail(strict=True, reason="RUI5FIX"); the coordinator removes the marker
when the code makes it green.
"""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from rui5_harness import (LANGS, V2, accent_backgrounds, booked, contacts_ok, end_closed, get_kept, go, me_ok,
                          profile_ok, schedule_texts, token)
from rui5_harness import app, phone, rw  # noqa: F401  (fixtures)

FIX = pytest.mark.xfail(strict=True, reason="RUI5FIX")
PROFILE_READY = "[data-profile-page][data-profile-state='ready']"
PRIVACY_READY = "[data-privacy-page][data-privacy-state='ready']"
CONTACTS_READY = "[data-contacts-page][data-contacts-state='ready']"
DARK = "(() => { window.Telegram.WebApp.colorScheme = 'dark'; })();"
HAPTIC_SPY = """(() => { window.__hap = []; const h = window.Telegram && window.Telegram.WebApp.HapticFeedback; if (!h) return;
  h.impactOccurred = () => window.__hap.push('impact'); h.selectionChanged = () => window.__hap.push('select');
  h.notificationOccurred = (t) => window.__hap.push('n:' + t); })();"""
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")

# Text inset of an element: the smallest left/top of its own non-empty text nodes against the element box.
TEXT_INSET_JS = """el => { const box = el.getBoundingClientRect(); const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let left = Infinity, top = Infinity, n;
  while ((n = w.nextNode())) { if (!n.nodeValue.trim()) continue; const r = document.createRange(); r.selectNodeContents(n);
    for (const x of r.getClientRects()) { if (x.width > 0) { left = Math.min(left, x.left); top = Math.min(top, x.top); } } }
  return {left: left - box.left, top: top - box.top}; }"""
# The card around an element: the first ancestor (or itself) with a background of its own.
CARD_JS = """el => { let c = el; while (c && ['rgba(0, 0, 0, 0)', 'transparent', ''].includes(getComputedStyle(c).backgroundColor))
  c = c.parentElement; return c; }"""
CLIPPED_JS = """el => [el, ...el.querySelectorAll('*')].filter(e => e.innerText && e.innerText.trim() &&
  (e.scrollWidth > e.clientWidth + 1 || getComputedStyle(e).textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth))
  .map(e => e.innerText.trim().slice(0, 30))"""


def _sql(rw, sql, *args):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(sql, args)
        conn.commit()


def _fields(rw, rid, **values):
    """Write request fields the way the bot stores them (parsed_fields JSON)."""
    with closing(sqlite3.connect(rw.path)) as conn:
        raw = conn.execute("SELECT parsed_fields FROM renter_requests WHERE id=?", (rid,)).fetchone()[0]
        data = json.loads(raw or "{}")
        data.update(values)
        conn.execute("UPDATE renter_requests SET parsed_fields=? WHERE id=?", (json.dumps(data), rid))
        conn.commit()


def _lang(rw, rid, lang):
    _sql(rw, "UPDATE renter_requests SET language=? WHERE id=?", lang, rid)


def _phone(phone, scheme="light", **kw):
    p = phone(**kw)
    if scheme == "dark":
        p.page.add_init_script(DARK)
    p.sent = []
    p.page.on("request", lambda req: p.sent.append(req.url) if req.method == "POST" else None)
    return p


def _cell(p, kind, label):
    text = p.page.locator(f"[data-profile-cell='{kind}']").first.inner_text()
    return text.replace(label, "", 1).strip()


def _font_size(p, tok):
    return p.page.evaluate("""t => { const d = document.createElement('div'); d.style.font = 'var(' + t + ')';
        document.body.appendChild(d); const v = getComputedStyle(d).fontSize; d.remove(); return v; }""", tok)


def _state(p, page_sel):
    """The one state block of a screen: its h2, p, svg markup."""
    block = page_sel + " [data-state-block]"
    p.wait(block)
    assert p.count(block) == 1, (page_sel, "one state block")
    return p.page.locator(block).first.evaluate("""b => ({h2: (b.querySelector('h2') || {}).innerText || '',
        p: (b.querySelector('p') || {}).innerText || '', svg: (b.querySelector('svg') || {}).innerHTML || ''})""")


def _home_svg(p):
    return p.page.evaluate("() => { const d = document.createElement('div'); d.innerHTML = TrueNestUI.ICON.home(28);"
                           " return d.querySelector('svg').innerHTML; }")


def _abort(part):
    return lambda r: part in r.request.url and r.request.method == "GET" and (r.abort() or True)


BAD_TOKEN = "000000:not-the-renter-bot"


# ---------------------------------------------------------------- F1 budget in millions (API)

@FIX
def test_f1_profile_budget_reads_in_millions_vi_and_ko(app, rw):
    s = booked(app, rw)
    _fields(rw, s.rid, min_price=12_000_000, max_price=18_000_000)
    vi = profile_ok(app)["profile"]["need"]["budget_text"]
    nums = [int(x) for x in re.findall(r"\d+", vi.replace(".", "").replace(",", ""))]
    assert "12" in re.findall(r"\d+", vi) and "18" in re.findall(r"\d+", vi) and max(nums) < 1000, \
        ("F1: 12M-18M reads '12 ... 18 ...' (millions)", vi)
    _lang(rw, s.rid, "ko")
    ko = profile_ok(app)["profile"]["need"]["budget_text"]
    digits = [int(x) for x in re.findall(r"\d+", ko.replace(",", ""))]
    assert "만" in ko and 1200 in digits and 1800 in digits and max(digits) < 100000, ("F1 ko: 1200만-1800만", ko)


# ---------------------------------------------------------------- F2 slots stay for the page

@FIX
@pytest.mark.parametrize("lang", LANGS)
def test_f2_profile_texts_keep_the_activity_slots_for_the_page(app, rw, lang):
    s = booked(app, rw)
    _lang(rw, s.rid, lang)
    texts = profile_ok(app)["texts"]
    assert "{open}" in texts["profile_requests_sub"] and "{closed}" in texts["profile_requests_sub"], \
        ("F2: slots filled with '—' before the page", texts["profile_requests_sub"])
    assert "{viewings}" in texts["profile_viewings_sub"] and "{answers}" in texts["profile_viewings_sub"], \
        texts["profile_viewings_sub"]


@FIX
def test_f2_profile_rows_show_real_numbers(app, rw, phone):
    booked(app, rw)
    body = profile_ok(app)["profile"]
    p = _phone(phone)
    go(p, "/v2/me/profile", PROFILE_READY)
    req = p.text("[data-profile-row='requests']")
    view = p.text("[data-profile-row='viewings']")
    assert "—" not in req and str(body["requests"]["open"]) in req, ("F2: requests sub", req)
    assert "—" not in view and str(body["viewings"]["viewings"]) in view, ("F2: viewings sub", view)


# ---------------------------------------------------------------- F3 kept tile (owner decision 09/11)

def _kept_count(app, rid):
    status, body = get_kept(app, rid)
    return len((body or {}).get("homes") or []) if status == 200 else 0


@FIX
def test_f3_kept_tile_counts_homes_on_the_kept_page_and_opens_it(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    n = _kept_count(app, s.rid)
    logs = len(profile_ok(app)["profile"]["logs"])
    assert n >= 1 and n != logs, ("harness: kept homes and contact logs differ here", n, logs)
    label = profile_ok(app)["texts"]["profile_cell_kept"]
    p = _phone(phone)
    go(p, "/v2/me/profile", PROFILE_READY)
    assert _cell(p, "kept", label) == str(n), ("F3: homes on the kept page, not the log count", _cell(p, "kept", label))
    p.tap("[data-profile-cell='kept']")
    p.wait("[data-kept-page]")
    assert "/kept/" + s.rid in p.page.url.replace("%3A", ":"), "F3: tap opens the kept page of that request"


@FIX
def test_f3_kept_tile_is_zero_while_nothing_is_kept(app, rw, phone):
    s = booked(app, rw)
    assert _kept_count(app, s.rid) == 0, "harness: open request keeps nothing"
    label = profile_ok(app)["texts"]["profile_cell_kept"]
    p = _phone(phone)
    go(p, "/v2/me/profile", PROFILE_READY)
    assert _cell(p, "kept", label) == "0", ("F3: 0 when none", _cell(p, "kept", label))


# ---------------------------------------------------------------- F4 date and language

@FIX
def test_f4_move_in_month_year_and_language_label(app, rw, phone):
    s = booked(app, rw)
    _fields(rw, s.rid, move_in="2026-12-13")
    texts = profile_ok(app)["texts"]
    p = _phone(phone)
    go(p, "/v2/me/profile", PROFILE_READY)
    move = _cell(p, "move_in", texts["profile_cell_move_in"])
    assert not ISO.search(move) and "2026" in move and "12" in move, ("F4: month/year, not ISO", move)
    lang = _cell(p, "language", texts["profile_cell_language"])
    assert lang != "vi" and lang in ("VI", "Tiếng Việt"), ("F4: upper code or name", lang)


# ---------------------------------------------------------------- F5 inner padding (lane CSS not overridden)

def _inset_ok(p, selector, min_left=8, min_top=4):
    bad = []
    loc = p.page.locator(selector)
    for i in range(loc.count()):
        ins = loc.nth(i).evaluate(TEXT_INSET_JS)
        if ins["left"] < min_left or ins["top"] < min_top:
            bad.append((selector, i, ins))
    return bad


@FIX
@pytest.mark.parametrize("lang", ["vi", "ko"])
def test_f5_profile_rows_and_group_header_have_inner_padding(app, rw, phone, lang):
    s = booked(app, rw)
    _lang(rw, s.rid, lang)
    group = profile_ok(app)["texts"]["profile_group"]
    p = _phone(phone, lang=lang)
    go(p, "/v2/me/profile", PROFILE_READY)
    assert not _inset_ok(p, "[data-profile-row]"), _inset_ok(p, "[data-profile-row]")
    head = p.page.get_by_text(group, exact=True).first
    card = head.evaluate_handle(CARD_JS)
    h, c = head.bounding_box(), card.as_element().bounding_box()
    ins = head.evaluate(TEXT_INSET_JS)
    assert h["x"] + ins["left"] - c["x"] >= 8 and h["y"] + ins["top"] - c["y"] >= 4, ("F5: group header on the card edge",
                                                                                     h, c, ins)
    assert head.evaluate("e => e.scrollHeight <= e.clientHeight + 1 && e.scrollWidth <= e.clientWidth + 1"), \
        ("F5: group header clipped", lang)


@FIX
def test_f5_privacy_rows_have_inner_padding(app, rw, phone):
    booked(app, rw)
    p = _phone(phone)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    assert not _inset_ok(p, "[data-privacy-row]"), _inset_ok(p, "[data-privacy-row]")


# ---------------------------------------------------------------- F6 page header

@FIX
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_f6_privacy_header_uses_the_page_title_style(app, rw, phone, scheme):
    booked(app, rw)
    p = _phone(phone, scheme=scheme)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    h1 = "[data-privacy-page] h1"
    assert p.count(h1) == 1
    want = _font_size(p, "--t-h1")
    got = p.page.locator(h1).first.evaluate("e => getComputedStyle(e).fontSize")
    assert got == want, ("F6: h1 at the --t-h1 size", got, want)
    sub = p.page.locator(h1).first.evaluate("e => { const s = e.nextElementSibling; if (!s) return null;"
                                            " const a = e.getBoundingClientRect(), b = s.getBoundingClientRect();"
                                            " return {h1: a.bottom, sub: b.top, left: a.left}; }")
    assert sub and sub["sub"] >= sub["h1"] - 0.5, ("F6: sub under the title, not overlapping", sub)
    assert sub["left"] >= 15, ("F6: header inside the 16 px gutter", sub)
    assert p.page.locator(h1).first.evaluate("e => getComputedStyle(e).color") == token(p, "--c-text", "color")


# ---------------------------------------------------------------- F7 kept rows on privacy

@FIX
def test_f7_privacy_kept_rows_blocks_header_until_and_spacing(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    kept = me_ok(app)["privacy"]["kept"]
    homes = kept["homes"]
    texts = me_ok(app)["texts"]
    until = texts.get("keep_until") or schedule_texts(app, "vi")["keep_until"]
    p = _phone(phone)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    p.wait("[data-privacy-kept] [data-kept-home]")
    rows = p.page.locator("[data-privacy-kept] [data-kept-home]")
    for i, home in enumerate(homes):
        text = rows.nth(i).inner_text()
        for a, b in ((home["title"], home["price_text"]), (home["price_text"], home["area_label"])):
            assert (a + b) not in text, ("F7: words glued", text)
    header = p.page.evaluate("""() => [...document.querySelectorAll('[data-privacy-kept] *')]
        .filter(e => !e.closest('[data-kept-home]') && !e.closest('[data-keep-choice]') && e.children.length === 0)
        .map(e => e.innerText.trim()).filter(Boolean)""")
    assert any(str(len(homes)) in x and re.search(r"[^\d\s·]", x) for x in header), ("F7: 'kept homes · N' header", header)
    section = p.text("[data-privacy-kept]")
    prefix = until.split("{date}")[0].strip()
    assert prefix and prefix in section and "2026" in section, ("F7: 'Lưu tới {date}' line", prefix, section[-120:])
    gap = p.page.evaluate("""() => { const b = [...document.querySelectorAll('[data-keep-choice]')].pop();
        const n = document.querySelector('[data-privacy-private]'); if (!b || !n) return null;
        return n.getBoundingClientRect().top - b.getBoundingClientRect().bottom; }""")
    assert gap is not None and gap >= 8, ("F7: keep buttons glued to the next group", gap)


# ---------------------------------------------------------------- F8 privacy four states

@FIX
@pytest.mark.parametrize("state", ["loading", "empty", "error", "expired"])
def test_f8_privacy_four_states(app, rw, phone, state):
    kw = {}
    if state != "empty":
        rw.scene()
    if state == "loading":
        kw["hook"] = lambda r: "/api/renter/me" in r.request.url
    if state == "error":
        kw["hook"] = _abort("/api/renter/me")
    if state == "expired":
        kw["token"] = BAD_TOKEN
    p = _phone(phone, **kw)
    page = f"[data-privacy-page][data-privacy-state='{state}']"
    go(p, "/v2/me/privacy", page)
    if state == "loading":
        assert p.count(page + " [data-skeleton]") >= 1, "F8: skeleton while loading"
        return
    st = _state(p, page)
    assert st["svg"] and st["h2"].strip() and st["p"].strip() and st["h2"].strip() != st["p"].strip(), ("F8", st)
    want = {"empty": None, "error": "[data-retry]", "expired": "[data-open-bot]"}[state]
    if want:
        assert p.visible(page + " [data-state-block] " + want), ("F8", want)
    if state == "empty":
        t = me_ok(app)["texts"]
        assert st["h2"].strip() == t["hub_empty_title"].strip() and st["p"].strip() == t["hub_empty_body"].strip()


# ---------------------------------------------------------------- F9 title != body, F10 icons

SCREENS = {"kept": ("/v2/kept/r-x", "[data-kept-page]", "/api/renter/kept/"),
           "contacts": ("/v2/contacts/r-x", "[data-contacts-page]", "/api/renter/contacts/"),
           "profile": ("/v2/me/profile", "[data-profile-page]", "/api/renter/profile"),
           "privacy": ("/v2/me/privacy", "[data-privacy-page]", "/api/renter/me")}


def _bad_state(phone, screen, state):
    """The world must exist already (rw.scene() once per test)."""
    path, page, api = SCREENS[screen]
    p = _phone(phone, **({"hook": _abort(api)} if state == "error" else {"token": BAD_TOKEN}))
    p.page.goto(p.base + path, wait_until="domcontentloaded")
    return p, _state(p, page)


F9_CASES = [pytest.param("kept", "error", marks=FIX), pytest.param("kept", "expired", marks=FIX),
            pytest.param("profile", "error", marks=FIX), pytest.param("profile", "expired", marks=FIX),
            pytest.param("contacts", "error"), pytest.param("contacts", "expired")]


@pytest.mark.parametrize("screen,state", F9_CASES)
def test_f9_state_title_is_not_the_body(app, rw, phone, screen, state):
    rw.scene()
    p, st = _bad_state(phone, screen, state)
    assert st["h2"].strip() and st["p"].strip(), ("F9: both have words", st)
    assert st["h2"].strip() != st["p"].strip(), ("F9: title printed again as body", st["h2"])


@pytest.mark.parametrize("screen", [pytest.param("contacts", marks=FIX), pytest.param("kept", marks=FIX),
                                    pytest.param("privacy", marks=FIX), "profile"])
def test_f10_error_lock_and_home_icons_differ(app, rw, phone, screen):
    rw.scene()
    p, err = _bad_state(phone, screen, "error")
    home = _home_svg(p)
    p.close()                      # one sync Playwright at a time
    q, exp = _bad_state(phone, screen, "expired")
    assert err["svg"] and exp["svg"], ("F10: icons present", screen)
    assert err["svg"] != exp["svg"], ("F10: error icon == session icon", screen)
    assert home not in (err["svg"], exp["svg"]), ("F10: home icon on a state block", screen)


# ---------------------------------------------------------------- F11 contacts head

def _count_label(p):
    return p.page.locator("[data-contacts-count]").first.evaluate("e => e.parentElement.innerText")


@FIX
def test_f11_contacts_count_carries_its_label_and_the_number_card_is_apart(app, rw, phone):
    s = booked(app, rw)
    label = schedule_texts(app, "vi")["contacts_count"]
    own = schedule_texts(app, "vi")["contacts_own_number"]
    body = contacts_ok(app, s.rid)
    p = _phone(phone)
    go(p, "/v2/contacts/" + s.rid, CONTACTS_READY)
    assert p.text("[data-contacts-count]").strip() == str(body["count"])
    assert label.strip() in _count_label(p), ("F11: number with 'brokers received your contact'", _count_label(p))
    card = p.page.locator("[data-contacts-phone]").first.evaluate_handle(CARD_JS).as_element()
    assert card.evaluate("c => !c.querySelector('[data-contacts-count]')"), "F11: number card apart from the count"
    assert own.strip() in card.inner_text() and body["contact"].replace(" ", "") in card.inner_text().replace(" ", "")
    assert card.evaluate("""c => [...c.querySelectorAll('*')].some(e => { const r = e.getBoundingClientRect();
        return r.width >= 28 && Math.abs(r.width - r.height) < 2 &&
        parseFloat(getComputedStyle(e).borderTopLeftRadius) >= r.width / 2 - 1; })"""), "F11: avatar in the number card"


@FIX
def test_f11_closed_request_shows_the_label_not_a_lone_number(app, rw, phone):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    label = schedule_texts(app, "vi")["contacts_count"]
    p = _phone(phone)
    go(p, "/v2/contacts/" + s.rid, CONTACTS_READY)
    assert p.count("[data-contacts-phone]") == 0
    assert label.strip() in _count_label(p), ("F11: lone number without its label", _count_label(p))


# ---------------------------------------------------------------- small

def _closed_privacy(app, rw, phone, **kw):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    p = _phone(phone, **kw)
    p.page.add_init_script(HAPTIC_SPY)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    p.wait("[data-keep-choice='keep']")
    return s, p


@FIX
def test_small_privacy_keep_choice_haptics_and_one_post_while_saving(app, rw, phone):
    s, p = _closed_privacy(app, rw, phone)
    p.page.evaluate("() => { const b = document.querySelector(\"[data-keep-choice='keep']\"); b.click(); b.click(); }")
    p.page.wait_for_timeout(500)
    posts = [u for u in p.sent if "/api/renter/kept/" in u]
    assert len(posts) == 1, ("small: lock while saving", len(posts))
    hap = p.page.evaluate("() => window.__hap")
    assert "impact" in hap and "n:success" in hap, ("small: tap + success haptics", hap)


@FIX
def test_small_privacy_keep_choice_401_shows_the_session_state(app, rw, phone):
    hook = (lambda r: r.request.method == "POST" and "/api/renter/kept/" in r.request.url and
            (r.fulfill(status=401, body='{"error":"auth"}', content_type="application/json") or True))
    s, p = _closed_privacy(app, rw, phone, hook=hook)
    p.tap("[data-keep-choice='keep']")
    p.wait("[data-privacy-page] [data-open-bot]")
    assert "n:error" in p.page.evaluate("() => window.__hap"), "small: error haptic"


@FIX
def test_small_dead_route_privacy_old_is_gone():
    text = (V2 / "pages-me.js").read_text(encoding="utf-8")
    assert "/me/privacy-old" not in text, "small: dead route still registered"


@FIX
@pytest.mark.parametrize("lang", ["vi", "ru"])
def test_small_never_row_wraps_without_ellipsis(app, rw, phone, lang):
    s = booked(app, rw)
    _lang(rw, s.rid, lang)
    p = _phone(phone, lang=lang)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    cut = p.page.locator("[data-privacy-row='never']").first.evaluate(CLIPPED_JS)
    assert cut == [], ("small: 'brokers never see' cut", cut)


def _accent_tile(p, row_sel):
    accents = accent_backgrounds(p)
    loc = p.page.locator(row_sel)
    missing = []
    for i in range(loc.count()):
        bgs = loc.nth(i).evaluate("r => [...r.querySelectorAll('*')].filter(e => e.querySelector('svg'))"
                                  ".map(e => getComputedStyle(e).backgroundColor)")
        if not any(b in accents for b in bgs):
            missing.append(i)
    return missing


@FIX
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_small_profile_icon_tiles_red_delete_note_green_pets(app, rw, phone, scheme):
    s = booked(app, rw)
    _fields(rw, s.rid, pets="allowed")
    assert profile_ok(app)["profile"]["need"]["pets"] is True, "harness: pets allowed"
    pets = profile_ok(app)["texts"]["profile_pets"]
    p = _phone(phone, scheme=scheme)
    go(p, "/v2/me/profile", PROFILE_READY)
    assert _accent_tile(p, "[data-profile-row]") == [], "small: accent icon tile on every profile row"
    bg = p.page.locator("[data-profile-delete-note]").first.evaluate("e => getComputedStyle(e).backgroundColor")
    assert bg == token(p, "--c-bad-soft"), ("small: delete note is the red soft callout", bg)
    chip = p.page.locator("[data-profile-chips] [data-chip]", has_text=pets).first
    greens = {token(p, "--acc-green-soft"), token(p, "--c-good-soft")} - {""}
    assert chip.evaluate("e => getComputedStyle(e).backgroundColor") in greens, ("small: pets chip green", pets)


@FIX
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_small_privacy_row_icons_and_private_group_header(app, rw, phone, scheme):
    booked(app, rw)
    head = me_ok(app)["texts"]["privacy_group_private"]
    p = _phone(phone, scheme=scheme)
    go(p, "/v2/me/privacy", PRIVACY_READY)
    assert _accent_tile(p, "[data-privacy-row]") == [], "small: accent icon tile on every privacy row"
    assert p.page.get_by_text(head, exact=True).count() >= 1, ("small: group header 'Riêng tư'", head)
