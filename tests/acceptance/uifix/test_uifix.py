"""UIFIX acceptance (round 0, written by Claude; rule R21: Codex must not edit it).

Spec: _task_uifix.md next to this file. Copy this file to tests/acceptance/uifix/ before round 1.
Real path: the real single page app in headless Chromium (390 x 844) against the real
webapp/server.py, stub Telegram.WebApp, no network, temp DB (harness of tests/acceptance/multi).
Tests check behavior (geometry, DOM identity, focus, calls), not whole sentences.
"""
import os
import pathlib
import re
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uifix_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))

import db  # noqa: E402
from mt_harness import CAP, Harness, Mini, VIEW, wait_until  # noqa: E402

pytest.importorskip("playwright.sync_api")
V2 = ROOT / "webapp" / "static" / "v2"
TEXT_INPUTS = 'input[type="text"], input[type="tel"], input:not([type])'


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker, **kw):
        m = Mini(h, broker, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _setup(h, uid=7401, n=6):
    me = h.broker(uid)
    return me, h.listings(me, n), h.client(me)


# ------------------------------------------------------------------ helpers
def mark(m):
    """Tag every card node so a rebuilt node (no tag) can be detected."""
    m.page.evaluate("""() => {
      const v = document.querySelector('.view:not([hidden])');
      v.querySelectorAll('.tn-list').forEach(n => n.__m = 1);
      v.querySelectorAll('.tn-lc').forEach(c => { c.__m = 1;
        c.querySelectorAll('*').forEach(n => { n.__m = 1; }); });
    }""")


def unmarked_outside(m, lid):
    """Count nodes inside cards other than lid that are not the tagged originals."""
    return m.page.evaluate("""(lid) => {
      const v = document.querySelector('.view:not([hidden])');
      let bad = 0, cards = 0;
      v.querySelectorAll('.tn-lc').forEach(c => {
        if (c.getAttribute('data-id') === String(lid)) return;
        cards++; if (!c.__m) bad++;
        c.querySelectorAll('*').forEach(n => { if (!n.__m) bad++; });
      });
      return {bad, cards};
    }""", lid)


def ring(m, lid):
    return m.page.locator(f'{VIEW} [data-pick="{lid}"]').first


def box(loc):
    b = loc.bounding_box()
    assert b, "element has no box"
    return b


def bar(m):
    return m.page.evaluate("""() => {
      const v = document.querySelector('.view:not([hidden])');
      const b = v && v.querySelector('.actionbar');
      if (!b) return {exists: false, visible: false};
      const cs = getComputedStyle(b), r = b.getBoundingClientRect();
      const vis = cs.display !== 'none' && cs.visibility !== 'hidden' && !b.hidden && r.height > 0 &&
        r.top < innerHeight && parseFloat(cs.opacity) > 0;
      return {exists: true, visible: vis, h: r.height, top: r.top, bottom: r.bottom, left: r.left, right: r.right,
              pad: parseFloat(getComputedStyle(v).paddingBottom), vh: innerHeight,
              padx: parseFloat(cs.paddingLeft)};
    }""")


def start_sampler(m):
    m.page.evaluate("""() => {
      const vis = () => { const v = document.querySelector('.view:not([hidden])');
        const b = v && v.querySelector('.actionbar'); if (!b) return false;
        const cs = getComputedStyle(b), r = b.getBoundingClientRect();
        return cs.display !== 'none' && cs.visibility !== 'hidden' && !b.hidden && r.height > 0 && r.top < innerHeight && parseFloat(cs.opacity) > 0; };
      const s = window.__samp = {on: true, seen: []};
      (function loop() { if (!s.on) return; s.seen.push(vis()); requestAnimationFrame(loop); })();
    }""")


def stop_sampler(m):
    return m.page.evaluate("() => { window.__samp.on = false; return window.__samp.seen; }")


def blur_active(m):
    m.page.evaluate("() => document.activeElement && document.activeElement.blur()")
    m.settle(250)


def focus(m, loc):
    loc.focus()
    m.settle(250)


def text_inputs(m):
    loc = m.page.locator(f"{VIEW} {TEXT_INPUTS}")
    assert loc.count() >= 2, f"form needs two text inputs, found {loc.count()}"
    return loc


# ================================================================== 1. selection ring
def test_ring_small_dot_in_photo_corner(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:1])
    lid = ids[1]
    r = ring(m, lid)
    r.scroll_into_view_if_needed()
    rb = box(r)
    assert rb["width"] >= 43.5 and rb["height"] >= 43.5, f"touch area must stay 44px: {rb}"
    ph = box(m.page.locator(f'{VIEW} .tn-lc[data-id="{lid}"] .tn-ph').first)
    cx, cy = rb["x"] + rb["width"] / 2, rb["y"] + rb["height"] / 2
    assert ph["x"] <= cx <= ph["x"] + ph["width"] and ph["y"] <= cy <= ph["y"] + ph["height"], \
        f"ring centre {cx, cy} must sit on the photo {ph}"
    assert cx > ph["x"] + ph["width"] / 2 and cy < ph["y"] + ph["height"] / 2, \
        f"ring must be in the top-right corner of the photo {ph}, centre {cx, cy}"
    assert m.count(f'[data-pick="{lid}"] .tn-select-ring__dot') == 1, "ring needs a .tn-select-ring__dot child"
    dot = m.page.locator(f'{VIEW} [data-pick="{lid}"] .tn-select-ring__dot').first
    dbox = box(dot)
    assert 24 <= dbox["width"] <= 32 and 24 <= dbox["height"] <= 32, f"visible dot ~28px: {dbox}"
    assert r.evaluate("e => e.textContent.indexOf('\\u2713') < 0"), "no check-mark character; use an icon"


