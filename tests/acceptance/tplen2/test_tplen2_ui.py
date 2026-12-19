"""TPLEN part 2 acceptance (mini app): the VI | EN switch on a built-in template's detail
screen, owner-approved mock B (09/11, .coord/tplen2/mock/).

Spec: .coord/tplen2/spec.md sections 2-4.
ACCEPTANCE FILE: Codex must not edit, rename, skip or xfail these tests; make them pass
in product code.

Real path: the real single page app in headless Chromium (390 x 844) against the real
webapp/server.py on a temp SQLite file, stub Telegram.WebApp (haptics, clipboard and
share links recorded), no network - harness of tests/acceptance/multi/mt_harness.py.

The expected sentences come from the server's own templates_core.fill() on the same
data (pinned word for word by tests/test_tplen.py), never from the mock: the mock's
Vietnamese line was typed by an agent and is not the real template.
Tests check behaviour (which text is in the box, which button is pressed, which request
went out, which haptic fired), and the three approved reason lines of mock B.
"""
import json
import os
import pathlib
import re
import sys
import tempfile
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="tplen2_"), "t.db"))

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
from listings import templates_core  # noqa: E402
from mt_harness import EXPIRED_TITLE, Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")

UID = 7401
KEY = "baogia"
V2 = ROOT / "webapp" / "static" / "v2"

# Mock B reason lines (.coord/tplen2/mock/tplen.js note()), owner-approved 09/11.
NOTE_CLIENT_EN = "Theo ngôn ngữ của khách (English)"
NOTE_CLIENT_VI = "Theo ngôn ngữ của khách (Tiếng Việt)"
NOTE_NO_LANG = "Khách chưa có ngôn ngữ, mặc định tiếng Việt"
NOTE_MANUAL = "Đã chọn tay"
NOTE_CLIENT_USES_EN = "khách dùng English"
RESET = "Dùng lại ngôn ngữ mặc định theo khách"


# ------------------------------------------------------------------ fixtures
@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


class Net:
    """Records every GET /api/templates and can break the ones that carry ?lang=."""

    def __init__(self):
        self.calls = []        # parsed query dicts, in order
        self.fail_lang = None  # None | "network" | 401

    def hook(self, route):
        u = urlparse(route.request.url)
        if u.path != "/api/templates" or route.request.method != "GET":
            return False
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        self.calls.append(q)
        if "lang" in q and self.fail_lang == "network":
            route.abort()
            return True
        if "lang" in q and self.fail_lang == 401:
            route.fulfill(status=401, content_type="application/json",
                          body=json.dumps({"ok": False, "error": "unauthorized"}))
            return True
        return False


@pytest.fixture
def net():
    return Net()


@pytest.fixture
def mini(h, net):
    made = []

    def make():
        m = Mini(h, UID, route_hook=net.hook)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _seed(h, language="en", name="Anna"):
    h.broker(UID)
    lid = h.listing(UID, "TPLTOA")
    cid = db.create_client(UID, name=name, phone="0901111111", language=language)
    db.link_listing(cid, lid)
    return cid, lid


def _want(cid, lang, key=KEY):
    return templates_core.fill(UID, key, client_id=cid, lang=lang)["filled"]


def _open_detail(m, cid, key=KEY):
    m.open(f"/tools/templates?client={cid}")
    m.tap(f'[data-open="{key}"]', "template list: open the detail screen")
    m.wait("[data-text]", "detail: the message box")


def _box(m):
    return m.page.locator(VIEW + " [data-text]").first.input_value()


def _pressed(m):
    return m.page.eval_on_selector_all(
        VIEW + " [data-lang]",
        "els => els.filter(e => e.getAttribute('aria-pressed') === 'true').map(e => e.getAttribute('data-lang'))")


def _note(m):
    loc = m.page.locator(VIEW + " [data-lang-note]")
    assert loc.count() == 1, "detail: no reason line [data-lang-note] under the card (mock B)"
    return " ".join(loc.first.inner_text().split())


