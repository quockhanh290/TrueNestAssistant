"""UIPOLISH2 acceptance (written by Claude; rule R21: Codex must not edit it).

Spec: .coord/uipolish2/_task_uipolish2.md. Base: main (aaea554).
Real path: the real single page app in headless Chromium (390 x 844) against the real
webapp/server.py, stub Telegram.WebApp, temp DB (harness of tests/acceptance/multi).
Everything is measured on behaviour, computed style and DOM roles, never on whole sentences.

Four items (UI review 30/10, items 1-4):
  1. test_delete_*   Sua hoa hong: "Xoa deal" is a danger button and asks first (showConfirm).
  2. test_form_*     Sua hoa hong: inputs look exactly like the ones of Ghi nhan hoa hong.
  3. test_post_*     Bai dang hien gi: Dia chi is choose-one (radio), Hien thi is choose-many
                     (checkbox); one mark per kind, no emoji, state readable by role and by style.
  4. test_session_*  Het phien: one shared "open it again" sentence on every screen; the technical
                     ?demo=1 sentence only when the server runs in dev mode.

Guard tests (green on main on purpose, kept so a fix cannot regress them):
  test_delete_asks_before_any_request, test_delete_cancel_keeps_deal,
  test_post_settings_still_persist.
"""
import os
import pathlib
import re
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish2_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "geo/locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))

import db  # noqa: E402
from mt_harness import Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker):
        m = Mini(h, broker)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def seed(h, uid=7801):
    me = h.broker(uid)
    ids = h.listings(me, 2)
    cid = h.client(me)
    db.create_deal(me, client_id=cid, client_name="Lan", listing_id=ids[0], commission_vnd=5000000)
    deal = db.list_deals(me)[0]
    return me, str(deal["id"])


def load(m, path, wait_sel=None):
    m.open(path)
    try:
        m.page.wait_for_function(
            "() => !document.querySelector('.view:not([hidden]) [aria-label=\"Đang tải\"]')", timeout=4000)
    except Exception:  # noqa: BLE001
        pass
    if wait_sel:
        m.wait(wait_sel, "screen content")
    m.settle(300)


# ------------------------------------------------------------------ 1. delete button
PROBE_JS = r"""(prop) => {
  const p = document.createElement('span'); p.style.color = 'var(--c-bad)'; document.body.appendChild(p);
  const c = getComputedStyle(p).color; p.remove(); return c; }"""


def test_delete_is_danger_style(h, mini):
    me, deal = seed(h)
    m = mini(me)
    load(m, "/deals/" + deal, "[data-delete]")
    got = m.page.eval_on_selector(VIEW + " [data-delete]", "e => getComputedStyle(e).color")
    bad = m.page.evaluate(PROBE_JS, "")
    assert got == bad, f"Xoa deal text colour {got} is not the palette destructive colour {bad}"
    soft = m.page.evaluate("""() => { const p = document.createElement('a'); p.className = 'tn-btn tn-btn--soft';
      document.body.appendChild(p); const c = getComputedStyle(p).backgroundColor; p.remove(); return c; }""")
    bg = m.page.eval_on_selector(VIEW + " [data-delete]", "e => getComputedStyle(e).backgroundColor")
    assert bg != soft, "Xoa deal still has the neutral soft-button background"


def _cancel_requests(m):
    reqs = []
    m.page.on("request", lambda r: reqs.append((r.method, r.url)) if "/cancel" in r.url else None)
    return reqs


def test_delete_asks_before_any_request(h, mini):
    me, deal = seed(h)
    m = mini(me)
    load(m, "/deals/" + deal, "[data-delete]")
    m.page.evaluate("""() => { window.__order = []; const w = window.Telegram.WebApp, f = w.showConfirm;
      w.showConfirm = (msg, cb) => { window.__order.push('confirm'); f(msg, cb); };
      const of = window.fetch; window.fetch = function (u) { if (String(u).indexOf('/cancel') >= 0) window.__order.push('cancel'); return of.apply(this, arguments); }; }""")
    m.page.click(VIEW + " [data-delete]")
    m.page.wait_for_function("() => window.__order.indexOf('cancel') >= 0", timeout=4000)
    order = m.page.evaluate("() => window.__order")
    assert order[:2] == ["confirm", "cancel"], f"confirm must come before the delete call, got {order}"
    for _ in range(20):
        if db.get_deal(deal) is None:
            break
        m.page.wait_for_timeout(200)
    assert db.get_deal(deal) is None


