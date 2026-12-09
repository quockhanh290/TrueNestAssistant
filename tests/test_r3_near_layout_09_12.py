"""RENTMAP-FIX 09/12: o Khu vuc (ghim + ban kinh) cua man Chinh sua nhu cau khach thue v3 (Khanh thu iPhone toi, 09/12).

Loi Khanh bao: (1) khoi Khu vuc nam ngoai the, lech le; (2) o tim + ban do chi rong nua khung (nhom la luoi 2 cot cua Ngan sach);
(3) hai o trang che ban do Google (luat `.r3-near__map img{position:absolute;inset:0;100%}` de len anh nut zoom cua Google);
(4) «Dung vi tri hien tai» la chu tro; (5) «Ko cuon dc luon»: gestureHandling 'greedy' nuot cu chi keo doc cua ban do.
Khuon nhu tests/test_bwfix2_v3_detail_shots.py: server.py that (DB tam, WEBAPP_DEV), Chromium that, Telegram gia, API khach gia.
Anh: bien moi truong NEARFIX_SHOT_DIR (mac dinh khong chup).
Chay: python -m pytest tests/test_r3_near_layout_09_12.py -q --timeout=120
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RID = "rr:aaaaaaaaaaaa"
FAKE_GMAPS = r"""(function(){
function L(){return {remove:function(){}}}
function Ctl(){}
window.google={maps:{
  Map:function(el,o){window.__gmOpts=o;this.addListener=L;this.fitBounds=function(){};
    var root=document.createElement('div');root.className='gm-style';root.style.cssText='position:absolute;inset:0;background:#cde';
    var b=document.createElement('button');b.className='gm-zoom';b.style.cssText='position:absolute;right:8px;top:8px;width:40px;height:40px;background:#fff';
    var im=document.createElement('img');im.alt='';im.src='data:image/gif;base64,R0lGODlhAQABAAAAACw=';im.style.cssText='width:18px;height:18px';
    b.appendChild(im);root.appendChild(b);el.appendChild(root);window.__gmZoomImg=im;},
  Marker:function(){this.addListener=L;this.setMap=function(){};this.setPosition=function(){}},
  Circle:function(){this.setMap=function(){};this.setCenter=function(){};this.setRadius=function(){};this.getBounds=function(){return {}}},
  SymbolPath:{CIRCLE:0}}};
setTimeout(function(){window.__tnGmapReady&&window.__tnGmapReady()},20);
})();"""


def _page_json(lang="vi"):
    sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp"))
    from renter import renter_rules
    now = time.time()
    row = {"id": RID, "language": lang, "status": "active", "expires_at": int(now) + 7 * 86400, "created_at": int(now) - 86400,
           "parsed_fields": {"max_price": 8000000, "accepted_bedrooms": [0],
                             "areas": [{"name": "Ngũ Hành Sơn", "district": "Ngũ Hành Sơn", "ward": None}], "district": "Ngũ Hành Sơn"},
           "edits_used": 0}
    page = renter_rules.edit_page(row, now)
    page["sponsored"] = None; page["sponsored_texts"] = {}
    page["summary"] = {"price_text": "≤ 8 triệu", "beds_text": "Studio", "areas_text": "Ngũ Hành Sơn", "move_in_text": "",
                       "chips": [], "left_text": "Sửa không giới hạn · Còn 7 ngày", "dots": {"used": 0, "total": 3}}
    page["stock"] = None; page["market"] = None
    return page


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("nearfix") / "nearfix.db")
    server.DEV_MODE = True
    db.init_db()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, page=_page_json(), page_ru=_page_json("ru"))
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


# 1x1 PNG cho anh ban do tinh
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082")


def _open(world, mode="static", scheme="light", path=None, lang="vi"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme).replace(
        "isExpanded:true}}", "isExpanded:true,LocationManager:{init:function(cb){cb()},getLocation:function(cb){cb({latitude:16.05,longitude:108.2})}}}}")))
    ctx.on("console", lambda m: print("CONSOLE", m.text) if os.environ.get("NEARFIX_DEBUG") else None)
    ctx.route(re.compile(r"maps\.googleapis\.com/maps/api/js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_GMAPS))
    ctx.route(re.compile(r"/img-test/|/near-map\.png"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))

    def api(route):
        url = route.request.url
        p = url.split("?", 1)[0]
        body = None
        if p.endswith("/api/renter/request/" + RID) and route.request.method == "GET":
            body = world.page_ru if lang == "ru" else world.page
        elif p.endswith("/api/renter/near/mapmode"):
            body = {"mode": "dynamic", "key": "FAKEKEY", "center": [16.04435, 108.20265]} if mode == "dynamic" else {"mode": "static"}
        elif p.endswith("/api/renter/near/map"):
            body = {"map": {"url": "/near-map.png", "m_per_pct": 118}}
        elif "/api/renter/" in p:
            body = {}
        if body is None:
            return route.continue_()
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))

    ctx.route(re.compile(r"/api/renter/"), api)
    page = ctx.new_page()
    page.goto(world.base + (path or "/v3/request/" + RID) + "?demo=1")
    page.wait_for_selector("[data-r3-near]", timeout=15000)
    if mode == "dynamic":
        page.wait_for_selector("[data-near-gmap-slot] .gm-style", timeout=8000)
    else:
        page.wait_for_selector("[data-near-map] img", timeout=8000)
    page.wait_for_timeout(300)
    return ctx, page


def _shot(page, name):
    d = os.environ.get("NEARFIX_SHOT_DIR")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        page.locator("[data-near-host]").scroll_into_view_if_needed()
        page.screenshot(path=str(Path(d) / (name + ".png")))


def _rect(page, sel):
    return page.evaluate("s=>{var e=document.querySelector(s);var r=e.getBoundingClientRect();return {x:r.left,w:r.width,h:r.height,y:r.top}}", sel)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_near_is_its_own_card_full_width(world, scheme):
    ctx, page = _open(world, "static", scheme)
    try:
        _shot(page, "sau-" + scheme)
        card = _rect(page, "[data-near-host]")
        budget = _rect(page, '.tn-fg:has([data-row="min_price"])')
        assert abs(card["x"] - budget["x"]) <= 1 and abs(card["w"] - budget["w"]) <= 2, (card, budget)
        assert page.evaluate("getComputedStyle(document.querySelector('[data-near-host]')).borderRadius") not in ("0px", "")
        assert page.evaluate("!document.querySelector('[data-near-host]').closest('.tn-fg')") or \
            page.evaluate("document.querySelector('[data-near-host]').closest('.tn-fg')!==document.querySelector('.tn-fg:has([data-row=min_price])')")
        for sel in ("[data-near-q]", "[data-near-map]"):
            r = _rect(page, sel)
            inner = card["w"] - 32
            assert abs(r["w"] - inner) <= 2, (sel, r, card)
    finally:
        ctx.close()


def test_location_button_is_a_real_button(world):
    ctx, page = _open(world, "static")
    try:
        if not page.query_selector("[data-near-loc]"):
            page.evaluate("0")
            pytest.skip("canLocate false in this browser (no Telegram location)")
        r = _rect(page, "[data-near-loc]")
        assert r["h"] >= 44 and page.evaluate("document.querySelector('[data-near-loc] svg')!==null")
        assert page.evaluate("getComputedStyle(document.querySelector('[data-near-loc]')).borderTopWidth") != "0px"
    finally:
        ctx.close()


def test_no_css_rule_touches_google_inner_images(world):
    ctx, page = _open(world, "dynamic")
    try:
        _shot(page, "sau-dyn-light")
        im = page.evaluate("""()=>{var i=window.__gmZoomImg;var s=getComputedStyle(i);return {pos:s.position,w:i.getBoundingClientRect().width,h:i.getBoundingClientRect().height}}""")
        assert im["pos"] == "static" and im["w"] <= 20 and im["h"] <= 20, im      # khong bi keo phu kin o
        # khong luat nao trong the style cua near chon `img`/`svg` ma khong gioi han vao ban do tinh
        css = page.evaluate("document.getElementById('r3-near-css').textContent")
        for rule in re.findall(r"([^{}]+)\{", css):
            if re.search(r"\b(img|svg)\b", rule):
                assert "[data-near-map]" in rule or ".r3-near__loc svg" in rule, rule
        assert page.evaluate("window.__gmOpts.gestureHandling") == "cooperative"
    finally:
        ctx.close()


def _swipe(ctx, page, x, y, dy):
    cdp = ctx.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    steps = 12
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y - dy * i / steps}]})
        page.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(400)


def _scroll_top(page):
    return page.evaluate("Math.max(window.scrollY, document.scrollingElement.scrollTop, document.body.scrollTop)")


@pytest.mark.parametrize("mode", ["static", "dynamic"])
def test_page_scrolls_with_one_finger_outside_and_on_the_map(world, mode):
    ctx, page = _open(world, mode)
    try:
        assert page.evaluate("document.documentElement.scrollHeight") > 900     # co cho de cuon
        page.evaluate("window.scrollTo(0,0)")
        _swipe(ctx, page, 20, 600, 200)      # le trai, ngoai moi o
        a = _scroll_top(page)
        assert a > 50, ("outside", a)
        page.locator("[data-near-host]").scroll_into_view_if_needed()
        page.evaluate("window.scrollBy(0,-0)")
        box = page.evaluate("(()=>{var r=document.querySelector('.r3-near__map').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.top,r.bottom]})()")
        if box[2] < 0 or box[3] > 844:
            page.evaluate("window.scrollBy(0,%d)" % int(box[2] - 100)); box = page.evaluate("(()=>{var r=document.querySelector('.r3-near__map').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        before = _scroll_top(page)
        _swipe(ctx, page, box[0], box[1], 150)
        after = _scroll_top(page)
        assert after > before + 30, ("on map", mode, before, after)
    finally:
        ctx.close()


@pytest.mark.parametrize("lang", ["vi", "ru"])
def test_hint_text_clears_the_search_box_by_8px(world, lang):
    ctx, page = _open(world, "static", "light", lang=lang)
    try:
        _shot(page, "sau-hint-" + lang)
        hint = _rect(page, ".r3-near__p")
        q = _rect(page, "[data-near-q]")
        assert hint["h"] >= 18 and q["y"] - (hint["y"] + hint["h"]) >= 8, (lang, hint, q)
        assert page.evaluate("document.querySelector('.r3-near__p').scrollHeight <= document.querySelector('.r3-near__p').clientHeight + 1")
    finally:
        ctx.close()
