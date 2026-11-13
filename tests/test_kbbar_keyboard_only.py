import threading
import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("kbbar") / "kbbar.db")
    server.DEV_MODE = True
    db.init_db()
    broker = 790101
    db.get_or_create_broker(broker, "kbbar", "KBBAR")
    listing = db.create_listing(broker, raw_text="KBBAR", status="submitted", parsed={
        "building_name": "Căn KBBAR", "price_vnd": 15_000_000,
        "district": "Sơn Trà", "description": "Mô tả cũ",
    })
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        browser_page = browser.new_page(viewport={"width": 390, "height": 844})
        browser_page.add_init_script("""
          (() => {
            const listeners = {};
            const vv = {height: 844, addEventListener: (name, fn) => { listeners[name] = fn; }};
            Object.defineProperty(window, 'visualViewport', {configurable: true, value: vv});
            window.__setKeyboardHeight = h => { vv.height = h; if (listeners.resize) listeners.resize(); };
          })();
        """)
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        edit = f"{base}/v2/listings/{listing}/edit?demo=1&broker_id={broker}"
        detail = f"{base}/v2/listings/{listing}?demo=1&broker_id={broker}"
        yield browser_page, edit, detail
        browser.close()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(page, url):
    page.goto(url, wait_until="networkidle")
    page.locator(".actionbar[data-chrome]").wait_for(state="visible")
    page.evaluate("window.__setKeyboardHeight(844)")


def _focused_state(page, selector, height):
    page.locator(selector).focus()
    page.evaluate("h => window.__setKeyboardHeight(h)", height)
    return page.locator(".actionbar[data-chrome]").is_hidden(), page.locator(".view:not([hidden])").evaluate("e => e.classList.contains('view--has-actionbar')")


def test_listing_edit_focus_with_keyboard_open_hides_bar(page):
    browser_page, edit, _ = page
    _open(browser_page, edit)
    assert _focused_state(browser_page, 'textarea[name="description"]', 600) == (True, False)


def test_listing_edit_keyboard_closes_while_field_keeps_focus(page):
    browser_page, edit, _ = page
    _open(browser_page, edit)
    assert _focused_state(browser_page, 'textarea[name="description"]', 600)[0]
    assert _focused_state(browser_page, 'textarea[name="description"]', 844) == (False, True)


def test_desktop_focus_without_viewport_shrink_keeps_bar(page):
    browser_page, edit, _ = page
    _open(browser_page, edit)
    assert _focused_state(browser_page, 'textarea[name="description"]', 844) == (False, True)


def test_non_form_actionbar_uses_the_same_keyboard_rule(page):
    browser_page, _, detail = page
    _open(browser_page, detail)
    browser_page.locator(".view:not([hidden])").evaluate("e => e.insertAdjacentHTML('beforeend', '<input data-kb-test type=text>')")
    assert _focused_state(browser_page, "[data-kb-test]", 600) == (True, False)
    assert _focused_state(browser_page, "[data-kb-test]", 844) == (False, True)


def test_schedule_marker_keeps_keyboard_only_behaviour(page):
    browser_page, _, detail = page
    _open(browser_page, detail)
    browser_page.locator(".view:not([hidden])").evaluate("e => e.insertAdjacentHTML('beforeend', '<div data-schedule-page><input data-kb-test type=text></div>')")
    assert _focused_state(browser_page, "[data-kb-test]", 600) == (True, False)
    assert _focused_state(browser_page, "[data-kb-test]", 844) == (False, True)