def test_delete_cancel_keeps_deal(h, mini):
    me, deal = seed(h)
    m = mini(me)
    load(m, "/deals/" + deal, "[data-delete]")
    reqs = _cancel_requests(m)
    m.page.evaluate("""() => { window.Telegram.WebApp.showConfirm = (msg, cb) => { window.__tg.confirms.push(msg); cb(false); }; }""")
    m.page.click(VIEW + " [data-delete]")
    m.settle(500)
    assert len(m.page.evaluate("() => window.__tg.confirms")) == 1
    assert not reqs, f"a declined confirm must not call the server: {reqs}"
    assert db.get_deal(deal) is not None


# ------------------------------------------------------------------ 2. edit form uses the shared form
STYLE_JS = r"""(sel) => {
  const e = document.querySelector('.view:not([hidden]) ' + sel);
  if (!e) return null;
  const s = getComputedStyle(e), box = e.closest('.field, .tn-fr'), l = box && box.querySelector('label');
  const ls = l ? getComputedStyle(l) : null;
  return {bg: s.backgroundColor, bw: s.borderTopWidth, br: s.borderTopLeftRadius, h: Math.round(e.getBoundingClientRect().height),
          fs: s.fontSize, col: s.color, pl: s.paddingLeft,
          lfs: ls && ls.fontSize, lcol: ls && ls.color, lfw: ls && ls.fontWeight};
}"""


@pytest.mark.parametrize("name", ["commission_amount", "closed_date", "notes"])
def test_form_inputs_match_record_form(h, mini, name):
    me, deal = seed(h)
    m = mini(me)
    sel = f"[name={name}]"
    load(m, "/deals/new", sel)
    ref = m.page.evaluate(STYLE_JS, sel)
    load(m, "/deals/" + deal, sel)
    got = m.page.evaluate(STYLE_JS, sel)
    assert ref and got, f"{name} missing on one of the two screens"
    diff = {k: (ref[k], got[k]) for k in ref if ref[k] != got[k]}
    assert not diff, f"{name}: edit screen differs from Ghi nhan hoa hong (record form, edit form): {diff}"


# ------------------------------------------------------------------ 3. Bai dang hien gi
EMOJI = re.compile("[✅⚪⬜☑⭕\U0001F7E3\U0001F7E2✔✓●○◯◉☐☒\U0001F518]")
ROWS_JS = r"""() => {
  const v = document.querySelector('.view:not([hidden])');
  const rec = (r) => { const m = r.querySelector('.tn-chk'); const s = m && getComputedStyle(m); const w = m && m.getBoundingClientRect().width;
    return {role: r.getAttribute('role'), checked: r.getAttribute('aria-checked'), text: r.innerText.trim(),
            hasMark: !!m, tick: !!(m && m.querySelector('svg') && parseFloat(getComputedStyle(m.querySelector('svg')).opacity)), bg: s && s.backgroundColor, bw: s && parseFloat(s.borderTopWidth), w: w,
            rad: s && parseFloat(s.borderTopLeftRadius), key: r.getAttribute('data-post-key')}; };
  return Array.from(v.querySelectorAll('.tn-row[data-post-key]')).map(rec);
}"""


def _post_rows(m):
    return m.page.evaluate(ROWS_JS)


def test_post_roles_one_vs_many(h, mini):
    me, _ = seed(h)
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    rows = _post_rows(m)
    addr = [r for r in rows if r["key"] == "location_level"]
    show = [r for r in rows if r["key"] != "location_level"]
    assert len(addr) == 4 and len(show) == 4, f"expected 4 + 4 rows, got {len(addr)} + {len(show)}"
    assert all(r["role"] == "radio" for r in addr), f"Dia chi is choose-one: roles {[r['role'] for r in addr]}"
    assert all(r["role"] == "checkbox" for r in show), f"Hien thi is choose-many: roles {[r['role'] for r in show]}"
    assert all(r["checked"] in ("true", "false") for r in rows), "aria-checked missing"
    assert sum(r["checked"] == "true" for r in addr) == 1, "exactly one Dia chi row is selected"