def test_ring_states_use_tokens(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:1])
    off, on = ids[1], ids[0]

    def css(lid):
        assert m.count(f'[data-pick="{lid}"] .tn-select-ring__dot') == 1, "ring needs a .tn-select-ring__dot child"
        return m.page.locator(f'{VIEW} [data-pick="{lid}"] .tn-select-ring__dot').first.evaluate(
            "e => { const s = getComputedStyle(e); return {bg: s.backgroundColor, svg: e.querySelectorAll('svg').length}; }")
    primary = m.page.evaluate("""() => { const p = document.createElement('i'); p.style.background = 'var(--c-primary)';
      document.body.appendChild(p); const c = getComputedStyle(p).backgroundColor; p.remove(); return c; }""")
    c_on, c_off = css(on), css(off)
    assert c_on["bg"] == primary, f"ticked dot must be the primary token {primary}: {c_on}"
    assert c_on["svg"] >= 1, "ticked dot shows an icon (svg)"
    assert c_off["svg"] == 0, "unticked dot is an empty circle"
    nums = [float(x) for x in re.findall(r"[\d.]+", c_off["bg"])]
    assert len(nums) == 4 and 0 < nums[3] < 1, f"unticked dot background must be semi-transparent: {c_off['bg']}"


def test_ring_rules_have_no_hex():
    css = (V2 / "app2.css").read_text(encoding="utf-8")
    rules = re.findall(r"[^{}]*tn-select-ring[^{}]*\{[^}]*\}", css)
    assert rules, "tn-select-ring rules not found in app2.css"
    for rule in rules:
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", rule), f"hex colour in {rule!r}; use tokens"


def test_unsendable_ring_dim_and_inert(h, mini):
    me, ids, _ = _setup(h, n=2)
    rented = h.listing(me, "RENTED")
    h.set_status(rented, "rented")
    m = mini(me)
    m.open("/listings")
    m.tap_text("Chọn để gửi", "select mode")
    m.wait(f'[data-pick="{rented}"]', "ring on the rented card")
    r = ring(m, rented)
    assert r.get_attribute("aria-disabled") == "true"
    assert float(r.evaluate("e => getComputedStyle(e).opacity")) < 1, "unsendable ring must look dim"
    card = box(m.page.locator(f'{VIEW} .tn-lc[data-id="{rented}"]').first)
    m.page.mouse.click(card["x"] + card["width"] / 2, card["y"] + card["height"] / 2)
    m.settle()
    assert str(rented) not in m.pressed(), "tapping an unsendable card must not select it"
    assert m.path().endswith("/listings"), f"must not open the detail either: {m.path()}"