def _wait_rendered(m, lang, reset_gone=False):
    """Wait until switchLang has re-rendered: [data-lang=lang] pressed and [data-body] not busy."""
    js = ("([view, lang, resetGone]) => { const b = document.querySelector(view + ' [data-lang=\"' + lang + '\"]');"
          " const body = document.querySelector(view + ' [data-body]');"
          " if (!b || b.getAttribute('aria-pressed') !== 'true' || b.disabled) return false;"
          " if (!body || body.hasAttribute('aria-busy')) return false;"
          " if (resetGone && document.querySelector(view + ' [data-lang-reset]')) return false;"
          " return true; }")
    m.page.wait_for_function(js, arg=[VIEW, lang, reset_gone], timeout=10000)


def _tap_lang(m, lang, desc=None):
    m.tap(f'[data-lang="{lang}"]', desc or f"detail: tap {lang.upper()}")
    _wait_rendered(m, lang)


def _tap_reset(m, lang, desc):
    m.tap("[data-lang-reset]", desc)
    _wait_rendered(m, lang, reset_gone=True)


def _selects(m):
    return m.tg()["haptics"].count("select")


# ------------------------------------------------------------------ the switch
def test_builtin_detail_opens_in_client_language_with_vi_en_buttons(h, mini):
    """RED before part 2: the detail screen has no [data-lang] buttons and no reason line.
    Mock B: an English client opens on EN, EN pressed, 'Theo ngôn ngữ của khách (English)'."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    assert m.count('[data-lang="vi"]') == 1 and m.count('[data-lang="en"]') == 1, \
        "detail: VI and EN buttons missing (mock B bar above the message)"
    labels = m.page.eval_on_selector_all(VIEW + " [data-lang]", "els => els.map(e => e.textContent.trim())")
    assert labels == ["VI", "EN"], labels
    assert _pressed(m) == ["en"]
    assert _box(m) == _want(cid, "en")
    assert _note(m) == NOTE_CLIENT_EN


def test_one_tap_switches_language_with_one_selection_haptic(h, mini, net):
    """RED before part 2: no VI button. One tap = one selectionChanged + one GET with
    lang=vi for the same client; the box shows the server's real Vietnamese sentence."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    m.wait('[data-lang="vi"]', "detail: VI button")
    before_sel, before_calls = _selects(m), len(net.calls)
    _tap_lang(m, "vi", "detail: tap VI")
    assert _selects(m) - before_sel == 1, m.tg()["haptics"]
    new = net.calls[before_calls:]
    assert len(new) == 1 and new[0].get("lang") == "vi" and new[0].get("client_id") == cid, new
    assert _box(m) == _want(cid, "vi")
    assert _pressed(m) == ["vi"]
    note = _note(m)
    assert note.startswith(NOTE_MANUAL) and NOTE_CLIENT_USES_EN in note and RESET in note, note
    assert m.count("[data-lang-reset]") == 1