def test_post_no_emoji_marks(h, mini):
    me, _ = seed(h)
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    rows = _post_rows(m)
    assert rows and all(r["hasMark"] for r in rows), "every row needs the shared .tn-chk mark element"
    leaked = [r["text"] for r in rows if EMOJI.search(r["text"])]
    assert not leaked, f"emoji used as selection marks: {leaked}"


def test_post_mark_shape_tells_one_from_many(h, mini):
    me, _ = seed(h)
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    rows = _post_rows(m)
    for r in rows:
        if not r["hasMark"]:
            pytest.fail("no .tn-chk mark in a row")
        if r["role"] == "radio":
            assert r["w"] >= 12, f"radio mark has no real size: {r['w']}"
            assert r["rad"] >= 0.5 * r["w"] - 0.5, f"radio mark must be a circle: radius {r['rad']} width {r['w']}"
        else:
            assert r["w"] >= 12, f"checkbox mark has no real size: {r['w']}"
            assert r["rad"] <= 0.4 * r["w"], f"checkbox mark must be a rounded square, not a circle: radius {r['rad']} width {r['w']}"


def test_post_mark_state_visible(h, mini):
    me, _ = seed(h)
    db.update_post_settings(me, {"show_costs": False})   # defaults are all on: make one unselected checkbox to measure
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    rows = _post_rows(m)
    for grp in ("radio", "checkbox"):
        g = [r for r in rows if r["role"] == grp]
        on = [r for r in g if r["checked"] == "true"]
        off = [r for r in g if r["checked"] == "false"]
        assert on, f"no selected {grp} row to measure (default data)"
        assert off, f"no unselected {grp} row to measure"
        assert off[0]["bw"] >= 1, f"unselected {grp} needs a visible outline"
        assert off[0]["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), f"unselected {grp} must be an empty mark, got {off[0]['bg']}"
        assert on[0]["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), f"selected {grp} must be filled"
        assert on[0]["tick"] and not off[0]["tick"], f"{grp}: tick must show only on the selected row"


def test_post_click_radio_selects_only_that_one(h, mini):
    me, _ = seed(h)
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    m.wait("[role=radio][data-post-value=ward]", "radio row")
    m.page.click(VIEW + " [role=radio][data-post-value=ward]")
    m.page.wait_for_function(
        "() => document.querySelector('.view:not([hidden]) [role=radio][data-post-value=ward]') && "
        "document.querySelector('.view:not([hidden]) [role=radio][data-post-value=ward]').getAttribute('aria-checked') === 'true'", timeout=4000)
    rows = _post_rows(m)
    assert [r["checked"] for r in rows if r["role"] == "radio"].count("true") == 1


def test_post_click_checkbox_toggles(h, mini):
    me, _ = seed(h)
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    sel = VIEW + " [role=checkbox][data-post-key=show_costs]"
    m.wait("[role=checkbox][data-post-key=show_costs]", "checkbox row")
    before = m.page.get_attribute(sel, "aria-checked")
    assert before in ("true", "false")
    m.page.click(sel)
    m.page.wait_for_function(
        "(b) => document.querySelector('.view:not([hidden]) [role=checkbox][data-post-key=show_costs]').getAttribute('aria-checked') !== b",
        arg=before, timeout=4000)
    assert m.page.get_attribute(sel, "aria-checked") != before
    m.settle(400)
    got = m.page.evaluate("(b) => fetch('/api/post-settings?demo=1&broker_id=' + b).then(r => r.json())", me)
    assert got["settings"]["show_costs"] is (before != "true"), "toggle was not saved"


def test_post_settings_still_persist(h, mini):
    me, _ = seed(h)
    m = mini(me)
    load(m, "/settings/post", "[data-post-key]")
    m.page.click(VIEW + " [data-post-key=location_level][data-post-value=ward]")
    m.settle(600)
    got = m.page.evaluate("(b) => fetch('/api/post-settings?demo=1&broker_id=' + b).then(r => r.json())", me)
    assert got["settings"]["location_level"] == "ward"


# ------------------------------------------------------------------ 4. session expired
@pytest.fixture(autouse=True)
def _bot_name(monkeypatch):
    """K3 (19/11): the session sentence names this environment's bot (BOT_USERNAME via <meta name="tn-bot">)."""
    from core import config
    monkeypatch.setattr(config, "BOT_USERNAME", "truenest_bot")


NONE_JS = "if (location.search.indexOf('nt=1') >= 0) window.Telegram.WebApp.initData = '';"
SCREENS = [("hub", "/"), ("listings", "/listings"), ("clients", "/clients"), ("deals", "/deals")]
SENTENCE = re.compile(r"[^.\n]*mở lại[^.\n]*", re.I)


def _expired_text(m, path, none_mode):
    q = "?nt=1" if none_mode else ""
    m.page.goto(m.base + "/v2" + (path if path != "/" else "/") + q, wait_until="networkidle")
    try:
        m.page.wait_for_function(
            "() => document.body.innerText.indexOf('hết hạn') >= 0",
            timeout=5000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{path}: no session-expired state shown; text={m.all_text()[:200]!r}") from exc
    text = m.all_text()
    assert "truenest_bot" in text.lower(), f"{path}: sentence must say to reopen from the bot @truenest_bot: {text[:300]!r}"
    return text


def _common(text):
    found = SENTENCE.findall(text)
    return re.sub(r"\s+", " ", found[0]).strip().lower() if found else None


def _collect(h, mini, none_mode, uid):
    me = h.broker(uid)
    m = mini(me)              # one browser (the sync driver cannot start two)
    m.page.add_init_script(NONE_JS)
    return {name: _expired_text(m, path, none_mode) for name, path in SCREENS}


def test_session_dev_off_one_sentence_no_technical_hint(h, mini, monkeypatch):
    import server
    monkeypatch.setattr(server, "DEV_MODE", False)
    texts = _collect(h, mini, True, 7811)
    for name, t in texts.items():
        assert "demo" not in t.lower() and "broker_id" not in t, f"{name}: technical hint shown while dev mode is off: {t!r}"
    sent = {n: _common(t) for n, t in texts.items()}
    assert all(sent.values()), f"every screen must say how to open the app again: {sent}"
    assert len(set(sent.values())) == 1, f"screens use different sentences: {sent}"


def test_session_dev_on_keeps_common_sentence_and_adds_hint(h, mini, monkeypatch):
    import server
    monkeypatch.setattr(server, "DEV_MODE", True)
    me = h.broker(7812)
    m = mini(me)
    m.page.add_init_script(NONE_JS)
    t = _expired_text(m, "/listings", True)
    assert _common(t), f"common 'open again' sentence missing in dev mode: {t!r}"
    assert "demo=1" in t, f"dev mode should still show the technical hint on the list screen: {t!r}"
    hub = _expired_text(m, "/", True)
    assert _common(hub) == _common(t), "hub and list must share the same common sentence in dev mode too"


def test_session_telegram_mode_same_sentence_everywhere(h, mini):
    texts = _collect(h, mini, False, 7813)
    sent = {n: _common(t) for n, t in texts.items()}
    assert all(sent.values()), f"{sent}"
    assert len(set(sent.values())) == 1, f"{sent}"
    assert all("demo" not in t.lower() for t in texts.values())


def test_session_same_sentence_in_both_modes(h, mini, monkeypatch):
    import server
    monkeypatch.setattr(server, "DEV_MODE", False)
    m = mini(h.broker(7814))
    m.page.add_init_script(NONE_JS)
    a = {_common(_expired_text(m, p, True)) for _, p in SCREENS}
    b = {_common(_expired_text(m, p, False)) for _, p in SCREENS}
    assert a == b and len(a) == 1 and None not in a, f"outside vs inside Telegram must give one same sentence: {a} / {b}"