# ================================================================== 2. tapping a card selects it
def test_tap_anywhere_on_card_toggles_without_opening(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.tap_text("Chọn để gửi", "select mode")
    m.wait(f'[data-pick="{ids[0]}"]', "rings")
    link = m.page.locator(f'{VIEW} .tn-lc[data-id="{ids[0]}"] .tn-lc__link').first
    link.scroll_into_view_if_needed()
    link.click()
    m.settle()
    assert m.path().endswith("/listings"), f"tap on the title must not open the detail: {m.path()}"
    assert m.pressed() == [str(ids[0])], f"tap on the title must select the card: {m.pressed()}"
    link.click()
    m.settle()
    assert m.pressed() == [], "second tap unselects"
    book = m.page.locator(f'{VIEW} .tn-lc[data-id="{ids[1]}"] [data-act="book"]').first
    book.scroll_into_view_if_needed()
    book.click()
    m.settle()
    assert m.page.locator(".scrim").count() == 0, "a card action button must not run in select mode (no sheet)"
    assert m.pressed() == [str(ids[1])], f"tap on an action button selects the card instead: {m.pressed()}"
    card = box(m.page.locator(f'{VIEW} .tn-lc[data-id="{ids[2]}"]').first)
    m.page.mouse.click(card["x"] + card["width"] - 6, card["y"] + card["height"] - 6)
    m.settle()
    assert str(ids[2]) in m.pressed() and m.path().endswith("/listings"), f"card corner tap selects: {m.pressed()}"


# ================================================================== 3. no rebuild on pick
def test_pick_updates_only_that_card(h, mini):
    me, ids, _ = _setup(h, n=8)
    m = mini(me)
    m.open("/listings")
    m.tap_text("Chọn để gửi", "select mode")
    m.wait(f'[data-pick="{ids[3]}"]', "rings")
    r = ring(m, ids[3])
    r.evaluate("e => e.scrollIntoView({block: 'center'})")
    m.settle(100)
    y0 = m.page.evaluate("() => window.pageYOffset")
    assert y0 > 0, "page must be scrolled for this check (fixture)"
    mark(m)
    r.click()
    m.settle()
    assert m.pressed() == [str(ids[3])]
    res = unmarked_outside(m, ids[3])
    assert res["cards"] >= 7 and res["bad"] == 0, f"other cards were rebuilt ({res['bad']} new nodes): photos would reload"
    assert abs(m.page.evaluate("() => window.pageYOffset") - y0) <= 1, "scroll position must not move"
    assert "Đã chọn 1/" in m.text(), "count line updates"
    mb = m.main_button()
    assert mb and "1" in mb["text"] and not mb["disabled"], f"Tiếp (1) expected: {mb}"
    ring(m, ids[3]).click()
    m.settle()
    res = unmarked_outside(m, ids[3])
    assert res["bad"] == 0, "unticking must not rebuild other cards either"
    assert m.pressed() == [] and "Đã chọn 0/" in m.text()
    mb = m.main_button()
    assert mb and mb["disabled"], "Tiếp disabled at 0"


def test_pick_at_cap_refused_without_rebuild(h, mini):
    me, ids, _ = _setup(h, n=CAP + 2)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:CAP])
    assert len(m.pressed()) == CAP
    mark(m)
    m.tap(f'[data-pick="{ids[CAP]}"]', "past the cap")
    assert len(m.pressed()) == CAP and str(ids[CAP]) not in m.pressed()
    assert m.toast(), "cap notice"
    assert unmarked_outside(m, ids[CAP])["bad"] == 0, "a refused pick must not rebuild the list"
    m.tap(f'[data-pick="{ids[0]}"]', "untick one")
    m.tap(f'[data-pick="{ids[CAP]}"]', "now the extra one fits")
    assert str(ids[CAP]) in m.pressed() and len(m.pressed()) == CAP
    assert f"Đã chọn {CAP}/{CAP}" in m.text()


