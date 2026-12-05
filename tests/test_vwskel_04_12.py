"""VWSKEL (Khanh 04/12: "man loading cua lich xem bi dinh skeleton").

Co che: skeleton() trong pages-viewings.js dung the .tn-card.v3-vw (display:block) nhung khong co
.v3-vw__top (flex) nhu dong that tu QA1, nen o anh 56x40 nam chong ngay tren thanh chu, khong khe ho,
xep doc thay vi theo dong (anh | gio | ten + dong phu | nhan).
Test: giu treo /api/viewings, do khung dang tai o 390px; roi cho tra mot buoi xem, do dong that.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_gap import FAKE_TG

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790412

ONE = {"viewings": [{"id": 1, "status": "scheduled", "state": "scheduled", "status_label": "Đã hẹn",
                     "scheduled_at": int(time.time()) + 86400, "client_name": "Ivan Petrov", "listing_ids": [5],
                     "listing_titles": ["3PN Mỹ Khê"],
                     "homes": [{"id": 5, "title": "3PN · Mỹ Khê Horizon", "price": "15tr", "address_short": "Võ Nguyên Giáp, An Hải"}]}],
       "awaiting_feedback": [], "pending_count": 0}

JS_SKEL = """() => { const l = document.querySelector('[data-list]'); const st = l && l.querySelector('[role=status]');
  if (!st) return null;
  const R = e => { const b = e.getBoundingClientRect(); return {x: b.left, y: b.top, r: b.right, b: b.bottom, h: b.height}; };
  const cards = [...st.querySelectorAll('.v3-vw')].map(c => ({card: R(c), bars: [...c.querySelectorAll('.tn-skb')].map(R)}));
  return {cards}; }"""
JS_ROW = """() => { const r = document.querySelector('[data-list] [data-viewing]'); if (!r) return null;
  const b = r.getBoundingClientRect(); return {h: b.height}; }"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("vwskel") / "vwskel.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "vwskel", "VW SKEL")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(world, handler, wait_sel):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                            body=FAKE_TG.replace('__SCHEME__', 'light')))
    ctx.route("**/api/viewings**", handler)
    page = ctx.new_page()
    page.goto("%s/v3/viewings?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="load")
    page.wait_for_selector(wait_sel, timeout=8000)
    page.wait_for_timeout(200)
    return ctx, page


def _overlap_v(a, b):
    return min(a["b"], b["b"]) - max(a["y"], b["y"])


def test_loading_skeleton_rows_are_laid_out_like_real_rows(world):
    """Khung dang tai: moi the co o anh BEN TRAI thanh chu (cung hang), cac thanh xep doc trong mot cot cach nhau >= 4px,
    va cao xap xi dong that (lech <= 12px) de khong nhay khi du lieu ve."""
    ctx, page = _open(world, lambda r: None, "[data-list] [role=status] .v3-vw")
    skel = page.evaluate(JS_SKEL)
    ctx.close()
    ctx, page = _open(world, lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(ONE)),
                      "[data-list] [data-viewing]")
    row = page.evaluate(JS_ROW)
    ctx.close()
    assert skel and len(skel["cards"]) >= 3, skel
    for c in skel["cards"]:
        bars = c["bars"]
        thumb = bars[0]
        rest = bars[1:]
        assert rest, c
        # anh va cot chu cung hang: moi thanh khac nam ben phai anh va chong theo chieu doc voi anh
        assert all(b["x"] >= thumb["r"] + 6 for b in rest), ("thanh chu khong nam ben phai anh", c)
        assert any(_overlap_v(thumb, b) > 0 for b in rest), ("anh va chu khong cung hang", c)
        # thanh xep doc trong cung cot khong dinh nhau
        cols = {}
        for b in rest:
            cols.setdefault(round(b["x"]), []).append(b)
        for col in cols.values():
            col.sort(key=lambda b: b["y"])
            for a, b in zip(col, col[1:]):
                assert b["y"] - a["b"] >= 4, ("thanh dinh nhau", a, b)
        assert abs(c["card"]["h"] - row["h"]) <= 12, ("cao lech dong that", c["card"]["h"], row["h"])
