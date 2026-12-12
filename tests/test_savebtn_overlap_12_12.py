"""SAVEOVERLAP 12/12: man So sanh phia khach (v3), nut «Luu» khong de len chu o dau cot.

Loi (phien ra nut khach 12/12): dau cot cao co dinh 178px, nut Luu absolute bottom:8px nen khi co dong «da thue»
va/hoac dong lich xem, chu de len nut 24-42px o kho 390px. Sua: dau cot 224px, nut nam trong luong (margin-top:auto).
Test do bang Chromium that (server.py that, phong that, API khach bi chan tra du lieu viet tay) o 390px.
Anh ghi vao thu muc tuyet doi SAVEOVERLAP_SHOT_DIR neu co (khong thi bo qua). Chay: python -m pytest tests/test_savebtn_overlap_12_12.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import os
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from renter import renter_offers, renter_text  # noqa: E402
from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RID = "rr:aaaaaaaaaaaa"
OT = dict(renter_text.public_miniapp_texts("vi"), **renter_offers._page_texts("vi", True))
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6300010000050001"
                    "0d0a2db40000000049454e44ae426082")


def _home(key, title, **over):
    h = {"key": key, "title": title, "price_text": "15 triệu", "price_vnd": 15_000_000, "rooms_text": "2PN", "area_text": "60 m²",
         "area_label": "Sơn Trà", "broker_name": "Linh Trần", "broker_key": "b1", "fit_text": "Khớp 4/5", "fit_reason_text": "",
         "thumb": "/img-test/%s.jpg" % key, "selectable": True, "skipped": False, "gone": False, "in_shortlist": False,
         "deposit_text": "1 tháng", "furnishing_text": "Đầy đủ", "pet_text": "Có", "available_text": "Trống ngay", "tags": [],
         "price_position": {"state": "below", "text": "Thấp hơn 5% giá giữa"}, "cheaper_text": "", "cheaper_short": ""}
    h.update(over)
    return h


HOMES = [
    _home("k1", "Căn hộ 2 phòng ngủ view biển An Thượng"),
    _home("k2", "Nhà 3 phòng ngủ gần biển Mỹ Khê Sơn Trà", gone=True, status_text="Đã cho thuê", selectable=False),
    _home("k3", "Căn hộ 2 phòng ngủ Ngũ Hành Sơn", in_shortlist=True, viewing_state="booked", viewing_at=1797735600),
    _home("k4", "Studio trung tâm Hải Châu gần sông Hàn", gone=True, status_text="Đã cho thuê", selectable=True,
          in_shortlist=True, viewing_state="booked", viewing_at=1797841800),
]
OFFERS = {"lang": "vi", "texts": OT, "brokers": [{"key": "b1", "name": "Linh Trần"}], "homes": HOMES,
          "summary": {"shown": 4, "homes": 4, "skipped": 0}, "best": {"price": ["k1"], "fit": ["k1"], "area": ["k2"]},
          "filters": {"price_chip": None}, "request": {"read_only": False, "can_request_more": True}}

MEASURE = """() => { const r = e => e.getBoundingClientRect(), out = [];
  const lh = document.querySelector('.r3-cmp__lh');
  document.querySelectorAll('[data-compare-col]').forEach(col => {
    const head = col.querySelector('.r3-cmp__head'), open = col.querySelector('.r3-cmp__open'), pick = col.querySelector('.r3-cmp__pick');
    const kids = Array.from(open.children), last = kids[kids.length - 1];
    out.push({key: col.dataset.compareCol, head_h: r(head).height, head_bottom: r(head).bottom,
      last_bottom: r(last).bottom, pick_top: pick ? r(pick).top : null, pick_bottom: pick ? r(pick).bottom : null,
      scroll_h: open.scrollHeight, client_h: open.clientHeight});
  });
  return {cols: out, lh_h: r(lh).height, width: window.innerWidth, fonts: document.fonts.check('13px "Be Vietnam Pro"')}; }"""


def _out_dir():
    return Path(os.environ["SAVEOVERLAP_SHOT_DIR"]) if os.environ.get("SAVEOVERLAP_SHOT_DIR") else None


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("saveoverlap") / "saveoverlap.db")
    server.DEV_MODE = True
    db.init_db()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _measure(world, homes, shot=None, scheme="light"):
    data = dict(OFFERS, homes=homes, summary={"shown": len(homes), "homes": len(homes), "skipped": 0})
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2,
                                    color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    ctx.route("**/img-test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))

    def api(route):
        if route.request.method == "GET" and re.search(r"/api/renter/offers/[^/]+$", route.request.url.split("?", 1)[0]):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(data, ensure_ascii=False))
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        page.goto("%s/v3/offers/%s?demo=1#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, RID), wait_until="domcontentloaded")
        try:
            page.wait_for_selector("[data-offer-card]", timeout=8000)
        except Exception:
            print("DBG", errs, page.inner_text("body")[:300]); raise
        page.get_by_role("button", name=re.compile(r"^So sánh \d")).click()
        page.wait_for_selector("[data-compare-col]", timeout=9000)
        page.evaluate("document.fonts.load('600 13px \"Be Vietnam Pro\"')")
        page.wait_for_timeout(900)
        info = page.evaluate(MEASURE)
        if shot and _out_dir():
            _out_dir().mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(_out_dir() / shot))
            page.evaluate("document.querySelector('[data-compare-scroll]').scrollLeft = 99999")   # hai cot cuoi: da thue + lich xem
            page.wait_for_timeout(400)
            page.screenshot(path=str(_out_dir() / shot.replace(".png", "-cuon-phai.png")))
        info["errs"] = errs
        return info
    finally:
        ctx.close()


def _check(info, n):
    assert not info["errs"], info["errs"]
    assert len(info["cols"]) == n and info["width"] == 390
    heads = {round(c["head_h"]) for c in info["cols"]}
    assert len(heads) == 1 and round(info["lh_h"]) in heads, (heads, info["lh_h"])      # nhan trai thang hang voi dau cot
    for c in info["cols"]:
        if c["pick_top"] is not None:
            assert c["pick_top"] >= c["last_bottom"] - 0.5, ("nut Luu de len chu", c)
            assert c["pick_bottom"] <= c["head_bottom"] + 0.5, ("nut Luu tran dau cot", c)
        assert c["last_bottom"] <= c["head_bottom"] + 0.5, ("chu tran dau cot, de len hang Gia", c)
        assert c["scroll_h"] <= c["client_h"] + 1, c


def test_no_overlap_gone_and_viewing(world):
    info = _measure(world, HOMES, "so-sanh-da-thue-va-lich-xem-390.png")
    _check(info, 4)
    assert info["fonts"], "phong Be Vietnam Pro chua nap"


def test_no_overlap_plain_columns(world):
    _check(_measure(world, HOMES[:1] + [_home("k5", "Căn hộ 1 phòng ngủ Mỹ An")]), 2)


def test_no_overlap_dark(world):
    _check(_measure(world, HOMES, "so-sanh-toi-390.png", scheme="dark"), 4)