def test_card_share_button_in_select_mode_keeps_dom(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:1])
    mark(m)
    m.tap(f'.tn-lc[data-id="{ids[2]}"] [data-act="share"]', "card share in select mode")
    assert str(ids[2]) in m.pressed()
    assert unmarked_outside(m, ids[2])["bad"] == 0


def test_more_while_selecting_keeps_selection(h, mini):
    me = h.broker(7402)
    ids = h.listings(me, 103)
    m = mini(me)
    m.open("/listings")
    m.board_select([ids[-1], ids[-2]])   # newest two are on the first page
    before = m.pressed()
    assert len(before) == 2
    m.tap("[data-more]", "Xem thêm")
    assert wait_until(lambda: m.count(".tn-lc") > 100), "more cards must load"
    assert m.pressed() == before, f"selection must survive Xem thêm: {m.pressed()} vs {before}"
    assert "Đã chọn 2/" in m.text()


# ================================================================== 5. visible Huỷ
def _state(m):
    visible_start = m.page.locator(f"{VIEW}").get_by_text("Chọn để gửi").filter(visible=True).count()
    return {"pressed": m.pressed(), "picks": len(m.picks()), "main": m.main_button(),
            "start_buttons": visible_start}


def test_cancel_button_exits_like_back(h, mini):
    me, ids, _ = _setup(h)
    m = mini(me)
    m.open("/listings")
    idle = _state(m)
    assert idle["start_buttons"] == 1 and idle["picks"] == 0
    m.tap_text("Chọn để gửi", "enter")
    assert _state(m)["start_buttons"] == 0, "Chọn để gửi must not show in select mode"
    head = m.page.locator(f"{VIEW} .tn-select-head [data-select-cancel]")
    assert head.count() == 1, "the count line needs a Huỷ button"
    assert head.first.inner_text().strip().startswith("Huỷ")
    hb, cb = box(m.page.locator(f"{VIEW} .tn-select-head").first), box(head.first)
    assert cb["x"] + cb["width"] / 2 > hb["x"] + hb["width"] / 2, "Huỷ sits on the right of the count line"
    assert m.page.locator(".actionbar [data-select-cancel], .crumb[data-select-cancel]").count() == 0, \
        "Huỷ is a content button, not in the bottom bar"
    m.tap(f'[data-pick="{ids[0]}"]', "tick")
    m.tap(f'[data-pick="{ids[1]}"]', "tick")
    assert m.main_button() is not None
    m.tap("[data-select-cancel]", "Huỷ")
    after_cancel = _state(m)
    assert after_cancel == idle, f"Huỷ must return to the idle board: {after_cancel} vs {idle}"
    assert m.path().endswith("/listings")
    m.tap_text("Chọn để gửi", "enter again")
    assert m.pressed() == [] and "Đã chọn 0/" in m.text(), "selection was cleared"
    m.tap(f'[data-pick="{ids[2]}"]', "tick")
    m.back()
    assert _state(m) == after_cancel, "BackButton and Huỷ must end in the same state"
    assert m.path().endswith("/listings")


# ================================================================== 4. swipe
SWIPE_JS = """(() => {
  const VER = '%s';
  const cmp = (a, b) => { const x = a.split('.').map(Number), y = b.split('.').map(Number);
    for (let i = 0; i < 3; i++) { const d = (x[i] || 0) - (y[i] || 0); if (d) return d; } return 0; };
  window.__sw = {dis: 0, en: 0};
  if (VER === 'none') { delete window.Telegram; return; }
  const t = window.Telegram.WebApp;
  t.version = VER; t.isVersionAtLeast = v => cmp(VER, v) >= 0;
  t.disableVerticalSwipes = () => { window.__sw.dis++; };
  t.enableVerticalSwipes = () => { window.__sw.en++; };
})();"""


