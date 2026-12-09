"""RENTMAP-FIX2 09/12: o Khu vuc cua man Chinh sua nhu cau khach thue (/v3/request/:id) - Khanh thu iPhone: «cuon duoc roi nhung
hoi lag, drop pin thi lag».

Do (Chromium, CPU cham 4x, mang tre 150 ms, ban do Google that che do dev, trung vi 5 lan): cham ban do -> ghim hien 293 ms
(ghim chi ve sau khi may chu tra loi), moi lan cham/doi ban kinh ve lai ca o 2 lan (innerHTML, go ban do ra gan lai).
Sua: ghim + vong hien ngay o diem cham, dong thong bao doi tai cho; may chu tra diem lam tron thi ve lai + khung; loi thi tra
ghim cu. Va gmap-near.js nap kem ?v=<ma noi dung> (Cloudflare tra max-age=14400 cho tep khong ?v=, iPhone giu ban cu toi 4 gio).
Khuon nhu tests/test_r3_near_layout_09_12.py (server that, Chromium, Telegram gia, API khach gia, Google gia).
Chay: python -m pytest tests/test_rentmap_fix2_09_12.py -q --timeout=120
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
import threading
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from test_v3fix_post import FAKE_TG  # noqa: E402
from test_r3_near_layout_09_12 import PNG, RID, _page_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# Google gia: giu ham nghe 'click' cua ban do de test cham duoc; ghi lai vi tri ghim, setMap(null), fitBounds.
FAKE_GMAPS = r"""(function(){
window.__g={clicks:[],marker:null,markers:0,fits:0,cleared:0};
function L(){return {remove:function(){}}}
function ll(p){return {lat:function(){return p.lat},lng:function(){return p.lng}}}
window.google={maps:{
  Map:function(el,o){var self=this;this.addListener=function(ev,fn){if(ev==='click')window.__g.clicks.push(fn);return L()};
    this.fitBounds=function(){window.__g.fits++};this.get=function(k){return o[k]};
    var root=document.createElement('div');root.className='gm-style';root.style.cssText='position:absolute;inset:0';el.appendChild(root);},
  Marker:function(o){window.__g.markers++;window.__g.marker=o.position;this.addListener=L;
    this.setMap=function(m){if(!m){window.__g.marker=null;window.__g.cleared++}};this.setPosition=function(p){window.__g.marker=p}},
  Circle:function(o){window.__g.radius=o.radius;this.setMap=function(){};this.setCenter=function(){};this.setRadius=function(r){window.__g.radius=r};this.getBounds=function(){return {}}},
  SymbolPath:{CIRCLE:0}}};
window.__gTap=function(lat,lng){window.__g.clicks.forEach(function(fn){fn({latLng:ll({lat:lat,lng:lng})})})};
setTimeout(function(){window.__tnGmapReady&&window.__tnGmapReady()},20);
})();"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("rentmapfix2") / "rentmapfix2.db")
    server.DEV_MODE = True
    db.init_db()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, page=_page_json())
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(world):
    """Trang that o che do ban do dong; POST /api/renter/near bi GIU lai trong world.held cho test tu tra loi."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    ctx.route(re.compile(r"maps\.googleapis\.com/maps/api/js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_GMAPS))
    ctx.route(re.compile(r"/near-map\.png"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    held, scripts = [], []

    def api(route):
        p = route.request.url.split("?", 1)[0]
        if p.endswith("/api/renter/near") and route.request.method == "POST":
            held.append(route)
            return None
        body = {}
        if p.endswith("/api/renter/request/" + RID) and route.request.method == "GET":
            body = world.page
        elif p.endswith("/api/renter/near/mapmode"):
            body = {"mode": "dynamic", "key": "FAKEKEY", "center": [16.04435, 108.20265]}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))

    ctx.route(re.compile(r"/api/renter/"), api)
    page = ctx.new_page()
    page.on("request", lambda r: scripts.append(r.url) if "gmap-near.js" in r.url else None)
    page.goto(world.base + "/v3/request/" + RID + "?demo=1")
    page.wait_for_selector("[data-near-gmap-slot] .gm-style", timeout=15000)
    page.wait_for_timeout(200)
    page.evaluate("""(()=>{window.__rebuilds=0;var h=document.querySelector('[data-near-host]');
      new MutationObserver(function(l){l.forEach(function(x){if(x.target===h)window.__rebuilds++})}).observe(h,{childList:true});})()""")
    return ctx, page, held, scripts


def _answer(held, lat, lon, km=2, status=200):
    route = held.pop(0)
    if status != 200:
        return route.fulfill(status=status, content_type="application/json",
                             body=json.dumps({"error": "bad_field", "reason": "outside", "text": "Ngoài vùng"}))
    body = {"near": {"lat": lat, "lon": lon, "radius_m": km * 1000}, "sentence": "x", "areas": ["Hải Châu"], "frame": {"x": 50, "y": 50}}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))


def _g(page):
    return page.evaluate("JSON.parse(JSON.stringify(window.__g, function(k,v){return k==='clicks'?v.length:v}))")


def test_lazy_map_script_is_loaded_with_content_version(world):
    """Cloudflare tra max-age=14400 cho tep .js khong ?v=; gmap-near.js nap kem ?v= nhu moi tep khac cua index."""
    html = urllib.request.urlopen(world.base + "/v3/request/" + RID).read().decode("utf-8")
    m = re.search(r'<meta name="tn-lazy-gmap-near" content="(/static/v3/gmap-near\.js\?v=[0-9a-f]{12})">', html)
    assert m, "thieu meta tn-lazy-gmap-near co ?v="
    head = urllib.request.urlopen(world.base + m.group(1)).headers
    assert "immutable" in head.get("Cache-Control", ""), head.get("Cache-Control")
    ctx, page, held, scripts = _open(world)
    try:
        assert scripts and all(re.search(r"gmap-near\.js\?v=[0-9a-f]{12}$", u) for u in scripts), scripts
    finally:
        ctx.close()


def test_pin_shows_at_once_then_snaps_to_server_point(world):
    ctx, page, held, scripts = _open(world)
    try:
        page.evaluate("window.__gTap(16.0612345, 108.2212345)")
        page.wait_for_timeout(150)
        g = _g(page)
        assert len(held) == 1, "chua goi may chu"
        # Ghim hien ngay o diem cham, truoc khi may chu tra loi; chua khung lai; o khong bi ve lai (ban do khong bi go ra)
        assert g["marker"] == {"lat": 16.0612345, "lng": 108.2212345}, g
        assert g["fits"] == 0 and g["radius"] == 2000, g
        assert page.evaluate("window.__rebuilds") == 0
        assert page.evaluate("document.querySelector('[data-near-msg]').textContent").strip() != ""
        _answer(held, 16.061, 108.221)
        page.wait_for_function("window.__g.fits === 1", timeout=5000)
        g = _g(page)
        assert g["marker"] == {"lat": 16.061, "lng": 108.221} and g["markers"] == 1, g
        assert page.evaluate("window.__rebuilds") == 1             # mot lan ve lai khi co ket qua (chip bat, nut Xoa)
        assert page.locator('[data-km="3"]').is_enabled()
        # Doi ban kinh: vong doi + khung ngay; may chu tra cung diem -> khong ve/khung lai lan nua
        page.locator('[data-km="3"]').click()
        page.wait_for_timeout(100)
        g = _g(page)
        assert g["radius"] == 3000 and g["fits"] == 2, g
        _answer(held, 16.061, 108.221, km=3)
        page.wait_for_timeout(300)
        assert _g(page)["fits"] == 2
    finally:
        ctx.close()


def test_refused_pin_goes_back(world):
    ctx, page, held, scripts = _open(world)
    try:
        page.evaluate("window.__gTap(16.05, 108.20)")
        page.wait_for_timeout(100)
        assert _g(page)["marker"] == {"lat": 16.05, "lng": 108.20}
        _answer(held, 0, 0, status=400)                               # ngoai vung: chua tung co ghim -> ghim tam bi go
        page.wait_for_function("window.__g.marker === null", timeout=5000)
        assert "--bad" in page.evaluate("document.querySelector('[data-near-msg]').className")
        page.evaluate("window.__gTap(16.07, 108.22)"); page.wait_for_timeout(100)
        _answer(held, 16.07, 108.22)
        page.wait_for_function("window.__g.marker && window.__g.marker.lat === 16.07", timeout=5000)
        page.evaluate("window.__gTap(10.0, 106.0)"); page.wait_for_timeout(100)
        _answer(held, 0, 0, status=400)                               # co ghim cu -> tra ve ghim cu
        page.wait_for_function("window.__g.marker && window.__g.marker.lat === 16.07", timeout=5000)
    finally:
        ctx.close()
