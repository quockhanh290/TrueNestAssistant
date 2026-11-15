"""UIFIX5: chạm hàng Giá thuê ở chi tiết căn mở bảng nhập giá (cùng đường PUT /api/listing/<id> với form Sửa)."""
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("uifix5") / "uifix5.db")
    server.DEV_MODE = True
    db.init_db()
    broker = 790511
    db.get_or_create_broker(broker, "uifix5", "UIFIX5")
    parsed = {"building_name": "Căn UIFIX5", "price_vnd": 15_000_000, "district": "Sơn Trà"}
    lid = db.create_listing(broker, raw_text="UIFIX5", status="submitted", parsed=parsed)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield SimpleNamespace(db=db, broker=broker, lid=lid, base=f"http://127.0.0.1:{srv.server_address[1]}")
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(w, p):
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 390, "height": 844})
    pg.goto(f"{w.base}/v2/listings/{w.lid}?demo=1&broker_id={w.broker}", wait_until="networkidle")
    pg.wait_for_selector("[data-price-edit]")
    return b, pg


def test_price_sheet_saves_13tr_and_rejects_junk(world):
    with sync_playwright() as p:
        b, pg = _open(world, p)
        bodies = []
        pg.on("request", lambda r: bodies.append(r.post_data) if r.method == "PUT" and "/api/listing/" in r.url else None)
        pg.click("[data-price-edit]")
        pg.fill("#price-in", "abc xyz")
        pg.click("[data-price-save]")
        pg.wait_for_selector("[data-err]:not([hidden])")
        assert pg.inner_text("[data-err]").strip()
        assert world.db.get_listing(world.lid)["parsed"]["price_vnd"] == 15_000_000
        pg.fill("#price-in", "13tr")
        pg.click("[data-price-save]")
        pg.wait_for_selector("[data-price-save]", state="detached")
        pg.wait_for_function("(document.querySelector('[data-field=price_vnd]') || {innerText: ''}).innerText.includes('13tr')")
        assert world.db.get_listing(world.lid)["parsed"]["price_vnd"] == 13_000_000
        assert any('"price_vnd"' in (x or "") and "13000000" in (x or "") for x in bodies), bodies
        b.close()


def test_price_sheet_network_error_shows_message(world):
    with sync_playwright() as p:
        b, pg = _open(world, p)
        pg.route("**/api/listing/*", lambda route: route.abort() if route.request.method == "PUT" else route.continue_())
        pg.click("[data-price-edit]")
        pg.fill("#price-in", "14tr")
        pg.click("[data-price-save]")
        pg.wait_for_selector("[data-err]:not([hidden])")
        assert "kết nối" in pg.inner_text("[data-err]").lower() or pg.inner_text("[data-err]").strip()
        assert pg.is_enabled("[data-price-save]")
        b.close()