def test_tapping_the_shown_language_sends_nothing(h, mini, net):
    """RED before part 2: no EN button. Tapping the button already on is a no-op."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    m.wait('[data-lang="en"]', "detail: EN button")
    n = len(net.calls)
    m.tap('[data-lang="en"]', "detail: tap EN while EN is shown")
    assert len(net.calls) == n, net.calls[n:]
    assert _box(m) == _want(cid, "en")


def test_reset_goes_back_to_the_client_language(h, mini, net):
    """RED before part 2: no switch, no 'Dùng lại ngôn ngữ mặc định theo khách'. Reset reloads with no lang
    (the client's default from the server) and the reason line returns to mock B 'default'."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    _tap_lang(m, "vi", "detail: tap VI")
    sel, n = _selects(m), len(net.calls)
    _tap_reset(m, "en", "detail: tap 'Đặt lại theo khách'")
    assert _selects(m) - sel == 1
    new = net.calls[n:]
    assert len(new) == 1 and "lang" not in new[0], new
    assert _box(m) == _want(cid, "en")
    assert _pressed(m) == ["en"]
    assert _note(m) == NOTE_CLIENT_EN
    assert m.count("[data-lang-reset]") == 0


def test_copy_and_share_hand_out_the_language_on_screen(h, mini):
    """RED before part 2: no switch, so the broker cannot hand out the Vietnamese text to
    an English client. Sao chép tin and Gửi qua Telegram use the text now in the box."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    _tap_lang(m, "vi", "detail: tap VI")
    vi = _want(cid, "vi")
    m.press_main("detail: copy", expect="Sao chép tin")
    assert m.tg()["copied"][-1] == vi
    m.tap(".actionbar__btn--secondary", "detail: Gửi qua Telegram")
    assert m.share_texts()[-1]["text"] == vi


@pytest.mark.parametrize("language", ["ko", "zh", "ru"])
def test_asian_and_russian_clients_open_on_english(h, mini, language):
    """RED before part 2: no buttons, no reason line. ko/zh/ru -> EN (owner 08/11). The exact
    reason wording for these clients awaits the owner (spec 5.2): only 'English' is pinned."""
    cid, _lid = _seed(h, language)
    m = mini()
    _open_detail(m, cid)
    assert _pressed(m) == ["en"]
    assert _box(m) == _want(cid, "en")
    note = _note(m)
    assert "English" in note and "chưa có ngôn ngữ" not in note and not note.startswith(NOTE_MANUAL), note


def test_vietnamese_client_reason_line(h, mini):
    """RED before part 2: no reason line. Mock B tplen.js: 'Theo ngôn ngữ của khách (Tiếng Việt)'."""
    cid, _lid = _seed(h, "vi")
    m = mini()
    _open_detail(m, cid)
    assert _pressed(m) == ["vi"]
    assert _note(m) == NOTE_CLIENT_VI


def test_client_without_language_defaults_to_vietnamese(h, mini):
    """RED before part 2: no reason line. Mock B 'none': VI pressed, 'Khách chưa có ngôn ngữ,
    mặc định tiếng Việt'; choosing EN by hand: 'Đã chọn tay · Đặt lại theo khách' with no
    'khách dùng ...' part (the client has no language to name)."""
    cid, _lid = _seed(h, None)
    m = mini()
    _open_detail(m, cid)
    assert _pressed(m) == ["vi"]
    assert _box(m) == _want(cid, "vi")
    assert _note(m) == NOTE_NO_LANG
    _tap_lang(m, "en", "detail: tap EN")
    assert _box(m) == _want(cid, "en")
    note = _note(m)
    assert note.startswith(NOTE_MANUAL) and RESET in note and "khách dùng" not in note, note


def test_no_client_chosen_opens_vietnamese_with_switch(h, mini):
    """RED before part 2: no switch. No client -> VI (owner 08/11); the wording of the reason
    line awaits the owner (spec 5.3): only 'tiếng Việt' is pinned."""
    h.broker(UID)
    m = mini()
    m.open("/tools/templates")
    m.tap(f'[data-open="{KEY}"]', "template list: open the detail screen")
    m.wait('[data-lang="en"]', "detail: EN button with no client")
    assert _pressed(m) == ["vi"]
    assert "tiếng Việt" in _note(m)


def test_changing_client_drops_the_manual_choice(h, mini, net):
    """RED before part 2: no switch. A hand choice belongs to the open client: picking
    another client in 'Điền cho' reloads with no lang, so the new client's default shows."""
    cid, _lid = _seed(h, "en")
    other = db.create_client(UID, name="Ben", phone="0902222222", language="en")
    m = mini()
    _open_detail(m, cid)
    _tap_lang(m, "vi", "detail: tap VI")
    assert _pressed(m) == ["vi"]
    n = len(net.calls)
    m.tap("[data-ctx]", "detail: open 'Điền cho'")
    pick = m.page.locator(f'.sheet [data-pc="{other}"]').first
    pick.wait_for(state="visible", timeout=4000)
    pick.click()
    m.settle()
    new = net.calls[n:]
    assert new and new[-1].get("client_id") == other and "lang" not in new[-1], new
    assert _pressed(m) == ["en"]
    assert _box(m) == _want(other, "en")
    assert _note(m) == NOTE_CLIENT_EN


def test_hand_edited_text_is_confirmed_before_switching(h, mini):
    """RED before part 2: no switch. Switching replaces the box, so a hand edit is lost:
    rule A12 asks with showConfirm first (stub answers yes, then the text is replaced)."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    m.page.locator(VIEW + " [data-text]").first.fill("Sửa tay một chút")
    asked = len(m.tg()["confirms"])
    _tap_lang(m, "vi", "detail: tap VI after editing")
    assert len(m.tg()["confirms"]) == asked + 1, m.tg()["confirms"]
    assert _box(m) == _want(cid, "vi")


# ------------------------------------------------------------------ states
def test_switch_network_error_keeps_the_old_text(h, mini, net):
    """RED before part 2: no switch. A failed switch keeps the old sentence, the old pressed
    button and the old reason line, and reports the failure (error haptic + toast)."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    m.wait('[data-lang="vi"]', "detail: VI button")
    net.fail_lang = "network"
    m.tap('[data-lang="vi"]', "detail: tap VI with no network")
    # EDGERETRY 10/12 (833c0009): api2.js retries a GET once 1 s after a network error, so the failure (haptic + toast)
    # lands after that retry; wait for it before reading the screen.
    for _ in range(50):
        if "notify:error" in m.tg()["haptics"]:
            break
        m.page.wait_for_timeout(100)
    assert _box(m) == _want(cid, "en")
    assert _pressed(m) == ["en"]
    assert _note(m) == NOTE_CLIENT_EN
    assert "notify:error" in m.tg()["haptics"], m.tg()["haptics"]
    assert m.toast(), "no toast after a failed switch"


def test_switch_session_expired_shows_the_401_state(h, mini, net):
    """RED before part 2: no switch. A 401 on the switch request shows the shared
    'Phiên đã hết hạn' block (ui2.js errorState)."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    m.wait('[data-lang="vi"]', "detail: VI button")
    net.fail_lang = 401
    m.tap('[data-lang="vi"]', "detail: tap VI with an expired session")
    m.wait_text(EXPIRED_TITLE, "detail: 401 state after the switch")


# ------------------------------------------------------------------ guards (green today)
def test_custom_template_has_no_switch(h, mini):
    """GREEN guard: a broker's own template has one language (spec TPLEN 1): no buttons,
    no reason line."""
    cid, _lid = _seed(h, "en")
    tid = db.create_template(UID, "Riêng", "Chào {client_name}, căn {bedrooms} nhé.")
    m = mini()
    _open_detail(m, cid, key=tid)
    assert m.count("[data-lang]") == 0
    assert m.count("[data-lang-note]") == 0
    assert _box(m) == _want(cid, None, key=tid)


def test_list_screen_has_no_switch_and_copies_the_default(h, mini):
    """GREEN guard: the list is unchanged; its row 'Sao chép' hands out the client's
    default language (server rule from part 1)."""
    cid, _lid = _seed(h, "en")
    m = mini()
    m.open(f"/tools/templates?client={cid}")
    m.wait(f'[data-copy="{KEY}"]', "list: copy button")
    assert m.count("[data-lang]") == 0
    m.tap(f'[data-copy="{KEY}"]', "list: copy")
    assert m.tg()["copied"][-1] == _want(cid, "en")


def test_no_message_text_is_kept_in_browser_storage(h, mini):
    """Rule A6: business data is not stored on the device. After a switch neither sentence
    sits in localStorage or sessionStorage (RED before part 2 only because there is no switch)."""
    cid, _lid = _seed(h, "en")
    m = mini()
    _open_detail(m, cid)
    _tap_lang(m, "vi", "detail: tap VI")
    stored = m.page.evaluate(
        "() => { const out = []; for (const s of [localStorage, sessionStorage]) for (let i = 0; i < s.length; i++)"
        " out.push(s.getItem(s.key(i))); return out.join('\\n'); }")
    for text in (_want(cid, "en"), _want(cid, "vi")):
        assert text not in stored


def test_template_screens_use_tokens_and_the_api_layer():
    """GREEN guard (CLAUDE.md A1, B8): no hex colour in pages-tools.js or app2.css, no
    fetch( in pages-tools.js."""
    hexre = re.compile(r"#[0-9a-fA-F]{3,6}\b")
    for name in ("pages-tools.js", "app2.css"):
        text = (V2 / name).read_text(encoding="utf-8")
        assert not hexre.findall(text), (name, hexre.findall(text)[:5])
    assert "fetch(" not in (V2 / "pages-tools.js").read_text(encoding="utf-8")
