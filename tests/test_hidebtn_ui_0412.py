"""HIDEBTN (Khanh 04/12): Quan ly can > Chon de gui: nut phu An / Hien lai tren trang cong khai ben canh nut chinh.
Chi hien khi da chon >= 1 can; nhan doi khi MOI can dang chon deu da an; bam an -> toast; bam hien lai -> khong toast.
Trinh duyet that, 390px, du lieu demo tren DB tam. HIDEBTN_SHOTS=<thu muc> de luu anh (khong commit)."""
import _layout  # reorg: topic dirs on sys.path
import os
import sqlite3
import sys
import threading
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_addbtn import FAKE_TG

SHOTS = os.environ.get("HIDEBTN_SHOTS")
HIDE, SHOW = "Ẩn khỏi trang công khai", "Hiện lại trên trang công khai"
TOAST = "Đã ẩn 2 căn khỏi trang công khai. Hiện lại ở Cài đặt › Trang Môi giới cá nhân của tôi › Căn ẩn khỏi trang."
BAR = ".actionbar[data-chrome] .actionbar__btn"


@pytest.fixture
def world(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path / "hidebtn.db")
    server.DEV_MODE = True
    db.init_db()
    bid = 790301
    db.get_or_create_broker(bid, "hidebtn", "HIDE BTN")
    db.update_broker(bid, name="Moi gioi HIDEBTN", phone="0901234567", status="active")
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE brokers SET tier='premium', tier_expires_at=? WHERE user_id=?", (4_000_000_000, bid))
        conn.commit()
    ids = [db.create_listing(bid, raw_text="HIDEBTN %d" % i, status="submitted",
                             parsed={"building_name": "Can HIDEBTN %d" % i, "price_vnd": (10 + i) * 1_000_000,
                                     "district": "Sơn Trà", "bedrooms": 2},
                             photo_file_ids=["f%d_%d" % (i, k) for k in range(5)]) for i in range(3)]
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], bid=bid, ids=ids, db=config.DB_PATH)
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _hidden(world):
    with closing(sqlite3.connect(world.db)) as conn:
        return sorted(r[0] for r in conn.execute("SELECT listing_id FROM broker_page_hidden WHERE broker_id=?", (world.bid,)))


def _open(browser, world, scheme="light"):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(
        status=200, content_type="application/javascript", body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.goto("%s/v3/listings?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, world.bid), wait_until="networkidle")
    page.wait_for_selector("[data-select-start]", timeout=6000)
    page.click("[data-select-start]")
    page.wait_for_selector("[data-pick]", timeout=6000)
    return page, errs


def _bar(page):
    return [b.inner_text().strip() for b in page.query_selector_all(BAR)]


def _pick(page, n):
    for r in page.query_selector_all("[data-pick]")[:n]:
        r.click()
    page.wait_for_timeout(300)


def _shot(page, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        page.screenshot(path=os.path.join(SHOTS, name + ".png"))


def _toast_text(page):
    return page.evaluate("(document.getElementById('toast')||{}).textContent||''").strip()


def test_button_only_with_selection_and_flips_label(world):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page, errs = _open(browser, world)
        assert _bar(page) == [], "chua chon can nao: khong co nut day"
        _pick(page, 2)
        bar = _bar(page)
        assert len(bar) == 2 and bar[0] == HIDE and bar[1].startswith("Tiếp"), bar
        boxes = [b.bounding_box() for b in page.query_selector_all(BAR)]
        assert abs(boxes[0]["width"] - boxes[1]["width"]) < 2, "hai nut chia deu"
        for b in page.query_selector_all(BAR):
            assert b.evaluate("e => e.scrollWidth <= e.clientWidth + 1"), "nhan bi cat o 390px: " + b.inner_text()
        _shot(page, "select-2-light")
        page.click(".actionbar__btn--secondary")
        page.wait_for_function("(document.getElementById('toast')||{}).textContent", timeout=5000)
        assert _toast_text(page) == TOAST
        _shot(page, "toast-light")
        assert len(_hidden(world)) == 2
        assert _bar(page)[0] == SHOW, "moi can dang chon deu da an: nhan doi"
        page.evaluate("document.getElementById('toast').textContent=''")
        page.click(".actionbar__btn--secondary")
        page.wait_for_timeout(800)
        assert _hidden(world) == []
        assert _toast_text(page) == "", "hien lai khong co cau bao moi"
        assert _bar(page)[0] == HIDE
        assert errs == []
        browser.close()


def test_label_follows_the_selection_when_mixed(world):
    from db import broker_page as bp
    bp.set_hidden(world.bid, world.ids[0], True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page, errs = _open(browser, world)
        by_id = {r.get_attribute("data-pick"): r for r in page.query_selector_all("[data-pick]")}
        by_id[world.ids[0]].click(); page.wait_for_timeout(300)
        assert _bar(page)[0] == SHOW, "mot can, da an: nhan Hien lai"
        by_id[world.ids[1]].click(); page.wait_for_timeout(300)
        assert _bar(page)[0] == HIDE, "chon lan (an + hien): nhan An"
        browser.close()


def test_dark_shots(world):
    if not SHOTS:
        pytest.skip("HIDEBTN_SHOTS khong dat")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page, _ = _open(browser, world, "dark")
        _pick(page, 2)
        _shot(page, "select-2-dark")
        page.click(".actionbar__btn--secondary")
        page.wait_for_function("(document.getElementById('toast')||{}).textContent", timeout=5000)
        _shot(page, "toast-dark")
        browser.close()