def _swipe_mini(h, mini, ver):
    me = h.broker(7403)
    h.listings(me, 2)
    m = mini(me)
    m.page.add_init_script(SWIPE_JS % ver)
    m.open("/listings")
    return m


def sw(m):
    return m.page.evaluate("() => window.__sw")


@pytest.mark.parametrize("ver", ["7.7", "8.0"])
def test_swipes_disabled_once_at_start(h, mini, ver):
    m = _swipe_mini(h, mini, ver)
    assert sw(m)["dis"] == 1, f"disableVerticalSwipes must be called once at start on {ver}: {sw(m)}"
    assert sw(m)["en"] == 0


@pytest.mark.parametrize("ver", ["7.6", "6.9", "none"])
def test_swipes_untouched_below_77_or_outside_telegram(h, mini, ver):
    m = _swipe_mini(h, mini, ver)
    assert sw(m) == {"dis": 0, "en": 0}, f"nothing may be called on {ver}: {sw(m)}"


def test_sheet_open_close_never_reenables_swipes(h, mini):
    m = _swipe_mini(h, mini, "8.0")
    assert sw(m)["dis"] == 1, "precondition: disabled at start"
    m.tap("#filter-btn", "open filter sheet")
    m.page.locator('.sheet [aria-label="Đóng"]').first.click()
    m.settle()
    assert m.page.locator(".scrim").count() == 0, "sheet closed (fixture)"
    assert sw(m)["en"] == 0, f"enableVerticalSwipes must never be called: {sw(m)}"


def test_root_scroller_has_no_overscroll(h, mini):
    me = h.broker(7404)
    m = mini(me)
    m.open("/")
    val = m.page.evaluate("() => getComputedStyle(document.documentElement).overscrollBehaviorY")
    assert val == "none", f"html overscroll-behavior-y must be none, got {val!r}"


def test_no_enable_vertical_swipes_in_source():
    hits = [p.name for p in V2.glob("*.js") if "enableVerticalSwipes" in p.read_text(encoding="utf-8")
            and p.name != "platform.js"]
    assert not hits, f"only platform.js may touch the Telegram swipe API: {hits}"
    src = (V2 / "platform.js").read_text(encoding="utf-8")
    assert not re.search(r"\.enableVerticalSwipes\s*\(", src), "platform.js must not call enableVerticalSwipes"


# ================================================================== 6. action bar
def test_bar_pinned_full_width_one_button(h, mini):
    me = h.broker(7405)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    b = bar(m)
    assert b["visible"] and abs(b["bottom"] - b["vh"]) <= 1, f"bar pinned to the bottom: {b}"
    btns = m.page.locator(f"{VIEW} .actionbar__btn")
    assert btns.count() == 1
    bb = box(btns.first)
    assert bb["width"] >= (b["right"] - b["left"]) - 2 * b["padx"] - 1.5, \
        f"one button must fill the bar minus margins: button {bb['width']} bar {b['right'] - b['left']} pad {b['padx']}"


def test_bar_two_buttons_share_width(h, mini):
    me, ids, cid = _setup(h, n=2)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:1])
    m.press_main("Tiếp", expect=r"^Tiếp")
    m.choose_client(cid)
    m.wait("[data-review]", "review screen")
    btns = m.page.locator(f"{VIEW} .actionbar__btn")
    assert btns.count() == 2
    a, c = box(btns.nth(0)), box(btns.nth(1))
    assert abs(a["width"] - c["width"]) <= 1.5, f"two buttons share the width equally: {a['width']} vs {c['width']}"
    b = bar(m)
    assert a["width"] + c["width"] >= (b["right"] - b["left"]) - 2 * b["padx"] - 20, "the two buttons fill the bar"


