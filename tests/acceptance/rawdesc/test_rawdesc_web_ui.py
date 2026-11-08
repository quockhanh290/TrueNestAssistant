"""RAWDESC button in the mini app "Sửa căn" form (code-spec 4.6), real JS in Chromium at 390 px.

pages-forms.js: label "Viết lại từ tin gốc"; shown from the listing payload (no AI call on page load);
tap fills the box without saving; asks before replacing text that is there; "Lấy từ bài đăng" gone."""
import threading

import pytest

from rawdesc_harness import BROKER, GOOD, RAW_SHORT, need, world  # noqa: F401

pw = pytest.importorskip("playwright.sync_api")
LABEL = "Viết lại từ tin gốc"


@pytest.fixture
def site(world, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    world.base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield world
    srv.shutdown()
    srv.server_close()


def _open(page, w, lid):
    page.goto(f"{w.base}/v2/listings/{lid}/edit?demo=1&broker_id={BROKER}", wait_until="networkidle")
    page.locator('textarea[name="description"]').wait_for()


def test_button_shown_from_payload_and_load_spends_no_ai(site):
    need("db.rawdesc")
    full, short = site.listing(description=""), site.listing(raw=RAW_SHORT, description="")
    with pw.sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 390, "height": 844})
        _open(page, site, full)
        assert page.get_by_role("button", name=LABEL).is_visible()
        assert page.get_by_role("button", name="Lấy từ bài đăng").count() == 0
        assert site.ai.calls == [], "opening Sửa căn must not call the AI"
        _open(page, site, short)
        assert page.get_by_role("button", name=LABEL).count() == 0
        b.close()


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: tap shows a draft, Dùng fills the box (Q3); descsrc test_form_button_*")
def test_tap_fills_box_without_saving(site):
    need("db.rawdesc")
    lid = site.listing(description="")
    with pw.sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 390, "height": 844})
        puts = []
        page.on("request", lambda r: puts.append(r.url) if r.method == "PUT" and "/api/listing/" in r.url else None)
        _open(page, site, lid)
        page.get_by_role("button", name=LABEL).click()
        page.wait_for_function(
            "() => (document.querySelector('textarea[name=\"description\"]') || {}).value.length > 0")
        assert GOOD[0] in page.locator('textarea[name="description"]').input_value()
        assert page.get_by_role("button", name="Lưu thay đổi").is_enabled()
        assert puts == [] and site.desc(lid) == ""
        b.close()


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: tap shows a draft, nothing is replaced before Dùng (Q3)")
def test_existing_text_asks_and_cancel_keeps_it(site):
    need("db.rawdesc")
    lid = site.listing(description="Mô tả cũ.")
    with pw.sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 390, "height": 844})
        page.on("dialog", lambda d: d.dismiss())
        _open(page, site, lid)
        page.get_by_role("button", name=LABEL).click()
        page.wait_for_timeout(300)
        assert page.locator('textarea[name="description"]').input_value() == "Mô tả cũ."
        assert site.ai.calls == []
        b.close()
