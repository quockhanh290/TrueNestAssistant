"""RFORM5 09/12: 5 loi mini app khach thue Khanh thay tren iPhone (staging bc2c4690, tieng Anh, che do toi).

1. /me rong -> «Rieng tu & ho so» phai mo trang Rieng tu that (khong lap lai khoi «Chua co yeu cau» cua trang chu).
2. ban do tai cham: mapmode + gmap-near.js + script Google duoc hoi song song voi texts/draft (truoc: noi tiep).
3. chip ngan sach 5..30 tr nam tren 1 dong o 390px; chip so phong cung vay.
4. khoi «Them cho sat hon» la mot khoi lien (than vuong goc tren), o toi thieu rong het khung va co nhan «Ngan sach toi thieu» (chu da duyet).
5. «Yeu cau khac» (chu tu do) khong co trong thiet ke khach thue: khong them o nao moi.
Khuon nhu tests/test_r3_near_layout_09_12.py (server that, Chromium that, Telegram gia). Chay: python -m pytest tests/test_rform5_09_12.py -q --timeout=120"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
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
FAKE_GMAPS = ("(function(){function L(){return {remove:function(){}}}window.google={maps:{Map:function(el,o){this.addListener=L;this.fitBounds=function(){};"
              "var r=document.createElement('div');r.className='gm-style';r.style.cssText='position:absolute;inset:0';el.appendChild(r)},"
              "Marker:function(){this.addListener=L;this.setMap=function(){};this.setPosition=function(){}},Circle:function(){this.setMap=function(){};this.setCenter=function(){};"
              "this.setRadius=function(){};this.getBounds=function(){return {}}},SymbolPath:{CIRCLE:0}}};setTimeout(function(){window.__tnGmapReady&&window.__tnGmapReady()},5)})();")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server
    from renter import renter_create

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("rform5") / "rform5.db")
    server.DEV_MODE = True
    db.init_db()
    drafts = {lang: dict(renter_create.draft_page(777000111, time.time()), lang=lang, texts=renter_create._texts(lang)) for lang in ("en", "vi")}
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, drafts=drafts)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(world, path, lang="en", mode="static", log=None):
    from renter import renter_text
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1, color_scheme="dark")
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'")))
    ctx.route(re.compile(r"maps\.googleapis\.com/maps/api/js"), lambda r: (log.append("google") if log is not None else None) or r.fulfill(status=200, content_type="application/javascript", body=FAKE_GMAPS))
    png = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082")
    ctx.route(re.compile(r"/near-map\.png"), lambda r: r.fulfill(status=200, content_type="image/png", body=png))

    def api(route):
        p = route.request.url.split("?", 1)[0]
        name = p.split("/api/renter/")[-1]
        if log is not None:
            log.append(name)
        if name == "near/mapmode":
            body = {"mode": "dynamic", "key": "K", "center": [16.04, 108.2]} if mode == "dynamic" else {"mode": "static"}
        elif name == "near/map":
            body = {"map": {"url": "/near-map.png", "m_per_pct": 118}}
        elif name == "me":
            body = {"lang": lang, "server_lang": lang, "texts": renter_text.hub_texts(lang), "request": None, "requests": [], "today": [], "rows": [],
                    "privacy": None, "renter_name": None, "offers_card": None, "profile_path": None, "sponsored": None, "sponsored_texts": {}}
        elif name == "draft":
            body = world.drafts[lang]
        else:
            return route.continue_()
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
    ctx.route(re.compile(r"/api/renter/"), api)
    page = ctx.new_page()
    page.goto(world.base + path + "?demo=1&lang=" + lang)
    return ctx, page


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_privacy_row_on_empty_hub_opens_the_privacy_page(world, lang):
    ctx, page = _open(world, "/v3/me", lang)
    try:
        page.wait_for_selector("[data-me-state=empty] [data-me-row=privacy]", timeout=15000)
        page.click("[data-me-row=privacy]")
        page.wait_for_selector("[data-privacy-page][data-privacy-state=empty]", timeout=8000)
        assert "/v3/me/privacy" in page.evaluate("location.pathname")
        assert page.query_selector("[data-privacy-private] [data-privacy-row=language]") is not None
        assert page.query_selector("[data-privacy-row=never]") is not None
        # khong lap lai khoi «Chua co yeu cau» + nut tao cua trang chu
        assert page.query_selector("[data-privacy-page] [data-state-block]") is None and page.query_selector("[data-privacy-page] [data-me-create]") is None
    finally:
        ctx.close()


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_budget_chips_one_line_and_more_block_is_one_piece(world, lang):
    ctx, page = _open(world, "/v3/request/new", lang)
    try:
        page.wait_for_selector("[data-create-state=form]", timeout=15000)
        page.wait_for_timeout(500)
        tops = page.evaluate("[...document.querySelectorAll('[data-create-quick] button')].map(b=>Math.round(b.getBoundingClientRect().top))")
        assert len(tops) == 6 and len(set(tops)) == 1, tops
        beds = page.evaluate("[...document.querySelectorAll('[data-row=accepted_bedrooms] .seg > button')].map(b=>Math.round(b.getBoundingClientRect().top))")
        assert len(set(beds)) == 1, beds
        pads = page.evaluate("['max_price','accepted_bedrooms'].map(n=>{var r=document.querySelector('[data-row='+n+']').getBoundingClientRect(),i=document.querySelector('[data-row='+n+'] input,[data-row='+n+'] .seg button').getBoundingClientRect();return Math.round(i.left-r.left)})")
        assert pads[0] == pads[1], pads                     # the ngan sach khong lech le so voi the phong ngu
        page.click("[data-create-more]")
        page.wait_for_timeout(300)
        info = page.evaluate("""()=>{var b=document.querySelector('[data-create-more-body]'),h=document.querySelector('[data-create-more]'),m=document.querySelector('[data-row=min_price]');
          var cs=getComputedStyle(b);return {tl:cs.borderTopLeftRadius,tr:cs.borderTopRightRadius,gap:Math.round(b.getBoundingClientRect().top-h.getBoundingClientRect().bottom),
          minw:Math.round(m.querySelector('input').getBoundingClientRect().width),groupw:Math.round(b.getBoundingClientRect().width),label:m.querySelector('.tn-fr__lb').textContent.trim()}}""")
        assert info["tl"] == "0px" and info["tr"] == "0px" and info["gap"] == 0, info
        assert info["minw"] >= info["groupw"] - 40, info          # o toi thieu rong het khung (truoc: chi nua)
        assert info["label"] == {"en": "Minimum budget", "vi": "Ngân sách tối thiểu"}[lang], info
        # RFREE (Khanh duyet 09/12): o «Yeu cau khac» luon hien cuoi More detail; ngoai no khong co o nhap van ban nhieu dong nao khac
        areas = page.evaluate("[...document.querySelectorAll('[data-create-more-body] textarea')].map(t=>t.closest('[data-row]').getAttribute('data-row'))")
        assert areas == ["free_text"], areas
    finally:
        ctx.close()


def test_map_requests_start_in_parallel_with_draft(world):
    log = []
    ctx, page = _open(world, "/v3/request/new", "en", "dynamic", log)
    try:
        page.wait_for_selector("[data-near-gmap-slot] .gm-style", timeout=15000)
        assert "near/mapmode" in log and "draft" in log and "google" in log
        # mapmode phai duoc hoi truoc khi ban nhap tra ve xong, va khong hoi lai lan hai (so luot dem o may chu khong tang)
        assert log.count("near/mapmode") == 1, log
        assert log.index("near/mapmode") <= log.index("draft") + 1, log
    finally:
        ctx.close()