def test_bar_hides_while_text_field_focused(h, mini):
    me = h.broker(7406)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    shown = bar(m)
    assert shown["visible"] and shown["pad"] >= shown["h"] - 1, f"content leaves room for the bar: {shown}"
    focus(m, text_inputs(m).nth(0))
    hid = bar(m)
    assert not hid["visible"], f"bar must hide while a text field has focus: {hid}"
    assert hid["pad"] <= shown["pad"] - shown["h"] + 2, f"no spare blank space while hidden: {hid['pad']} vs {shown}"
    blur_active(m)
    back = bar(m)
    assert back["visible"] and back["pad"] >= back["h"] - 1, f"bar returns after blur: {back}"


def test_bar_does_not_flash_between_two_fields(h, mini):
    me = h.broker(7407)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    ins = text_inputs(m)
    focus(m, ins.nth(0))
    assert not bar(m)["visible"], "precondition: hidden while focused"
    start_sampler(m)
    ins.nth(1).focus()
    m.page.wait_for_timeout(400)
    seen = stop_sampler(m)
    assert len(seen) >= 5, "sampler must have run (fixture)"
    assert not any(seen), "the bar must never be painted while moving between fields"
    assert not bar(m)["visible"]


def test_bar_stays_for_select_checkbox_radio(h, mini):
    me = h.broker(7408)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
      v.insertAdjacentHTML('beforeend', '<select id="t-sel"><option>a</option></select><input id="t-cb" type="checkbox"><input id="t-rd" type="radio">'); }""")
    for sel in ("#t-sel", "#t-cb", "#t-rd"):
        focus(m, m.page.locator(sel))
        assert bar(m)["visible"], f"{sel} focus must not hide the bar"
    focus(m, text_inputs(m).nth(0))
    assert not bar(m)["visible"]
    focus(m, m.page.locator("#t-cb"))
    assert bar(m)["visible"], "moving focus from a text field to a checkbox shows the bar"


def test_bar_hides_for_textarea_number_email_search(h, mini):
    me = h.broker(7409)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
      v.insertAdjacentHTML('beforeend', '<textarea id="t-ta"></textarea><input id="t-nu" type="number"><input id="t-em" type="email"><input id="t-se" type="search">'); }""")
    for sel in ("#t-ta", "#t-nu", "#t-em", "#t-se"):
        focus(m, m.page.locator(sel))
        assert not bar(m)["visible"], f"{sel} is a text-entry control: bar must hide"
        blur_active(m)
        assert bar(m)["visible"]


def test_focus_then_navigate_new_screen_bar_not_hidden(h, mini):
    me = h.broker(7410)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    focus(m, text_inputs(m).nth(0))
    assert not bar(m)["visible"]
    m.page.evaluate("() => window.TrueNestApp.go('/clients/new')")
    m.wait(".actionbar__btn--main", "Lưu khách button", visible=False)
    m.settle(400)
    assert m.path().endswith("/clients/new"), m.path()
    assert bar(m)["visible"], "the new screen's bar must show; stale focus state must not hide it"
    m.back()
    m.settle(300)
    assert m.path().endswith("/profile/edit")
    assert bar(m)["visible"], "returning shows the old screen's bar again (its field is no longer focused)"


def test_save_works_after_keyboard_closed(h, mini):
    me = h.broker(7411)
    m = mini(me)
    m.open("/profile/edit")
    m.wait(".actionbar__btn--main", "Lưu button")
    name = text_inputs(m).nth(0)
    name.fill("Moi Gioi UIFIX")
    m.settle(250)
    assert not bar(m)["visible"]
    blur_active(m)
    assert bar(m)["visible"]
    m.press_main("save")
    assert wait_until(lambda: (db.get_broker(me) or {}).get("display_name") == "Moi Gioi UIFIX"), \
        f"typed name must be saved: {(db.get_broker(me) or {}).get('display_name')!r}"


def test_legacy_focusin_scroll_removed_from_forms():
    src = (V2 / "forms.js").read_text(encoding="utf-8")
    assert not re.search(r"addEventListener\(\s*['\"]focusin['\"]", src), \
        "forms.js focusin scroll-away-from-bar code is dead once the bar hides; remove it"
